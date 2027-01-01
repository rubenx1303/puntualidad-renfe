{# Esquemas con el nombre exacto (bronze, silver, gold) en lugar de main_bronze... #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}

{# Hora GTFS ("25:09:00", puede pasar de 24) + fecha de servicio -> instante real en Madrid #}
{% macro hora_gtfs(fecha, hora) -%}
    timezone('{{ var("zona") }}',
        cast({{ fecha }} as timestamp)
        + to_seconds(cast(split_part(trim({{ hora }}), ':', 1) as int) * 3600
                   + cast(split_part(trim({{ hora }}), ':', 2) as int) * 60
                   + cast(split_part(trim({{ hora }}), ':', 3) as int)))
{%- endmacro %}

{# Hora local de Madrid de un instante (para franjas horarias) #}
{% macro local(ts) -%}
    timezone('{{ var("zona") }}', {{ ts }})
{%- endmacro %}

{# Identificador estable de un viaje. En AVE, LD y MD es "0019412026-12-20": tren (00194), variante (1) y una fecha
   que NO es la del viaje, sino la del fichero de horarios. El tiempo real y el horario guardado suelen venir de
   ficheros de días distintos, así que con la fecha puesta casi ningún tren cruzaba. #}
{% macro viaje_id(red, trip_id) -%}
    case {{ red }} when 'ld' then left(trim({{ trip_id }}), 6) else trim({{ trip_id }}) end
{%- endmacro %}

{# Un tren, aunque lleve varios ramales. En AVE, LD y MD la sexta cifra es el ramal o tramo: el 622 figura como
   Barcelona - Vigo, Barcelona - Ourense y Lleida - Vigo, y es un solo tren. Para contar trenes, sin ella. #}
{% macro tren_id(red, trip_id) -%}
    case {{ red }} when 'ld' then left({{ trip_id }}, 5) else {{ trip_id }} end
{%- endmacro %}

{# Línea a partir del trip_id de Cercanías: "1053D27307C4a" -> "C4a", "5153D77468R4" -> "R4" #}
{% macro linea_de_trip(trip_id) -%}
    regexp_extract({{ trip_id }}, '[0-9]([A-Z]+[0-9]*[A-Za-z]*)$', 1)
{%- endmacro %}

{# Laborable / Sábado / Domingo #}
{% macro tipo_dia(fecha) -%}
    case isodow({{ fecha }}) when 6 then 'Sábado' when 7 then 'Domingo' else 'Laborable' end
{%- endmacro %}

{# Ciudad de una estación: "Madrid-Chamartín-Clara Campoamor" -> "Madrid", "Zaragoza Delicias" -> "Zaragoza" #}
{% macro ciudad(nombre) -%}
    trim(split_part(regexp_replace(trim(split_part({{ nombre }}, '-', 1)),
        ' (Delicias|del Carmen|Estació de França|Urzaiz|Guixar|María Zambrano|Campo Grande|Santa Justa|Intermod.*)$', ''),
        '/', 1))
{%- endmacro %}
