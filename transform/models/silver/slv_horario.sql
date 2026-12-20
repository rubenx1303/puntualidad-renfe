-- Horario programado de las dos redes: una fila por día, tren y parada, con la hora real en Madrid
with h as (
    select 'cercanias' as red, h.*, left(h.route_id, 2) || '-' || trim(r.route_short_name) as linea_id
    from {{ ref('brz_horario_cercanias') }} h
    left join {{ ref('brz_rutas_cercanias') }} r on trim(r.route_id) = h.route_id
    union all by name
    select 'ld' as red, h.*, h.route_id as linea_id
    from {{ ref('brz_horario_ld') }} h
)

select
    red,
    fecha,
    trip_id,
    -- número comercial del tren: "1053D27307C4a" -> 27307 (Cercanías), "0019412026-12-20" -> 1941 (LD)
    case red when 'ld' then cast(left(trip_id, 5) as int)
             else cast(regexp_extract(trip_id, '^[0-9]+[A-Z]([0-9]+)', 1) as int) end as tren,
    linea_id,
    stop_id,
    cast(stop_sequence as int) as orden_parada,
    {{ hora_gtfs('fecha', 'coalesce(arrival_time, departure_time)') }} as hora_programada
from h
qualify row_number() over (partition by red, fecha, trip_id, stop_sequence order by _ingested_at desc) = 1
