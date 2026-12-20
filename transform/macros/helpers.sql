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
