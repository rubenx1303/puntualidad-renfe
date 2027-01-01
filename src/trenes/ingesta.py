"""Capa bronce.

- compactar(): junta las fotos del tiempo real (una cada ~10 min) en un Parquet por día.
- horario(): descarga el horario oficial (GTFS) de una red y guarda el de cada día.
"""

import codecs
import gzip
import json
import shutil
import tempfile
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb

from . import bronze, config

# Columnas fijas para que todos los días tengan el mismo esquema aunque el feed cambie
COLS_VIAJES = {
    "red": "VARCHAR", "capturado": "TIMESTAMPTZ", "feed_ts": "BIGINT", "entidad_id": "VARCHAR",
    "trip_id": "VARCHAR", "relacion": "VARCHAR", "stop_id": "VARCHAR", "llegada": "BIGINT",
    "retraso_s": "INTEGER", "fecha_salida": "VARCHAR",
}
COLS_POSICIONES = {
    "red": "VARCHAR", "capturado": "TIMESTAMPTZ", "feed_ts": "BIGINT", "entidad_id": "VARCHAR",
    "trip_id": "VARCHAR", "vehiculo_id": "VARCHAR", "etiqueta": "VARCHAR", "lat": "DOUBLE", "lon": "DOUBLE",
    "estado": "VARCHAR", "stop_id": "VARCHAR", "ts": "BIGINT",
}
COLS_AVISOS = {
    "capturado": "TIMESTAMPTZ", "aviso_id": "VARCHAR", "inicio": "BIGINT", "fin": "BIGINT",
    "entidades": "VARCHAR", "texto": "VARCHAR",
}
REDES_RT = {"cercanias": ("trip_updates", "vehicle_positions"), "ld": ("trip_updates_LD", "vehicle_positions_LD")}


