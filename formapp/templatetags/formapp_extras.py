from django import template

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
