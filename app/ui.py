"""Estilo del panel: sobrio, ferroviario. Overpass (señalética) y Overpass Mono para las cifras."""

import html

import altair as alt
import streamlit as st

TINTA = "#111827"
GRIS = "#6b7280"
LINEA_GRIS = "#e5e5e0"
ROJO = "#b91c1c"       # acento (el rojo de Cercanías)
VERDE = "#15803d"
AMBAR = "#b45309"
FUENTE = "Overpass, sans-serif"
MONO = "'Overpass Mono', monospace"

CSS = """
<style>
.block-container {padding-top:2.2rem; max-width:1180px;}
h1, h2, h3 {letter-spacing:-.01em;}
.cer-banda {background:#111827; color:#f9fafb; border-radius:6px; padding:22px 26px 18px; margin-bottom:18px;
  border-left:6px solid #b91c1c;}
.cer-banda .ant {font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:#9ca3af; font-weight:700;}
.cer-banda h1 {color:#fff; font-size:2rem; font-weight:800; margin:4px 0 6px; padding:0; line-height:1.15;}
.cer-banda p {color:#d1d5db; margin:0; font-size:.98rem; max-width:760px;}
.cer-kpi {background:#fff; border:1px solid #e5e5e0; border-radius:6px; padding:14px 16px; height:100%;}
.cer-kpi .e {font-size:.7rem; letter-spacing:.1em; text-transform:uppercase; color:#6b7280; font-weight:700;}
.cer-kpi .v {font-family:'Overpass Mono',monospace; font-size:1.45rem; white-space:nowrap; font-weight:700; color:#111827; line-height:1.2; margin-top:4px;}
.cer-kpi .n {font-size:.8rem; color:#6b7280; margin-top:2px;}
.cer-ins {display:inline-flex; align-items:center; justify-content:center; min-width:44px; height:26px; padding:0 8px;
  border-radius:5px; color:#fff; font-weight:800; font-size:.92rem; letter-spacing:.02em;}
.cer-tablero {background:#0b0f19; border-radius:6px; padding:6px 0; border:1px solid #1f2937;}
.cer-tablero .cab, .cer-tablero .fila {display:grid; grid-template-columns:minmax(0,1fr) 84px 92px minmax(40px,110px); align-items:center;
  gap:12px; padding:9px 18px;}
.cer-tablero .cab {font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:#9ca3af; font-weight:700;
  border-bottom:1px solid #1f2937;}
.cer-tablero .fila {border-bottom:1px solid #161d2b; color:#e5e7eb;}
.cer-tablero .fila:last-child {border-bottom:none;}
.cer-tablero .lin {display:flex; align-items:center; gap:12px; min-width:0;}
.cer-tablero .rec {color:#d1d5db; font-size:.9rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0;}
.cer-tablero .cab span {white-space:nowrap;}
.cer-tablero .num {font-family:'Overpass Mono',monospace; font-size:1.05rem; color:#fbbf24; text-align:right;}
.cer-tablero .num.ok {color:#4ade80;} .cer-tablero .num.mal {color:#f87171;}
.cer-tablero .barra {height:6px; background:#1f2937; border-radius:3px; overflow:hidden;}
.cer-tablero .barra i {display:block; height:100%; border-radius:3px;}
.cer-tablero .sin {color:#6b7280; font-family:'Overpass Mono',monospace; text-align:right;}
.cer-nota {border-left:3px solid #d1d5db; padding:6px 12px; color:#4b5563; font-size:.9rem; margin:8px 0 14px;}
.cer-aviso {border:1px solid #e5e5e0; background:#fff; border-radius:6px; padding:10px 14px; margin-bottom:8px; font-size:.9rem;}
.cer-aviso .t {font-size:.68rem; letter-spacing:.1em; text-transform:uppercase; font-weight:700; color:#b45309;}
.cer-paso {display:flex; gap:14px; align-items:flex-start; margin:18px 0 6px;}
.cer-paso .n {flex:0 0 34px; height:34px; border-radius:50%; border:2px solid #111827; display:flex; align-items:center;
  justify-content:center; font-family:'Overpass Mono',monospace; font-weight:700;}
.cer-paso h3 {margin:2px 0 0; font-size:1.2rem;}
.cer-fabric {font-size:.85rem; color:#6b7280; margin-top:4px;}
</style>
"""


def estilos() -> None:
    st.html(CSS)


def e(x) -> str:
    return html.escape(str(x))


def banda(antetitulo: str, titulo: str, texto: str = "") -> None:
    st.html(f'<div class="cer-banda"><div class="ant">{e(antetitulo)}</div><h1>{e(titulo)}</h1>'
            f'{f"<p>{texto}</p>" if texto else ""}</div>')


def kpi(col, etiqueta: str, valor: str, nota: str = "") -> None:
    col.html(f'<div class="cer-kpi"><div class="e">{e(etiqueta)}</div><div class="v">{e(valor)}</div>'
             f'{f"<div class=n>{e(nota)}</div>" if nota else ""}</div>')


def insignia(linea: str, color: str) -> str:
    return f'<span class="cer-ins" style="background:{e(color)}">{e(linea)}</span>'


def nota(texto: str) -> None:
    st.html(f'<div class="cer-nota">{texto}</div>')


def paso(n: int, titulo: str) -> None:
    st.html(f'<div class="cer-paso"><div class="n">{n}</div><h3>{e(titulo)}</h3></div>')


def fabric(texto: str) -> None:
    st.html(f'<div class="cer-fabric"><b>En Fabric:</b> {texto}</div>')


def num(x, dec: int = 1, sufijo: str = "") -> str:
    if x is None or x != x:
        return "—"
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".") + sufijo


def miles(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def grafico(chart: alt.Chart, altura: int = 300) -> None:
    chart = (chart.properties(height=altura)
             .configure(font=FUENTE)
             .configure_view(strokeWidth=0)
             .configure_axis(labelColor=GRIS, titleColor=GRIS, gridColor="#ecebe6", domainColor="#d6d3cc",
                             labelFont=FUENTE, titleFont=FUENTE, titleFontWeight=600)
             .configure_legend(labelColor=GRIS, titleColor=GRIS, labelFont=FUENTE, titleFont=FUENTE))
    st.altair_chart(chart, width="stretch", theme=None)


def sin_datos() -> None:
    st.warning("Todavía no hay datos. Ejecuta el pipeline desde la página **Ejecutar** o con "
               "`.\\run.ps1 foto` y `.\\run.ps1 diario`.")
