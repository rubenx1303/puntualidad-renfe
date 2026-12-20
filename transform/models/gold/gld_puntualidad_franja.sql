-- Retraso por hora del día: ¿a qué hora llega peor cada línea o servicio?
select
    o.red, l.grupo, l.linea, any_value(l.color) as color, o.tipo_dia, o.hora,
    count(*) as llegadas_observadas,
    round(avg(o.retraso_min), 2) as retraso_medio_min,
    round(100.0 * avg(o.puntual::int), 1) as pct_puntual
from {{ ref('slv_observaciones') }} o
join {{ ref('slv_lineas') }} l using (red, linea_id)
group by all
