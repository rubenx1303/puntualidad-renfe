import altair as alt
import pandas as pd
import streamlit as st

import datos
import ui

ui.cabecera("Alta velocidad · Larga y Media Distancia", "¿Qué AVE llega peor?",
            "AVE, Avlo, Euromed, Avant, Intercity y Regionales. Aquí Renfe sí publica el retraso de cada tren; "
            "se cuenta como puntual si llega con menos de <b>5 minutos</b>.")
if not datos.hay_base():
    ui.sin_datos()
    st.stop()

srv = datos.sql("""SELECT linea AS servicio, grupo AS categoria, any_value(color) AS color, min(orden) AS orden,
        sum(trenes_programados) AS programados, sum(trenes_observados) AS vistos, sum(trenes_cancelados) AS cancelados,
        sum(llegadas_observadas) AS llegadas,
        sum(pct_puntual * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS puntual,
        sum(retraso_medio_min * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS retraso
    FROM gold.gld_puntualidad_linea_dia WHERE red = 'ld' GROUP BY ALL ORDER BY orden""")

tot = srv.llegadas.sum()
ui.senales([
    ("Puntuales", ui.num((srv.puntual * srv.llegadas).sum() / tot if tot else None), "%",
     f"{ui.miles(tot)} llegadas observadas", ui.VERDE),
    ("Retraso medio", ui.num((srv.retraso * srv.llegadas).sum() / tot if tot else None), "min", "en cada llegada", ui.AMBAR),
    ("Trenes vistos", ui.miles(srv.vistos.sum()), "", f"de {ui.miles(srv.programados.sum())} programados", "#8b93a3"),
    ("Cancelados", ui.miles(srv.cancelados.sum()), "", "marcados así en el tiempo real", ui.ROJO),
])

# ---------- un rótulo por servicio ----------
st.subheader("Por servicio")
ui.senales([(r.servicio, ui.num(r.puntual, 0) if pd.notna(r.puntual) else "—", "%" if pd.notna(r.puntual) else "",
             f"puntual · {ui.minutos(r.retraso)} de media · {ui.miles(r.vistos)} trenes" if pd.notna(r.puntual)
             else f"sin trenes vistos aún · {ui.miles(r.programados)} programados", r.color)
            for r in srv.itertuples()])

# ---------- corredores ----------
izq, der = st.columns([1.35, 1], gap="large")
with izq:
    cor = datos.sql("""SELECT corredor, sum(trenes_observados) AS trenes,
            sum(retraso_medio_min * llegadas_observadas) / sum(llegadas_observadas) AS retraso,
            sum(pct_puntual * llegadas_observadas) / sum(llegadas_observadas) AS puntual,
            list(servicio ORDER BY orden) AS servicios, list(color ORDER BY orden) AS colores
        FROM gold.gld_puntualidad_corredor GROUP BY corredor ORDER BY trenes DESC, retraso DESC LIMIT 14""")
    filas = []
    for r in cor.itertuples():
        ins = " ".join(ui.insignia(s, c) for s, c in zip(r.servicios, r.colores))
        filas.append([f'<div class="txt">{ui.e(r.corredor)}</div>', f"<div>{ins}</div>",
                      f'<div class="der dim">{ui.miles(r.trenes)}</div>',
                      f'<div class="tr-ret {ui.clase_retraso(r.retraso, 5)}">{ui.minutos(r.retraso)}</div>'])
    ui.tablero("Corredores", "más trenes arriba", "minmax(0,1fr) minmax(0,1fr) 54px 86px",
               ["Corredor", "Servicios", "Trenes", "Retraso"], filas)
with der:
    tr = datos.sql("""SELECT fecha, tren, linea, color, origen, destino, retraso_final_min
        FROM gold.gld_trenes_dia WHERE red = 'ld' AND NOT cancelado AND retraso_final_min IS NOT NULL
        ORDER BY retraso_final_min DESC LIMIT 10""")
    filas = [[f'<div class="dim">{r.fecha:%d/%m}</div>', f"<div>{ui.insignia(r.linea or '?', r.color)}</div>",
              f'<div class="txt">{ui.e(r.origen or "?")} → {ui.e(r.destino or "?")}</div>',
              f'<div class="tr-ret {ui.clase_retraso(r.retraso_final_min, 5)}">{ui.minutos(r.retraso_final_min)}</div>']
             for r in tr.itertuples()]
    ui.tablero("Los peores viajes", "último retraso", "44px 92px minmax(0,1fr) 84px",
               ["Día", "Tren", "Recorrido", "Retraso"], filas)

# ---------- retraso por hora ----------
st.subheader("Cuánto retraso llevan según la hora")
fr = datos.sql("""SELECT linea AS servicio, any_value(color) AS color, hora,
        sum(retraso_medio_min * llegadas_observadas) / sum(llegadas_observadas) AS retraso,
        sum(llegadas_observadas) AS llegadas
    FROM gold.gld_puntualidad_franja WHERE red = 'ld' GROUP BY linea, hora""")
if len(fr):
    colores = srv.dropna(subset=["puntual"])
    graf = alt.Chart(fr).mark_circle(opacity=.9, stroke="#0c0f15", strokeWidth=1).encode(
        x=alt.X("hora:Q", title="hora programada de llegada", scale=alt.Scale(domain=[0, 24]),
                axis=alt.Axis(tickCount=12)),
        y=alt.Y("retraso:Q", title="retraso medio (min)"),
        size=alt.Size("llegadas:Q", legend=None, scale=alt.Scale(range=[40, 600])),
        color=alt.Color("servicio:N", title=None,
                        scale=alt.Scale(domain=colores.servicio.tolist(), range=colores.color.tolist())),
        tooltip=["servicio", "hora", alt.Tooltip("retraso:Q", format=".1f"), "llegadas"])
    regla = alt.Chart(pd.DataFrame({"y": [5]})).mark_rule(color=ui.VERDE, strokeDash=[4, 4]).encode(y="y:Q")
    ui.grafico(alt.layer(regla, graf), alto=300)
    st.caption("Cada punto es un servicio a una hora; su tamaño, cuántas llegadas hay detrás. "
               "La línea verde marca los 5 minutos.")
