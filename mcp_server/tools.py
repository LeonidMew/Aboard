import json
from dataclasses import dataclass
from typing import Any, Callable, Literal
from uuid import UUID

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from django.urls import reverse
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator

from aboard.models import (
    Item,
    MCPImage,
    MCPUploadTicket,
    build_unique_humanurl,
    build_unique_humanurl_en,
)


class InputModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class MaterialListInput(InputModel):
    query: str = Field(default='', description='Необязательная подстрока для поиска в русских и английских заголовках и описаниях; регистр не учитывается.')
    include_deleted: bool = Field(default=False, description='True добавляет в выдачу мягко удалённые материалы. По умолчанию возвращаются только опубликованные.')
    limit: int = Field(default=20, ge=1, le=100, description='Максимальное число материалов в ответе, от 1 до 100.')
    offset: int = Field(default=0, ge=0, description='Сколько записей пропустить для постраничного обхода.')


class MaterialGetInput(InputModel):
    material_id: int | None = Field(default=None, gt=0, description='Числовой ID материала. Укажите либо его, либо humanurl.')
    humanurl: str | None = Field(default=None, min_length=1, max_length=255, description='ЧПУ материала без начального и конечного слеша. Укажите либо его, либо material_id. Поле language выбирает русский или английский ЧПУ.')
    language: Literal['ru', 'en'] = Field(default='ru', description='Язык ЧПУ при поиске по humanurl: ru — humanurl, en — humanurl_en. Не ограничивает возвращаемые переводы.')

    @model_validator(mode='after')
    def exactly_one_identifier(self):
        if (self.material_id is None) == (self.humanurl is None):
            raise ValueError('Укажите ровно один идентификатор: material_id или humanurl.')
        return self


class MaterialCreateInput(InputModel):
    title: str = Field(min_length=1, max_length=255, description='Обязательный русский заголовок материала и fallback для SEO title, Open Graph и JSON-LD. Сделайте его уникальным, точным и соответствующим поисковому интенту, без clickbait и переспама.')
    description: str = Field(min_length=1, max_length=500, description='Обязательное русское краткое описание для карточки, fallback meta description/Open Graph и JSON-LD. Раскройте пользу и содержание материала естественным языком.')
    cover_alt: str = Field(default='', max_length=255, description='Русский alt-текст обложки: кратко и точно опишите изображение. Пустая строка означает fallback на русский заголовок материала.')
    text: str = Field(default='', description='Полный русский текст в Markdown. Для SEO создавайте оригинальный полезный контент с логичными заголовками, естественными запросами и синонимами, внутренними ссылками и понятной структурой; не выдумывайте факты. HTML не санитизируется: помещайте только доверенное содержимое.')
    humanurl: str | None = Field(default=None, max_length=255, description='Желаемое русское ЧПУ без слешей: короткое, читаемое и описывающее тему. Если опущено или пусто, формируется из заголовка; русские буквы транслитерируются, конфликты получают числовой суффикс.')
    show_toc: bool = Field(default=False, description='Показывать ли автоматическое оглавление Markdown. Для длинных материалов включение улучшает структуру и навигацию пользователей.')
    seo_title: str = Field(default='', max_length=255, description='Русский SEO title для поисковой выдачи. Укажите основной запрос ближе к началу, сохраните уникальность и точность; ориентир около 50–60 символов не является жёстким лимитом. Пусто — используется title.')
    seo_description: str = Field(default='', description='Русское meta description: конкретное предложение ценности с естественным основным запросом и призывом к действию без clickbait. Мягкий ориентир 140–160 символов; пусто — используется description.')
    seo_keywords: str = Field(default='', max_length=255, description='Необязательные русские ключевые слова через запятую. Только несколько релевантных терминов без спама; Google игнорирует meta keywords, поэтому это не замена оптимизации title, description и текста.')
    canonical_url: AnyHttpUrl | None = Field(default=None, description='Абсолютный canonical URL русской версии. Оставьте пустым для автоматического self-canonical; задавайте только для осознанного выбора предпочтительного адреса дубля и не указывайте английскую версию.')
    robots: Literal['index,follow', 'noindex,follow', 'index,nofollow', 'noindex,nofollow'] | None = Field(default=None, description='Meta robots материала, общее для русской и английской версий. Для полезной публичной страницы обычно оставьте пустым или index,follow; noindex осознанно исключает обе версии из выдачи и sitemap. null или пропуск оставляет поле пустым.')
    og_title: str = Field(default='', max_length=255, description='Русский Open Graph title для привлекательного превью в соцсетях и мессенджерах; пусто — title. Это представление ссылки, а не самостоятельный фактор поискового ранжирования.')
    og_description: str = Field(default='', description='Русское Open Graph description с краткой пользой материала для повышения привлекательности превью; пусто — description. Не дублируйте бессмысленно og_title.')
    is_published_en: bool = Field(default=False, description='Публикует английскую версию по /en/ и добавляет её в sitemap/hreflang. Для публикации обязательны title_en и description_en; включайте только для полноценного качественного перевода.')
    title_en: str = Field(default='', max_length=255, description='Английский заголовок и fallback для SEO title, Open Graph и JSON-LD. Локализуйте под англоязычный поисковый интент, а не переводите русские ключевые слова механически.')
    humanurl_en: str | None = Field(default=None, max_length=255, description='Английское ЧПУ без слешей: короткое описательное English slug. Если пусто, формируется из title_en с устранением дублей среди английских адресов.')
    description_en: str = Field(default='', max_length=500, description='Английское краткое описание для карточки, fallback meta description/Open Graph и JSON-LD. Пишите естественно для англоязычной аудитории и точно раскрывайте пользу материала.')
    cover_alt_en: str = Field(default='', max_length=255, description='Английский alt-текст обложки для страницы /en/. Пустая строка означает fallback на title_en; русский cover_alt не подставляется.')
    text_en: str = Field(default='', description='Полный английский текст в Markdown: качественная локализация с учётом англоязычного интента, терминологии, заголовков, естественных запросов и внутренних ссылок, а не дословный машинный перевод.')
    seo_title_en: str = Field(default='', max_length=255, description='Английский SEO title, приоритетный при оптимизации для Google. Уникальный и точный, с основным английским запросом ближе к началу; около 50–60 символов как мягкий ориентир. Пусто — title_en.')
    seo_description_en: str = Field(default='', description='Английское meta description, приоритетное для Google: естественный search intent, конкретная польза и призыв к действию без clickbait; ориентир 140–160 символов не жёсткий. Пусто — description_en.')
    seo_keywords_en: str = Field(default='', max_length=255, description='Необязательные английские ключевые слова через запятую. Google игнорирует meta keywords; не используйте список для переспама и не заменяйте им качественные title, description и text_en.')
    canonical_en: AnyHttpUrl | None = Field(default=None, description='Абсолютный canonical URL английской версии. Пусто — автоматический self-canonical; не связывайте языковые версии через canonical: для них сайт автоматически создаёт hreflang.')
    og_title_en: str = Field(default='', max_length=255, description='Английский Open Graph title для превью в соцсетях и мессенджерах; пусто — title_en. Пишите естественно для англоязычной аудитории.')
    og_description_en: str = Field(default='', description='Английское Open Graph description для привлекательного превью; пусто — description_en. Не влияет напрямую на поисковые позиции.')


