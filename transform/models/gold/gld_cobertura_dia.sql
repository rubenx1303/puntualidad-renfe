-- Calidad de la captura: fotos de cada día y qué parte de los trenes y del tiempo real cruza con el horario
with fotos as (
    select red, cast({{ local('capturado') }} as date) as fecha,
        count(distinct capturado) as fotos,
        count(*) filter (relacion in ('SCHEDULED', 'ADDED') and stop_id is not null) as filas_rt
    from {{ ref('brz_viajes_rt') }} group by all
),
sin as (select red, dia as fecha, sum(fotos) as filas_sin_horario from {{ ref('slv_rt_sin_horario') }} group by all),
prog as (select red, fecha, count(distinct trip_id) as trenes_programados from {{ ref('slv_horario') }} group by all),
obs as (select red, fecha, count(distinct trip_id) as trenes_observados, count(*) as llegadas_observadas
        from {{ ref('slv_observaciones') }} group by all),
canc as (select red, fecha, count(*) as trenes_cancelados from {{ ref('slv_cancelaciones') }} group by all)
select
    f.fecha, f.red, f.fotos, p.trenes_programados,
    coalesce(o.trenes_observados, 0) as trenes_observados,
    round(100.0 * coalesce(o.trenes_observados, 0) / nullif(p.trenes_programados, 0), 1) as pct_trenes_observados,
    coalesce(o.llegadas_observadas, 0) as llegadas_observadas,
    coalesce(c.trenes_cancelados, 0) as trenes_cancelados,
    round(100.0 * (f.filas_rt - coalesce(s.filas_sin_horario, 0)) / nullif(f.filas_rt, 0), 1) as pct_cruce_horario
from fotos f
left join prog p using (red, fecha)
left join obs o using (red, fecha)
left join sin s using (red, fecha)
left join canc c using (red, fecha)
