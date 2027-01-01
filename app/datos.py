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


def ld_sin_retraso() -> bool:
    """¿Ha dejado Renfe de publicar el retraso de AVE, Larga y Media Distancia? (último día con fotos)"""
    d = sql("""SELECT count(retraso_s) < 0.5 * count(*) AS sin FROM bronze.brz_viajes_rt
               WHERE red = 'ld' AND relacion = 'SCHEDULED' AND capturado >
                   (SELECT max(capturado) - INTERVAL 1 DAY FROM bronze.brz_viajes_rt WHERE red = 'ld')""")
    return bool(d.sin.iloc[0])


def dias() -> list:
    """Días con fotos propias. Los trenes que pasan de medianoche dejan unas pocas llegadas en el día
    siguiente: ese no se ofrece hasta que tiene sus fotos."""
    return sql("""SELECT fecha FROM gold.gld_puntualidad_linea_dia
                  WHERE fecha IN (SELECT fecha FROM gold.gld_cobertura_dia)
                  GROUP BY 1 HAVING sum(llegadas_observadas) >= 100 ORDER BY 1 DESC""").fecha.tolist()
