"""Capas plata y oro con dbt sobre DuckDB, y exportación de oro."""

import os
import subprocess
import sys

import duckdb

from . import config

GOLD_TABLES = ["gld_puntualidad_linea_dia", "gld_puntualidad_franja", "gld_puntualidad_estacion",
               "gld_puntualidad_corredor", "gld_trenes_dia", "gld_ultima_foto", "gld_cobertura_dia"]


def run_dbt(*args: str) -> bool:
    """Lanza dbt en un proceso aparte (así suelta la base DuckDB al terminar)."""
    config.DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "TRN_DUCKDB_PATH": config.DUCKDB_PATH.as_posix(), "TRN_BRONZE_DIR": config.BRONZE_DIR.as_posix()}
    cmd = [sys.executable, "-c", "from dbt.cli.main import cli; cli()",
           *args, "--project-dir", str(config.DBT_DIR), "--profiles-dir", str(config.DBT_DIR)]
    return subprocess.run(cmd, env=env).returncode == 0


def export_gold() -> None:
    """Copia las tablas de oro a data/gold (Parquet para Power BI, CSV para cualquiera)."""
    out = config.DATA_DIR / "gold"
    out.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(config.DUCKDB_PATH), read_only=True) as con:
        for t in GOLD_TABLES:
            q = f"SELECT * FROM gold.{t} ORDER BY ALL"
            con.execute(f"COPY ({q}) TO '{(out / f'{t}.parquet').as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
            con.execute(f"COPY ({q}) TO '{(out / f'{t}.csv').as_posix()}' (HEADER, DELIMITER ',')")
            n = con.execute(f"SELECT count(*) FROM gold.{t}").fetchone()[0]
            print(f"[oro] {t}: {n} filas -> data/gold/", flush=True)


def build() -> bool:
    ok = run_dbt("build")
    if ok:
        export_gold()
    return ok
