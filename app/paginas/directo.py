import pandas as pd
import pydeck as pdk
import streamlit as st

import datos
import ui

if not datos.hay_base():
    ui.cabecera("Directo", "¿Llegan a su hora los trenes?")
    ui.sin_datos()
    st.stop()

foto = datos.sql("SELECT * FROM gold.gld_ultima_foto")
cap = foto.capturado.max() if len(foto) else None
ui.cabecera(
    "Directo · toda la red de Renfe", "¿Llegan a su hora los trenes?",
    "Cercanías de 15 núcleos, AVE, Avlo, Avant, Intercity y Regionales. Cada 10 minutos se guarda lo que "
    "dice Renfe de cada tren; cruzado con el horario oficial, sale la puntualidad."
    + (" De AVE, Larga y Media Distancia, solo hasta el 29 de diciembre de 2026." if datos.ld_sin_retraso() else ""),
    reloj=f"{cap:%H:%M}" if cap is not None else "--:--",
    reloj_etq=f"Última foto · {cap:%d/%m/%Y}" if cap is not None else "Sin fotos")

dias = datos.dias()
c1, _ = st.columns([1, 3])
dia = c1.selectbox("Día", dias, format_func=ui.fecha_larga, label_visibility="collapsed")

# ---------- señales del día: Cercanías y las tres categorías de largo recorrido ----------
cat = datos.sql("""SELECT CASE red WHEN 'cercanias' THEN 'Cercanías' ELSE grupo END AS cat,
        sum(llegadas_observadas) AS llegadas,
        sum(pct_puntual * llegadas_observadas) / nullif(sum(llegadas_observadas), 0) AS puntual,
        sum(trenes_observados) AS vistos, sum(trenes_programados) AS programados,
        sum(trenes_cancelados) AS cancelados
    FROM gold.gld_puntualidad_linea_dia WHERE fecha = ? GROUP BY 1""", (dia,)).set_index("cat")
COLOR_CAT = {"Cercanías": ui.VERDE, "Alta velocidad": "#6b2c91", "Larga distancia": "#0f766e",
             "Media distancia": "#d9731a", "Otros": "#7a6a4f"}
UMBRAL_TXT = {"Cercanías": "menos de 3 min"}
items = []
for c, color in COLOR_CAT.items():
    if c in cat.index and (cat.loc[c].llegadas or 0) > 0:
        r = cat.loc[c]
        items.append((c, ui.num(r.puntual), "%" if r.puntual == r.puntual else "",
                      f"puntuales ({UMBRAL_TXT.get(c, 'menos de 5 min')}) · {ui.miles(r.llegadas or 0)} llegadas",
                      color))
con_dato = cat[cat.llegadas.fillna(0) > 0]   # si de una categoría no hay retrasos, no cuenta como «no medida»
if not datos.sql("SELECT 1 FROM gold.gld_cobertura_dia WHERE red = 'ld' AND sin_retraso AND fecha = ?", (dia,)).empty:
    con_dato = con_dato[con_dato.index == "Cercanías"]
items.append(("Trenes medidos", ui.miles(con_dato.vistos.sum()), "",
              f"de {ui.miles(con_dato.programados.sum())} programados · {ui.miles(cat.cancelados.sum())} cancelados",
              ui.AMBAR))
ui.senales(items)

# ---------- mapa en directo ----------
st.subheader("Dónde estaba cada tren en la última foto")
redes = st.pills("Red", ["Cercanías", "Larga y Media Distancia"], selection_mode="multi",
                 default=["Cercanías", "Larga y Media Distancia"],
                 label_visibility="collapsed")
