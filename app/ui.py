"""Piezas visuales del panel: estilo de panel de estación nocturno (azul marino, ámbar LED, señales)."""

import html

import altair as alt
import streamlit as st

# Paleta: la del tema (.streamlit/config.toml) más los colores de señal
FONDO, SUPERFICIE, BORDE = "#0d1b2e", "#13233a", "#263a59"
TEXTO, APAGADO = "#eef1f5", "#8fa0b8"
AMBAR, VERDE, ROJO = "#ffb81c", "#3ddc97", "#ff5a4f"
FUENTE = "Overpass"

e = html.escape


def estilos() -> None:
    st.html("""<style>
@import url('https://fonts.googleapis.com/css2?family=Doto:wght@700;900&display=swap');
.block-container{max-width:1240px;padding-top:4.6rem;padding-bottom:4rem}
h1,h2,h3{letter-spacing:.01em}
h2{font-size:2rem!important;text-transform:uppercase}
h3{font-size:1.35rem!important;text-transform:uppercase;color:#c9d3e0}
[data-testid="stHeader"]{background:rgba(13,27,46,.92);backdrop-filter:blur(6px);border-bottom:1px solid #1b2d48}

/* Mapa: el fondo de Carto es casi negro; se tiñe de azul marino (solo el mapa base, no los trenes) */
.maplibregl-canvas,.mapboxgl-canvas{filter:contrast(.8) sepia(1) hue-rotate(178deg) saturate(2.6) brightness(.95)}

/* Cabecera de página: rótulo + reloj LED */
.tr-cab{display:flex;gap:28px;align-items:flex-end;justify-content:space-between;flex-wrap:wrap;
  padding:6px 0 22px;border-bottom:1px solid #263a59;margin-bottom:26px}
.tr-cab .sup{font:700 .74rem Overpass;letter-spacing:.22em;text-transform:uppercase;color:#ffb81c;
  display:flex;align-items:center;gap:10px}
.tr-cab .sup:before{content:"";width:26px;height:3px;background:#ffb81c;display:inline-block}
.tr-cab h1{font-family:'Big Shoulders Display';font-weight:900;font-size:3.4rem;line-height:.95;
  text-transform:uppercase;margin:10px 0 10px;padding:0;color:#eef1f5}
.tr-cab p{color:#8fa0b8;max-width:640px;margin:0;font-size:1rem;line-height:1.5}
.tr-reloj{background:#081324;border:1px solid #263a59;border-radius:6px;padding:12px 18px 10px;min-width:210px;
  box-shadow:inset 0 0 0 4px #0d1b2e}
.tr-reloj .led{font:900 2.7rem 'Doto',monospace;color:#ffb81c;letter-spacing:.04em;line-height:1;
  text-shadow:0 0 12px rgba(255,184,28,.45)}
.tr-reloj .etq{font:600 .7rem Overpass;letter-spacing:.16em;text-transform:uppercase;color:#8fa0b8;margin-top:6px}

/* Fila de señales (indicadores) */
.tr-senales{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0;background:#12223a;
  border:1px solid #263a59;border-radius:6px;overflow:hidden;margin:0 0 30px}
.tr-senal{background:#12223a;padding:16px 18px 16px;border-top:3px solid var(--c,#ffb81c);
  box-shadow:inset -1px 0 #263a59,inset 0 -1px #263a59}
.tr-senal .etq{font:700 .7rem Overpass;letter-spacing:.16em;text-transform:uppercase;color:#8fa0b8}
.tr-senal .val{font:800 2.5rem 'Big Shoulders Display';color:#eef1f5;line-height:1.05;margin-top:6px;white-space:nowrap}
.tr-senal .val small{font-size:1.2rem;color:#8fa0b8;margin-left:3px}
.tr-senal .sub{font-size:.82rem;color:#8fa0b8;margin-top:2px}

/* Insignia de línea / servicio */
.tr-ins{display:inline-flex;align-items:center;justify-content:center;min-width:42px;height:24px;padding:0 7px;
  border-radius:4px;font:800 .8rem Overpass;color:#fff;letter-spacing:.02em;white-space:nowrap}

/* Panel de llegadas (tablero) */
.tr-tab{background:#081324;border:1px solid #263a59;border-radius:6px;overflow:hidden;container-type:inline-size;
  box-shadow:inset 0 0 0 4px #0d1b2e}
.tr-tab .titulo{display:flex;justify-content:space-between;align-items:center;padding:12px 18px;
  border-bottom:1px solid #1b2d48;font:700 .74rem Overpass;letter-spacing:.2em;text-transform:uppercase;color:#8fa0b8}
.tr-tab .titulo b{color:#ffb81c;font-weight:700}
.tr-fila{display:grid;grid-template-columns:var(--cols);gap:14px;align-items:center;padding:9px 18px;
  border-bottom:1px solid #10203a;font-family:'Overpass Mono',monospace;font-size:.88rem;color:#eef1f5}
.tr-fila:last-child{border-bottom:0}
.tr-fila.cab{font:700 .66rem Overpass;letter-spacing:.16em;text-transform:uppercase;color:#62759a;padding:8px 18px}
.tr-fila.cab>div{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tr-fila .amb{color:#ffb81c}
/* si no caben dos tablas lado a lado, una debajo de otra; y en móvil se quita la columna que menos dice */
[data-testid="stHorizontalBlock"]:has(.tr-tab){flex-wrap:wrap}
[data-testid="stColumn"]:has(.tr-tab){min-width:min(100%,400px);flex-grow:1}
@container (max-width:470px){
.tr-fila{gap:8px;padding-left:12px!important;padding-right:12px!important;grid-template-columns:var(--estrecho)}
.tr-fila.cab{letter-spacing:.06em}
.quita3 .tr-fila>:nth-child(3),.quita5 .tr-fila>:nth-child(5){display:none}}
.tr-fila .dim{color:#8fa0b8}
.tr-fila .txt{font-family:Overpass;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tr-fila .der{text-align:right}
.tr-ret{font-weight:700;text-align:right;white-space:nowrap}
.tr-ret.ok{color:#3ddc97}.tr-ret.med{color:#ffb81c}.tr-ret.mal{color:#ff5a4f}
.tr-ret.mal:after{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:#ff5a4f;
  margin-left:8px;vertical-align:middle;animation:tr-parpadeo 1.1s steps(2) infinite}
@keyframes tr-parpadeo{50%{opacity:0}}
.tr-barra{height:6px;background:#1b2d48;border-radius:3px;overflow:hidden}
.tr-barra i{display:block;height:100%;border-radius:3px}

/* Leyenda */
.tr-ley{display:flex;gap:18px;flex-wrap:wrap;font-size:.8rem;color:#8fa0b8;margin:8px 0 0}
.tr-ley span:before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;
  background:var(--c);margin-right:7px;vertical-align:-1px}

/* Línea de metro (cómo funciona) */
.tr-metro{position:relative;display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin:18px 0 34px}
.tr-metro:before{content:"";position:absolute;left:8%;right:8%;top:17px;height:8px;border-radius:4px;
  background:linear-gradient(90deg,#8fa0b8,#b87333 28%,#c0c7d2 52%,#e2b53b 76%,#ffb81c)}
.tr-parada{position:relative;text-align:center;padding:0 4px}
.tr-parada .bola{width:42px;height:42px;border-radius:50%;background:#0d1b2e;border:6px solid var(--c);
  margin:0 auto 12px;position:relative;z-index:1}
.tr-parada .n{font:800 1.25rem 'Big Shoulders Display';text-transform:uppercase;color:#eef1f5;letter-spacing:.03em}
.tr-parada .d{font-size:.78rem;color:#8fa0b8;line-height:1.35;margin-top:3px}
@container (max-width:700px){.tr-metro{grid-template-columns:repeat(3,1fr);row-gap:22px}.tr-metro:before{display:none}}

/* Tarjetas de texto */
.tr-nota{background:#12223a;border:1px solid #263a59;border-left:3px solid var(--c,#ffb81c);border-radius:6px;
  padding:14px 18px;margin:0 0 12px;color:#c9d3e0;font-size:.94rem;line-height:1.55}
.tr-nota .etq{font:700 .68rem Overpass;letter-spacing:.16em;text-transform:uppercase;color:var(--c,#ffb81c);
  margin-bottom:4px}
.tr-nota b{color:#eef1f5}
.tr-cod{font-family:'Overpass Mono';background:#081324;border:1px solid #263a59;border-radius:4px;padding:1px 6px;
  font-size:.85em;color:#ffb81c}
</style>""")