class MaterialUpdateInput(InputModel):
    material_id: int = Field(gt=0, description='ID существующего материала. Перед SEO-аудитом получите актуальную запись через material_get.')
    cover_image_id: int | None = Field(default=None, gt=0, description='Числовой ID изображения из image_list или image_get, которое нужно назначить обложкой материала. Файл не копируется: обложка ссылается на WebP изображения по его относительному URL, поэтому удаление изображения через image_delete сломает обложку. null убирает обложку; пропуск сохраняет текущую. UUID ticket_id не подходит.')
    cover_alt: str | None = Field(default=None, max_length=255, description='Новый русский alt-текст обложки. Пустая строка очищает поле и возвращает fallback на title; пропуск сохраняет значение.')
    title: str | None = Field(default=None, min_length=1, max_length=255, description='Новый русский заголовок: уникальный, точный, соответствующий интенту; fallback для SEO/Open Graph/JSON-LD. Опустите поле, чтобы не менять его.')
    description: str | None = Field(default=None, min_length=1, max_length=500, description='Новое русское краткое описание с конкретной пользой; fallback для meta description/Open Graph/JSON-LD.')
    text: str | None = Field(default=None, description='Новый полный русский Markdown-текст. Улучшайте полезность, полноту, структуру, заголовки, семантические термины и внутренние ссылки без переспама и выдуманных фактов; пустая строка очищает текст.')
    humanurl: str | None = Field(default=None, max_length=255, description='Новое русское ЧПУ. Меняйте проиндексированный адрес только при крайней необходимости: автоматический редирект не создаётся. Пустая строка или null сбрасывает на адрес по заголовку; пропуск сохраняет адрес.')
    show_toc: bool | None = Field(default=None, description='Новое значение показа оглавления; для длинного материала оно улучшает навигацию и восприятие структуры.')
    seo_title: str | None = Field(default=None, max_length=255, description='Новый русский SEO title, приоритетный для оптимизации под Яндекс: уникальный, точный, с основным запросом ближе к началу и без переспама. Пустая строка очищает поле и возвращает fallback на title.')
    seo_description: str | None = Field(default=None, description='Новое русское meta description, приоритетное для Яндекса: конкретная польза и интент, естественный запрос, ориентир 140–160 символов не жёсткий. Пустая строка возвращает fallback на description.')
    seo_keywords: str | None = Field(default=None, max_length=255, description='Новые русские SEO keywords через запятую; только релевантные термины без нагромождения. Пустая строка очищает поле; этот тег не заменяет оптимизацию содержимого.')
    canonical_url: AnyHttpUrl | None = Field(default=None, description='Новый canonical URL русской версии; используйте только для предпочтительного адреса дубля, не для ссылки на английский перевод. null возвращает автоматический self-canonical, пропуск сохраняет значение.')
    robots: Literal['index,follow', 'noindex,follow', 'index,nofollow', 'noindex,nofollow'] | None = Field(default=None, description='Новое meta robots, общее для RU и EN. Для полезной публичной страницы обычно index,follow или пусто; noindex исключает обе версии из выдачи и sitemap. null сбрасывает поле, пропуск сохраняет прежнее значение.')
    og_title: str | None = Field(default=None, max_length=255, description='Новый русский Open Graph title для привлекательного превью ссылки; пустая строка возвращает fallback на title. Не является самостоятельным фактором ранжирования.')
    og_description: str | None = Field(default=None, description='Новое русское Open Graph description с краткой пользой материала для превью; пустая строка возвращает fallback на description.')
    is_published_en: bool | None = Field(default=None, description='Включает или снимает публикацию английской версии, её sitemap и hreflang. При включении обязательны качественные title_en и description_en; отключение не удаляет перевод.')
    title_en: str | None = Field(default=None, max_length=255, description='Новый английский заголовок под англоязычный поисковый интент; fallback для SEO/Open Graph/JSON-LD. Пустая строка очищает поле.')
    humanurl_en: str | None = Field(default=None, max_length=255, description='Новое английское ЧПУ. Не меняйте проиндексированный URL без необходимости: редирект автоматически не создаётся. Пустая строка или null сбрасывает на адрес по title_en; пропуск сохраняет адрес.')
    description_en: str | None = Field(default=None, max_length=500, description='Новое английское краткое описание с конкретной пользой для англоязычной аудитории; fallback для meta description/Open Graph/JSON-LD. Пустая строка очищает поле.')
    cover_alt_en: str | None = Field(default=None, max_length=255, description='Новый английский alt-текст обложки для /en/. Пустая строка очищает поле и возвращает fallback на title_en; пропуск сохраняет значение.')
    text_en: str | None = Field(default=None, description='Новый английский Markdown-текст: полноценная локализация с полезным оригинальным содержимым, структурой, естественными английскими запросами и внутренними ссылками; пустая строка очищает текст.')
    seo_title_en: str | None = Field(default=None, max_length=255, description='Новый английский SEO title, приоритетный для Google: уникальный, точный, с основным английским запросом ближе к началу; 50–60 символов — мягкий ориентир. Пустая строка возвращает fallback на title_en.')
    seo_description_en: str | None = Field(default=None, description='Новое английское meta description, приоритетное для Google: search intent, конкретная польза и естественный язык без clickbait; 140–160 символов — мягкий ориентир. Пустая строка возвращает fallback на description_en.')
    seo_keywords_en: str | None = Field(default=None, max_length=255, description='Новые английские SEO keywords; Google игнорирует meta keywords, поэтому не нагромождайте запросы. Пустая строка очищает поле.')
    canonical_en: AnyHttpUrl | None = Field(default=None, description='Новый canonical URL английской версии, только для предпочтительного адреса дубля; не указывайте русскую версию. null возвращает self-canonical, пропуск сохраняет значение.')
    og_title_en: str | None = Field(default=None, max_length=255, description='Новый английский Open Graph title для превью; пустая строка возвращает fallback на title_en.')
    og_description_en: str | None = Field(default=None, description='Новое английское Open Graph description для превью с конкретной пользой; пустая строка возвращает fallback на description_en.')