cod = {"Cercanías": "cercanias", "Larga y Media Distancia": "ld"}
f = foto[foto.red.isin([cod[r] for r in redes or []])].copy()
if len(f):
    f["color"] = [ui.color_retraso(m, datos.UMBRAL[r]) for m, r in zip(f.retraso_min, f.red)]
    f["radio"] = f.red.map({"cercanias": 900, "ld": 2600})
    f["retraso_txt"] = f.retraso_min.map(ui.minutos)
    f["nombre"] = (f.linea.fillna("Tren") + " " + f.tren.astype("Int64").astype(str).replace("<NA>", "")).str.strip()
    f["destino"] = f.recorrido.fillna("recorrido desconocido")
    f["proxima"] = f.proxima_parada.fillna("—")
    capa = pdk.Layer("ScatterplotLayer", f, get_position=["lon", "lat"], get_fill_color="color",
                     get_radius="radio", radius_min_pixels=3, radius_max_pixels=14, pickable=True,
                     stroked=True, get_line_color=[13, 27, 46], line_width_min_pixels=1, opacity=0.95)
    st.pydeck_chart(pdk.Deck(
        layers=[capa], map_style="dark",
        initial_view_state=pdk.ViewState(latitude=40.0, longitude=-3.4, zoom=5.1),
        tooltip={"html": "<b>{nombre}</b><br/>{destino}<br/>Próxima parada: {proxima}<br/>Retraso: <b>{retraso_txt}</b>",
                 "style": {"background": "#081324", "color": "#eef1f5", "font-family": "Overpass",
                           "border": "1px solid #263a59", "font-size": "13px"}}),
        height=560)
    if "Larga y Media Distancia" in (redes or []) and datos.ld_sin_retraso():
        st.caption("Los AVE, Larga y Media Distancia salen en gris: desde el 29 de diciembre de 2026 Renfe no publica "
                   "su retraso, solo dónde están.")
    ui.leyenda("en hora (Cercanías &lt; 3 min, Larga y Media Distancia &lt; 5 min)")
else:
    ui.nota("No hay posiciones para esa selección.")

st.write("")

# ---------- panel de llegadas: los que más se retrasan ----------
izq, der = st.columns([1.55, 1], gap="large")
with izq:
    peores = datos.sql("""SELECT * FROM gold.gld_trenes_dia
        WHERE fecha = ? AND NOT cancelado AND retraso_final_min IS NOT NULL
        ORDER BY retraso_final_min DESC LIMIT 12""", (dia,))
    filas = []
    for r in peores.itertuples():
        hora = f"{r.salida:%H:%M}" if pd.notna(r.salida) else "--:--"
        recorrido = f"{r.origen or '?'} → {r.destino or '?'}"
        filas.append([
            f'<div class="amb">{hora}</div>',
            f'<div>{ui.insignia(r.linea or "?", r.color)}</div>',
            f'<div class="dim">{int(r.tren) if pd.notna(r.tren) else ""}</div>',
            f'<div class="txt">{ui.e(recorrido)}</div>',
            f'<div class="tr-ret {ui.clase_retraso(r.retraso_final_min, datos.UMBRAL[r.red])}">'
            f'{ui.minutos(r.retraso_final_min)}</div>'])
    ui.tablero("Llegadas con más retraso", f"{dia:%d.%m.%Y}", "54px 74px 58px minmax(0,1fr) 92px",
               ["Salida", "Línea", "Tren", "Recorrido", "Retraso"], filas,
               estrecho="46px 62px minmax(0,1fr) 84px")
    st.caption("Último retraso conocido de cada tren ese día. Un punto rojo parpadeante: más de 15 minutos.")

with der:
    nuc = datos.sql("""SELECT CASE red WHEN 'ld' THEN linea ELSE grupo END AS nombre, red,
            sum(pct_puntual * llegadas_observadas) / sum(llegadas_observadas) AS puntual,
            sum(llegadas_observadas) AS llegadas
        FROM gold.gld_puntualidad_linea_dia WHERE fecha = ? AND llegadas_observadas > 0
        GROUP BY ALL HAVING sum(llegadas_observadas) >= 3 ORDER BY puntual""", (dia,))
    filas = [[f'<div class="txt">{ui.e(r.nombre)}</div>',
              f'<div class="tr-barra"><i style="width:{r.puntual:.0f}%;background:'
              f'{ui.VERDE if r.puntual >= 80 else ui.AMBAR if r.puntual >= 50 else ui.ROJO}"></i></div>',
              f'<div class="der">{ui.num(r.puntual, 0)} %</div>'] for r in nuc.itertuples()]
    ui.tablero("Puntualidad por núcleo y servicio", "peor arriba", "minmax(0,1.3fr) minmax(0,1fr) 76px",
               ["Núcleo / servicio", "", "Puntual"], filas)
