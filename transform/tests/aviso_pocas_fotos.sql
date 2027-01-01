-- AVISO: un día completo (ya pasado) con menos de 100 fotos (un día entero son 144). GitHub a veces retrasa o se salta
-- ejecuciones programadas; con pocas fotos se ven menos trenes y el retraso es menos preciso.
{{ config(severity='warn') }}
select fecha, red, fotos
from {{ ref('gld_cobertura_dia') }}
where fotos < 100 and fecha < current_date - 1
