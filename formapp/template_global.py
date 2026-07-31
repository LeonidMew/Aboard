from django.urls import reverse
from django.conf import settings as django_settings

def template_global_dict(request):
    """
    A context processor to add a custom dictionary to the template context.
    """
    return {
        'page': {
            'title': 'LeonidMew',
            'menu':  []
        },
        'metrika_id': getattr(django_settings, 'YANDEX_METRICA_ID', ''),
    }
