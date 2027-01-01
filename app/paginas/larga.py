import altair as alt
import pandas as pd
import streamlit as st

import datos
import ui

ui.cabecera("Alta velocidad · Larga y Media Distancia", "¿Qué tren de largo recorrido llega peor?",
            "AVE, Avlo y Euromed (alta velocidad), Intercity (larga distancia), Avant y Regionales (media "
            "distancia). El retraso es el que publicaba Renfe para cada tren; es puntual si llega con menos de "
            "<b>5 minutos</b>.")
if not datos.hay_base():
    ui.sin_datos()
    st.stop()

if datos.ld_sin_retraso():
    ui.nota("Desde el 29 de diciembre de 2026 Renfe ha quitado de sus datos abiertos el retraso de los AVE, Larga y Media "
            "Distancia: publica dónde está cada tren, pero no cuánto retraso lleva. Los retrasos de esta página son de los "
            "días anteriores.", "Sin retrasos nuevos")

CATEGORIAS = {"Alta velocidad": "#6b2c91", "Larga distancia": "#0f766e", "Media distancia": "#d9731a"}

srv = datos.sql("""SELECT linea AS servicio, grupo AS categoria, any_value(color) AS color, min(orden) AS orden,
        sum(trenes_programados) FILTER (fecha IN (SELECT fecha FROM gold.gld_cobertura_dia WHERE red = 'ld' AND NOT sin_retraso)) AS programados,
        sum(trenes_observados) FILTER (fecha IN (SELECT fecha FROM gold.gld_cobertura_dia WHERE red = 'ld' AND NOT sin_retraso)) AS vistos, sum(trenes_cancelados) AS cancelados,
        sum(llegadas_observadas) AS llegadas,
        sum(pct_puntual * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS puntual,
        sum(retraso_medio_min * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS retraso
    FROM gold.gld_puntualidad_linea_dia WHERE red = 'ld' GROUP BY ALL ORDER BY orden""")
if (srv.categoria == "Otros").any():  # servicios sin clasificar, solo si los hay
    CATEGORIAS["Otros"] = "#7a6a4f"


def resumen(df: pd.DataFrame) -> tuple:
    n = df.llegadas.sum()
    if not n:
        return None, None, n
    return (df.puntual * df.llegadas).sum() / n, (df.retraso * df.llegadas).sum() / n, n


# ---------- una señal por categoría ----------
items = []
for c, color in CATEGORIAS.items():
    p, r, n = resumen(srv[srv.categoria == c])
    sub = srv[srv.categoria == c]
    items.append((c, ui.num(p), "%" if p is not None else "",
                  f"puntuales · {ui.minutos(r)} de media · {ui.miles(sub.vistos.sum())} trenes medidos de "
                  f"{ui.miles(sub.programados.sum())}" if p is not None else
                  f"sin llegadas observadas aún · {ui.miles(sub.programados.sum())} programados", color))
items.append(("Cancelados", ui.miles(srv.cancelados.sum()), "", "marcados así en el tiempo real", ui.ROJO))
ui.senales(items)

cat = st.segmented_control("Categoría", ["Todas", *CATEGORIAS], default="Todas",
                           label_visibility="collapsed") or "Todas"
filtro = "" if cat == "Todas" else f"AND categoria = '{cat}'"
sel = srv if cat == "Todas" else srv[srv.categoria == cat]

# ---------- un rótulo por servicio ----------
st.subheader("Por servicio")
ui.senales([(r.servicio, ui.num(r.puntual, 0) if pd.notna(r.puntual) else "—", "%" if pd.notna(r.puntual) else "",
             f"{r.categoria} · puntual · {ui.minutos(r.retraso)} de media · {ui.miles(r.vistos)} trenes"
             if pd.notna(r.puntual) else f"{r.categoria} · sin trenes medidos aún · {ui.miles(r.programados)} programados",
             r.color) for r in sel.itertuples()])

# ---------- corredores y peores viajes ----------
izq, der = st.columns([1.35, 1], gap="large")
with izq:
    cor = datos.sql(f"""SELECT corredor, sum(trenes_observados) AS trenes,
            sum(retraso_medio_min * llegadas_observadas) / sum(llegadas_observadas) AS retraso,
            list(servicio ORDER BY orden) AS servicios, list(color ORDER BY orden) AS colores
        FROM (SELECT c.*, coalesce(s.categoria, 'Otros') AS categoria FROM gold.gld_puntualidad_corredor c
              LEFT JOIN ref.servicios s ON s.servicio = c.servicio)
        WHERE true {filtro}
        GROUP BY corredor ORDER BY trenes DESC, retraso DESC LIMIT 14""")
    filas = []
    for r in cor.itertuples():
        ins = " ".join(ui.insignia(s, c) for s, c in zip(r.servicios, r.colores))
        filas.append([f'<div class="txt">{ui.e(r.corredor)}</div>', f"<div>{ins}</div>",
                      f'<div class="der dim">{ui.miles(r.trenes)}</div>',
                      f'<div class="tr-ret {ui.clase_retraso(r.retraso, 5)}">{ui.minutos(r.retraso)}</div>'])
    ui.tablero("Corredores", "más trenes arriba", "minmax(0,1fr) minmax(0,1fr) 54px 86px",
               ["Corredor", "Servicios", "Trenes", "Retraso"], filas,
               estrecho="minmax(0,1fr) minmax(0,.9fr) 84px")
with der:
    tr = datos.sql(f"""SELECT fecha, tren, linea, color, origen, destino, retraso_final_min
        FROM (SELECT *, grupo AS categoria FROM gold.gld_trenes_dia)
        WHERE red = 'ld' AND NOT cancelado AND retraso_final_min IS NOT NULL {filtro}
        ORDER BY retraso_final_min DESC LIMIT 10""")
    filas = [[f'<div class="dim">{r.fecha:%d/%m}</div>', f"<div>{ui.insignia(r.linea or '?', r.color)}</div>",
              f'<div class="txt">{ui.e(r.origen or "?")} → {ui.e(r.destino or "?")}</div>',
              f'<div class="tr-ret {ui.clase_retraso(r.retraso_final_min, 5)}">{ui.minutos(r.retraso_final_min)}</div>']
             for r in tr.itertuples()]
    ui.tablero("Los peores viajes", "último retraso", "44px 92px minmax(0,1fr) 84px",
               ["Día", "Tren", "Recorrido", "Retraso"], filas)

# ---------- retraso por hora ----------
st.subheader("Cuánto retraso llevan según la hora")
fr = datos.sql(f"""SELECT linea AS servicio, hora,
        sum(retraso_medio_min * llegadas_observadas) / sum(llegadas_observadas) AS retraso,
        sum(llegadas_observadas) AS llegadas
    FROM (SELECT *, grupo AS categoria FROM gold.gld_puntualidad_franja)
    WHERE red = 'ld' {filtro} GROUP BY linea, hora""")
if len(fr):
    colores = srv[srv.servicio.isin(fr.servicio)]
    graf = alt.Chart(fr).mark_circle(opacity=.9, stroke="#0d1b2e", strokeWidth=1).encode(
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
else:
    ui.nota("Aún no hay llegadas observadas de esta categoría.")
