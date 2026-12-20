import pydeck as pdk
import streamlit as st

import datos
import ui

ui.cabecera("Estaciones", "¿Dónde llegan peor los trenes?",
            "Retraso medio con el que llegan los trenes a cada estación. El tamaño del punto es el número de "
            "llegadas observadas.")
if not datos.hay_base():
    ui.sin_datos()
    st.stop()

est = datos.sql("SELECT * FROM gold.gld_puntualidad_estacion")
c1, c2 = st.columns([2, 1], gap="large")
red = c1.segmented_control("Red", ["Todas", "Cercanías", "Larga y Media Distancia"], default="Todas",
                           label_visibility="collapsed") or "Todas"
minimo = c2.slider("Mínimo de llegadas observadas", 1, 20, 2)
f = est[est.llegadas_observadas >= minimo]
if red != "Todas":
    f = f[f.red == ("cercanias" if red == "Cercanías" else "ld")]
f = f.copy()

if len(f):
    f["color"] = [ui.color_retraso(m, datos.UMBRAL[r]) for m, r in zip(f.retraso_medio_min, f.red)]
    f["radio"] = f.llegadas_observadas.clip(upper=60) * 120 + 500
    f["retraso_txt"] = f.retraso_medio_min.map(ui.minutos)
    f["red_txt"] = f.red.map({"cercanias": "Cercanías", "ld": "Larga y Media Distancia"}) + " · " + f.grupo
    capa = pdk.Layer("ScatterplotLayer", f, get_position=["lon", "lat"], get_fill_color="color",
                     get_radius="radio", radius_min_pixels=3, radius_max_pixels=22, pickable=True,
                     opacity=.85, stroked=True, get_line_color=[13, 27, 46], line_width_min_pixels=1)
    st.pydeck_chart(pdk.Deck(
        layers=[capa], map_style="dark", initial_view_state=pdk.ViewState(latitude=40.0, longitude=-3.4, zoom=5.1),
        tooltip={"html": "<b>{nombre}</b><br/>{red_txt}<br/>Líneas: {lineas}<br/>"
                         "Retraso medio: <b>{retraso_txt}</b> · {llegadas_observadas} llegadas",
                 "style": {"background": "#081324", "color": "#eef1f5", "font-family": "Overpass",
                           "border": "1px solid #263a59", "font-size": "13px"}}), height=600)
    ui.leyenda("en hora (Cercanías &lt; 3 min, Larga y Media Distancia &lt; 5 min)")

    st.subheader("Todas las estaciones")
    tabla = f.sort_values("retraso_medio_min", ascending=False)[
        ["nombre", "ciudad", "grupo", "lineas", "llegadas_observadas", "retraso_medio_min", "pct_puntual"]]
    st.dataframe(tabla, hide_index=True, width="stretch", height=420, column_config={
        "nombre": "Estación", "ciudad": "Ciudad", "grupo": "Núcleo / red", "lineas": "Líneas",
        "llegadas_observadas": st.column_config.NumberColumn("Llegadas"),
        "retraso_medio_min": st.column_config.NumberColumn("Retraso medio (min)", format="%.1f"),
        "pct_puntual": st.column_config.ProgressColumn("Puntuales", format="%.0f %%", min_value=0, max_value=100)})
else:
    ui.nota("Ninguna estación cumple el filtro. Baja el mínimo de llegadas.")
