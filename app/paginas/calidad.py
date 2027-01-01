import json
import os
import subprocess
import sys

import pandas as pd
import streamlit as st

import datos
import ui

ESTADO = {"pass": "Correcto", "warn": "Aviso", "fail": "Error", "error": "Error"}
CAPA = [("brz_", "Bronce"), ("slv_", "Plata"), ("gld_", "Oro")]

ui.cabecera("Calidad y datos", "¿Me puedo fiar de los datos?",
            "En cada ejecución dbt comprueba los datos capa a capa. <b>Error</b>: el pipeline se para y GitHub "
            "avisa por email. <b>Aviso</b>: sigue adelante, pero queda anotado para revisarlo.")

fichero = datos.DBT_TARGET / "run_results.json"
if fichero.exists():
    res = json.loads(fichero.read_text(encoding="utf-8"))
    df = pd.DataFrame([{
        "Capa": next((c for p, c in CAPA if p in r["unique_id"]), "Reglas de negocio"),
        "Resultado": ESTADO.get(r["status"], r["status"]),
        "Comprobación": r["unique_id"].split(".")[2],
        "Filas afectadas": r.get("failures") or 0,
    } for r in res["results"] if r["unique_id"].startswith("test.")])
    if len(df):
        ui.senales([
            ("Tests", str(len(df)), "", f"última ejecución {res['metadata']['generated_at'][:16].replace('T', ' ')} UTC",
             "#8fa0b8"),
            ("Correctos", str((df.Resultado == "Correcto").sum()), "", "sin nada que revisar", ui.VERDE),
            ("Avisos", str((df.Resultado == "Aviso").sum()), "", "anotados, no paran nada", ui.AMBAR),
            ("Errores", str((df.Resultado == "Error").sum()), "", "paran el pipeline", ui.ROJO),
        ])
        for r in df[df.Resultado != "Correcto"].itertuples():
            ui.nota(f"<span class='tr-cod'>{ui.e(r.Comprobación)}</span> · {r.Capa} · "
                    f"{ui.miles(r._4)} filas afectadas", r.Resultado, ui.ROJO if r.Resultado == "Error" else ui.AMBAR)
else:
    df = pd.DataFrame()
    ui.nota("Aún no hay resultados de tests. Pulsa <b>Actualizar todo</b> abajo.", "Sin tests")

if datos.hay_base():
    st.subheader("Cobertura de la captura")
    cob = datos.sql("SELECT * FROM gold.gld_cobertura_dia ORDER BY fecha DESC, red")
    cob["red"] = cob.red.map({"cercanias": "Cercanías", "ld": "Larga y Media Distancia"})
    cob["pct_cruce_horario"] = cob.pct_cruce_horario.map(lambda v: "sin dato" if pd.isna(v) else f"{v:.1f} %".replace(".", ","))
    st.dataframe(cob, hide_index=True, width="stretch", column_config={
        "sin_retraso": None, "fecha": st.column_config.DateColumn("Día", format="DD/MM/YYYY"), "red": "Red", "fotos": "Fotos",
        "trenes_programados": "Programados", "trenes_observados": "Vistos",
        "pct_trenes_observados": st.column_config.ProgressColumn("% vistos", format="%.0f %%", min_value=0, max_value=100),
        "llegadas_observadas": "Llegadas", "trenes_cancelados": "Cancelados",
        "pct_cruce_horario": "Cruza con horario"})
    st.caption("Con una foto cada 10 minutos se ve casi cada tren varias veces. Hasta el 1 de enero de 2027 GitHub "
               "solo lanzaba unas 4 al día, así que esos días se vieron pocos trenes. "
               "Llegadas son las que tienen retraso conocido: de AVE, Larga y Media Distancia, Renfe no lo "
               "publica desde el 29 de diciembre de 2026.")

if len(df):
    with st.expander(f"Las {len(df)} comprobaciones"):
        st.dataframe(df.sort_values(["Capa", "Resultado", "Comprobación"]), width="stretch", hide_index=True)

# ---------- ejecutar a mano ----------
st.subheader("Actualizar a mano")
OPCIONES = {
    "Foto ahora": (["foto"], "Descarga una foto del tiempo real de Renfe (lo que GitHub hace cada 10 minutos)."),
    "Actualizar todo": (["foto", "horario", "compactar", "transform"],
                        "Foto + horarios oficiales + fotos a bronce + plata, oro y tests (lo que GitHub hace cada día)."),
    "Solo transformar": (["transform"], "Reconstruye plata y oro y pasa los tests, sin descargar nada."),
}
eleccion = st.segmented_control("Qué hacer", list(OPCIONES), default="Actualizar todo",
                                label_visibility="collapsed") or "Actualizar todo"
pasos, desc = OPCIONES[eleccion]
st.caption(desc)
if st.button("Ejecutar", type="primary", icon=":material/play_arrow:"):
    caja = st.empty()
    lineas: list[str] = []
    ok = True
    with st.status("Ejecutando…", expanded=True) as estado:
        for paso in pasos:
            proc = subprocess.Popen([sys.executable, "-m", "trenes.cli", paso], cwd=datos.RAIZ,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding="utf-8", errors="replace",
                                    env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1"})
            for linea in proc.stdout:
                lineas.append(linea.rstrip())
                caja.code("\n".join(lineas[-30:]), language="text")
            if proc.wait() != 0:
                ok = False
                break
        estado.update(label="Terminado sin errores" if ok else "Ha fallado algún paso",
                      state="complete" if ok else "error")
    st.cache_data.clear()
    (st.success if ok else st.error)("Listo: el resto de páginas ya muestran los datos nuevos." if ok
                                     else "Revisa el registro de arriba.")
