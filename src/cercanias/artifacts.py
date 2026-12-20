"""Descarga las fotos del tiempo real que GitHub Actions guarda como artifacts (cada ~10 min).

Los artifacts son temporales (3 días) y no ocupan sitio en el repositorio: cada noche se
juntan en un único Parquet por día en bronce.
"""

import io
import os
import zipfile
from pathlib import Path

import requests

API = "https://api.github.com"


def bajar_fotos(destino: Path, prefijo: str = "foto-") -> int:
    repo = os.environ["GITHUB_REPOSITORY"]          # "usuario/repositorio", lo pone GitHub Actions
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                      "Accept": "application/vnd.github+json"})
    destino.mkdir(parents=True, exist_ok=True)
    n, pagina = 0, 1
    while True:
        r = s.get(f"{API}/repos/{repo}/actions/artifacts", params={"per_page": 100, "page": pagina}, timeout=60)
        r.raise_for_status()
        lote = r.json()["artifacts"]
        if not lote:
            break
        for a in lote:
            if a["expired"] or not a["name"].startswith(prefijo):
                continue
            z = s.get(a["archive_download_url"], timeout=120)
            if z.status_code != 200:
                print(f"  {a['name']}: HTTP {z.status_code}", flush=True)
                continue
            zipfile.ZipFile(io.BytesIO(z.content)).extractall(destino)
            n += 1
        pagina += 1
    print(f"[fotos] {n} artifacts descargados de GitHub", flush=True)
    return n
