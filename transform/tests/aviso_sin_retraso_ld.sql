-- AVISO: días en los que Renfe no publica el retraso de los AVE, Larga y Media Distancia. Se ve dónde están,
-- pero no cuánto retraso llevan. Pasa desde el 29 de diciembre de 2026: quitaron el campo "delay" del feed.
{{ config(severity='warn') }}
select cast({{ local('capturado') }} as date) as fecha, count(*) as filas, count(retraso_s) as con_retraso
from {{ ref('brz_viajes_rt') }}
where red = 'ld' and relacion = 'SCHEDULED'
group by 1
having count(retraso_s) < 0.5 * count(*)