class MaterialDeleteInput(InputModel):
    material_id: int = Field(gt=0, description='ID материала, который нужно мягко удалить.')


class MaterialRestoreInput(InputModel):
    material_id: int = Field(gt=0, description='ID ранее мягко удалённого материала.')


class ImageTicketCreateInput(InputModel):
    """Пустой объект {}. Не передавайте title, filename, file_size, байты или base64: заголовок и файл пользователь указывает позже в веб-форме."""


class ImageTicketGetInput(InputModel):
    ticket_id: UUID = Field(description='UUID из поля ticket_id ответа image_upload_ticket_create. Это НЕ числовой image_id и НЕ ЧПУ изображения.')


class ImageListInput(InputModel):
    query: str = Field(default='', description='Необязательная подстрока для поиска по заголовку, ЧПУ, alt-тексту и исходному имени файла.')
    limit: int = Field(default=20, ge=1, le=100, description='Максимальное число изображений в ответе, от 1 до 100.')
    offset: int = Field(default=0, ge=0, description='Сколько записей пропустить для постраничного обхода.')


class ImageGetInput(InputModel):
    image_id: int = Field(gt=0, description='Числовой ID изображения из image_list или из поля image_id тикета со status=used. Не передавайте UUID ticket_id.')


class ImageUpdateInput(InputModel):
    image_id: int = Field(gt=0, description='Числовой ID существующего изображения, не UUID тикета. Запись можно найти через image_list.')
    title: str | None = Field(default=None, min_length=1, max_length=255, description='Новый заголовок. ЧПУ и URL файла намеренно остаются прежними, чтобы не ломать публикации.')
    alt_text: str | None = Field(default=None, max_length=255, description='Новый alt-текст: кратко и точно опишите содержимое и функцию значимого изображения на языке материала, с естественным ключевым словом только при уместности и без перечисления запросов. Пустая строка очищает поле; пропуск сохраняет значение.')


