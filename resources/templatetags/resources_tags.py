"""Small template helpers for the resources app."""
from urllib.parse import urlencode

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def querystring(context, **kwargs):
    """
    Build a querystring that takes the current request's GET params and
    overlays the given keyword arguments. Pass an empty string to clear a key.

        <a href="?{% querystring grade='k-2' page='' %}">K-2</a>
    """
    request = context["request"]
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    encoded = params.urlencode()
    return encoded


@register.filter
def filename(value):
    """Return just the basename of a FieldFile path."""
    if not value:
        return ""
    try:
        return value.name.rsplit("/", 1)[-1]
    except AttributeError:
        return str(value).rsplit("/", 1)[-1]
