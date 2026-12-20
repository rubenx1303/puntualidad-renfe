-- Avisos e incidencias que afectan a estaciones o líneas de Madrid
with a as (
    select
        aviso_id,
        trim(regexp_replace(texto, '\s+', ' ', 'g')) as texto,
        to_timestamp(inicio) as inicio,
        to_timestamp(fin) as fin,
        cast(json_extract_string(entidades, '$[*].stopId') as varchar[]) as paradas,
        cast(json_extract_string(entidades, '$[*].routeId') as varchar[]) as rutas,
        min(primera_vez) as primera_vez,
        max(ultima_vez) as ultima_vez
    from {{ ref('brz_avisos') }}
    group by all
)
select
    a.*,
    case
        when lower(texto) similar to '.*(ascensor|escalera|rampa).*' then 'Accesibilidad'
        when lower(texto) similar to '.*(obra|corte|interrup|suspend|desvi).*' then 'Obras y cortes'
        else 'Servicio'
    end as tipo
from a
where exists (select 1 from unnest(a.paradas) p(s) join {{ ref('slv_paradas') }} sp on sp.stop_id = trim(p.s))
   or exists (select 1 from unnest(a.rutas) r(s) where trim(r.s) like '10T%')