class ImageDeleteInput(InputModel):
    image_id: int = Field(gt=0, description='Числовой ID изображения, не UUID тикета. Удаление записи и WebP-файла необратимо.')


class ToolError(Exception):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_model: type[InputModel]
    handler: Callable[[Any, Any], dict]


TOOLS = {}


SEO_GUIDANCE = (
    'SEO-ОПТИМИЗАЦИЯ: вы можете улучшать все доступные поля материала, влияющие на поисковую выдачу: title, description, text, humanurl, show_toc, '
    'cover_alt, seo_title, seo_description, seo_keywords, canonical_url, robots, og_title, og_description, их английские аналоги с _en и is_published_en; '
    'alt-текст обложки меняйте через cover_alt и cover_alt_en в material_create/material_update, alt-тексты остальных изображений — через image_update. Для существующего материала сначала вызовите material_get, определите тему, поисковый интент, '
    'целевую аудиторию и недостатки, затем меняйте через material_update только обоснованные поля и сообщайте пользователю, что и почему улучшено. '
    'ПРИОРИТЕТ ПОИСКОВИКОВ: для Яндекса в первую очередь и наиболее тщательно оптимизируйте русские поля, для Google — английские поля _en. '
    'Это приоритет, а не запрет оптимизировать другую опубликованную языковую версию. Русский и английский тексты должны быть самостоятельными '
    'качественными локализациями под поисковый интент соответствующей аудитории, а не дословной подстановкой перевода. '
    'Применяйте современные белые on-page SEO-методы: полезность, оригинальность и полнота ответа на интент, точные факты и признаки E-E-A-T, '
    'логичная иерархия заголовков, естественные основные и дополнительные запросы, синонимы и термины темы, читаемость, содержательные внутренние '
    'ссылки, оглавление для длинных текстов и информативные alt у значимых изображений. Не используйте переспам, скрытый текст, дорвеи, clickbait, '
    'выдуманные факты и механическое наполнение ключевыми словами; не обещайте гарантированных позиций. '
    'SEO title и description делайте уникальными, точными и привлекательными; 50–60 и 140–160 символов соответственно — лишь мягкие ориентиры. '
    'ЧПУ должно быть коротким и описательным, но не меняйте уже опубликованный URL без крайней необходимости: автоматический редирект не создаётся. '
    'Пустые canonical дают self-canonical; явный canonical нужен только для предпочтительного адреса дубля и не должен связывать разные языки. '
    'Для полезных публичных страниц обычно подходит пустой robots или index,follow; noindex исключает страницу из выдачи и sitemap. '
    'meta keywords не считайте значимым фактором: Google его игнорирует. Open Graph улучшает превью ссылок, а не ранжирование напрямую. '
    'Hreflang, self-canonical по умолчанию и JSON-LD Article сайт формирует сам. Обложка назначается через cover_image_id в material_update; og_image эти инструменты не изменяют. '
)


def tool(name, description, input_model):
    def decorator(function):
        TOOLS[name] = Tool(name, description, input_model, function)
        return function
    return decorator


def validation_messages(exc):
    return {field: [str(message) for message in messages] for field, messages in exc.message_dict.items()}


def save_validated(item):
    try:
        item.full_clean()
    except ValidationError as exc:
        raise ToolError('Материал не прошёл проверку полей.', validation_messages(exc)) from exc
    item.save()
    return item


