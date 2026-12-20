-- AVISO: menos del 85 % del tiempo real de una red cruza con el horario oficial. Suele significar
-- que Renfe ha publicado horarios nuevos o ha cambiado el formato de los identificadores.
{{ config(severity='warn') }}
select fecha, red, pct_cruce_horario
from {{ ref('gld_cobertura_dia') }}
where pct_cruce_horario < 85
