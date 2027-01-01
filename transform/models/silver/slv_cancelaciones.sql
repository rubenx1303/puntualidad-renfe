-- Trenes que el tiempo real marca como cancelados (una fila por tren y día)
with c as (
    -- por día: el mismo identificador vuelve a circular otros días
    select red, {{ viaje_id('red', 'trip_id') }} as trip_id,
           try_strptime(fecha_salida, '%Y%m%d')::date as fecha_salida,
           cast({{ local('capturado') }} as date) as dia,
           min(capturado) as visto_cancelado
    from {{ ref('brz_viajes_rt') }}
    where relacion = 'CANCELED'
    group by all
),

trenes as (
    select red, fecha, trip_id, any_value(tren) as tren, any_value(linea_id) as linea_id,
           min(hora_programada) as salida_programada
    from {{ ref('slv_horario') }}
    group by all
),

cruce as (
    select
        c.red,
        coalesce(t.fecha, c.fecha_salida, c.dia) as fecha,
        c.trip_id,
        t.tren,
        coalesce(t.linea_id, left(c.trip_id, 2) || '-' || {{ linea_de_trip('c.trip_id') }}) as linea_id,
        t.salida_programada,
        c.visto_cancelado
    from c
    left join trenes t
        on t.red = c.red and t.trip_id = c.trip_id
        and case when c.fecha_salida is not null then t.fecha = c.fecha_salida
                 else t.fecha between c.dia - 1 and c.dia + 1 end
    -- Renfe mantiene un cancelado en el feed hasta bien entrado el día siguiente: vale la fecha de salida que da.
    -- Antes del 29-12-2026 no se guardaba; ahí se toma la salida más cercana a la primera vez que se vio, que
    -- acierta el día en unas 3 de cada 4 (comprobado con las fotos que sí la traen).
    qualify row_number() over (partition by c.red, c.trip_id, c.fecha_salida, c.dia
                               order by abs(epoch(coalesce(t.salida_programada, c.visto_cancelado)) - epoch(c.visto_cancelado))) = 1
)

-- el mismo tren visto cancelado antes y después de medianoche es uno solo
select * from cruce
qualify row_number() over (partition by red, fecha, trip_id order by visto_cancelado) = 1
