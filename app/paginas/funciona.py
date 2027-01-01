import streamlit as st

import datos
import ui

ui.cabecera("Cómo funciona", "Del tiempo real de Renfe a la puntualidad",
            "Renfe publica dónde está cada tren ahora mismo, pero no guarda el histórico ni la puntualidad. "
            "Este pipeline la construye con datos abiertos, Python, DuckDB, dbt y GitHub Actions, sin coste.")

n = {}
if datos.hay_base():
    n = datos.sql("""SELECT
        (SELECT count(DISTINCT capturado) FROM bronze.brz_viajes_rt) AS fotos,
        (SELECT count(*) FROM bronze.brz_viajes_rt) + (SELECT count(*) FROM bronze.brz_posiciones) AS bronce,
        (SELECT count(*) FROM silver.slv_horario) AS horario,
        (SELECT count(*) FROM silver.slv_observaciones) AS plata,
        (SELECT count(*) FROM gold.gld_puntualidad_linea_dia) + (SELECT count(*) FROM gold.gld_trenes_dia) AS oro
    """).iloc[0].to_dict()

paradas = [
    ("#8fa0b8", "Renfe", "5 ficheros abiertos: tiempo real de Cercanías y de Larga y Media Distancia, posiciones y avisos"),
    ("#8fa0b8", "Fotos", f"cada 10 min en GitHub Actions · {ui.miles(n.get('fotos'))} guardadas"),
    ("#b87333", "Bronce", f"Parquet, un fichero por día · {ui.miles(n.get('bronce'))} filas"),
    ("#c0c7d2", "Plata", f"retraso de cada llegada · {ui.miles(n.get('plata'))} llegadas"),
    ("#e2b53b", "Oro", f"puntualidad por línea, hora y estación · {ui.miles(n.get('oro'))} filas"),
    ("#ffb81c", "Panel", "este panel o Power BI Desktop sobre data/gold"),
]
st.html('<div class="tr-metro">' + "".join(
    f'<div class="tr-parada" style="--c:{c}"><div class="bola"></div><div class="n">{t}</div>'
    f'<div class="d">{ui.e(d)}</div></div>' for c, t, d in paradas) + "</div>")

st.subheader("Paso a paso")
a, b = st.columns(2, gap="large")
with a:
    ui.nota("Un workflow de GitHub Actions deja en marcha un script de Python <b>sin dependencias</b> "
            "que cada 10 minutos descarga los cinco ficheros de Renfe y los guarda comprimidos (hasta 35 KB) como "
            "<i>artifact</i>, que GitHub borra a los 3 días. Así el repositorio no se llena de fotos sueltas.",
            "1 · Fotos", "#8fa0b8")
    ui.nota("Cada día otro workflow junta las fotos del día en un Parquet por día, descarga los dos "
            "horarios oficiales (Cercanías y Larga/Media Distancia, unos 16 MB) y guarda el de cada fecha. Todo tal cual "
            "llega: si algo falla después, se reconstruye desde aquí.", "2 · Bronce", "#b87333")
with b:
    ui.nota("dbt cruza cada foto con el horario: qué tren es, de qué día y qué parada le toca. Se queda la "
            "última predicción antes de llegar y calcula el retraso. 36 tests vigilan que no haya duplicados, "
            "estaciones fuera de España o retrasos imposibles.", "3 · Plata", "#c0c7d2")
    ui.nota("Tablas listas para usar: puntualidad por línea y día, por hora, por estación, por corredor de "
            "AVE, cada tren con su peor retraso y dónde estaba cada uno en la última foto. Se exportan a "
            "<span class='tr-cod'>data/gold</span> en Parquet y CSV.", "4 · Oro", "#e2b53b")

