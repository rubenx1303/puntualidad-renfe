import altair as alt
import streamlit as st

import datos
import ui


def tablero(df) -> str:
    filas = []
    for r in df.itertuples():
        if r.observaciones == 0 or r.pct_puntual != r.pct_puntual:
            p, m, barra = '<span class="sin">sin datos</span>', '<span class="sin">—</span>', ""
        else:
            clase = "ok" if r.pct_puntual >= 80 else ("mal" if r.pct_puntual < 60 else "")
            p = f'<span class="num {clase}">{ui.num(r.pct_puntual)} %</span>'
            m = f'<span class="num">{ui.num(r.retraso_medio, 1)} min</span>'
            barra = f'<div class="barra"><i style="width:{r.pct_puntual:.0f}%;background:{r.color}"></i></div>'
        filas.append(f'<div class="fila"><div class="lin">{ui.insignia(r.linea, r.color)}'
                     f'<span class="rec" title="{ui.e(r.recorrido)}">{ui.e(r.recorrido)}</span></div>'
                     f'{p}{m}{barra or "<span></span>"}</div>')
    cab = ('<div class="cab"><span>Línea y recorrido</span><span style="text-align:right">Puntuales</span>'
           '<span style="text-align:right">Retraso</span><span>A tiempo</span></div>')
    return f'<div class="cer-tablero">{cab}{"".join(filas)}</div>'


def pagina():
    if not datos.hay_base():
        ui.banda("Cercanías Madrid", "¿Qué línea llega peor, y a qué hora?")
        ui.sin_datos()
        return

    tipo = st.session_state.get("tipo_dia", "Todos")
    filtro = "" if tipo == "Todos" else "WHERE tipo_dia = ?"
    params = () if tipo == "Todos" else (tipo,)

    rango = datos.sql("SELECT min(fecha) a, max(fecha) b, count(distinct fecha) d, count(*) n FROM silver.slv_observaciones").iloc[0]
    ui.banda("Cercanías Madrid · tiempo real de Renfe", "¿Qué línea llega peor, y a qué hora?",
             f"Cada 10 minutos se guarda dónde está cada tren y a qué hora llegará a su próxima estación; "
             f"se compara con el horario oficial. {ui.miles(rango.n)} llegadas observadas en {rango.d} "
             f"{'día' if rango.d == 1 else 'días'} ({rango.a:%d/%m/%Y} – {rango.b:%d/%m/%Y}).")

    st.segmented_control("Tipo de día", ["Todos", "Laborable", "Sábado", "Domingo"], key="tipo_dia",
                         default="Todos", label_visibility="collapsed")

    por_linea = datos.sql(f"""
        SELECT l.linea, l.color, l.recorrido, l.orden,
               count(o.trip_id) AS observaciones,
               round(100.0 * avg(o.puntual::int), 1) AS pct_puntual,
               avg(o.retraso_min) AS retraso_medio
        FROM silver.slv_lineas l
        LEFT JOIN (SELECT * FROM silver.slv_observaciones {filtro}) o USING (linea)
        GROUP BY ALL ORDER BY l.orden""", params)
    total = datos.sql(f"""SELECT count(*) n, avg(puntual::int) p, avg(retraso_min) r, quantile_cont(retraso_min, .9) p90
                          FROM silver.slv_observaciones {filtro}""", params).iloc[0]
    canc = datos.sql("SELECT count(*) n FROM silver.slv_cancelaciones").iloc[0].n
    con_datos = por_linea[por_linea.observaciones >= 10]
    peor = con_datos.sort_values("pct_puntual").iloc[0] if len(con_datos) else None

    k = st.columns(4)
    ui.kpi(k[0], "Puntualidad", f"{ui.num(100 * total.p)} %" if total.n else "—", "llegan con menos de 3 min de retraso")
    ui.kpi(k[1], "Retraso medio", f"{ui.num(total.r)} min" if total.n else "—",
           f"1 de cada 10 llega con {ui.num(total.p90, 0)} min o más" if total.n else "")
    ui.kpi(k[2], "Peor línea", peor.linea if peor is not None else "—",
           f"{ui.num(peor.pct_puntual)} % puntual" if peor is not None else "pocos datos todavía")
    ui.kpi(k[3], "Trenes cancelados", ui.miles(canc), "marcados como cancelados en tiempo real")

    st.subheader("Panel de puntualidad")
    st.html(tablero(por_linea))
    st.caption("Verde: 80 % o más de llegadas a tiempo. Rojo: menos del 60 %. Las líneas con pocas observaciones "
               "pueden variar mucho de un día a otro.")

    st.subheader("¿A qué hora llega peor cada línea?")
    franja = datos.sql(f"""
        SELECT linea, orden, hora, sum(observaciones) obs,
               sum(retraso_medio_min * observaciones) / sum(observaciones) AS retraso
        FROM gold.gld_puntualidad_franja {filtro} GROUP BY ALL""", params)
    if franja.empty:
        st.info("Sin observaciones para este tipo de día.")
    else:
        orden = por_linea.linea.tolist()
        mapa = alt.Chart(franja).mark_rect(cornerRadius=2, stroke="#f7f7f5", strokeWidth=1.5).encode(
            x=alt.X("hora:O", title="Hora programada de llegada", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("linea:N", sort=orden, title=None),
            color=alt.Color("retraso:Q", title="Retraso medio (min)",
                            scale=alt.Scale(scheme="orangered", domainMin=0, clamp=True)),
            tooltip=[alt.Tooltip("linea:N", title="Línea"), alt.Tooltip("hora:O", title="Hora"),
                     alt.Tooltip("retraso:Q", title="Retraso medio (min)", format=".1f"),
                     alt.Tooltip("obs:Q", title="Llegadas observadas")])
        ui.grafico(mapa, altura=36 * max(len(franja.linea.unique()), 4))

    avisos = datos.sql("""SELECT tipo, texto, ultima_vez FROM silver.slv_avisos
                          WHERE tipo <> 'Accesibilidad' ORDER BY ultima_vez DESC LIMIT 4""")
    if len(avisos):
        st.subheader("Últimos avisos de servicio")
        for a in avisos.itertuples():
            st.html(f'<div class="cer-aviso"><div class="t">{ui.e(a.tipo)} · visto {a.ultima_vez:%d/%m %H:%M}</div>'
                    f'{ui.e(a.texto.capitalize() if a.texto.isupper() else a.texto)}</div>')


pagina()
