from django.urls import reverse

def template_global_dict(request):
    """
    A context processor to add a custom dictionary to the template context.
    """
    return {
        'page': {
            'title': 'App',
            'menu':  [
                {
                    'key':   'testdropdown',
                    'title': 'Разделы',
                    'url':    '#',
                    'icon':  'fa-solid fa-layer-group',
                    'items': [
                        {
                            'key':   'profile',
                            'title': 'Профиль',
                            'url':    reverse('profile'),
                            'icon':  'fa-solid fa-layer-group',
                        },
                        {
                            'key':   'aboard_add',
                            'title': 'Добавить элемент',
                            'url':    reverse('item_create'),
                            'icon':  'fa-solid fa-plus',
                        },
                        {
                            'key':   'booklist',
                            'title': 'Книги',
                            'url':    reverse('book_table'),
                        },
                        {
                            'key':   'bookform',
                            'title': 'Добавить книгу',
                            'url':    reverse('book_create'),
                        },
                        {
                            'key':   'reviewform',
                            'title': 'Добавить отзыв',
                            'url':    reverse('book_review_create'),
                        }
                    ]
                        
                },
                {
                    'key':   'logout',
                    'title': 'Выход',
                    'url':    reverse('logout'),
                    'items': [],
                    'icon':  'fa-solid fa-right-from-bracket',
                }
            ]
        }
    }
