from django import template

register = template.Library()


@register.filter(is_safe=True)
def row_header_scope(value):
    """Conserva el HTML escapado de Admin y explicita el alcance de sus filas."""
    return str(value).replace("<th ", '<th scope="row" ', 1)
