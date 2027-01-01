-- Retraso medio con el que llegan los trenes a cada estación
select
    o.red,
    case when o.red = 'ld' then 'Larga y Media Distancia' else any_value(l.grupo) end as grupo,
    o.stop_id, e.nombre, e.ciudad, e.lat, e.lon,
    count(*) as llegadas_observadas,
    count(distinct {{ tren_id('o.red', 'o.trip_id') }}) as trenes,
    round(avg(o.retraso_min), 2) as retraso_medio_min,
    round(100.0 * avg(o.puntual::int), 1) as pct_puntual,
    string_agg(distinct l.linea, ' ' order by l.linea) as lineas
from {{ ref('slv_observaciones') }} o
join {{ ref('slv_estaciones') }} e using (stop_id)
join {{ ref('slv_lineas') }} l using (red, linea_id)
group by o.red, o.stop_id, e.nombre, e.ciudad, e.lat, e.lon
