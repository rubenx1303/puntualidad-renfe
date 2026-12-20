# Puntualidad de Cercanías Madrid

¿Qué línea de Cercanías llega peor, y a qué hora? Renfe publica en tiempo real dónde está cada tren y
cuándo llegará a su próxima estación, pero no guarda el histórico ni dice cuánto se retrasa. Este pipeline
hace una foto del tiempo real cada 10 minutos, la cruza con el horario oficial y calcula la puntualidad
por línea, franja horaria y estación.

Arquitectura **medallion** (bronce → plata → oro) con Python, DuckDB y dbt, automatizada con
GitHub Actions. Coste: **0 €**.

## Arquitectura

```
Renfe (datos abiertos)          Bronce (Parquet)             Plata (dbt)                 Oro (dbt)
──────────────────────          ────────────────             ───────────                 ─────────
trip_updates.json   ─┐  cada    viajes_rt/dia=…   ─┐         slv_horario                 gld_puntualidad_linea_dia
vehicle_positions   ─┼─ 10 min  posiciones/dia=…   │  ──►    slv_observaciones (retraso) gld_puntualidad_franja
alerts.json         ─┘  (fotos) avisos/dia=…       ├─ dbt ─► slv_cancelaciones      ──►  gld_puntualidad_estacion
                                                   │         slv_avisos                  gld_cobertura_dia
GTFS horario (15 MB) ─ diario ─ horario/fecha=…   ─┘         slv_lineas, slv_paradas
                                gtfs/rutas, paradas                                       ──► panel / Power BI
```

| Pieza | Aquí | En Microsoft Fabric |
|---|---|---|
| Captura cada 10 min | GitHub Actions + Python (sin dependencias) | Data Pipeline programado (Copy data) |
| Bronce | Parquet en `data/bronze`, un fichero por día | Files del lakehouse |
| Plata y oro | dbt sobre DuckDB | Tablas Delta (notebooks o dbt) |
| Tests | 32 tests de dbt (errores y avisos) | Data quality / expectations |
| Uso | Panel Streamlit y Power BI Desktop | Modelo semántico + informe Power BI |

## Cómo se calcula el retraso

El feed GTFS-Realtime de Renfe **no trae el retraso**: para cada tren solo da su próxima parada y la hora
prevista de llegada (segundos UTC). El retraso se calcula así:

1. De todas las fotos de un tren en una parada, se toma la **última predicción** antes de llegar.
2. Se cruza por `trip_id` + `stop_id` con el **horario programado** de ese día (GTFS `stop_times`).
3. `retraso = hora prevista − hora programada`. Un tren es **puntual** si llega con menos de 3 minutos.

Datos sucios que el pipeline resuelve:

- Textos y cabeceras del GTFS rellenos de espacios. En `trips.txt`, 4 de cada 10 trenes de Madrid traen el
  `trip_id` con espacios y no cruzaban con sus paradas hasta recortarlos.
- Horas que pasan de las 24:00 (`25:09:00` es la 1:09 del día siguiente) y zona horaria de Madrid.
- Un calendario con un código de servicio distinto para cada día y un fichero que solo cubre unas semanas:
  el horario se guarda cada día en bronce.
- Trenes del tiempo real que no cruzan con el horario: se separan (`slv_rt_sin_horario`) y un test avisa si
  bajan del 85 %.

## Almacenamiento gratis y sin hinchar el repositorio

- Cada foto (unos 15 KB) se guarda 3 días como *artifact* de GitHub, no en git.
- Cada noche, el workflow `diario` junta las fotos del día en un único Parquet, descarga el horario oficial,
  ejecuta dbt y hace **un commit**. Solo se guardan días cerrados, así cada fichero se escribe una vez.
- Plata y oro no se versionan: se reconstruyen desde bronce en cada ejecución.

## Uso en local (Windows)

Requisitos: [uv](https://docs.astral.sh/uv/). `run.ps1` deja el entorno, la base DuckDB y los temporales de
dbt en `C:\dev\cercanias-madrid`, fuera de OneDrive.

```powershell
.\run.ps1 foto        # una foto del tiempo real
.\run.ps1 diario      # horario + fotos a bronce + dbt build (plata, oro y tests)
.\run.ps1 panel       # panel en http://localhost:8502
```

O doble clic en **Abrir panel.cmd**.

## Panel

- **Resumen:** puntualidad global, panel de líneas con sus colores oficiales y mapa de calor línea × hora.
- **Por línea:** retraso por hora, reparto de los retrasos, estaciones donde más se acumula y evolución diaria.
- **Por estación:** mapa y tabla con el retraso medio de llegada.
- **Cómo funciona:** el recorrido de un dato real por las capas.
- **Calidad del dato:** resultado de los tests y cobertura de la captura de cada día.

## Power BI Desktop

`data/gold/*.parquet` (o `.csv`) se cargan con *Obtener datos → Parquet*. Sin publicar en Power BI Service,
así no hace falta licencia de pago.

## Limitaciones

- GitHub puede retrasar o saltarse ejecuciones programadas en horas de mucha carga: unos días tendrán menos
  fotos (el test `aviso_pocas_fotos` lo marca y la página de calidad lo muestra).
- El retraso es el previsto por Renfe en la última foto antes de llegar (de media, unos 3 minutos antes),
  no la hora real de paso, que el feed no publica.
- Los trenes que no circulan en tiempo real sin estar marcados como cancelados no se pueden distinguir de
  los que simplemente no se vieron.

## Fuentes y licencia de los datos

Renfe Viajeros, portal de datos abiertos ([data.renfe.com](https://data.renfe.com)): horarios de Cercanías
(GTFS), horarios de viaje e incidencias en tiempo real (GTFS-Realtime).
