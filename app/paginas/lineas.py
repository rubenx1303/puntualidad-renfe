import altair as alt
import streamlit as st

import datos
import ui


def pagina():
    if not datos.hay_base():
        ui.banda("Por línea", "Puntualidad de cada línea")
        ui.sin_datos()
        return
    lin = datos.lineas()
    nombres = lin.linea.tolist()
    linea = st.session_state.get("linea_sel") or "C4a"
    fila = lin[lin.linea == linea].iloc[0] if linea in nombres else lin.iloc[0]

    st.html(f'<div class="cer-banda" style="border-left-color:{fila.color}"><div class="ant">Por línea</div>'
            f'<h1>{ui.insignia(fila.linea, fila.color)} &nbsp;{ui.e(fila.recorrido)}</h1></div>')
    st.segmented_control("Línea", nombres, key="linea_sel", default=fila.linea, label_visibility="collapsed")

    o = datos.sql("SELECT * FROM silver.slv_observaciones WHERE linea = ?", (fila.linea,))
    if o.empty:
        st.info("Todavía no hay llegadas observadas de esta línea.")
        return

    k = st.columns(4)
    ui.kpi(k[0], "Puntualidad", f"{ui.num(100 * o.puntual.mean())} %", "menos de 3 min de retraso")
    ui.kpi(k[1], "Retraso medio", f"{ui.num(o.retraso_min.mean())} min",
           f"mediana {ui.num(o.retraso_min.median())} min")
    ui.kpi(k[2], "Llegan 10+ min tarde", f"{ui.num(100 * (o.retraso_min >= 10).mean())} %")
    ui.kpi(k[3], "Llegadas observadas", ui.miles(len(o)), f"{ui.miles(o.trip_id.nunique())} trenes distintos")

    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        st.markdown("#### Retraso medio por hora")
        por_hora = o.groupby("hora", as_index=False).agg(retraso=("retraso_min", "mean"), obs=("trip_id", "size"))
        barras = alt.Chart(por_hora).mark_bar(color=fila.color, cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
            x=alt.X("hora:O", title="Hora programada", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("retraso:Q", title="minutos"),
            tooltip=[alt.Tooltip("hora:O", title="Hora"), alt.Tooltip("retraso:Q", format=".1f", title="Retraso medio"),
                     alt.Tooltip("obs:Q", title="Llegadas")])
        umbral = alt.Chart().mark_rule(color=ui.ROJO, strokeDash=[4, 3]).encode(y=alt.datum(3))
        ui.grafico(alt.layer(barras, umbral, data=por_hora), 280)
    with c2:
        st.markdown("#### Cómo se reparten los retrasos")
        o["tramo"] = o.retraso_min.clip(-2, 30).round()
        o["tipo"] = (o.retraso_min >= 3).map({True: "3 min o más", False: "a tiempo"})
        hist = alt.Chart(o).mark_bar().encode(
            x=alt.X("tramo:O", title="minutos de retraso (30 = 30 o más)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("count():Q", title="llegadas", axis=alt.Axis(tickMinStep=1)),
            color=alt.Color("tipo:N", scale=alt.Scale(domain=["a tiempo", "3 min o más"],
                                                      range=["#c7c7c0", fila.color]), legend=None))
        ui.grafico(hist, 280)

    st.subheader("Estaciones donde más retraso acumula")
    est = datos.sql("""
        SELECT p.estacion, count(*) AS llegadas, round(avg(o.retraso_min), 1) AS retraso_medio_min,
               round(100.0 * avg(o.puntual::int), 1) AS pct_puntual
        FROM silver.slv_observaciones o JOIN silver.slv_paradas p USING (stop_id)
        WHERE o.linea = ? GROUP BY ALL HAVING count(*) >= 2 ORDER BY retraso_medio_min DESC LIMIT 12""", (fila.linea,))
    st.dataframe(est, hide_index=True, width="stretch", column_config={
        "estacion": "Estación", "llegadas": "Llegadas",
        "retraso_medio_min": st.column_config.NumberColumn("Retraso medio (min)", format="%.1f"),
        "pct_puntual": st.column_config.ProgressColumn("Puntuales", format="%.0f %%", min_value=0, max_value=100)})

    dias = datos.sql("SELECT * FROM gold.gld_puntualidad_linea_dia WHERE linea = ? ORDER BY fecha", (fila.linea,))
    if len(dias) > 1:
        st.subheader("Día a día")
        ev = alt.Chart(dias).mark_line(point=True, color=fila.color).encode(
            x=alt.X("fecha:T", title=None), y=alt.Y("pct_puntual:Q", title="% puntual", scale=alt.Scale(domain=[0, 100])),
            tooltip=["fecha:T", "pct_puntual:Q", "retraso_medio_min:Q", "trenes_cancelados:Q"])
        ui.grafico(ev, 240)


pagina()
