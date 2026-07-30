from django.urls import reverse

def template_global_dict(request):
    """
    A context processor to add a custom dictionary to the template context.
    """
    return {
        'page': {
            'title': 'App',
            'menu':  []
        }
    }
