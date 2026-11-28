from django import template

register = template.Library()


@register.filter
def thousands(value):
    """1450 -> "1,450" (the way prices are written on the site)."""
    return f"{value:,}"
