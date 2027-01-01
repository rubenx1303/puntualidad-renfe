-- El corazón del proyecto: el retraso de cada tren en cada parada.
-- De todas las fotos de un tren camino de una parada se queda la última (la más cercana a la llegada) y
-- se resta la hora programada (en AVE, LD y MD, el retraso que publica Renfe en esa foto).
with u as (
    select * from {{ ref('slv_rt') }}
    where fecha is not null
    qualify row_number() over (partition by red, fecha, {{ tren_id('red', 'trip_id') }},
                                            case red when 'ld' then stop_id else cast(orden_parada as varchar) end
                               order by capturado desc, trip_id) = 1
)

select
    red, fecha, linea_id, trip_id, tren, stop_id, orden_parada,
    hora_programada, hora_prevista, capturado,
    round((epoch(hora_prevista) - epoch(hora_programada)) / 60, 1) as retraso_min,
    round((epoch(hora_prevista) - epoch(capturado)) / 60, 1) as antelacion_min,
    (epoch(hora_prevista) - epoch(hora_programada)) / 60
        < case red when 'ld' then {{ var('umbral_ld_min') }} else {{ var('umbral_cercanias_min') }} end as puntual,
    hour({{ local('hora_programada') }}) as hora,
    {{ tipo_dia('fecha') }} as tipo_dia
from u