# ---------- formato ----------

def num(x, dec: int = 1) -> str:
    if x is None or x != x:
        return "—"
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def miles(x) -> str:
    return num(x, 0)


def minutos(m) -> str:
    """+7 min, +1 h 05, en hora."""
    if m is None or m != m:
        return "—"
    m = round(m)
    if m <= 0:
        return "en hora" if m > -2 else f"{m} min"
    return f"+{m} min" if m < 60 else f"+{m // 60} h {m % 60:02d}"


def clase_retraso(m, umbral: float = 3) -> str:
    if m is None or m != m:
        return "dim"
    return "ok" if m < umbral else ("med" if m < 15 else "mal")


def color_retraso(m, umbral: float = 3) -> list[int]:
    """Para el mapa (RGB)."""
    if m is None or m != m:
        return [139, 147, 163]
    return [61, 220, 151] if m < umbral else ([255, 184, 28] if m < 15 else [255, 90, 79])


# ---------- piezas ----------

def cabecera(sup: str, titulo: str, texto: str = "", reloj: str | None = None, reloj_etq: str = "") -> None:
    r = (f'<div class="tr-reloj"><div class="led">{e(reloj)}</div><div class="etq">{e(reloj_etq)}</div></div>'
         if reloj else "")
    st.html(f'<div class="tr-cab"><div><div class="sup">{e(sup)}</div><h1>{e(titulo)}</h1>'
            f'<p>{texto}</p></div>{r}</div>')


