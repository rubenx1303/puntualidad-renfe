-- Puntualidad de cada línea cada día
with obs as (
    select fecha, linea,
        count(*) as observaciones,
        count(distinct trip_id) as trenes_observados,
        round(avg(retraso_min), 2) as retraso_medio_min,
        round(median(retraso_min), 1) as retraso_mediana_min,
        round(quantile_cont(retraso_min, 0.9), 1) as retraso_p90_min,
        round(100.0 * avg(puntual::int), 1) as pct_puntual,
        count(*) filter (retraso_min >= 10) as llegadas_10min_tarde
    from {{ ref('slv_observaciones') }}
    group by all
),

prog as (
    select fecha, linea, count(distinct trip_id) as trenes_programados
    from {{ ref('slv_horario') }} group by all
),

canc as (
    select fecha, linea, count(*) as trenes_cancelados from {{ ref('slv_cancelaciones') }} group by all
)

select
    p.fecha, p.linea, l.color, l.orden,
    case isodow(p.fecha) when 6 then 'Sábado' when 7 then 'Domingo' else 'Laborable' end as tipo_dia,
    p.trenes_programados,
    coalesce(o.trenes_observados, 0) as trenes_observados,
    coalesce(c.trenes_cancelados, 0) as trenes_cancelados,
    o.observaciones, o.retraso_medio_min, o.retraso_mediana_min, o.retraso_p90_min,
    o.pct_puntual, o.llegadas_10min_tarde
from prog p
join {{ ref('slv_lineas') }} l using (linea)
left join obs o using (fecha, linea)
left join canc c using (fecha, linea)
-- solo días con tiempo real capturado (el horario también trae días futuros)
where p.fecha in (select distinct fecha from {{ ref('slv_observaciones') }})
