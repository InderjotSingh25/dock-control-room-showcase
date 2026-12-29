{# The trip files and the station list sometimes differ only by a trailing zero: 6140.1 and 6140.10 #}
{% macro station_key(col) -%}
case when regexp_full_match(trim({{ col }}), '\d+\.\d') then trim({{ col }}) || '0'
     else nullif(trim({{ col }}), '') end
{%- endmacro %}
