import pydeck as pdk
import streamlit as st

import datos
import ui


def color(retraso: float) -> list[int]:
    if retraso < 2:
        return [21, 128, 61, 200]
    if retraso < 5:
        return [217, 119, 6, 210]
    return [185, 28, 28, 220]


def pagina():
    ui.banda("Por estación", "¿Dónde llegan peor los trenes?",
             "Retraso medio con el que llegan los trenes a cada estación. Tamaño: número de llegadas observadas.")
    if not datos.hay_base():
        ui.sin_datos()
        return
    minimo = st.slider("Mínimo de llegadas observadas", 1, 50, 3)
    df = datos.sql("SELECT * FROM gold.gld_puntualidad_estacion WHERE observaciones >= ?", (minimo,))
    if df.empty:
        st.info("Ninguna estación tiene tantas observaciones todavía.")
        return
    df["rgba"] = df.retraso_medio_min.apply(color)
    df["radio"] = 250 + 60 * df.observaciones.clip(upper=60)
    capa = pdk.Layer("ScatterplotLayer", df, get_position="[lon, lat]", get_fill_color="rgba",
                     get_radius="radio", pickable=True, stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1)
    vista = pdk.ViewState(latitude=40.45, longitude=-3.72, zoom=8.6)
    st.pydeck_chart(pdk.Deck(layers=[capa], initial_view_state=vista, map_style="light",
                             tooltip={"text": "{estacion}\n{lineas}\nRetraso medio: {retraso_medio_min} min\n"
                                              "Puntuales: {pct_puntual} %\nLlegadas: {observaciones}"}), height=460)
    st.caption("Verde: menos de 2 min de retraso medio · Ámbar: 2 a 5 min · Rojo: 5 min o más.")
    st.dataframe(df.sort_values("retraso_medio_min", ascending=False)[
                     ["estacion", "lineas", "observaciones", "retraso_medio_min", "pct_puntual", "avisos"]],
                 hide_index=True, width="stretch", column_config={
                     "estacion": "Estación", "lineas": "Líneas", "observaciones": "Llegadas",
                     "retraso_medio_min": st.column_config.NumberColumn("Retraso medio (min)", format="%.1f"),
                     "pct_puntual": st.column_config.ProgressColumn("Puntuales", format="%.0f %%", min_value=0, max_value=100),
                     "avisos": "Avisos"})


pagina()
