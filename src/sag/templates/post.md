# Blog {{ date_str }}

- {{ created_date }}

## WCZORAJ
{% for item in wczoraj %}
- {{ item }}{% endfor %}{% if not wczoraj %}
{% endif %}

## DZIŚ
{% for item in dzis %}
- {{ item }}{% endfor %}{% if not dzis %}
{% endif %}

## ZROBIONE
{% for item in zrobione %}
- {{ item }}{% endfor %}{% if not zrobione %}
{% endif %}

## JUTRO
{% for item in jutro %}
- {{ item }}{% endfor %}{% if not jutro %}
{% endif %}

## Plany
{% for item in plany %}
- {{ item }}{% endfor %}{% if not plany %}
{% endif %}

## Zdrowie
{% for item in zdrowie %}
- {{ item }}{% endfor %}{% if not zdrowie %}
{% endif %}
