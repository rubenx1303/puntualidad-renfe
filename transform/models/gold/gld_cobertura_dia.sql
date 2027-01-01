-- Calidad de la captura: fotos de cada día y qué parte de los trenes y del tiempo real cruza con el horario.
-- En AVE, LD y MD un tren cuenta como visto si sale en el tiempo real, aunque Renfe no diga su retraso
-- (desde el 29-12-2026 no lo dice): llegadas_observadas sí cuenta solo las que tienen retraso.
with ld as (
    select cast({{ local('b.capturado') }} as date) as dia, h.fecha, {{ tren_id('b.red', 'h.trip_id') }} as tren, b.retraso_s
    from {{ ref('brz_viajes_rt') }} b
    left join {{ ref('slv_horario') }} h
        on h.red = b.red and h.trip_id = {{ viaje_id('b.red', 'b.trip_id') }} and h.stop_id = trim(b.stop_id)
        and h.fecha between cast({{ local('b.capturado') }} as date) - 1 and cast({{ local('b.capturado') }} as date) + 1
        and h.fecha = coalesce(try_strptime(b.fecha_salida, '%Y%m%d')::date, h.fecha)
    where b.red = 'ld' and b.relacion in ('SCHEDULED', 'ADDED') and b.stop_id is not null
    qualify row_number() over (partition by b.capturado, b.entidad_id, b.trip_id, b.stop_id
                               order by abs(epoch(h.hora_programada) - epoch(b.capturado)) nulls last) = 1
),
ld_vistos as (select 'ld' as red, fecha, count(distinct tren) as trenes_vistos from ld where fecha is not null group by all),
ld_cruce as (select 'ld' as red, dia as fecha, round(100.0 * avg((fecha is not null)::int), 1) as pct_cruce,
                    count(retraso_s) < 0.5 * count(*) as sin_retraso from ld group by all),
fotos as (
    select red, cast({{ local('capturado') }} as date) as fecha,
        count(distinct capturado) as fotos,
        count(*) filter (relacion in ('SCHEDULED', 'ADDED') and stop_id is not null
            and llegada is not null) as filas_rt
    from {{ ref('brz_viajes_rt') }} group by all
),
sin as (select red, dia as fecha, sum(fotos) as filas_sin_horario from {{ ref('slv_rt_sin_horario') }} group by all),
prog as (select red, fecha, count(distinct {{ tren_id('red', 'trip_id') }}) as trenes_programados from {{ ref('slv_horario') }} group by all),
obs as (select red, fecha, count(distinct {{ tren_id('red', 'trip_id') }}) as trenes_observados, count(*) as llegadas_observadas
        from {{ ref('slv_observaciones') }} group by all),
canc as (select red, fecha, count(distinct {{ tren_id('red', 'trip_id') }}) as trenes_cancelados from {{ ref('slv_cancelaciones') }} group by all)
select
    f.fecha, f.red, f.fotos, p.trenes_programados,
    coalesce(v.trenes_vistos, o.trenes_observados, 0) as trenes_observados,
    round(100.0 * coalesce(v.trenes_vistos, o.trenes_observados, 0) / nullif(p.trenes_programados, 0), 1) as pct_trenes_observados,
    coalesce(o.llegadas_observadas, 0) as llegadas_observadas,
    coalesce(c.trenes_cancelados, 0) as trenes_cancelados,
    case f.red when 'ld' then x.pct_cruce
         else round(100.0 * (f.filas_rt - coalesce(s.filas_sin_horario, 0)) / nullif(f.filas_rt, 0), 1) end as pct_cruce_horario,
    coalesce(x.sin_retraso, false) as sin_retraso   -- Renfe no publicó el retraso ese día
from fotos f
left join prog p using (red, fecha)
left join obs o using (red, fecha)
left join sin s using (red, fecha)
left join canc c using (red, fecha)
left join ld_vistos v using (red, fecha)
left join ld_cruce x using (red, fecha)
