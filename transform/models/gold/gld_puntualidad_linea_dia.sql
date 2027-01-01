-- Puntualidad de cada línea (Cercanías) o servicio (AVE, Avlo, Intercity...) cada día
with lin as (select * from {{ ref('slv_lineas') }}),

prog as (
    select h.fecha, l.red, l.grupo, l.linea, count(distinct {{ tren_id('h.red', 'h.trip_id') }}) as trenes_programados
    from {{ ref('slv_horario') }} h join lin l using (red, linea_id)
    group by all
),

obs as (
    select o.fecha, l.red, l.grupo, l.linea,
        count(*) as llegadas_observadas,
        count(distinct {{ tren_id('o.red', 'o.trip_id') }}) as trenes_observados,
        round(avg(o.retraso_min), 2) as retraso_medio_min,
        round(median(o.retraso_min), 1) as retraso_mediana_min,
        round(quantile_cont(o.retraso_min, 0.9), 1) as retraso_p90_min,
        round(100.0 * avg(o.puntual::int), 1) as pct_puntual,
        count(*) filter (o.retraso_min >= 10) as llegadas_10min_tarde
    from {{ ref('slv_observaciones') }} o join lin l using (red, linea_id)
    group by all
),

canc as (
    select c.fecha, l.red, l.grupo, l.linea, count(distinct {{ tren_id('c.red', 'c.trip_id') }}) as trenes_cancelados
    from {{ ref('slv_cancelaciones') }} c join lin l using (red, linea_id)
    group by all
),

info as (
    select red, grupo, linea, any_value(color) as color, min(orden) as orden,
           -- Cercanías: recorrido de la línea; LD: número de corredores que cubre
           case when red = 'ld' then count(distinct corredor) || ' corredores' else arg_min(recorrido, linea_id) end as recorrido
    from lin group by red, grupo, linea
)

select
    p.fecha, p.red, p.grupo, p.linea, i.color, i.orden, i.recorrido,
    {{ tipo_dia('p.fecha') }} as tipo_dia,
    p.trenes_programados,
    coalesce(o.trenes_observados, 0) as trenes_observados,
    coalesce(c.trenes_cancelados, 0) as trenes_cancelados,
    o.llegadas_observadas, o.retraso_medio_min, o.retraso_mediana_min, o.retraso_p90_min,
    o.pct_puntual, o.llegadas_10min_tarde
from prog p
join info i using (red, grupo, linea)
left join obs o using (fecha, red, grupo, linea)
left join canc c using (fecha, red, grupo, linea)
-- solo días con tiempo real capturado (el horario también trae días futuros)
where p.fecha in (select distinct fecha from {{ ref('slv_observaciones') }})
