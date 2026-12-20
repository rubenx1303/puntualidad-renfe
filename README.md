# Puntualidad de los trenes de Renfe

¿Qué línea de Cercanías llega peor, y a qué hora? ¿Qué AVE acumula más retraso? Renfe publica en tiempo real
dónde está cada tren y cuándo llegará a su próxima estación, pero no guarda el histórico ni la puntualidad.
Este pipeline hace una foto del tiempo real cada 10 minutos, la cruza con el horario oficial y calcula la
puntualidad por línea, franja horaria, estación y corredor.

Cubre **toda la red de Renfe**: Cercanías y Rodalies de los 15 núcleos (Madrid, Barcelona, Valencia, Sevilla,
Bilbao, Asturias, Málaga…) y **AVE, Avlo, Euromed, Avant, Intercity y Regionales**.

Arquitectura **medallion** (bronce → plata → oro) con Python, DuckDB y dbt, automatizada con GitHub Actions.
Coste: **0 €**.

## Arquitectura

```
Renfe, datos abiertos              Bronce (Parquet)            Plata (dbt)                    Oro (dbt)
─────────────────────              ────────────────            ───────────                    ─────────
trip_updates      (Cercanías) ─┐   viajes_rt/dia=…   ─┐        slv_horario                    gld_puntualidad_linea_dia
trip_updates_LD   (AVE/LD/MD) ─┤   posiciones/dia=…   │        slv_rt (cruce con horario)     gld_puntualidad_franja
vehicle_positions (x2)        ─┼─► avisos/dia=…       ├─ dbt ─► slv_observaciones (retraso) ─► gld_puntualidad_estacion
alerts                        ─┘   (cada 10 min)      │        slv_cancelaciones, slv_avisos  gld_puntualidad_corredor
GTFS Cercanías + GTFS AVE/LD ── diario ─ horario_*/  ─┘        slv_lineas, slv_estaciones     gld_trenes_dia
                                   gtfs/rutas, paradas                                        gld_ultima_foto
                                                                                              gld_cobertura_dia ─► panel / Power BI
```

| Pieza | Aquí | En Microsoft Fabric |
|---|---|---|
| Captura cada 10 min | GitHub Actions + Python sin dependencias | Data Pipeline programado (Copy data) |
| Bronce | Parquet en `data/bronze`, un fichero por día | Files del lakehouse |
| Plata y oro | dbt sobre DuckDB (24 modelos) | Tablas Delta (notebooks o dbt) |
| Tests | 34 tests de dbt (errores y avisos) | Expectativas de calidad / alertas |
| Uso | Panel Streamlit y Power BI Desktop | Modelo semántico + informe Power BI |

## Cómo se calcula el retraso

- **Cercanías:** el feed no trae el retraso. Para cada tren da su próxima parada y la hora prevista de llegada.
  De todas las fotos de un tren camino de una parada se toma la **última predicción** y se resta la **hora
  programada** de esa parada en el horario oficial. Puntual: menos de **3 minutos**.
- **AVE, Larga y Media Distancia:** el feed trae `delay`, el retraso que lleva el tren camino de su próxima
  parada. Se queda el último antes de llegar. Puntual: menos de **5 minutos**.

## Datos sucios que el pipeline resuelve

- **Identificadores con relleno.** En `trips.txt`, 4 de cada 10 trenes traen el `trip_id` con espacios al final
  y no cruzaban con sus paradas. Se perdían en silencio: se detectó al ver que faltaba un 40 % de llegadas.
- **Un campo que no es lo que parece.** En el tiempo real de AVE y Larga Distancia, `arrival.time` no es la
  llegada prevista: a veces cae horas antes de la propia foto. Lo destaparon los tests de plata; lo fiable es
  `delay`.
- **Trenes sin fecha.** El tiempo real de Cercanías no dice de qué día es cada tren y el mismo identificador
  circula a diario. Se prueban el día anterior, el mismo y el siguiente, y se queda el horario que mejor encaja.
