from django import template

register = template.Library()


@register.filter
def thousands(value):
    """1450 -> "1,450" (the way prices are written on the site)."""
    return f"{value:,}"


@register.simple_tag
def static_v(path):
    """A static file's address with its version, e.g. /static/rentals/site.css?v=1764500000.

    The version is the file's last change time, so a phone or browser that saved an
    older copy fetches the new one at once after every update (no Ctrl + F5 needed).
    """
    from pathlib import Path

    from django.conf import settings
    from django.contrib.staticfiles import finders
    from django.templatetags.static import static

    found = finders.find(path) or (Path(settings.STATIC_ROOT) / path)
    try:
        version = int(Path(found).stat().st_mtime)
    except OSError:
        return static(path)
    return f"{static(path)}?v={version}"


@register.simple_tag
def istanbul_map(points, size="full"):
    """Rota's drawn Istanbul map for these pins (see rentals/istanbul_map.py)."""
    from ..istanbul_map import map_svg
    return map_svg(points, size)
