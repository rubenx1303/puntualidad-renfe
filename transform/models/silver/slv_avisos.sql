-- Avisos e incidencias, con el núcleo o la red a la que afectan
with a as (
    select
        aviso_id,
        trim(regexp_replace(texto, '\s+', ' ', 'g')) as texto,
        to_timestamp(inicio) as inicio,
        to_timestamp(fin) as fin,
        cast(json_extract_string(entidades, '$[*].routeId') as varchar[]) as rutas,
        cast(json_extract_string(entidades, '$[*].stopId') as varchar[]) as paradas,
        min(primera_vez) as primera_vez,
        max(ultima_vez) as ultima_vez
    from {{ ref('brz_avisos') }}
    group by all
),

ambito as (
    select a.aviso_id, a.texto, a.inicio,
        coalesce(
            (select any_value(n.nucleo) from unnest(a.rutas) r(s)
             join {{ ref('nucleos') }} n on n.codigo = left(trim(r.s), 2) and trim(r.s) like '__T%'),
            (select any_value(n.nucleo) from unnest(a.paradas) p(s)
             join {{ ref('slv_horario') }} h on h.red = 'cercanias' and h.stop_id = trim(p.s)
             join {{ ref('nucleos') }} n on n.codigo = left(h.trip_id, 2)),
            case when len(a.rutas) + len(a.paradas) > 0 then 'Larga y Media Distancia' else 'General' end
        ) as ambito
    from a
)

select
    a.*,
    m.ambito,
    case
        when lower(a.texto) similar to '.*(ascensor|escalera|rampa|accesib).*' then 'Accesibilidad'
        when lower(a.texto) similar to '.*(obra|corte|interrup|suspend|desv[ií]).*' then 'Obras y cortes'
        else 'Servicio'
    end as tipo
from a
join ambito m using (aviso_id, texto, inicio)
