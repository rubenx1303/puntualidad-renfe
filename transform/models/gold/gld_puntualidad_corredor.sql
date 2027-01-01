-- AVE, Larga y Media Distancia por corredor (Madrid - Barcelona, Madrid - Sevilla...)
with o as (
    select l.corredor, l.linea as servicio, l.color, l.orden, o.*
    from {{ ref('slv_observaciones') }} o
    join {{ ref('slv_lineas') }} l using (red, linea_id)
    where o.red = 'ld'
)
select
    corredor, servicio, any_value(color) as color, min(orden) as orden,
    count(distinct fecha || {{ tren_id('o.red', 'trip_id') }}) as trenes_observados,
    count(*) as llegadas_observadas,
    round(avg(retraso_min), 2) as retraso_medio_min,
    round(max(retraso_min), 1) as retraso_max_min,
    round(100.0 * avg(puntual::int), 1) as pct_puntual
from o
where corredor is not null
group by corredor, servicio
