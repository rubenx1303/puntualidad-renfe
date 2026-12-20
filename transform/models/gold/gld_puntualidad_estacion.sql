-- Estaciones: retraso con el que llegan los trenes
select
    p.stop_id, p.estacion, p.lat, p.lon,
    string_agg(distinct o.linea, ' · ' order by o.linea) as lineas,
    count(*) as observaciones,
    round(avg(o.retraso_min), 2) as retraso_medio_min,
    round(100.0 * avg(o.puntual::int), 1) as pct_puntual,
    (select count(*) from {{ ref('slv_avisos') }} a where list_contains(a.paradas, p.stop_id)) as avisos
from {{ ref('slv_observaciones') }} o
join {{ ref('slv_paradas') }} p using (stop_id)
group by all
