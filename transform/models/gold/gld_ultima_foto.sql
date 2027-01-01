-- Dónde estaba cada tren en la última foto guardada y con cuánto retraso iba (para el mapa en directo)
with ultima as (
    select red, max(capturado) as capturado from {{ ref('brz_posiciones') }} group by red
),
pos as (
    select p.red, p.capturado, {{ viaje_id('p.red', 'p.trip_id') }} as trip_id, p.lat, p.lon, p.estado, trim(p.stop_id) as stop_id
    from {{ ref('brz_posiciones') }} p join ultima u using (red, capturado)
    where p.lat between 27 and 45
),
ret as (
    select red, trip_id, capturado, tren, linea_id,
        round((epoch(hora_prevista) - epoch(hora_programada)) / 60, 1) as retraso_min
    from {{ ref('slv_rt') }}
    where fecha is not null
    qualify row_number() over (partition by red, trip_id, capturado order by orden_parada) = 1
),
-- qué tren es aunque Renfe no diga su retraso: el viaje programado más cercano a la foto
prog as (
    select p.red, p.trip_id, h.tren, h.linea_id
    from pos p join {{ ref('slv_horario') }} h on h.red = p.red and h.trip_id = p.trip_id
        and h.fecha between cast({{ local('p.capturado') }} as date) - 1 and cast({{ local('p.capturado') }} as date) + 1
    qualify row_number() over (partition by p.red, p.trip_id
                               order by abs(epoch(h.hora_programada) - epoch(p.capturado))) = 1
)
select
    p.red, p.capturado, p.trip_id, coalesce(r.tren, g.tren) as tren, l.grupo, l.linea, l.color, l.recorrido,
    p.lat, p.lon, p.estado, e.nombre as proxima_parada,
    r.retraso_min
from pos p
left join ret r using (red, trip_id, capturado)
left join prog g using (red, trip_id)
left join {{ ref('slv_lineas') }} l on l.red = p.red and l.linea_id = coalesce(r.linea_id, g.linea_id)
left join {{ ref('slv_estaciones') }} e on e.stop_id = p.stop_id
