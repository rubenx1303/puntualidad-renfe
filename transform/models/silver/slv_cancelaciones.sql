-- Trenes que el tiempo real marca como cancelados (una fila por tren y día)
with c as (
    select red, trim(trip_id) as trip_id, min(capturado) as visto_cancelado
    from {{ ref('brz_viajes_rt') }}
    where relacion = 'CANCELED'
    group by all
),

trenes as (
    select red, fecha, trip_id, any_value(tren) as tren, any_value(linea_id) as linea_id,
           min(hora_programada) as salida_programada
    from {{ ref('slv_horario') }}
    group by all
)

select
    c.red,
    coalesce(t.fecha, cast({{ local('c.visto_cancelado') }} as date)) as fecha,
    c.trip_id,
    t.tren,
    coalesce(t.linea_id, left(c.trip_id, 2) || '-' || {{ linea_de_trip('c.trip_id') }}) as linea_id,
    t.salida_programada,
    c.visto_cancelado
from c
left join trenes t
    on t.red = c.red and t.trip_id = c.trip_id
    and t.fecha between cast({{ local('c.visto_cancelado') }} as date) - 1
                    and cast({{ local('c.visto_cancelado') }} as date) + 1
qualify row_number() over (partition by c.red, c.trip_id, c.visto_cancelado
                           order by abs(epoch(coalesce(t.salida_programada, c.visto_cancelado)) - epoch(c.visto_cancelado))) = 1
