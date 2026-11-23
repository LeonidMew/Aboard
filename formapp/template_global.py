from django.conf import settings as django_settings


def template_global_dict(request):
    return {
        'page': {
            'title': 'LeonidMew',
            'menu': [],
        },
        'metrika_id': getattr(django_settings, 'YANDEX_METRICA_ID', ''),
        'website_structured_data': {
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            'name': 'LeonidMew',
            'url': request.build_absolute_uri('/'),
            'inLanguage': 'ru-RU',
        },
    }
