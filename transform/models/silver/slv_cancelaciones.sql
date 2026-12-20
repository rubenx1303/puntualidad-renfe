-- Trenes de Madrid que el tiempo real marca como cancelados (una fila por tren)
with c as (
    select trim(trip_id) as trip_id, min(capturado) as visto_cancelado
    from {{ ref('brz_viajes_rt') }}
    where trim(trip_id) like '10%' and relacion = 'CANCELED'
    group by 1
)
select
    coalesce(h.fecha, strftime({{ local('c.visto_cancelado') }}, '%Y-%m-%d')::date) as fecha,
    coalesce(h.linea, {{ linea_de_trip('c.trip_id') }}) as linea,
    c.trip_id,
    h.salida_programada,
    c.visto_cancelado
from c
left join (
    select trip_id, any_value(fecha) as fecha, any_value(linea) as linea, min(hora_programada) as salida_programada
    from {{ ref('slv_horario') }} group by 1
) h using (trip_id)
