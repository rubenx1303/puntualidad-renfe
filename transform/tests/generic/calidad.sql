{# Falla si algún valor se sale del rango físico razonable #}
{% test en_rango(model, column_name, min_value, max_value) %}
select {{ column_name }} as valor_fuera_de_rango
from {{ model }}
where {{ column_name }} < {{ min_value }} or {{ column_name }} > {{ max_value }}
{% endtest %}

{# Falla si una combinación de columnas (la clave) se repite #}
{% test combinacion_unica(model, columnas) %}
select {{ columnas | join(', ') }}, count(*) as repeticiones
from {{ model }}
group by all
having count(*) > 1
{% endtest %}