def serialize_item(item, include_text=True):
    result = {
        'id': item.pk,
        'title': item.title,
        'humanurl': item.url_slug,
        'description': item.description,
        'show_toc': item.show_toc,
        'url': item.get_absolute_url(),
        'cover_url': item.cover.url if item.cover else None,
        'cover_alt': item.cover_alt,
        'seo_title': item.seo_title,
        'seo_description': item.seo_description,
        'seo_keywords': item.seo_keywords,
        'canonical_url': item.canonical_url,
        'robots': item.robots,
        'og_title': item.og_title,
        'og_description': item.og_description,
        'og_image_url': item.og_image.url if item.og_image else None,
        'is_published_en': item.is_published_en,
        'title_en': item.title_en,
        'humanurl_en': item.url_slug_en,
        'description_en': item.description_en,
        'cover_alt_en': item.cover_alt_en,
        'url_en': item.get_absolute_url_en() if item.is_published_en else None,
        'seo_title_en': item.seo_title_en,
        'seo_description_en': item.seo_description_en,
        'seo_keywords_en': item.seo_keywords_en,
        'canonical_en': item.canonical_en,
        'og_title_en': item.og_title_en,
        'og_description_en': item.og_description_en,
        'is_deleted': item.is_deleted,
        'deleted_at': item.deleted_at.isoformat() if item.deleted_at else None,
        'created_at': item.created_at.isoformat(),
    }
    if include_text:
        result['text'] = item.text
        result['text_en'] = item.text_en
    return result


def serialize_image(image):
    return {
        'id': image.pk,
        'title': image.title,
        'slug': image.slug,
        'alt_text': image.alt_text,
        'url': image.file.url,
        'markdown': f'![{image.alt_text}]({image.file.url})',
        'mime_type': 'image/webp',
        'width': image.width,
        'height': image.height,
        'file_size': image.file_size,
        'sha256': image.sha256,
        'original_filename': image.original_filename,
        'original_mime_type': image.original_mime_type,
        'original_size': image.original_size,
        'original_width': image.original_width,
        'original_height': image.original_height,
        'original_sha256': image.original_sha256,
        'uploaded_by': image.uploaded_by.email,
        'created_at': image.created_at.isoformat(),
        'updated_at': image.updated_at.isoformat(),
    }


def serialize_ticket(ticket):
    image = getattr(ticket, 'image', None)
    if ticket.used_at is not None:
        status = 'used'
    elif ticket.is_expired:
        status = 'expired'
    else:
        status = 'active'
    return {
        'ticket_id': str(ticket.pk),
        'upload_url': reverse('mcp_image_upload', kwargs={'ticket_id': ticket.pk}),
        'title': ticket.title or None,
        'filename': ticket.original_filename or None,
        'file_size': ticket.expected_size,
        'status': status,
        'created_at': ticket.created_at.isoformat(),
        'expires_at': ticket.expires_at.isoformat(),
        'used_at': ticket.used_at.isoformat() if ticket.used_at else None,
        'image_id': image.pk if image else None,
    }


def get_material(material_id):
    item = Item.objects.filter(pk=material_id).first()
    if item is None:
        raise ToolError(f'Материал с ID {material_id} не найден.')
    return item


def get_image(image_id):
    image = MCPImage.objects.select_related('uploaded_by').filter(pk=image_id).first()
    if image is None:
        raise ToolError(f'Изображение с ID {image_id} не найдено.')
    return image


@tool(
    'material_list',
    'Возвращает постраничный список материалов с русскими и английскими метаданными и SEO, но без полей text и text_en с Markdown. Используйте для поиска кандидатов на SEO-аудит: сравнивайте уникальность заголовков и описаний, полноту русских и английских полей, canonical и robots; затем читайте выбранную запись через material_get. query ищет сразу в переводах, limit и offset обходят большую базу. Мягко удалённые записи по умолчанию скрыты; include_deleted=true нужен только для восстановления или административного анализа. url_en присутствует только у опубликованного английского перевода.',
    MaterialListInput,
)
def material_list(data, user):
    items = Item.objects.all()
    if not data.include_deleted:
        items = items.filter(is_deleted=False)
    if data.query:
        items = items.filter(
            Q(title__icontains=data.query)
            | Q(description__icontains=data.query)
            | Q(title_en__icontains=data.query)
            | Q(description_en__icontains=data.query)
        )
    total = items.count()
    selected = list(items[data.offset:data.offset + data.limit])
    return {'items': [serialize_item(item, include_text=False) for item in selected], 'total': total, 'limit': data.limit, 'offset': data.offset}


