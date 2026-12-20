-- El corazón del proyecto: cada foto dice, para cada tren, cuál es su próxima parada y a qué hora
-- llegará. Renfe no da el retraso: se calcula restando la hora programada de esa parada.
-- De todas las fotos de un tren en una parada se queda la última (la más cercana a la llegada).
with rt as (
    select
        trim(trip_id) as trip_id,
        trim(stop_id) as stop_id,
        to_timestamp(llegada) as hora_prevista,
        capturado
    from {{ ref('brz_viajes_rt') }}
    where trim(trip_id) like '10%'          -- núcleo de Madrid
      and relacion = 'SCHEDULED'
      and stop_id is not null and llegada is not null
),

ultima as (
    select * from rt
    qualify row_number() over (partition by trip_id, stop_id order by capturado desc) = 1
),

cruce as (
    select
        h.fecha, h.linea, u.trip_id, h.tren, u.stop_id, h.orden_parada,
        h.hora_programada, u.hora_prevista, u.capturado,
        round((epoch(u.hora_prevista) - epoch(h.hora_programada)) / 60, 1) as retraso_min,
        round((epoch(u.hora_prevista) - epoch(u.capturado)) / 60, 1) as antelacion_min
    from ultima u
    join {{ ref('slv_horario') }} h on h.trip_id = u.trip_id and h.stop_id = u.stop_id
    -- si un tren pasa dos veces por la misma estación, la parada programada más cercana
    qualify row_number() over (partition by u.trip_id, u.stop_id
                               order by abs(epoch(u.hora_prevista) - epoch(h.hora_programada))) = 1
)

select *,
    retraso_min < {{ var('umbral_puntual_min') }} as puntual,
    hour({{ local('hora_programada') }}) as hora,
    case isodow(fecha) when 6 then 'Sábado' when 7 then 'Domingo' else 'Laborable' end as tipo_dia
from cruce
where abs(retraso_min) <= {{ var('retraso_max_min') }}   -- predicciones absurdas fuera
