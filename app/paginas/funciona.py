import streamlit as st

import datos
import ui

FLUJO = """
<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:0;border:1px solid #e5e5e0;border-radius:6px;background:#fff;overflow:hidden">
{celdas}
</div>
"""
CELDA = ('<div style="padding:14px 16px;border-right:1px solid #e5e5e0">'
         '<div style="font-size:.68rem;letter-spacing:.12em;text-transform:uppercase;color:{c};font-weight:800">{t}</div>'
         '<div style="font-family:\'Overpass Mono\',monospace;font-size:1.2rem;font-weight:700;margin:4px 0 2px;white-space:nowrap">{n}</div>'
         '<div style="font-size:.82rem;color:#6b7280;line-height:1.35">{d}</div></div>')


def pagina():
    ui.banda("Cómo funciona", "Del tiempo real de Renfe a la puntualidad de cada línea",
             "Renfe publica dónde está cada tren y cuándo llegará a su próxima estación, pero no guarda el "
             "histórico ni dice cuánto se retrasa. Este pipeline lo construye.")
    if not datos.hay_base():
        ui.sin_datos()
        return

    n = datos.sql("""SELECT
        (SELECT count(DISTINCT feed_ts) FROM bronze.brz_viajes_rt) fotos,
        (SELECT count(*) FROM bronze.brz_viajes_rt) brz,
        (SELECT count(*) FROM silver.slv_horario) horario,
        (SELECT count(*) FROM silver.slv_observaciones) obs,
        (SELECT count(*) FROM gold.gld_puntualidad_linea_dia) oro""").iloc[0]
    celdas = [("#374151", "Fuentes", "3", "ficheros de Renfe: tiempo real, horario oficial y avisos"),
              ("#9a5b23", "Bronce", ui.miles(n.brz), f"filas de {ui.miles(n.fotos)} fotos, tal cual llegan"),
              ("#64748b", "Plata", ui.miles(n.obs), f"llegadas con su retraso, cruzadas con {ui.miles(n.horario)} paradas programadas"),
              ("#a87b12", "Oro", ui.miles(n.oro), "filas línea × día, más franjas y estaciones"),
              ("#b91c1c", "Uso", "2", "salidas: este panel y Power BI Desktop sobre data/gold")]
    st.html(FLUJO.format(celdas="".join(CELDA.format(c=c, t=t, n=v, d=d) for c, t, v, d in celdas)))

    ui.paso(1, "Una foto cada 10 minutos")
    st.markdown("GitHub Actions lanza un script de Python que descarga tres ficheros de Renfe: **trip_updates** "
                "(cada tren, su próxima parada y la hora prevista), **vehicle_positions** (dónde está) y **alerts** "
                "(incidencias). Cubren toda España; Madrid se separa después. Cada foto se guarda 3 días como "
                "*artifact* de GitHub, sin ensuciar el repositorio.")
    ui.fabric("un Data Pipeline programado con una actividad Copy data.")

    ui.paso(2, "Bronce: cada noche, un fichero por día")
    st.markdown("Otro workflow junta las fotos del día en Parquet (unos cientos de KB) y descarga el **horario "
                "oficial** (GTFS, 15 MB, cambia a menudo) para guardar solo el de Madrid. Se escribe tal cual "
                "llega: si algo falla después, todo se reconstruye desde aquí.")
    ui.fabric("la carpeta Files del lakehouse.")

    ui.paso(3, "Plata: calcular el retraso")
    st.markdown("Renfe no da el retraso: hay que calcularlo. Para cada tren y parada se toma la **última "
                "predicción** antes de llegar y se resta la **hora programada** de esa parada en el horario.")
    ej = datos.sql("""SELECT o.linea, o.tren, p.estacion, o.hora_programada, o.hora_prevista, o.retraso_min, o.capturado
                      FROM silver.slv_observaciones o JOIN silver.slv_paradas p USING (stop_id)
                      ORDER BY o.retraso_min DESC LIMIT 1""")
    if len(ej):
        r = ej.iloc[0]
        ui.nota(f"Ejemplo real: tren <b>{r.tren}</b> de la <b>{r.linea}</b> en <b>{ui.e(r.estacion)}</b>. "
                f"Programado a las <b>{r.hora_programada:%H:%M}</b>; a las {r.capturado:%H:%M} Renfe preveía que "
                f"llegaría a las <b>{r.hora_prevista:%H:%M}</b>: <b>{ui.num(r.retraso_min, 0)} minutos</b> de retraso.")
    st.markdown("Lo difícil son los datos sucios de verdad, que el SQL resuelve:\n"
                "- Textos y cabeceras rellenos de espacios; en `trips.txt` 4 de cada 10 trenes de Madrid llevan el "
                "identificador con espacios y no cruzaban con sus paradas.\n"
                "- Horas que pasan de las 24:00 (`25:09:00` es la 1:09 del día siguiente).\n"
                "- Zona horaria de Madrid y cambios de hora: el tiempo real viene en segundos UTC.\n"
                "- Trenes que no cruzan con el horario o predicciones absurdas: se separan y se vigilan con tests.")
    with st.expander("Ver el SQL de dbt que calcula el retraso"):
        st.code((datos.DBT_DIR / "models" / "silver" / "slv_observaciones.sql").read_text(encoding="utf-8"), language="sql")
    ui.fabric("tablas Delta construidas con notebooks o dbt.")

    ui.paso(4, "Oro: listo para analizar")
    st.markdown("Puntualidad por **línea y día**, por **franja horaria** y tipo de día, y por **estación**, más la "
                "**cobertura** de la captura. Se exportan a Parquet y CSV para Power BI.")
    ui.fabric("el modelo semántico sobre el que se construye el informe.")

    ui.paso(5, "Tests en cada ejecución")
    st.markdown("dbt comprueba claves únicas, nulos, rangos y relaciones. En plata los fallos **paran** el "
                "pipeline; en bronce y en las reglas de negocio solo **avisan** (pocas fotos un día, menos del "
                "85 % del tiempo real cruzando con el horario, retrasos de más de una hora).")
    st.page_link("paginas/calidad.py", label="Ver el resultado de los tests", icon=":material/verified:")


pagina()