@tool(
    'material_get',
    'Читает один материал по числовому material_id или по humanurl; нужно передать ровно один идентификатор. Это обязательный первый шаг SEO-аудита существующей записи: проанализируйте оба текста, интент, заголовки, описания, ЧПУ, canonical, robots и Open Graph перед material_update. При поиске по ЧПУ language=ru использует humanurl, language=en — humanurl_en. Возвращает оба Markdown-текста, относительные URL, переводы, все доступные SEO/Open Graph-поля и признаки публикации и удаления. url_en равен null у неопубликованной английской версии. Работает и с удалёнными записями для проверки перед восстановлением.',
    MaterialGetInput,
)
def material_get(data, user):
    if data.material_id is not None:
        item = get_material(data.material_id)
    elif data.language == 'en':
        item = Item.objects.filter(humanurl_en=data.humanurl).first()
        if item is None:
            item = next((candidate for candidate in Item.objects.filter(humanurl_en__isnull=True) if candidate.url_slug_en == data.humanurl), None)
        if item is None:
            raise ToolError(f'Материал с английским ЧПУ «{data.humanurl}» не найден.')
    else:
        item = Item.objects.filter(humanurl=data.humanurl).first()
        if item is None:
            item = next((candidate for candidate in Item.objects.filter(humanurl__isnull=True) if candidate.url_slug == data.humanurl), None)
        if item is None:
            raise ToolError(f'Материал с ЧПУ «{data.humanurl}» не найден.')
    return serialize_item(item)


@tool(
    'material_create',
    'Создаёт новый материал. Обязательны русские title и description; text и text_en принимают Markdown. Если humanurl или humanurl_en не заданы, адрес строится из заголовка с транслитерацией и устранением дублей. Английская версия доступна по /en/ только при is_published_en=true; для неё обязательны title_en и description_en, русские значения не подставляются. Поддерживаются show_toc и SEO/Open Graph-поля обоих языков. Файловые обложки инструмент не меняет; изображения сначала загружайте через image_upload_ticket_create. ' + SEO_GUIDANCE,
    MaterialCreateInput,
)
def material_create(data, user):
    values = data.model_dump(exclude={'canonical_url', 'canonical_en'})
    values['canonical_url'] = str(data.canonical_url) if data.canonical_url else ''
    values['canonical_en'] = str(data.canonical_en) if data.canonical_en else ''
    values['robots'] = data.robots or ''
    if not values.get('humanurl'):
        values['humanurl'] = None
    if not values.get('humanurl_en'):
        values['humanurl_en'] = None
    item = Item(**values)
    if item.humanurl:
        item.humanurl = build_unique_humanurl(item.humanurl)
    if item.humanurl_en:
        item.humanurl_en = build_unique_humanurl_en(item.humanurl_en)
    save_validated(item)
    return serialize_item(item)


@tool(
    'material_update',
    'Частично обновляет материал по material_id: изменяются только явно переданные поля. Это основной инструмент SEO-оптимизации существующего материала после предварительного material_get. Поддерживаются русские и английские заголовки, описания, Markdown, ЧПУ, оглавление, публикация перевода и SEO/Open Graph-поля. Чтобы назначить обложку, передайте cover_image_id с числовым ID из image_get или image_list: файл не копируется, обложка напрямую ссылается на WebP MCP-изображения, поэтому его удаление через image_delete сломает обложку материала. cover_image_id=null убирает обложку, пропуск сохраняет её; другие файлы не изменяются. Пустая строка очищает необязательное текстовое поле. canonical_url, canonical_en и robots сбрасываются через null. is_published_en=false отключает только английский URL и удаляет его из sitemap, не удаляя перевод. После изменения возвращается вся запись; мягкое удаление и восстановление выполняются отдельными инструментами. ' + SEO_GUIDANCE,
    MaterialUpdateInput,
)
def material_update(data, user):
    item = get_material(data.material_id)
    values = data.model_dump(exclude_unset=True, exclude={'material_id', 'cover_image_id', 'canonical_url', 'canonical_en'})
    if 'cover_image_id' in data.model_fields_set:
        if data.cover_image_id is None:
            item.cover = None
        else:
            image = get_image(data.cover_image_id)
            item.cover = image.file.name
    if 'canonical_url' in data.model_fields_set:
        values['canonical_url'] = str(data.canonical_url) if data.canonical_url else ''
    if 'canonical_en' in data.model_fields_set:
        values['canonical_en'] = str(data.canonical_en) if data.canonical_en else ''
    if 'robots' in values and values['robots'] is None:
        values['robots'] = ''
    if 'humanurl' in values and not values['humanurl']:
        values['humanurl'] = None
    if 'humanurl_en' in values and not values['humanurl_en']:
        values['humanurl_en'] = None
    if values.get('humanurl_en'):
        values['humanurl_en'] = build_unique_humanurl_en(values['humanurl_en'], exclude_pk=item.pk)
    for field, value in values.items():
        setattr(item, field, value)
    save_validated(item)
    return serialize_item(item)


