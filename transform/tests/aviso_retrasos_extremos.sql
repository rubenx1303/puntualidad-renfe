-- AVISO: retrasos de más de dos horas. Pueden ser reales (avería, incidencia) o un fallo del dato:
-- quedan anotados para revisarlos.
{{ config(severity='warn') }}
select red, fecha, trip_id, stop_id, hora_programada, hora_prevista, retraso_min
from {{ ref('slv_observaciones') }}
where retraso_min > 120
