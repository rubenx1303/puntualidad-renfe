"""Línea de comandos: trenes foto | compactar | horario | transform | diario | bajar-fotos"""

import argparse
import sys
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(prog="trenes", description="Puntualidad de los trenes de Renfe")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("foto", help="captura una foto del tiempo real de Renfe")
    c = sub.add_parser("compactar", help="junta las fotos en bronce (un fichero por día)")
    c.add_argument("--carpeta", type=Path, default=None)
    sub.add_parser("horario", help="descarga el horario oficial (GTFS) a bronce")
    sub.add_parser("transform", help="dbt: plata, oro y tests")
    d = sub.add_parser("diario", help="horario + compactar + transform (lo que hace GitHub Actions cada noche)")
    d.add_argument("--carpeta", type=Path, default=None)
    d.add_argument("--solo-cerrados", action="store_true", help="no compacta el día en curso")
    sub.add_parser("bajar-fotos", help="descarga de GitHub las fotos guardadas como artifacts")
    a = p.parse_args()

    from . import config
    if a.cmd == "foto":
        from .foto import capturar
        sys.exit(0 if capturar(config.FOTOS_DIR) else 1)
    from . import ingesta, transform
    if a.cmd == "compactar":
        ingesta.compactar(a.carpeta)
    elif a.cmd == "horario":
        ingesta.horario()
    elif a.cmd == "transform":
        sys.exit(0 if transform.build() else 1)
    elif a.cmd == "bajar-fotos":
        from .artifacts import bajar_fotos
        bajar_fotos(config.FOTOS_DIR)
    elif a.cmd == "diario":
        ingesta.horario()
        ingesta.compactar(a.carpeta, solo_cerrados=a.solo_cerrados)
        sys.exit(0 if transform.build() else 1)


if __name__ == "__main__":
    main()
