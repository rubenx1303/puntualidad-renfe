-- Un tren, un día: su último retraso conocido, el peor y si se canceló. Para los rankings.
-- Un tren con varios ramales es una sola fila, del primer origen al último destino.
with obs as (
    select red, fecha, {{ tren_id('red', 'trip_id') }} as trip_id, any_value(tren) as tren, any_value(linea_id) as linea_id,
        count(*) as paradas_observadas,
        arg_max(retraso_min, hora_programada) as retraso_final_min,
        arg_max(stop_id, hora_programada) as ultima_parada,
        max(retraso_min) as retraso_max_min,
        min(hora_programada) as primera_hora_observada
    from {{ ref('slv_observaciones') }}
    group by all
),
cancelados as (
    select red, fecha, {{ tren_id('red', 'trip_id') }} as trip_id, any_value(tren) as tren, any_value(linea_id) as linea_id
    from {{ ref('slv_cancelaciones') }}
    group by all
),
viajes as (
    select red, fecha, {{ tren_id('red', 'trip_id') }} as trip_id,
        min(hora_programada) as salida, max(hora_programada) as llegada,
        arg_min(stop_id, hora_programada) as origen_id, arg_max(stop_id, hora_programada) as destino_id
    from {{ ref('slv_horario') }}
    where (red, fecha, {{ tren_id('red', 'trip_id') }}) in (select (red, fecha, trip_id) from obs)
       or (red, fecha, {{ tren_id('red', 'trip_id') }}) in (select (red, fecha, trip_id) from cancelados)
    group by all
),
todo as (
    select * from (
        select red, fecha, trip_id, tren, linea_id, false as cancelado from obs
        union all
        select red, fecha, trip_id, tren, linea_id, true from cancelados
    )
    -- un tren visto circulando cuenta como circulado aunque luego aparezca cancelado
    qualify row_number() over (partition by red, fecha, trip_id order by cancelado) = 1
)
select
    t.red, t.fecha, t.trip_id, t.tren, l.grupo, l.linea, l.color,
    eo.ciudad as origen, ed.ciudad as destino,
    v.salida, v.llegada,
    t.cancelado,
    o.paradas_observadas, o.retraso_final_min, o.retraso_max_min,
    eu.nombre as ultima_parada_observada
from todo t
left join obs o using (red, fecha, trip_id)
left join viajes v using (red, fecha, trip_id)
left join {{ ref('slv_lineas') }} l on l.red = t.red and l.linea_id = t.linea_id
left join {{ ref('slv_estaciones') }} eo on eo.stop_id = v.origen_id
left join {{ ref('slv_estaciones') }} ed on ed.stop_id = v.destino_id
left join {{ ref('slv_estaciones') }} eu on eu.stop_id = o.ultima_parada
