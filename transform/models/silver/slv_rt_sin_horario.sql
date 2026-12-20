-- Filas del tiempo real que no cruzan con el horario oficial (para vigilar la calidad)
select
    red,
    cast({{ local('capturado') }} as date) as dia,
    trip_id,
    stop_id,
    case when not exists (select 1 from {{ ref('slv_horario') }} h where h.red = r.red and h.trip_id = r.trip_id)
         then 'tren desconocido' else 'parada fuera de su recorrido' end as motivo,
    count(*) as fotos
from {{ ref('slv_rt') }} r
where fecha is null
group by all
