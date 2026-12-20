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

{# "C4a" a partir del trip_id "1053D27307C4a" (para viajes que no cruzan con el horario) #}
{% macro linea_de_trip(trip_id) -%}
    regexp_extract({{ trip_id }}, '(C[0-9]+[a-z]?)$', 1)
{%- endmacro %}
