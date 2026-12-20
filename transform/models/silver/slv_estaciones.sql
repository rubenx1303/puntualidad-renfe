-- Estaciones de las dos redes (muchas comparten código, como Madrid-Chamartín)
with p as (
    select 'ld' as red, trim(stop_id) as stop_id, trim(stop_name) as nombre,
           try_cast(trim(stop_lat) as double) as lat, try_cast(trim(stop_lon) as double) as lon
    from {{ ref('brz_paradas_ld') }}
    union all
    select 'cercanias', trim(stop_id), trim(stop_name),
           try_cast(trim(stop_lat) as double), try_cast(trim(stop_lon) as double)
    from {{ ref('brz_paradas_cercanias') }}
)
select
    stop_id,
    arg_max(nombre, red) as nombre,          -- 'ld' > 'cercanias': el nombre de larga distancia es más completo
    {{ ciudad('arg_max(nombre, red)') }} as ciudad,
    arg_max(lat, red) as lat,
    arg_max(lon, red) as lon,
    list(distinct red order by red) as redes
from p
where stop_id is not null and lat between 27 and 45   -- fuera, coordenadas vacías o a cero
group by stop_id
