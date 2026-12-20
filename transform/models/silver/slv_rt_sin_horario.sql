-- Filas del tiempo real de Madrid que no cruzan con el horario oficial (para vigilar la calidad)
select
    strftime({{ local('v.capturado') }}, '%Y-%m-%d')::date as dia,
    {{ linea_de_trip('trim(v.trip_id)') }} as linea,
    trim(v.trip_id) as trip_id,
    trim(v.stop_id) as stop_id,
    case when not exists (select 1 from {{ ref('slv_horario') }} h where h.trip_id = trim(v.trip_id))
         then 'tren desconocido' else 'parada fuera de su recorrido' end as motivo,
    count(*) as fotos
from {{ ref('brz_viajes_rt') }} v
where trim(v.trip_id) like '10%' and v.relacion = 'SCHEDULED' and v.stop_id is not null
  and not exists (select 1 from {{ ref('slv_horario') }} h
                  where h.trip_id = trim(v.trip_id) and h.stop_id = trim(v.stop_id))
group by all
