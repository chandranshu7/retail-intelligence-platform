{#- The extract date as a SQL date literal. -#}
{% macro var_date() -%}
    '{{ var("extract_date") }}'::date
{%- endmacro %}