def _int(x, tope: int = 2**31 - 1):
    """Entero, o vacío si llega texto o un número imposible: un valor raro no debe tirar la carga entera."""
    try:
        n = int(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if abs(n) <= tope else None


def _ts(x):
    """Segundos desde 1970, hasta el año 2100."""
    n = _int(x, 4_102_444_800)
    return n if n is None or n >= 0 else None


def _real(x):
    try:
        n = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if abs(n) <= 180 else None   # solo se usa para coordenadas; descarta también nan e infinito


def _aplanar(foto: dict):
    """Una foto (feeds GTFS-Realtime en JSON) -> filas planas, sin interpretar nada."""
    cap = foto["capturado"]
    datetime.fromisoformat(cap)   # sin hora de captura válida, la foto no sirve
    for red, (f_viajes, f_pos) in REDES_RT.items():
        tu = foto.get(f_viajes) or {}
        ts = _ts((tu.get("header") or {}).get("timestamp"))
        for e in (tu.get("entity") or []):
            t = (e.get("tripUpdate") or {})
            paradas = t.get("stopTimeUpdate") or [{}]  # un tren cancelado o sin parada no trae ninguna
            for s in paradas:
                hora = s.get("arrival") or s.get("departure") or {}
                yield "viajes", {
                    "red": red, "capturado": cap, "feed_ts": ts, "entidad_id": e.get("id"),
                    "trip_id": (t.get("trip") or {}).get("tripId"),
                    "relacion": (t.get("trip") or {}).get("scheduleRelationship"),
                    "stop_id": s.get("stopId"), "llegada": _ts(hora.get("time")),
                    # el feed de larga distancia trae el retraso; el de Cercanías no
                    "retraso_s": _int(hora.get("delay", t.get("delay"))),
                    "fecha_salida": (t.get("trip") or {}).get("startDate"),
                }
        vp = foto.get(f_pos) or {}
        ts_vp = _ts((vp.get("header") or {}).get("timestamp"))
        for e in (vp.get("entity") or []):
            v = (e.get("vehicle") or {})
            yield "posiciones", {
                "red": red, "capturado": cap, "feed_ts": ts_vp, "entidad_id": e.get("id"),
                "trip_id": (v.get("trip") or {}).get("tripId"), "vehiculo_id": (v.get("vehicle") or {}).get("id"),
                "etiqueta": (v.get("vehicle") or {}).get("label"),
                "lat": _real((v.get("position") or {}).get("latitude")),
                "lon": _real((v.get("position") or {}).get("longitude")),
                "estado": v.get("currentStatus"), "stop_id": v.get("stopId"), "ts": _ts(v.get("timestamp")),
            }
    al = foto.get("alerts") or {}
    for e in (al.get("entity") or []):
        a = (e.get("alert") or {})
        periodo = (a.get("activePeriod") or [{}])[0]
        textos = (a.get("descriptionText") or {}).get("translation") or [{}]
        yield "avisos", {
            "capturado": cap, "aviso_id": e.get("id"), "inicio": _ts(periodo.get("start")),
            "fin": _ts(periodo.get("end")), "entidades": json.dumps(a.get("informedEntity", []), ensure_ascii=False),
            "texto": textos[0].get("text"),
        }


def _columnas(cols: dict) -> str:
    return "{" + ", ".join(f"'{k}': '{v}'" for k, v in cols.items()) + "}"


def _dias(con, solo_cerrados: bool) -> list[str]:
    hoy = con.execute("SELECT strftime(now(), '%Y-%m-%d')").fetchone()[0]  # hora de Madrid
    return [d for (d,) in con.execute("SELECT DISTINCT dia FROM t ORDER BY 1").fetchall()
            if not (solo_cerrados and d >= hoy)]


def compactar(carpeta: Path | None = None, solo_cerrados: bool = False) -> None:
    """Fotos sueltas -> bronce/viajes_rt, posiciones y avisos, un fichero por día (hora de Madrid).

    solo_cerrados: deja fuera el día en curso (en GitHub, así cada fichero se escribe una sola vez)."""
    carpeta = carpeta or config.FOTOS_DIR
    fotos = sorted(carpeta.rglob("*.json.gz"))
    if not fotos:
        print("[bronce] no hay fotos que compactar", flush=True)
        return
    tmp = Path(tempfile.mkdtemp(prefix="trenes-"))
    salidas = {n: gzip.open(tmp / f"{n}.ndjson.gz", "wt", encoding="utf-8") for n in ("viajes", "posiciones", "avisos")}
    rotas = 0
    for f in fotos:
        try:
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                filas = list(_aplanar(json.load(fh)))
        except Exception as e:  # cortada, con otro formato...: se pierde esa foto, no las demás
            rotas += 1
            print(f"[bronce] foto descartada {f.name}: {e!r}", flush=True)
            continue
        for tabla, fila in filas:
            salidas[tabla].write(json.dumps(fila, ensure_ascii=False) + "\n")
    for s in salidas.values():
        s.close()
    print(f"[bronce] {len(fotos)} fotos leídas ({rotas} dañadas)", flush=True)
    if rotas == len(fotos):
        raise RuntimeError("ninguna foto se puede leer: ¿ha cambiado Renfe el formato?")

    con = duckdb.connect()
    con.execute(f"SET timezone = '{config.ZONA}'")
    try:
        for tabla, cols, destino, claves, orden in [
            ("viajes", COLS_VIAJES, "viajes_rt", ["red", "feed_ts", "entidad_id", "stop_id"],
             "red, trip_id, stop_id, capturado"),
            ("posiciones", COLS_POSICIONES, "posiciones", ["red", "feed_ts", "entidad_id"],
             "red, vehiculo_id, trip_id, capturado"),
        ]:
            distinto = "red, feed_ts, entidad_id" + (", stop_id" if tabla == "viajes" else "")
            con.execute(f"""CREATE OR REPLACE TEMP TABLE t AS
                SELECT DISTINCT ON ({distinto}) *, strftime(capturado, '%Y-%m-%d') AS dia
                FROM read_json('{(tmp / f'{tabla}.ndjson.gz').as_posix()}', format='newline_delimited',
                               columns={_columnas(cols)})
                ORDER BY capturado""")
            if tabla == "posiciones":
                # El retraso sale de los viajes; de las posiciones solo se usa la última foto (el mapa).
                # Con la última de cada hora basta y el repositorio crece mucho menos.
                con.execute("""CREATE OR REPLACE TEMP TABLE t AS SELECT * FROM t
                    QUALIFY capturado = max(capturado) OVER (PARTITION BY red, date_trunc('hour', capturado))""")
            for dia in _dias(con, solo_cerrados):
                n = bronze.upsert(con, f"SELECT * EXCLUDE (dia) FROM t WHERE dia = '{dia}'",
                                  config.BRONZE_DIR / destino / f"dia={dia}.parquet", claves, "renfe_gtfs_rt", orden)
                print(f"[bronce] {destino} {dia}: {n} filas", flush=True)

        # Los avisos se repiten en cada foto: se guardan una vez por día con su primera y última aparición
        con.execute(f"""CREATE OR REPLACE TEMP TABLE t AS
            SELECT strftime(capturado, '%Y-%m-%d') AS dia, aviso_id, texto, inicio, fin, entidades,
                   min(capturado) AS primera_vez, max(capturado) AS ultima_vez
            FROM read_json('{(tmp / 'avisos.ndjson.gz').as_posix()}', format='newline_delimited',
                           columns={_columnas(COLS_AVISOS)})
            GROUP BY ALL""")
        for dia in _dias(con, solo_cerrados):
            n = bronze.upsert(con, f"SELECT * EXCLUDE (dia) FROM t WHERE dia = '{dia}'",
                              config.BRONZE_DIR / "avisos" / f"dia={dia}.parquet",
                              ["aviso_id", "texto", "inicio", "entidades"], "renfe_gtfs_rt")
            print(f"[bronce] avisos {dia}: {n} filas", flush=True)
    finally:
        con.close()
        shutil.rmtree(tmp, ignore_errors=True)


def _codificacion(ruta: Path) -> str:
    """Renfe publica unos ficheros en UTF-8 y otros en latin-1 (de ahí "Chamart\ufffdn")."""
    dec = codecs.getincrementaldecoder("utf-8")()
    try:
        with open(ruta, "rb") as f:
            while bloque := f.read(1 << 22):
                dec.decode(bloque)
        return "utf-8"
    except UnicodeDecodeError:
        return "latin-1"


def _servicio_dia(con, csv, con_excepciones: bool) -> None:
    """Qué servicio circula cada día: calendar.txt (rango + días de la semana) y, si existe,
    calendar_dates.txt (1 = se añade ese día, 2 = se quita)."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE servicio_dia AS
        WITH c AS (SELECT *, strptime(trim(start_date), '%Y%m%d')::DATE AS ini,
                             strptime(trim(end_date), '%Y%m%d')::DATE AS fin FROM {csv('calendar.txt')})
        SELECT DISTINCT trim(service_id) AS service_id, d::DATE AS fecha
        FROM c, generate_series(c.ini, c.fin, INTERVAL 1 DAY) AS g(d)
        WHERE [trim(monday), trim(tuesday), trim(wednesday), trim(thursday), trim(friday),
               trim(saturday), trim(sunday)][isodow(d)] = '1'""")
    if con_excepciones:
        con.execute(f"""CREATE OR REPLACE TEMP TABLE excepciones AS
            SELECT trim(service_id) AS service_id, strptime(trim(date), '%Y%m%d')::DATE AS fecha,
                   trim(exception_type) AS tipo FROM {csv('calendar_dates.txt')}""")
        con.execute("""CREATE OR REPLACE TEMP TABLE servicio_dia AS
            SELECT * FROM servicio_dia
            WHERE (service_id, fecha) NOT IN (SELECT service_id, fecha FROM excepciones WHERE tipo = '2')
            UNION SELECT service_id, fecha FROM excepciones WHERE tipo = '1'""")