- **Horas que pasan de 24** (`25:09:00` es la 1:09 del día siguiente) y calendarios con un código de servicio
  por día o por rango, con excepciones (`calendar_dates.txt`).
- **Estaciones fuera de España.** El test de coordenadas falló con Marsella, Aviñón y Valence: son reales
  (AVE a Francia), así que se amplió el rango en vez de borrarlas.
- Trenes del tiempo real que no cruzan con el horario: se separan en `slv_rt_sin_horario` y un test avisa si
  bajan del 85 %.

## Almacenamiento gratis y sin hinchar el repositorio

- Cada foto (10-15 KB comprimida) se guarda 3 días como *artifact* de GitHub, no en git.
- Cada noche, el workflow `diario` junta las fotos del día en un único Parquet por tabla, descarga los dos
  horarios oficiales, ejecuta dbt y hace **un commit**. Solo se guardan días cerrados: cada fichero se escribe
  una vez.
- Del horario solo se guardan las columnas que se usan, ordenadas y con zstd al máximo: unos 300 KB al día
  para toda España. El repositorio crece en torno a 120 MB al año.
- Plata y oro no se versionan: se reconstruyen desde bronce en cada ejecución (unos 35 s).

## Uso en local (Windows)

Requisitos: [uv](https://docs.astral.sh/uv/). `run.ps1` deja el entorno, la base DuckDB y los temporales de
dbt en `C:\dev\puntualidad-renfe`, fuera de OneDrive.

```powershell
.\run.ps1 foto        # una foto del tiempo real
.\run.ps1 diario      # horarios + fotos a bronce + dbt build (plata, oro y tests)
.\run.ps1 panel       # panel en http://localhost:8502
```

O doble clic en **Abrir panel.cmd**.

## Panel

Página clara de andén; los paneles de llegadas, el reloj y el mapa van oscuros, como las pantallas de una estación:

- **Directo:** mapa de España con cada tren de la última foto coloreado por su retraso, las llegadas con más
  retraso del día y la puntualidad de cada núcleo y servicio.
- **Cercanías:** por núcleo, cada línea con su color oficial, mapa de calor línea × hora, estaciones donde más
  retraso se acumula y avisos de Renfe.
- **Larga y Media Distancia:** alta velocidad, larga y media distancia por separado, puntualidad por servicio y por corredor (Madrid - Barcelona, Madrid - Sevilla…) y
  los peores viajes.
- **Estaciones:** mapa y tabla con el retraso medio de llegada.
- **Cómo funciona:** el pipeline dibujado como una línea de metro, un dato real de principio a fin y los datos
  sucios resueltos.
- **Calidad y datos:** resultado de los tests, cobertura de la captura y botones para actualizar a mano.

## Power BI Desktop

`data/gold/*.parquet` (o `.csv`) se cargan con *Obtener datos → Parquet*. Sin publicar en Power BI Service:
no hace falta licencia de pago.

## Limitaciones

- GitHub puede retrasar o saltarse ejecuciones programadas en horas de mucha carga. Esos días tendrán menos
  fotos: el test `aviso_pocas_fotos` lo marca y la página de calidad lo muestra.
- El retraso es el que Renfe prevé o publica en la última foto antes de llegar, no la hora real de paso, que
  el feed no publica.
- Un tren que no aparece en el tiempo real sin estar marcado como cancelado no se distingue de uno que
  simplemente no se vio.
- Para que los minutos de GitHub Actions sean gratis (~130 ejecuciones al día), el repositorio debe ser público.

## Fuentes y licencia de los datos

Renfe Viajeros, portal de datos abiertos ([data.renfe.com](https://data.renfe.com)): horarios de Cercanías y de
Alta Velocidad, Larga y Media Distancia (GTFS), horarios de viaje, posición de los trenes e incidencias en tiempo
real (GTFS-Realtime).