st.subheader("Un dato real, de principio a fin")
if datos.hay_base():
    ej = datos.sql("""SELECT o.red, l.linea, l.color, l.grupo, o.tren, e.nombre, o.hora_programada, o.hora_prevista,
            o.capturado, o.retraso_min
        FROM silver.slv_observaciones o JOIN silver.slv_lineas l USING (red, linea_id)
        JOIN silver.slv_estaciones e USING (stop_id)
        WHERE o.retraso_min BETWEEN 4 AND 45 AND o.antelacion_min BETWEEN 0 AND 30
        ORDER BY o.red = 'ld', l.grupo = 'Madrid' DESC, o.retraso_min DESC LIMIT 1""")
    ld = datos.sql("""SELECT l.linea, l.recorrido, o.tren, e.nombre, o.hora_programada, o.capturado, o.retraso_min
        FROM silver.slv_observaciones o JOIN silver.slv_lineas l USING (red, linea_id)
        JOIN silver.slv_estaciones e USING (stop_id)
        WHERE o.red = 'ld' AND o.retraso_min BETWEEN 10 AND 90 ORDER BY o.retraso_min DESC LIMIT 1""")
    a, b = st.columns(2, gap="large")
    if len(ej):
        r = ej.iloc[0]
        a.html(f'<div class="tr-nota" style="--c:{ui.AMBAR}"><div class="etq">Cercanías · {ui.e(r.grupo)}</div>'
               f'Tren <b>{int(r.tren)}</b> de la {ui.insignia(r.linea, r.color)} hacia <b>{ui.e(r.nombre)}</b>. '
               f'Programado a las <b>{r.hora_programada:%H:%M}</b>. En la foto de las {r.capturado:%H:%M}, Renfe '
               f'preveía que llegaría a las <b>{r.hora_prevista:%H:%M}</b>: '
               f'<b>{ui.minutos(r.retraso_min).replace("+", "")} de retraso</b>.</div>')
    if len(ld):
        r = ld.iloc[0]
        b.html(f'<div class="tr-nota" style="--c:#b8327e"><div class="etq">{ui.e(r.linea)} · {ui.e(r.recorrido)}</div>'
               f'Tren <b>{int(r.tren)}</b> camino de <b>{ui.e(r.nombre)}</b>, programado a las '
               f'<b>{r.hora_programada:%H:%M}</b>. En la foto de las {r.capturado:%H:%M} Renfe indicaba que llevaba '
               f'<b>{ui.minutos(r.retraso_min).replace("+", "")} de retraso</b>.</div>')

st.subheader("Los datos sucios que hubo que resolver")
for titulo, texto in [
    ("Identificadores con relleno",
     "En <span class='tr-cod'>trips.txt</span> 4 de cada 10 trenes traen el identificador con espacios al final "
     "y no cruzaban con sus paradas: se perdían en silencio. Detectado al ver que faltaba un 40 % de llegadas."),
    ("Un campo que no es lo que parece",
     "En el tiempo real de AVE y Larga Distancia, el campo <span class='tr-cod'>time</span> no es la llegada "
     "prevista: a veces cae horas antes de la propia foto. Los tests de plata lo destaparon; lo fiable es "
     "<span class='tr-cod'>delay</span>."),
    ("Trenes sin fecha",
     "El tiempo real de Cercanías no dice de qué día es cada tren, y el mismo identificador circula todos los "
     "días. Se prueba el día anterior, el mismo y el siguiente y se queda el horario que mejor encaja."),
    ("Horas que pasan de 24",
     "GTFS escribe <span class='tr-cod'>25:09:00</span> para la 1:09 del día siguiente, y los calendarios "
     "cambian: hay un código de servicio por día. El horario se guarda cada día en bronce."),
    ("Estaciones en Francia",
     "Un test de coordenadas falló con Marsella, Aviñón y Valence: son reales (AVE Barcelona - Lyon/Marsella). "
     "Se amplió el rango en vez de borrarlas."),
]:
    ui.nota(texto, titulo, ui.ROJO)

st.subheader("Lo mismo en Microsoft Fabric")
st.html('<div class="tr-tab" style="--cols:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr)">'
        '<div class="tr-fila cab"><div>Pieza</div><div>Aquí</div><div>En Fabric</div></div>' + "".join(
            f'<div class="tr-fila"><div class="txt amb">{a}</div><div class="txt">{b}</div>'
            f'<div class="txt dim">{c}</div></div>' for a, b, c in [
                ("Captura cada 10 min", "GitHub Actions + Python", "Data Pipeline programado (Copy data)"),
                ("Bronce", "Parquet en data/bronze", "Files del lakehouse"),
                ("Plata y oro", "dbt sobre DuckDB", "Tablas Delta con notebooks o dbt"),
                ("Tests", "tests de dbt", "Expectativas de calidad / alertas"),
                ("Uso", "Streamlit y Power BI Desktop", "Modelo semántico + informe de Power BI"),
            ]) + "</div>")

with st.expander("Ver el SQL que cruza el tiempo real con el horario (plata)"):
    st.code((datos.DBT_DIR / "models" / "silver" / "slv_rt.sql").read_text(encoding="utf-8"), language="sql")
