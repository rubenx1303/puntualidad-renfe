"""Rutas y fuentes del pipeline."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("CER_DATA_DIR", ROOT / "data"))
BRONZE_DIR = DATA_DIR / "bronze"
FOTOS_DIR = Path(os.environ.get("CER_FOTOS_DIR", DATA_DIR / "fotos"))
DUCKDB_PATH = Path(os.environ.get("CER_DUCKDB_PATH", ROOT / "warehouse" / "cercanias.duckdb"))
DBT_DIR = ROOT / "transform"

# Renfe, datos abiertos (sin clave). El tiempo real cubre todos los núcleos de Cercanías de España.
RT_FEEDS = {
    "trip_updates": "https://gtfsrt.renfe.com/trip_updates.json",
    "vehicle_positions": "https://gtfsrt.renfe.com/vehicle_positions.json",
    "alerts": "https://gtfsrt.renfe.com/alerts.json",
}
GTFS_URL = "https://ssl.renfe.com/ftransit/Fichero_CER_FOMENTO/fomento_transit.zip"

# Los trip_id de Madrid empiezan por el código de núcleo 10 (10T... en route_id)
NUCLEO = "10"
ZONA = "Europe/Madrid"