def horario(red: str, dias_atras: int = 3, dias_adelante: int = 1) -> None:
    """Horario oficial (GTFS) de una red: rutas y paradas completas, y el horario de cada día en bronce.
    Los ficheros de Renfe solo cubren unas semanas y cambian, así que se guardan día a día."""
    zip_path = bronze.download(config.GTFS[red], suffix=".zip")
    tmp = Path(tempfile.mkdtemp(prefix="gtfs-"))
    try:
        with zipfile.ZipFile(zip_path) as z:
            nombres = set(z.namelist())
            for n in ("routes.txt", "stops.txt", "trips.txt", "stop_times.txt", "calendar.txt", "calendar_dates.txt"):
                if n in nombres:
                    z.extract(n, tmp)

        cod = {n: _codificacion(tmp / n) for n in ("routes.txt", "stops.txt", "trips.txt")}

        def csv(n):
            enc = cod.get(n, "utf-8")  # stop_times y calendar solo traen códigos y horas
            return (f"read_csv('{(tmp / n).as_posix()}', all_varchar=true, normalize_names=true, "
                    f"encoding='{enc}')")

        con = duckdb.connect()
        try:
            # Se acumulan en vez de sustituirse: Renfe renombra rutas de vez en cuando y los horarios
            # de días anteriores siguen usando los códigos viejos
            for n, destino, clave in (("routes.txt", "rutas", "route_id"), ("stops.txt", "paradas", "stop_id")):
                filas = bronze.upsert(con, f"SELECT * FROM {csv(n)}",
                                      config.BRONZE_DIR / "gtfs" / f"{destino}_{red}.parquet", [clave],
                                      f"renfe_gtfs_{red}")
                print(f"[bronce] gtfs/{destino}_{red}: {filas} filas", flush=True)

            _servicio_dia(con, csv, (tmp / "calendar_dates.txt").exists())
            con.execute(f"CREATE OR REPLACE TEMP TABLE viajes AS SELECT * FROM {csv('trips.txt')}")
            con.execute(f"CREATE OR REPLACE TEMP TABLE paradas_viaje AS SELECT * FROM {csv('stop_times.txt')}")

            hoy, dias = date.today(), 0
            for d in range(-dias_atras, dias_adelante + 1):
                f = hoy + timedelta(days=d)
                destino = config.BRONZE_DIR / f"horario_{red}" / f"fecha={f}.parquet"
                # Solo lo que se usa, sin el relleno de espacios y ordenado: comprime ~3 veces más
                sql = f"""SELECT DATE '{f}' AS fecha, trim(v.route_id) AS route_id, trim(st.trip_id) AS trip_id,
                                 trim(st.stop_id) AS stop_id, trim(st.stop_sequence) AS stop_sequence,
                                 trim(st.arrival_time) AS arrival_time, trim(st.departure_time) AS departure_time
                          FROM paradas_viaje st
                          -- trips.txt trae muchos trip_id con espacios de relleno y stop_times.txt no
                          JOIN viajes v ON trim(v.trip_id) = trim(st.trip_id)
                          JOIN servicio_dia s ON s.service_id = trim(v.service_id)
                          WHERE s.fecha = DATE '{f}'
                          ORDER BY trip_id, try_cast(stop_sequence AS INT)"""
                nuevas = con.execute(f"SELECT count(*) FROM ({sql})").fetchone()[0]
                if nuevas == 0:
                    continue  # ese día ya no (o todavía no) está en el fichero de Renfe
                dias += 1
                if destino.exists():
                    habia = con.execute(f"SELECT count(*) FROM read_parquet('{destino.as_posix()}')").fetchone()[0]
                    # De un día pasado vale el horario que ya había: el fichero de después trae otros trenes.
                    # Salvo que el guardado esté claramente recortado. Y uno recortado no pisa a uno bueno.
                    if nuevas < habia / 2 or (f < hoy and nuevas <= habia * 2):
                        continue
                filas = bronze.overwrite(con, sql, destino, f"renfe_gtfs_{red}")
                print(f"[bronce] horario_{red} {f}: {filas} paradas programadas", flush=True)
            if not dias:
                raise RuntimeError(f"el horario de {red} no trae ninguno de estos días")
        finally:
            con.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        zip_path.unlink(missing_ok=True)
