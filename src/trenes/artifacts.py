"""Descarga las fotos del tiempo real que GitHub Actions guarda como artifacts (cada ~10 min).

Los artifacts son temporales (3 días) y no ocupan sitio en el repositorio: cada día se
juntan en un único Parquet por día en bronce.
"""

import io
import os
import zipfile
import zlib
from pathlib import Path

import requests

API = "https://api.github.com"


def bajar_fotos(destino: Path, prefijo: str = "foto-") -> int:
    repo = os.environ["GITHUB_REPOSITORY"]          # "usuario/repositorio", lo pone GitHub Actions
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                      "Accept": "application/vnd.github+json"})
    destino.mkdir(parents=True, exist_ok=True)
    n, fallos, pagina = 0, 0, 1
    while True:
        r = s.get(f"{API}/repos/{repo}/actions/artifacts", params={"per_page": 100, "page": pagina}, timeout=60)
        r.raise_for_status()
        lote = r.json()["artifacts"]
        if not lote:
            break
        for a in lote:
            if a["expired"] or not a["name"].startswith(prefijo):
                continue
            try:
                z = s.get(a["archive_download_url"], timeout=120)
                z.raise_for_status()
                zipfile.ZipFile(io.BytesIO(z.content)).extractall(destino)
                n += 1
            except (requests.RequestException, zipfile.BadZipFile, zlib.error, EOFError) as e:
                fallos += 1   # sigue en GitHub 3 días: se vuelve a intentar mañana
                print(f"  {a['name']} no se ha podido bajar: {type(e).__name__}", flush=True)
        pagina += 1
    print(f"[fotos] {n} artifacts descargados de GitHub ({fallos} fallidos)", flush=True)
    if fallos and not n:
        raise RuntimeError("no se ha podido bajar ninguna foto")
    return n
