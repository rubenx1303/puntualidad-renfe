-- Una fila por línea de Cercanías (C1 de Madrid, R2 de Rodalies...) y por ruta de AVE, Larga y Media Distancia
with cer as (
    select
        trim(route_id) as route_id,
        left(trim(route_id), 2) as nucleo_cod,
        trim(route_short_name) as linea,
        nullif(upper(trim(route_color)), '') as color,
        -- "Principe Pio        -Aeropuerto-T4      " -> "Principe Pio - Aeropuerto-T4"
        regexp_replace(trim(route_long_name), '\s+-\s*', ' - ', 'g') as recorrido
    from {{ ref('brz_rutas_cercanias') }}
    union all
    -- rutas que siguen en horarios de días anteriores pero Renfe ya quitó de su GTFS: "51T0010R2S" -> R2S
    select distinct h.route_id, left(h.route_id, 2), regexp_extract(h.route_id, '^[0-9]{2}T[0-9]{4}(.+)$', 1),
           null, null
    from {{ ref('brz_horario_cercanias') }} h
    where h.route_id not in (select trim(route_id) from {{ ref('brz_rutas_cercanias') }})
),

lineas_cer as (
    select
        'cercanias' as red,
        c.nucleo_cod || '-' || c.linea as linea_id,
        coalesce(n.nucleo, 'Núcleo ' || c.nucleo_cod) as grupo,
        c.linea,
        '#' || coalesce(any_value(c.color), '6B7280') as color,
        arg_min(c.recorrido, c.route_id) as recorrido,
        cast(null as varchar) as corredor,
        -- orden natural dentro del núcleo: C1, C2, ..., C4, C4a, C4b, ..., C10
        coalesce(try_cast(regexp_extract(c.linea, '[0-9]+') as int), 99) * 10
            + coalesce(nullif(ascii(regexp_extract(c.linea, '[a-z]$')), 0) - 96, 0) as orden
    from cer c
    left join {{ ref('nucleos') }} n on n.codigo = c.nucleo_cod
    group by c.nucleo_cod, c.linea, n.nucleo
),

ld as (
    select
        trim(r.route_id) as route_id,
        upper(trim(r.route_short_name)) as codigo,
        -- route_id = estación de origen (5 cifras) + estación de destino (5 cifras) + sufijo
        o.ciudad as origen,
        d.ciudad as destino
    from {{ ref('brz_rutas_ld') }} r
    left join {{ ref('slv_estaciones') }} o on o.stop_id = substr(trim(r.route_id), 1, 5)
    left join {{ ref('slv_estaciones') }} d on d.stop_id = substr(trim(r.route_id), 6, 5)
    union all
    -- rutas que salen en el horario pero no en la lista de rutas de Renfe
    select distinct h.route_id, null, o.ciudad, d.ciudad
    from {{ ref('brz_horario_ld') }} h
    left join {{ ref('slv_estaciones') }} o on o.stop_id = substr(h.route_id, 1, 5)
    left join {{ ref('slv_estaciones') }} d on d.stop_id = substr(h.route_id, 6, 5)
    where h.route_id not in (select trim(route_id) from {{ ref('brz_rutas_ld') }})
)

select * from lineas_cer
union all
select
    'ld',
    ld.route_id,
    coalesce(s.categoria, 'Otros'),   -- un servicio que aún no está en la lista no para el proceso: avisa un test
    coalesce(s.servicio, ld.codigo, 'Sin clasificar'),
    coalesce(s.color, '#6B7280'),
    ld.origen || ' - ' || ld.destino,
    -- mismo corredor en los dos sentidos, con Madrid delante cuando aparece
    case when ld.destino = 'Madrid' or (ld.origen <> 'Madrid' and ld.destino < ld.origen)
         then ld.destino || ' - ' || ld.origen else ld.origen || ' - ' || ld.destino end,
    coalesce(s.orden, 99)
from ld
left join {{ ref('servicios') }} s on s.codigo = ld.codigo
