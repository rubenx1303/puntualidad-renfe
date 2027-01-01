import altair as alt
import pandas as pd
import streamlit as st

import datos
import ui

ui.cabecera("Cercanías y Rodalies", "¿Qué línea llega peor, y a qué hora?",
            "Las líneas de cada núcleo con su color oficial. Un tren es puntual si llega con menos de "
            "<b>3 minutos</b> de retraso a la parada.")
if not datos.hay_base():
    ui.sin_datos()
    st.stop()

nucleos = datos.sql("""SELECT grupo, sum(llegadas_observadas) AS n FROM gold.gld_puntualidad_linea_dia
    WHERE red = 'cercanias' GROUP BY 1 ORDER BY (grupo = 'Madrid') DESC, n DESC NULLS LAST""").grupo.tolist()
nucleo = st.pills("Núcleo", nucleos, default=nucleos[0], label_visibility="collapsed") or nucleos[0]
tipo = st.segmented_control("Día", ["Todos", "Laborable", "Sábado", "Domingo"], default="Todos",
                            label_visibility="collapsed") or "Todos"
filtro_tipo = "" if tipo == "Todos" else f"AND tipo_dia = '{tipo}'"

lin = datos.sql(f"""SELECT linea, any_value(color) AS color, any_value(recorrido) AS recorrido, min(orden) AS orden,
        sum(trenes_programados) AS programados, sum(trenes_observados) AS vistos,
        sum(trenes_cancelados) AS cancelados, sum(llegadas_observadas) AS llegadas,
        sum(pct_puntual * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS puntual,
        sum(retraso_medio_min * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS retraso,
        sum(llegadas_10min_tarde) AS tarde10
    FROM gold.gld_puntualidad_linea_dia WHERE red = 'cercanias' AND grupo = ? {filtro_tipo}
    GROUP BY linea ORDER BY orden""", (nucleo,))

tot = lin.llegadas.sum()
pp = (lin.puntual * lin.llegadas).sum() / tot if tot else None
rm = (lin.retraso * lin.llegadas).sum() / tot if tot else None
peor = lin.dropna(subset=["puntual"]).sort_values("puntual").head(1)
ui.senales([
    ("Puntuales", ui.num(pp), "%", f"{ui.miles(tot)} llegadas observadas", ui.VERDE),
    ("Retraso medio", ui.num(rm), "min", "en cada llegada", ui.AMBAR),
    ("Trenes vistos", ui.miles(lin.vistos.sum()), "", f"de {ui.miles(lin.programados.sum())} programados", "#8fa0b8"),
    ("Línea que peor llega", peor.linea.iloc[0] if len(peor) else "—", "",
     f"{ui.num(peor.puntual.iloc[0], 0)} % puntual" if len(peor) else "", peor.color.iloc[0] if len(peor) else ui.ROJO),
])

# ---------- tablero de líneas ----------
filas = []
for r in lin.itertuples():
    sin = pd.isna(r.puntual)
    barra = ("" if sin else f'<div class="tr-barra"><i style="width:{r.puntual:.0f}%;background:'
             f'{ui.VERDE if r.puntual >= 80 else ui.AMBAR if r.puntual >= 50 else ui.ROJO}"></i></div>')
    filas.append([
        f"<div>{ui.insignia(r.linea, r.color)}</div>",
        f'<div class="txt">{ui.e(r.recorrido or "")}</div>',
        f'<div class="der {"dim" if sin else "amb"}">{"sin datos" if sin else ui.num(r.puntual, 1) + " %"}</div>',
        f'<div class="tr-ret {ui.clase_retraso(r.retraso)}">{ui.minutos(r.retraso) if not sin else ""}</div>',
        f"<div>{barra}</div>"])
ui.tablero(f"Líneas · {ui.e(nucleo)}", f"{len(lin)} líneas", "56px minmax(0,1fr) 88px 86px minmax(50px,150px)",
           ["Línea", "Recorrido", "Puntual", "Retraso", ""], filas,
           estrecho="44px minmax(0,1fr) 62px 76px", quita=5)
st.caption("Retraso medio por llegada. Verde: puntual · ámbar: hasta 15 min · rojo: más de 15 min.")

# ---------- mapa de calor hora x línea ----------
st.subheader("A qué hora llega peor cada línea")
fr = datos.sql(f"""SELECT linea, hora, sum(retraso_medio_min * llegadas_observadas) / sum(llegadas_observadas) AS retraso,
        sum(llegadas_observadas) AS llegadas
    FROM gold.gld_puntualidad_franja WHERE red = 'cercanias' AND grupo = ? {filtro_tipo} GROUP BY ALL""", (nucleo,))
if len(fr):
    orden = lin.linea.tolist()
    base = alt.Chart(fr).encode(
        x=alt.X("hora:O", title="hora programada de llegada", scale=alt.Scale(domain=list(range(24))),
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("linea:N", title=None, sort=orden))
    calor = base.mark_rect(cornerRadius=2, stroke="#0d1b2e", strokeWidth=2).encode(
        color=alt.Color("retraso:Q", scale=ui.ESCALA_RETRASO, title="retraso medio (min)",
                        legend=alt.Legend(gradientLength=260)),
        tooltip=[alt.Tooltip("linea:N", title="Línea"), alt.Tooltip("hora:O", title="Hora"),
                 alt.Tooltip("retraso:Q", title="Retraso medio (min)", format=".1f"),
                 alt.Tooltip("llegadas:Q", title="Llegadas")])
    ui.grafico(calor, alto=max(160, 30 * len(orden)))
else:
    ui.nota("Aún no hay llegadas observadas para este filtro.")

# ---------- estaciones y avisos ----------
izq, der = st.columns(2, gap="large")
with izq:
    est = datos.sql("""SELECT nombre, lineas, llegadas_observadas, retraso_medio_min, pct_puntual
        FROM gold.gld_puntualidad_estacion WHERE red = 'cercanias' AND grupo = ? AND llegadas_observadas >= 2
        ORDER BY retraso_medio_min DESC LIMIT 8""", (nucleo,))
    filas = [[f'<div class="txt">{ui.e(r.nombre)}</div>', f'<div class="dim txt">{ui.e(r.lineas or "")}</div>',
              f'<div class="tr-ret {ui.clase_retraso(r.retraso_medio_min)}">{ui.minutos(r.retraso_medio_min)}</div>']
             for r in est.itertuples()]
    ui.tablero("Estaciones donde más retraso acumula", "media", "minmax(0,1fr) 90px 84px",
               ["Estación", "Líneas", "Retraso"], filas)
with der:
    av = datos.sql("""SELECT tipo, texto, ultima_vez FROM silver.slv_avisos WHERE ambito = ?
        ORDER BY ultima_vez DESC, primera_vez DESC LIMIT 5""", (nucleo,))
    st.markdown("### Avisos de Renfe")
    if len(av):
        color = {"Accesibilidad": "#7aa2f7", "Obras y cortes": ui.ROJO, "Servicio": ui.AMBAR}
        for r in av.itertuples():
            texto = r.texto.capitalize() if r.texto.isupper() else r.texto
            ui.nota(ui.e(texto), f"{r.tipo} · visto {r.ultima_vez:%d/%m %H:%M}", color.get(r.tipo, ui.AMBAR))
    else:
        ui.nota("Sin avisos recientes en este núcleo.", "Avisos", ui.VERDE)
