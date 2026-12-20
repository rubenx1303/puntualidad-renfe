"""Rutas y fuentes del pipeline."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("TRN_DATA_DIR", ROOT / "data"))
BRONZE_DIR = DATA_DIR / "bronze"
FOTOS_DIR = Path(os.environ.get("TRN_FOTOS_DIR", DATA_DIR / "fotos"))
DUCKDB_PATH = Path(os.environ.get("TRN_DUCKDB_PATH", ROOT / "warehouse" / "trenes.duckdb"))
DBT_DIR = ROOT / "transform"

# Renfe, datos abiertos (sin clave). Dos redes con su propio tiempo real y su propio horario.
RT = "https://gtfsrt.renfe.com"
GTFS = {
    # Cercanías y Rodalies de todos los núcleos (calendar.txt, un código de servicio por día)
    "cercanias": "https://ssl.renfe.com/ftransit/Fichero_CER_FOMENTO/fomento_transit.zip",
    # AVE, Avlo, Avant, Euromed, Intercity y Regionales (calendar.txt + calendar_dates.txt)
    "ld": "https://ssl.renfe.com/gtransit/Fichero_AV_LD/google_transit.zip",
}
ZONA = "Europe/Madrid"
