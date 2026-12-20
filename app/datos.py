"""Acceso de solo lectura a la base DuckDB del pipeline."""

import os
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from trenes import config  # noqa: E402

DB = config.DUCKDB_PATH
DBT_DIR = config.DBT_DIR
DBT_TARGET = Path(os.environ.get("DBT_TARGET_PATH", DBT_DIR / "target"))
UMBRAL = {"cercanias": 3, "ld": 5}   # minutos: igual que en dbt_project.yml


@st.cache_data(show_spinner=False, ttl=300)
def sql(query: str, params: tuple = ()) -> pd.DataFrame:
    with duckdb.connect(str(DB), read_only=True) as con:
        con.execute(f"SET timezone = '{config.ZONA}'")
        return con.execute(query, list(params)).df()


def hay_base() -> bool:
    if not DB.exists():
        return False
    try:
        return not sql("SELECT 1 FROM gold.gld_puntualidad_linea_dia LIMIT 1").empty
    except duckdb.Error:
        return False


def dias() -> list:
    """Días con tiempo real de verdad (los trenes que pasan de medianoche dejan unas pocas llegadas
    en el día siguiente: esos días no se ofrecen hasta que tienen datos propios)."""
    d = sql("""SELECT fecha, sum(llegadas_observadas) AS n FROM gold.gld_puntualidad_linea_dia
               GROUP BY 1 ORDER BY 1 DESC""")
    return d[d.n >= 0.2 * d.n.max()].fecha.tolist()
