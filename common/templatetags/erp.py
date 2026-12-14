from django import template

register = template.Library()


@register.filter
def attr(obj, name):
    v = getattr(obj, name)
    v = v() if callable(v) else v
    if v is True:
        return '예'
    if v is False:
        return '아니오'
    return v


@register.filter
def add_class(field, css='form-control'):
    if field.field.widget.__class__.__name__ in ('Select', 'SelectMultiple'):
        css = 'form-select'
    return field.as_widget(attrs={'class': css})


@register.filter
def won(v):
    try:
        return f'{int(v):,}'
    except (TypeError, ValueError):
        return v
