from django import template
from django.utils.safestring import mark_safe
import markdown as md_lib

register = template.Library()

@register.filter
def get_attribute(obj, attr):
    """
    Позволяет получить атрибут объекта или ключ словаря по имени переменной.
    Использование: {{ my_object|get_attribute:field.name }}
    """
    if hasattr(obj, 'get') and callable(obj.get):
        return obj.get(attr)
    return getattr(obj, attr, None)


@register.filter
def render_markdown(value):
    """Преобразует Markdown-текст в HTML с оглавлением."""
    if not value:
        return ''
    md = md_lib.Markdown(extensions=['toc', 'fenced_code', 'codehilite', 'tables'])
    return mark_safe(md.convert(value))


@register.simple_tag
def markdown_toc(value):
    """Генерирует оглавление из Markdown-текста."""
    if not value:
        return ''
    md = md_lib.Markdown(extensions=['toc', 'fenced_code', 'codehilite', 'tables'])
    md.convert(value)
    return mark_safe(md.toc)
