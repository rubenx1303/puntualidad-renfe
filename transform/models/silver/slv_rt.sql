-- Cada fila del tiempo real unida a la parada programada que le corresponde.
--  * Cercanías: el feed da la hora prevista de llegada a la próxima parada; el retraso se calcula.
--  * AVE, LD y MD: el campo "time" NO es la llegada prevista (a veces cae horas antes de la foto);
--    lo fiable es "delay", el retraso que lleva el tren camino de esa parada.
-- El tiempo real no dice de qué día es el tren: se prueban el día anterior, el mismo y el siguiente
-- y se queda la parada programada que mejor encaja en el tiempo.
{{ config(materialized='table') }}
with rt as (
    select
        red,
        {{ viaje_id('red', 'trip_id') }} as trip_id,
        trim(stop_id) as stop_id,
        to_timestamp(llegada) as llegada_feed,
        retraso_s,
        capturado
    from {{ ref('brz_viajes_rt') }}
    where relacion in ('SCHEDULED', 'ADDED') and stop_id is not null
      and (case red when 'ld' then retraso_s else llegada end) is not null
),

candidatos as (
    select rt.*, cast({{ local('rt.capturado') }} as date) + d.n as fecha
    from rt, unnest([-1, 0, 1]) as d(n)
),

cruce as (
    select
        c.red, c.trip_id, c.stop_id, c.retraso_s, c.capturado,
        h.fecha, h.tren, h.linea_id, h.orden_parada, h.hora_programada,
        case when c.red = 'ld' then h.hora_programada + to_seconds(c.retraso_s)
             else c.llegada_feed end as hora_prevista
    from candidatos c
    left join {{ ref('slv_horario') }} h
        on h.red = c.red and h.fecha = c.fecha and h.trip_id = c.trip_id and h.stop_id = c.stop_id
)

select *,
    -- qué tal encaja: Cercanías, hora prevista frente a programada; LD, llegada prevista frente a la foto
    abs(epoch(case red when 'ld' then capturado else hora_programada end) - epoch(hora_prevista)) / 60 as desfase_min
from cruce
-- un tren no llega horas antes de su hora: un "delay" muy negativo es un error del dato de Renfe
where (red <> 'ld' or retraso_s >= -60 * {{ var('adelanto_max_min') }})
  and (hora_programada is null
   or abs(epoch(case red when 'ld' then capturado else hora_programada end) - epoch(hora_prevista)) / 60
      <= case red when 'ld' then 720 else {{ var('retraso_max_min') }} end)
qualify row_number() over (partition by red, trip_id, stop_id, capturado
                           order by hora_programada is null, desfase_min) = 1
