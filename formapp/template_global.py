from django.conf import settings as django_settings
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


UI_TEXT = {
    'skip': _('К содержимому'),
    'navigation': _('Основная навигация'),
    'home_aria': _('LeonidMew — на главную'),
    'show_menu': _('Показать меню'),
    'language_switcher': _('Выбор языка'),
    'home': _('Главная'),
    'resume': _('Резюме'),
    'feedback': _('Обратная связь'),
    'moderation': _('Модерация'),
    'close': _('Закрыть'),
    'logout': _('Выход'),
    'admin': _('Админ'),
    'cancel': _('Отмена'),
    'yes': _('Да'),
    'save': _('Сохранить'),
    'send': _('Отправить'),
    'back': _('Назад'),
    'edit': _('Редактировать'),
    'delete': _('Удалить'),
    'restore': _('Восстановить'),
    'download': _('Скачать .md'),
    'download_en': _('Скачать английский .md'),
    'download_cover': _('Скачать обложку'),
    'publications': _('Публикации'),
    'add': _('Добавить'),
    'home_seo': _('SEO главной'),
    'scale_images': _('Обложки'),
    'no_publications': _('Публикаций пока нет.'),
    'deleted': _('Удалено'),
    'material': _('Материал'),
    'toc': _('Оглавление'),
    'comments': _('Комментарии'),
    'no_comments': _('Пока нет комментариев.'),
    'add_comment': _('Добавить комментарий'),
    'comment_pending': _('Комментарий добавлен и ожидает модерации.'),
    'contacts': _('Контакты'),
    'editor': _('Редактор'),
    'suggestion': _('This site is available in English'),
    'suggestion_link': _('Open English version'),
    'russian_suggestion': _('Этот сайт доступен на русском языке'),
    'russian_suggestion_link': _('Открыть русскую версию'),
}


def accept_language_weights(header):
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
    return weights


def prefers_english(header):
    weights = accept_language_weights(header)
    return weights.get('en', 0.0) > 0 and weights['en'] >= weights.get('ru', 0.0)


def prefers_russian(header):
    weights = accept_language_weights(header)
    return weights.get('ru', 0.0) > 0 and weights['ru'] > weights.get('en', 0.0)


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
    suggest_language = (
        url_name in {'item_list', 'item_detail', 'feedback'}
        and request.COOKIES.get('site_language') not in {'ru', 'en'}
    )
    accept_language = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
    home_url = reverse('en:item_list' if language == 'en' else 'item_list')
    return {
        'page': {
            'title': 'LeonidMew',
            'menu': [],
        },
        'ui': UI_TEXT,
        'language_urls': language_urls,
        'show_english_suggestion': suggest_language and language == 'ru' and prefers_english(accept_language),
        'english_suggestion_url': getattr(request, 'english_suggestion_url', language_urls['en']),
        'show_russian_suggestion': suggest_language and language == 'en' and prefers_russian(accept_language),
        'russian_suggestion_url': language_urls['ru'],
        'metrika_id': getattr(django_settings, 'YANDEX_METRICA_ID', ''),
        'website_structured_data': {
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            'name': 'LeonidMew',
            'url': request.build_absolute_uri(home_url),
            'inLanguage': language,
        },
    }
