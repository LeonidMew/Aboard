from django.conf import settings as django_settings
from django.urls import reverse


UI_TEXT = {
    'ru': {
        'skip': 'К содержимому',
        'navigation': 'Основная навигация',
        'home_aria': 'LeonidMew — на главную',
        'show_menu': 'Показать меню',
        'language_switcher': 'Выбор языка',
        'home': 'Главная',
        'resume': 'Резюме',
        'feedback': 'Обратная связь',
        'moderation': 'Модерация',
        'close': 'Закрыть',
        'logout': 'Выход',
        'admin': 'Админ',
        'cancel': 'Отмена',
        'yes': 'Да',
        'save': 'Сохранить',
        'send': 'Отправить',
        'back': 'Назад',
        'edit': 'Редактировать',
        'delete': 'Удалить',
        'restore': 'Восстановить',
        'download': 'Скачать .md',
        'publications': 'Публикации',
        'add': 'Добавить',
        'home_seo': 'SEO главной',
        'no_publications': 'Публикаций пока нет.',
        'deleted': 'Удалено',
        'material': 'Материал',
        'toc': 'Оглавление',
        'comments': 'Комментарии',
        'no_comments': 'Пока нет комментариев.',
        'add_comment': 'Добавить комментарий',
        'comment_pending': 'Комментарий добавлен и ожидает модерации.',
        'contacts': 'Контакты',
        'editor': 'Редактор',
        'suggestion': 'This site is available in English',
        'suggestion_link': 'Open English version',
    },
    'en': {
        'skip': 'Skip to content',
        'navigation': 'Main navigation',
        'home_aria': 'LeonidMew — home',
        'show_menu': 'Show menu',
        'language_switcher': 'Language selection',
        'home': 'Home',
        'resume': 'Resume',
        'feedback': 'Contact',
        'moderation': 'Moderation',
        'close': 'Close',
        'logout': 'Log out',
        'admin': 'Admin',
        'cancel': 'Cancel',
        'yes': 'Yes',
        'save': 'Save',
        'send': 'Send',
        'back': 'Back',
        'edit': 'Edit',
        'delete': 'Delete',
        'restore': 'Restore',
        'download': 'Download .md',
        'publications': 'Publications',
        'add': 'Add',
        'home_seo': 'Homepage SEO',
        'no_publications': 'No publications yet.',
        'deleted': 'Deleted',
        'material': 'Article',
        'toc': 'Contents',
        'comments': 'Comments',
        'no_comments': 'No comments yet.',
        'add_comment': 'Add a comment',
        'comment_pending': 'Your comment has been submitted and is awaiting moderation.',
        'contacts': 'Contacts',
        'editor': 'Editor',
        'suggestion': '',
        'suggestion_link': '',
    },
}


def prefers_english(header):
    weights = {}
    for part in header.split(','):
        pieces = [piece.strip() for piece in part.split(';')]
        language = pieces[0].lower().split('-', 1)[0]
        if language not in {'ru', 'en'}:
            continue
        quality = 1.0
        for parameter in pieces[1:]:
            if parameter.startswith('q='):
                try:
                    quality = float(parameter[2:])
                except ValueError:
                    quality = 0.0
        weights[language] = max(weights.get(language, 0.0), quality)
    return weights.get('en', 0.0) > 0 and weights['en'] >= weights.get('ru', 0.0)


def template_global_dict(request):
    language = getattr(request, 'site_language', 'ru')
    path = request.path_info
    if language == 'en':
        default_ru_path = path[3:] or '/'
        default_en_path = path
    else:
        default_ru_path = path
        default_en_path = f'/en{path}'
    language_urls = getattr(request, 'language_urls', {'ru': default_ru_path, 'en': default_en_path})
    url_name = getattr(getattr(request, 'resolver_match', None), 'url_name', '')
    show_suggestion = (
        language == 'ru'
        and url_name in {'item_list', 'item_detail', 'feedback'}
        and request.COOKIES.get('site_language') not in {'ru', 'en'}
        and prefers_english(request.META.get('HTTP_ACCEPT_LANGUAGE', ''))
    )
    home_url = reverse('en:item_list' if language == 'en' else 'item_list')
    return {
        'page': {
            'title': 'LeonidMew',
            'menu': [],
        },
        'ui': UI_TEXT[language],
        'language_urls': language_urls,
        'show_english_suggestion': show_suggestion,
        'english_suggestion_url': getattr(request, 'english_suggestion_url', language_urls['en']),
        'metrika_id': getattr(django_settings, 'YANDEX_METRICA_ID', ''),
        'website_structured_data': {
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            'name': 'LeonidMew',
            'url': request.build_absolute_uri(home_url),
            'inLanguage': language,
        },
    }
