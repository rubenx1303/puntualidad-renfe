"""Escritura de la capa bronce: datos tal cual llegan, en Parquet, más metadatos de carga.

Las escrituras son idempotentes: si no hay nada nuevo, el fichero no se toca (el repo no crece)."""

import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import requests

from . import config

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "puntualidad-renfe (proyecto de portfolio, datos abiertos)"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def download(url: str, params: dict | None = None, suffix: str = "") -> Path:
    """Descarga a un fichero temporal, con reintentos (y espera si la API nos frena)."""
    last_error = None
    for _ in range(6):
        try:
            with SESSION.get(url, params=params, stream=True, timeout=300) as r:
                if r.status_code == 429:  # límite de peticiones de la API gratuita
                    print("  la API pide esperar; reintento en 65 s", flush=True)
                    time.sleep(65)
                    last_error = "429 Too Many Requests"
                    continue
                r.raise_for_status()
                r.raw.decode_content = True  # descomprime gzip si el servidor lo usa
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                with tmp:
                    shutil.copyfileobj(r.raw, tmp)
                return Path(tmp.name)
        except requests.RequestException as e:
            last_error = e
    raise RuntimeError(f"No se pudo descargar {url}: {last_error}")


def _write(con: duckdb.DuckDBPyConnection, select_sql: str, target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".parquet.tmp")
    con.execute(f"COPY ({select_sql}) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 19)")
    tmp.replace(target)
    return con.execute(f"SELECT count(*) FROM read_parquet('{target.as_posix()}')").fetchone()[0]


META = "EXCLUDE (_source, _ingested_at)"


def _count(con, target: Path) -> int:
    return con.execute(f"SELECT count(*) FROM read_parquet('{target.as_posix()}')").fetchone()[0]


def _filas_nuevas(con, select_sql: str, target: Path) -> int:
    """Filas que llegan ahora y no estaban ya en el fichero (comparando solo los datos).
    Si el esquema ha cambiado (la API añade una columna), lo tratamos como cambio."""
    try:
        return con.execute(
            f"SELECT count(*) FROM (SELECT * FROM ({select_sql}) "
            f"EXCEPT SELECT * {META} FROM read_parquet('{target.as_posix()}'))"
        ).fetchone()[0]
    except duckdb.Error:
        return -1


def _filas_quitadas(con, select_sql: str, target: Path) -> int:
    try:
        return con.execute(
            f"SELECT count(*) FROM (SELECT * {META} FROM read_parquet('{target.as_posix()}') "
            f"EXCEPT SELECT * FROM ({select_sql}))"
        ).fetchone()[0]
    except duckdb.Error:
        return -1


def overwrite(con, select_sql: str, target: Path, source: str) -> int:
    """Sustituye el fichero entero (instantánea completa), solo si el contenido ha cambiado."""
    if target.exists():
        if _filas_quitadas(con, select_sql, target) == 0 and _filas_nuevas(con, select_sql, target) == 0:
            return _count(con, target)  # sin cambios: no reescribimos (el repo no crece)
    sql = f"SELECT *, '{source}' AS _source, TIMESTAMP '{now_utc()}' AS _ingested_at FROM ({select_sql})"
    return _write(con, sql, target)


def upsert(con, select_sql: str, target: Path, keys: list[str], source: str, orden: str = "") -> int:
    """Añade filas nuevas a un fichero y, si una clave se repite, se queda con la carga más reciente."""
    if target.exists() and _filas_nuevas(con, select_sql, target) == 0:
        return _count(con, target)  # nada nuevo
    new = f"SELECT *, '{source}' AS _source, TIMESTAMP '{now_utc()}' AS _ingested_at FROM ({select_sql})"
    if target.exists():
        new = (
            f"SELECT * FROM read_parquet('{target.as_posix()}') "
            f"UNION ALL BY NAME {new}"
        )
    sql = (
        f"SELECT * FROM ({new}) "
        f"QUALIFY row_number() OVER (PARTITION BY {', '.join(keys)} ORDER BY _ingested_at DESC) = 1"
        + (f" ORDER BY {orden}" if orden else "")  # ordenado comprime el doble
    )
    return _write(con, sql, target)