def senales(items: list[tuple]) -> None:
    """items: (etiqueta, valor, unidad, subtítulo, color)."""
    celdas = "".join(
        f'<div class="tr-senal" style="--c:{c}"><div class="etq">{e(et)}</div>'
        f'<div class="val">{e(v)}<small>{e(u)}</small></div><div class="sub">{s}</div></div>'
        for et, v, u, s, c in items)
    st.html(f'<div class="tr-senales">{celdas}</div>')


def insignia(codigo: str, color: str) -> str:
    return f'<span class="tr-ins" style="background:{e(color or "#6b7280")}">{e(codigo)}</span>'


def tablero(titulo: str, derecha: str, cols: str, cabeza: list[str], filas: list[list[str]],
            estrecho: str = "", quita: int = 3) -> None:
    """Panel de llegadas. cols: grid-template-columns; celdas ya en HTML.
    estrecho: columnas para móvil, sin la número `quita`."""
    cab = "".join(f"<div>{e(c)}</div>" for c in cabeza)
    cuerpo = "".join(f'<div class="tr-fila">{"".join(f)}</div>' for f in filas)
    st.html(f'<div class="tr-tab{f" quita{quita}" if estrecho else ""}" style="--cols:{cols};--estrecho:{estrecho or cols}"><div class="titulo"><span>{titulo}</span>'
            f'<b>{derecha}</b></div><div class="tr-fila cab">{cab}</div>{cuerpo}</div>')


def leyenda(umbral_txt: str = "en hora") -> None:
    st.html(f'<div class="tr-ley"><span style="--c:{VERDE}">{umbral_txt}</span>'
            f'<span style="--c:{AMBAR}">retraso de hasta 15 min</span>'
            f'<span style="--c:{ROJO}">más de 15 min</span>'
            f'<span style="--c:{APAGADO}">sin dato de retraso</span></div>')


def nota(texto: str, etiqueta: str = "", color: str = AMBAR) -> None:
    et = f'<div class="etq">{e(etiqueta)}</div>' if etiqueta else ""
    st.html(f'<div class="tr-nota" style="--c:{color}">{et}{texto}</div>')


def sin_datos() -> None:
    nota("Todavía no hay datos. Abre <b>Calidad y datos</b> y pulsa <b>Actualizar todo</b>, "
         "o espera a la primera ejecución diaria en GitHub.", "Sin datos")


def grafico(chart: alt.Chart, alto: int = 320):
    """Altair con el tema oscuro del panel."""
    st.altair_chart(
        chart.properties(height=alto, background="transparent")
        .configure(font=FUENTE)
        .configure_view(stroke=None)
        .configure_axis(labelColor=APAGADO, titleColor=APAGADO, gridColor="#1b2d48", domainColor=BORDE,
                        tickColor=BORDE, labelFontSize=11, titleFontSize=11, titleFontWeight=600)
        .configure_legend(labelColor=APAGADO, titleColor=APAGADO, orient="bottom"),
        width="stretch")


ESCALA_RETRASO = alt.Scale(domain=[0, 3, 8, 15, 30], range=["#1e3b4f", "#2f8f6a", AMBAR, "#ff7a3d", ROJO],
                           clamp=True)


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def fecha_larga(d) -> str:
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"
