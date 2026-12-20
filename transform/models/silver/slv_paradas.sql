-- Estaciones de Cercanías Madrid (las que aparecen en el horario de Madrid)
select
    trim(stop_id) as stop_id,
    trim(stop_name) as estacion,
    cast(trim(stop_lat) as double) as lat,
    cast(trim(stop_lon) as double) as lon
from {{ ref('brz_paradas') }}
where trim(stop_id) in (select distinct stop_id from {{ ref('slv_horario') }})
