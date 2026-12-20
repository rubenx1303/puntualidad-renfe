"""Panel de puntualidad de Cercanías Madrid. Arranque: .\\run.ps1 panel  (o doble clic en "Abrir panel.cmd")."""

import streamlit as st

import ui

st.set_page_config(page_title="Puntualidad Cercanías Madrid", page_icon=":material/train:", layout="wide")
ui.estilos()

nav = st.navigation({
    "Puntualidad": [
        st.Page("paginas/resumen.py", title="Resumen", icon=":material/dashboard:", default=True),
        st.Page("paginas/lineas.py", title="Por línea", icon=":material/timeline:"),
        st.Page("paginas/estaciones.py", title="Por estación", icon=":material/location_on:"),
    ],
    "Proyecto": [
        st.Page("paginas/funciona.py", title="Cómo funciona", icon=":material/route:"),
        st.Page("paginas/calidad.py", title="Calidad del dato", icon=":material/verified:"),
        st.Page("paginas/ejecutar.py", title="Ejecutar", icon=":material/play_circle:"),
    ],
})

with st.sidebar:
    st.markdown("### Cercanías Madrid")
    st.caption("Tiempo real de Renfe cruzado con el horario oficial · DuckDB · dbt · GitHub Actions")
    st.divider()
    st.caption("Fuente: Renfe, datos abiertos (GTFS y GTFS-Realtime). Un tren es puntual si llega "
               "con menos de 3 minutos de retraso.")

nav.run()
