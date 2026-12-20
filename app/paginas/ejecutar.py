import os
import subprocess
import sys

import streamlit as st

import datos
import ui

OPCIONES = {
    "Foto ahora": (["foto"], "Descarga una foto del tiempo real de Renfe (lo que GitHub hace cada 10 minutos)."),
    "Actualizar todo": (["horario"], "Horario oficial + fotos a bronce + plata, oro y tests (lo que GitHub hace cada noche)."),
    "Solo transformar": (["transform"], "Reconstruye plata y oro y pasa los tests, sin descargar nada."),
}


def pagina():
    ui.banda("Ejecutar", "Lanza el pipeline a mano",
             "En GitHub todo va solo. Aquí puedes lanzarlo en tu ordenador y ver en directo qué hace cada paso.")
    eleccion = st.segmented_control("¿Qué quieres hacer?", list(OPCIONES), default="Foto ahora")
    pasos, desc = OPCIONES[eleccion or "Foto ahora"]
    if eleccion == "Actualizar todo":
        pasos = ["horario", "compactar", "transform"]
    st.caption(desc)

    if st.button("Ejecutar", type="primary", icon=":material/play_arrow:"):
        caja = st.empty()
        lineas: list[str] = []
        ok = True
        with st.status("Ejecutando…", expanded=True) as estado:
            for paso in pasos:
                proc = subprocess.Popen([sys.executable, "-m", "cercanias.cli", paso], cwd=datos.RAIZ,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                        encoding="utf-8", errors="replace",
                                        env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1"})
                for linea in proc.stdout:
                    lineas.append(linea.rstrip())
                    caja.code("\n".join(lineas[-30:]), language="text")
                if proc.wait() != 0:
                    ok = False
                    break
            estado.update(label="Terminado sin errores" if ok else "Ha fallado algún paso",
                          state="complete" if ok else "error")
        st.cache_data.clear()
        if ok:
            st.success("Listo. El resto de páginas ya muestran los datos nuevos.")
        else:
            st.error("Revisa el registro de arriba o la página **Calidad del dato**.")


pagina()
