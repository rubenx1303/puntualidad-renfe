-- Líneas de Cercanías Madrid con su color oficial (routes.txt trae una ruta por sentido y mucho relleno)
with rutas as (
    select
        trim(route_id) as route_id,
        trim(route_short_name) as linea,
        '#' || upper(trim(route_color)) as color,
        -- "Principe Pio        -Aeropuerto-T4      " -> "Principe Pio - Aeropuerto-T4"
        regexp_replace(trim(route_long_name), '\s+-\s*', ' - ', 'g') as recorrido
    from {{ ref('brz_rutas') }}
    where trim(route_id) like '10T%'
)
select
    linea,
    any_value(color) as color,
    arg_min(recorrido, route_id) as recorrido,
    count(*) as rutas,
    -- orden natural: C1, C2, ..., C4, C4a, C4b, ..., C10
    cast(regexp_extract(linea, '[0-9]+') as int) * 10
        + coalesce(nullif(ascii(regexp_extract(linea, '[a-z]$')), 0) - 96, 0) as orden
from rutas
group by linea
