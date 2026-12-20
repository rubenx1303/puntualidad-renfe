import json

import pandas as pd
import streamlit as st

import datos
import ui

ESTADO = {"pass": "Correcto", "warn": "Aviso", "fail": "Error", "error": "Error"}


def capa(nombre: str) -> str:
    if "brz_" in nombre:
        return "Bronce"
    if "slv_" in nombre:
        return "Plata"
    if "gld_" in nombre:
        return "Oro"
    return "Reglas de negocio"


def pagina():
    ui.banda("Calidad del dato", "¿Me puedo fiar de los datos?",
             "En cada ejecución dbt comprueba los datos capa a capa. <b>Error</b>: el pipeline se para y GitHub "
             "avisa por email. <b>Aviso</b>: sigue adelante, pero queda anotado para revisarlo.")
    fichero = datos.DBT_TARGET / "run_results.json"
    if not fichero.exists():
        st.info("Aún no hay resultados. Ve a **Ejecutar**.")
        return
    res = json.loads(fichero.read_text(encoding="utf-8"))
    filas = [{
        "Capa": capa(r["unique_id"]),
        "Resultado": ESTADO.get(r["status"], r["status"]),
        "Comprobación": r["unique_id"].split(".")[2],
        "Filas afectadas": r.get("failures") or 0,
    } for r in res["results"] if r["unique_id"].startswith("test.")]
    if not filas:
        st.info("La última ejecución no pasó tests.")
        return
    df = pd.DataFrame(filas)

    k = st.columns(4)
    ui.kpi(k[0], "Tests", str(len(df)))
    ui.kpi(k[1], "Correctos", str((df.Resultado == "Correcto").sum()))
    ui.kpi(k[2], "Avisos", str((df.Resultado == "Aviso").sum()))
    ui.kpi(k[3], "Errores", str((df.Resultado == "Error").sum()),
           f"última ejecución {res['metadata']['generated_at'][:16].replace('T', ' ')} UTC")
    st.write("")

    avisos = df[df.Resultado != "Correcto"]
    if len(avisos):
        st.subheader("Para revisar")
        for r in avisos.itertuples():
            st.markdown(f"**{r.Resultado}** · {r.Capa} · `{r.Comprobación}` · {ui.miles(r._4)} filas")

    st.subheader("Cobertura de la captura")
    if datos.hay_base():
        cob = datos.sql("SELECT * FROM gold.gld_cobertura_dia ORDER BY fecha DESC")
        st.dataframe(cob, hide_index=True, width="stretch", column_config={
            "fecha": st.column_config.DateColumn("Día", format="DD/MM/YYYY"), "fotos": "Fotos",
            "trenes_programados": "Trenes programados", "trenes_observados": "Trenes vistos",
            "pct_trenes_observados": st.column_config.NumberColumn("% vistos", format="%.1f"),
            "observaciones": "Llegadas",
            "pct_cruce_horario": st.column_config.NumberColumn("% cruza con horario", format="%.1f")})
        st.caption("Con una foto cada 10 minutos se ve casi cada tren varias veces. Si GitHub retrasa las "
                   "ejecuciones programadas, bajan las fotos y el porcentaje de trenes vistos.")

    st.subheader("Todas las comprobaciones")
    st.dataframe(df.sort_values(["Capa", "Resultado", "Comprobación"]), width="stretch", hide_index=True, height=460)
    with st.expander("¿Qué comprueba cada tipo?"):
        st.markdown(
            "- **combinacion_unica / unique:** que no haya filas repetidas (un tren dos veces en la misma parada).\n"
            "- **not_null:** que no falten datos obligatorios.\n"
            "- **en_rango:** retrasos posibles, estaciones dentro de Madrid, porcentajes entre 0 y 100.\n"
            "- **relationships:** que cada línea y estación exista en el horario oficial.\n"
            "- **datos_recientes:** que la captura automática siga funcionando.\n"
            "- **aviso_cruce_horario, aviso_pocas_fotos, aviso_retrasos_extremos:** reglas de negocio que avisan."
        )


pagina()
