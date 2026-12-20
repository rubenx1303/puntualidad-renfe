"""Acceso de solo lectura a la base DuckDB del pipeline."""

import os
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from cercanias import config  # noqa: E402

DB = config.DUCKDB_PATH
DBT_DIR = config.DBT_DIR
DBT_TARGET = Path(os.environ.get("DBT_TARGET_PATH", DBT_DIR / "target"))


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


def lineas() -> pd.DataFrame:
    return sql("SELECT linea, color, recorrido, orden FROM silver.slv_lineas ORDER BY orden")
