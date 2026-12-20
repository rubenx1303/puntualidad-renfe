"""Capa bronce.

- compactar(): junta las fotos del tiempo real (una cada ~10 min) en un Parquet por día.
- horario(): descarga el horario oficial (GTFS) y guarda el de Madrid de cada día.
"""

import gzip
import json
import shutil
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

import duckdb

from . import bronze, config

# Columnas fijas para que todos los días tengan el mismo esquema aunque el feed cambie
COLS_VIAJES = {
    "capturado": "TIMESTAMPTZ", "feed_ts": "BIGINT", "entidad_id": "VARCHAR", "trip_id": "VARCHAR",
    "relacion": "VARCHAR", "stop_id": "VARCHAR", "llegada": "BIGINT", "retraso_s": "INTEGER",
}
COLS_POSICIONES = {
    "capturado": "TIMESTAMPTZ", "feed_ts": "BIGINT", "entidad_id": "VARCHAR", "trip_id": "VARCHAR",
    "vehiculo_id": "VARCHAR", "etiqueta": "VARCHAR", "lat": "DOUBLE", "lon": "DOUBLE",
    "estado": "VARCHAR", "stop_id": "VARCHAR", "ts": "BIGINT",
}
COLS_AVISOS = {
    "capturado": "TIMESTAMPTZ", "aviso_id": "VARCHAR", "inicio": "BIGINT", "fin": "BIGINT",
    "entidades": "VARCHAR", "texto": "VARCHAR",
}


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def _aplanar(foto: dict):
    """Una foto (tres feeds GTFS-Realtime en JSON) -> filas planas, sin interpretar nada."""
    cap = foto["capturado"]
    tu = foto.get("trip_updates") or {}
    ts = _int(tu.get("header", {}).get("timestamp"))
    for e in tu.get("entity", []):
        t = e.get("tripUpdate", {})
        paradas = t.get("stopTimeUpdate") or [{}]  # un viaje cancelado no trae paradas
        for s in paradas:
            yield "viajes", {
                "capturado": cap, "feed_ts": ts, "entidad_id": e.get("id"),
                "trip_id": t.get("trip", {}).get("tripId"),
                "relacion": t.get("trip", {}).get("scheduleRelationship"),
                "stop_id": s.get("stopId"), "llegada": _int(s.get("arrival", {}).get("time")),
                "retraso_s": _int(s.get("arrival", {}).get("delay")),
            }
    vp = foto.get("vehicle_positions") or {}
    ts_vp = _int(vp.get("header", {}).get("timestamp"))
    for e in vp.get("entity", []):
        v = e.get("vehicle", {})
        yield "posiciones", {
            "capturado": cap, "feed_ts": ts_vp, "entidad_id": e.get("id"),
            "trip_id": v.get("trip", {}).get("tripId"), "vehiculo_id": v.get("vehicle", {}).get("id"),
            "etiqueta": v.get("vehicle", {}).get("label"),
            "lat": v.get("position", {}).get("latitude"), "lon": v.get("position", {}).get("longitude"),
            "estado": v.get("currentStatus"), "stop_id": v.get("stopId"), "ts": _int(v.get("timestamp")),
        }
    al = foto.get("alerts") or {}
    for e in al.get("entity", []):
        a = e.get("alert", {})
        periodo = (a.get("activePeriod") or [{}])[0]
        textos = a.get("descriptionText", {}).get("translation") or [{}]
        yield "avisos", {
            "capturado": cap, "aviso_id": e.get("id"), "inicio": _int(periodo.get("start")),
            "fin": _int(periodo.get("end")), "entidades": json.dumps(a.get("informedEntity", []), ensure_ascii=False),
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
    tmp = Path(tempfile.mkdtemp(prefix="cercanias-"))
    salidas = {n: gzip.open(tmp / f"{n}.ndjson.gz", "wt", encoding="utf-8") for n in ("viajes", "posiciones", "avisos")}
    rotas = 0
    for f in fotos:
        try:
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                foto = json.load(fh)
        except (OSError, json.JSONDecodeError):
            rotas += 1
            continue
        for tabla, fila in _aplanar(foto):
            salidas[tabla].write(json.dumps(fila, ensure_ascii=False) + "\n")
    for s in salidas.values():
        s.close()
    print(f"[bronce] {len(fotos)} fotos leídas ({rotas} dañadas)", flush=True)

    con = duckdb.connect()
    con.execute(f"SET timezone = '{config.ZONA}'")
    try:
        for tabla, cols, destino, claves in [
            ("viajes", COLS_VIAJES, "viajes_rt", ["feed_ts", "entidad_id", "stop_id"]),
            ("posiciones", COLS_POSICIONES, "posiciones", ["feed_ts", "entidad_id"]),
        ]:
            con.execute(f"""CREATE OR REPLACE TEMP TABLE t AS
                SELECT DISTINCT ON (feed_ts, entidad_id, {'stop_id' if tabla == 'viajes' else 'trip_id'}) *,
                       strftime(capturado, '%Y-%m-%d') AS dia
                FROM read_json('{(tmp / f'{tabla}.ndjson.gz').as_posix()}', format='newline_delimited',
                               columns={_columnas(cols)})
                ORDER BY capturado""")
            for dia in _dias(con, solo_cerrados):
                n = bronze.upsert(con, f"SELECT * EXCLUDE (dia) FROM t WHERE dia = '{dia}'",
                                  config.BRONZE_DIR / destino / f"dia={dia}.parquet", claves, "renfe_gtfs_rt")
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


def horario(dias_atras: int = 3, dias_adelante: int = 1) -> None:
    """Horario oficial (GTFS de Renfe, ~15 MB): rutas y paradas completas, y el horario de Madrid
    por día. El fichero de Renfe solo cubre unas semanas y cambia, así que se guarda cada día."""
    zip_path = bronze.download(config.GTFS_URL, suffix=".zip")
    tmp = Path(tempfile.mkdtemp(prefix="gtfs-"))
    try:
        with zipfile.ZipFile(zip_path) as z:
            for n in ("routes.txt", "stops.txt", "trips.txt", "stop_times.txt", "calendar.txt"):
                z.extract(n, tmp)
        csv = lambda n: f"read_csv('{(tmp / n).as_posix()}', all_varchar=true, normalize_names=true)"  # noqa: E731
        con = duckdb.connect()
        try:
            for n, destino in (("routes.txt", "rutas"), ("stops.txt", "paradas")):
                filas = bronze.overwrite(con, f"SELECT * FROM {csv(n)}",
                                         config.BRONZE_DIR / "gtfs" / f"{destino}.parquet", "renfe_gtfs")
                print(f"[bronce] gtfs/{destino}: {filas} filas", flush=True)

            # Días de cada servicio (calendar.txt: rango de fechas + días de la semana)
            con.execute(f"""CREATE TEMP TABLE servicio_dia AS
                WITH c AS (SELECT *, strptime(trim(start_date), '%Y%m%d')::DATE AS ini,
                                     strptime(trim(end_date), '%Y%m%d')::DATE AS fin FROM {csv('calendar.txt')})
                SELECT DISTINCT trim(service_id) AS service_id, d::DATE AS fecha
                FROM c, generate_series(c.ini, c.fin, INTERVAL 1 DAY) AS g(d)
                WHERE [trim(monday), trim(tuesday), trim(wednesday), trim(thursday), trim(friday),
                       trim(saturday), trim(sunday)][isodow(d)] = '1'""")
            con.execute(f"""CREATE TEMP TABLE viajes AS SELECT * FROM {csv('trips.txt')}
                            WHERE trim(trip_id) LIKE '{config.NUCLEO}%'""")
            con.execute(f"""CREATE TEMP TABLE paradas_viaje AS SELECT * FROM {csv('stop_times.txt')}
                            WHERE trim(trip_id) LIKE '{config.NUCLEO}%'""")

            hoy = date.today()
            for d in range(-dias_atras, dias_adelante + 1):
                f = hoy + timedelta(days=d)
                sql = f"""SELECT DATE '{f}' AS fecha, v.route_id, v.service_id, st.*
                          FROM paradas_viaje st
                          -- trips.txt trae muchos trip_id con espacios de relleno y stop_times.txt no
                          JOIN viajes v ON trim(v.trip_id) = trim(st.trip_id)
                          JOIN servicio_dia s ON s.service_id = trim(v.service_id)
                          WHERE s.fecha = DATE '{f}'"""
                if con.execute(f"SELECT count(*) FROM ({sql})").fetchone()[0] == 0:
                    continue  # ese día ya no (o todavía no) está en el fichero de Renfe
                filas = bronze.overwrite(con, sql, config.BRONZE_DIR / "horario" / f"fecha={f}.parquet", "renfe_gtfs")
                print(f"[bronce] horario {f}: {filas} paradas programadas", flush=True)
        finally:
            con.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        zip_path.unlink(missing_ok=True)