@tool(
    'material_delete',
    'Мягко удаляет материал: запись, Markdown и файлы остаются в базе и хранилище, но анонимные посетители перестают видеть материал в списке и получают 404 на его странице. Операция идемпотентна. Это не физическое удаление; для возврата публикации используйте material_restore с тем же ID.',
    MaterialDeleteInput,
)
def material_delete(data, user):
    item = get_material(data.material_id)
    if not item.is_deleted:
        item.is_deleted = True
        item.deleted_at = timezone.now()
        item.save(update_fields=['is_deleted', 'deleted_at'])
    return {'item': serialize_item(item), 'message': 'Материал мягко удалён и может быть восстановлен.'}


@tool(
    'material_restore',
    'Восстанавливает ранее мягко удалённый материал по material_id, очищая признак и дату удаления. Дата публикации created_at обновляется до текущего момента; заголовок, ЧПУ, текст и SEO остаются без изменений. Операция идемпотентна: повторный вызов для активной записи просто возвращает её текущее состояние. Публичный URL восстановленной публикации возвращается в ответе.',
    MaterialRestoreInput,
)
def material_restore(data, user):
    item = get_material(data.material_id)
    if item.is_deleted:
        item.is_deleted = False
        item.deleted_at = None
        item.created_at = timezone.now()
        item.save(update_fields=['is_deleted', 'deleted_at', 'created_at'])
    return {'item': serialize_item(item), 'message': 'Материал опубликован снова.'}


@tool(
    'image_upload_ticket_create',
    'НАЗНАЧЕНИЕ: первый шаг только для загрузки НОВОГО изображения. ВЫЗОВ: arguments={} без title, filename, file_size, байтов и base64. РЕЗУЛЬТАТ: ticket_id (UUID), относительный upload_url, expires_at, status=active и image_id=null; изображение ещё НЕ загружено. ОБЯЗАТЕЛЬНОЕ ДЕЙСТВИЕ: покажите пользователю upload_url как ссылку, добавив схему и хост MCP endpoint, и попросите открыть её в браузере под учётной записью владельца тикета, ввести заголовок и выбрать JPEG, PNG или WebP. Не отправляйте HTTP PUT/POST или multipart на upload_url от имени ИИ. СЛЕДУЮЩИЙ ШАГ: только после подтверждения пользователя вызовите image_upload_ticket_get с ticket_id. Не создавайте второй тикет для той же загрузки, пока первый active. Тикет действует 10 минут; успешная форма делает его used и сохраняет WebP шириной не более 416 px.',
    ImageTicketCreateInput,
)
def image_upload_ticket_create(data, user):
    ticket = MCPUploadTicket.objects.create(user=user)
    result = serialize_ticket(ticket)
    result.update({
        'method': 'web_form',
        'instructions': 'Покажите пользователю upload_url: он открывает её в браузере под учётной записью владельца тикета, вводит title и выбирает файл. После его подтверждения вызовите image_upload_ticket_get с ticket_id; при status=used вызовите image_get с image_id.',
        'max_width': settings.MCP_IMAGE_MAX_WIDTH,
        'output_format': 'image/webp',
    })
    return result


@tool(
    'image_upload_ticket_get',
    'НАЗНАЧЕНИЕ: проверить результат веб-формы после image_upload_ticket_create, особенно после подтверждения пользователя. ВЫЗОВ: {"ticket_id":"<UUID из ticket_id>"}; не используйте image_id или slug. РЕШЕНИЕ ПО РЕЗУЛЬТАТУ: status=active означает, что файл ещё не сохранён — покажите пользователю тот же upload_url, дождитесь формы и не создавайте новый тикет; status=expired означает, что ссылка недействительна — вызовите image_upload_ticket_create для нового тикета; status=used означает успех — обязательно возьмите числовое поле image_id и вызовите image_get для URL и Markdown. До used поля title, filename, file_size и image_id могут быть null. Инструмент ничего не загружает и не изменяет.',
    ImageTicketGetInput,
)
def image_upload_ticket_get(data, user):
    ticket = MCPUploadTicket.objects.filter(id=data.ticket_id, user=user).first()
    if ticket is None:
        raise ToolError('Тикет не найден, имеет неверный UUID или принадлежит другому администратору.')
    return serialize_ticket(ticket)


