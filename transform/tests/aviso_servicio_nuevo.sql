-- AVISO: Renfe ha estrenado un tipo de servicio que no está en seeds/servicios.csv. Mientras tanto sale
-- en la categoría "Otros" con su código; para darle nombre, categoría y color hay que añadirlo a la lista.
{{ config(severity='warn') }}
select upper(trim(r.route_short_name)) as codigo, count(*) as rutas
from {{ ref('brz_rutas_ld') }} r
left join {{ ref('servicios') }} s on s.codigo = upper(trim(r.route_short_name))
where s.codigo is null
group by 1
