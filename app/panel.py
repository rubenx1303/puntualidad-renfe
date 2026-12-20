"""Panel de puntualidad de los trenes de Renfe. Arranque: .\\run.ps1 panel  (o doble clic en "Abrir panel.cmd")."""

import streamlit as st

import ui

st.set_page_config(page_title="Puntualidad Renfe", page_icon=":material/train:", layout="wide",
                   initial_sidebar_state="collapsed")
ui.estilos()

st.navigation([
    st.Page("paginas/directo.py", title="Directo", icon=":material/radar:", default=True),
    st.Page("paginas/cercanias.py", title="Cercanías", icon=":material/directions_railway:"),
    st.Page("paginas/larga.py", title="Larga y Media Distancia", icon=":material/train:"),
    st.Page("paginas/estaciones.py", title="Estaciones", icon=":material/location_on:"),
    st.Page("paginas/funciona.py", title="Cómo funciona", icon=":material/route:"),
    st.Page("paginas/calidad.py", title="Calidad y datos", icon=":material/fact_check:"),
], position="top").run()
