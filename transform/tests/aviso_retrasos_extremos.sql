-- AVISO: retrasos de más de una hora. Pueden ser reales (avería, incidencia) o un fallo del dato:
-- quedan anotados para revisarlos.
{{ config(severity='warn') }}
select fecha, linea, trip_id, stop_id, hora_programada, hora_prevista, retraso_min
from {{ ref('slv_observaciones') }}
where retraso_min > 60
