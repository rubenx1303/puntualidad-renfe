"""Foto del tiempo real de Renfe: guarda los feeds tal cual, comprimidos.

Solo usa la librería estándar para que en GitHub Actions arranque en segundos
(no hace falta instalar dependencias). Uso: python src/trenes/foto.py <carpeta>
"""

import gzip
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RT = "https://gtfsrt.renfe.com"
FEEDS = {
    "trip_updates": f"{RT}/trip_updates.json",              # Cercanías: próxima parada y hora prevista
    "vehicle_positions": f"{RT}/vehicle_positions.json",    # Cercanías: posición
    "trip_updates_LD": f"{RT}/trip_updates_LD.json",        # AVE, LD y MD: incluye el retraso
    "vehicle_positions_LD": f"{RT}/vehicle_positions_LD.json",
    "alerts": f"{RT}/alerts.json",                          # incidencias y avisos
}
AGENTE = "puntualidad-renfe (proyecto de portfolio, datos abiertos)"


def descargar(url: str, intentos: int = 3):
    error = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=30) as r:
                datos = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    datos = gzip.decompress(datos)
                return json.loads(datos)
        except Exception as e:  # red, JSON roto, 5xx...
            error = e
            time.sleep(5 * (i + 1))
    print(f"  {url}: {error}", file=sys.stderr)
    return None


def capturar(carpeta: Path) -> Path | None:
    ahora = datetime.now(timezone.utc)
    foto = {"capturado": ahora.isoformat(timespec="seconds")}
    for nombre, url in FEEDS.items():
        foto[nombre] = descargar(url)
    if foto["trip_updates"] is None and foto["trip_updates_LD"] is None:
        print("Sin tiempo real: no se guarda la foto", file=sys.stderr)
        return None
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{ahora:%Y%m%dT%H%M%SZ}.json.gz"
    with gzip.open(destino, "wt", encoding="utf-8") as f:
        json.dump(foto, f, ensure_ascii=False, separators=(",", ":"))
    n = {k: len((foto[k] or {}).get("entity", [])) for k in ("trip_updates", "trip_updates_LD")}
    print(f"Foto {destino.name}: {n['trip_updates']} trenes de Cercanías, {n['trip_updates_LD']} de AVE/LD/MD, "
          f"{destino.stat().st_size // 1024} KB")
    return destino


if __name__ == "__main__":
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/fotos")
    sys.exit(0 if capturar(salida) else 1)
