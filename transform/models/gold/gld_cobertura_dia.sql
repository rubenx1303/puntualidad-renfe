-- Calidad de la captura: cuántas fotos hubo cada día y qué parte de los trenes se llegó a ver
with fotos as (
    select strftime({{ local('capturado') }}, '%Y-%m-%d')::date as fecha,
        count(distinct feed_ts) as fotos,
        count(*) filter (trim(trip_id) like '10%' and relacion = 'SCHEDULED' and stop_id is not null) as filas_rt_madrid
    from {{ ref('brz_viajes_rt') }} group by 1
),
sin as (select dia as fecha, sum(fotos) as filas_sin_horario from {{ ref('slv_rt_sin_horario') }} group by 1),
prog as (select fecha, count(distinct trip_id) as trenes_programados from {{ ref('slv_horario') }} group by 1),
obs as (select fecha, count(distinct trip_id) as trenes_observados, count(*) as observaciones
        from {{ ref('slv_observaciones') }} group by 1)
select
    f.fecha, f.fotos, p.trenes_programados,
    coalesce(o.trenes_observados, 0) as trenes_observados,
    round(100.0 * coalesce(o.trenes_observados, 0) / nullif(p.trenes_programados, 0), 1) as pct_trenes_observados,
    coalesce(o.observaciones, 0) as observaciones,
    round(100.0 * (f.filas_rt_madrid - coalesce(s.filas_sin_horario, 0)) / nullif(f.filas_rt_madrid, 0), 1) as pct_cruce_horario
from fotos f
left join prog p using (fecha)
left join obs o using (fecha)
left join sin s using (fecha)