@tool(
    'image_list',
    'НАЗНАЧЕНИЕ: найти УЖЕ ЗАГРУЖЕННЫЕ изображения в общем каталоге администраторов, например перед повторным использованием, обновлением или удалением. Не используйте list для создания загрузки или определения статуса тикета: для этого нужны image_upload_ticket_create и image_upload_ticket_get. ВЫЗОВ: arguments={} возвращает первые 20 записей; query ищет по title, slug, alt_text и исходному имени; limit от 1 до 100 и offset от 0 управляют страницами. РЕЗУЛЬТАТ: images, total, limit, offset. В каждом элементе есть числовой id, title, slug, url, markdown, alt_text, размеры и метаданные. Используйте id как image_id в image_get, image_update или image_delete; total помогает решить, нужен ли следующий offset.',
    ImageListInput,
)
def image_list(data, user):
    images = MCPImage.objects.select_related('uploaded_by').all()
    if data.query:
        images = images.filter(
            Q(title__icontains=data.query)
            | Q(slug__icontains=data.query)
            | Q(alt_text__icontains=data.query)
            | Q(original_filename__icontains=data.query)
        )
    total = images.count()
    selected = list(images[data.offset:data.offset + data.limit])
    return {'images': [serialize_image(image) for image in selected], 'total': total, 'limit': data.limit, 'offset': data.offset}


@tool(
    'image_get',
    'НАЗНАЧЕНИЕ: получить готовую ссылку и метаданные УЖЕ СУЩЕСТВУЮЩЕГО изображения. ПРЕДУСЛОВИЕ: нужен числовой image_id из image_list или из тикета со status=used; UUID ticket_id не подходит. ВЫЗОВ: {"image_id":123}. РЕЗУЛЬТАТ: title, slug, alt_text, относительный url WebP, готовое поле markdown, размеры и контрольные суммы. ДЛЯ ПУБЛИКАЦИИ: вставьте значение markdown без перекодирования в text через material_create или material_update; url относится к тому же сайту. Не считайте вызов image_get загрузкой файла: он только читает запись и не возвращает байты изображения.',
    ImageGetInput,
)
def image_get(data, user):
    return serialize_image(get_image(data.image_id))


@tool(
    'image_update',
    'НАЗНАЧЕНИЕ: изменить только метаданные существующего изображения, а не загрузить или заменить файл. ВЫЗОВ: обязательный числовой image_id плюс хотя бы одно поле title или alt_text, например {"image_id":123,"alt_text":"Схема обработки заказа"}. Не переданные поля сохраняются; пустой alt_text очищается. ЧПУ и URL намеренно НЕ меняются даже при новом title, поэтому старые ссылки не ломаются. РЕЗУЛЬТАТ: обновлённые метаданные и новое поле markdown — используйте его для новых вставок в материалы. Для замены изображения создайте новую загрузку через image_upload_ticket_create; для удаления файла используйте image_delete.',
    ImageUpdateInput,
)
def image_update(data, user):
    image = get_image(data.image_id)
    for field in ('title', 'alt_text'):
        if field in data.model_fields_set:
            value = getattr(data, field)
            if value is not None:
                setattr(image, field, value)
    try:
        image.full_clean()
    except ValidationError as exc:
        raise ToolError('Метаданные изображения не прошли проверку.', validation_messages(exc)) from exc
    image.save(update_fields=['title', 'alt_text', 'updated_at'])
    return serialize_image(image)


@tool(
    'image_delete',
    'ОПАСНАЯ ОПЕРАЦИЯ: безвозвратно удалить запись и WebP-файл существующего изображения. Вызывайте только по явной просьбе и после подтверждения пользователя. ВЫЗОВ: {"image_id":123} с числовым ID из image_list/image_get, не с UUID тикета. ПЕРЕД ВЫЗОВОМ: предупредите, что опубликованные Markdown-ссылки на url перестанут работать, и по возможности найдите такие материалы через material_list. Если изображение назначено обложкой материала через cover_image_id, обложка тоже сломается: файл не копируется, а ссылается на этот WebP. Это НЕ мягкое удаление: восстановить запись или файл нельзя, повторно использовать тикет тоже нельзя. РЕЗУЛЬТАТ: id, title, удалённый url и предупреждение. Не используйте image_delete для замены метаданных или удаления материала.',
    ImageDeleteInput,
)
def image_delete(data, user):
    image = get_image(data.image_id)
    result = {'id': image.pk, 'title': image.title, 'url': image.file.url}
    storage = image.file.storage
    filename = image.file.name
    image.delete()
    storage.delete(filename)
    result['message'] = 'Изображение и файл удалены безвозвратно. Обновите Markdown-материалы, которые ссылались на этот URL.'
    return result


def tool_definitions():
    return [
        {
            'name': item.name,
            'description': item.description,
            'inputSchema': item.input_model.model_json_schema(),
        }
        for item in TOOLS.values()
    ]


def call_tool(name, arguments, user):
    item = TOOLS[name]
    data = item.input_model.model_validate(arguments)
    result = item.handler(data, user)
    if isinstance(result, Item):
        result = serialize_item(result)
    return {
        'content': [{'type': 'text', 'text': json.dumps(result, ensure_ascii=False, indent=2)}],
        'structuredContent': result,
        'isError': False,
    }
