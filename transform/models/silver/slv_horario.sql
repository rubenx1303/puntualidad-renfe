-- Horario programado de Madrid: una fila por día, tren y parada, con la hora real en Madrid
with h as (
    select *,
        row_number() over (partition by fecha, trim(trip_id), trim(stop_sequence) order by _ingested_at desc) as n
    from {{ ref('brz_horario') }}
),

rutas as (
    select trim(route_id) as route_id, trim(route_short_name) as linea from {{ ref('brz_rutas') }}
)

select
    h.fecha,
    trim(h.trip_id) as trip_id,
    regexp_extract(trim(h.trip_id), '^[0-9]+[A-Z]([0-9]+)', 1) as tren,
    r.linea,
    trim(h.stop_id) as stop_id,
    cast(trim(h.stop_sequence) as int) as orden_parada,
    {{ hora_gtfs('h.fecha', 'h.arrival_time') }} as hora_programada
from h
left join rutas r on r.route_id = trim(h.route_id)
where h.n = 1
