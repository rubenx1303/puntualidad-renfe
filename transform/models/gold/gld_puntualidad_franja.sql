-- ¿A qué hora llega peor cada línea? (todos los días juntos, por tipo de día y hora)
select
    o.linea, l.color, l.orden, o.tipo_dia, o.hora,
    count(*) as observaciones,
    count(distinct o.fecha) as dias,
    round(avg(o.retraso_min), 2) as retraso_medio_min,
    round(100.0 * avg(o.puntual::int), 1) as pct_puntual
from {{ ref('slv_observaciones') }} o
join {{ ref('slv_lineas') }} l using (linea)
group by all
