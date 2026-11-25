import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.urls import reverse
from django.utils.safestring import mark_safe
import markdown as md_lib

register = template.Library()


@register.simple_tag(takes_context=True)
def language_url(context, name, **kwargs):
    language = getattr(context.get('request'), 'site_language', 'ru')
    return reverse(f'en:{name}' if language == 'en' else name, kwargs=kwargs or None)


@register.filter
def json_ld(value):
    escaped_json = json.dumps(value, cls=DjangoJSONEncoder).translate({
        ord('<'): '\\u003C',
        ord('>'): '\\u003E',
        ord('&'): '\\u0026',
    })
    return mark_safe(escaped_json)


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
