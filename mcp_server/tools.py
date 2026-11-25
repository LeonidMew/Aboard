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
    title: str = Field(min_length=1, max_length=255, description='Обязательный заголовок материала.')
    description: str = Field(min_length=1, max_length=500, description='Обязательное краткое описание для карточки и метаданных.')
    text: str = Field(default='', description='Полный текст в Markdown. HTML внутри Markdown не санитизируется, поэтому помещайте только доверенное содержимое.')
    humanurl: str | None = Field(default=None, max_length=255, description='Желаемое ЧПУ без слешей. Если опущено или пусто, формируется из заголовка; русские буквы транслитерируются, конфликты получают числовой суффикс.')
    show_toc: bool = Field(default=False, description='Показывать ли автоматическое оглавление Markdown на странице материала.')
    seo_title: str = Field(default='', max_length=255, description='Необязательный отдельный SEO title; пустая строка означает использование обычного заголовка.')
    seo_description: str = Field(default='', description='Необязательное SEO description.')
    seo_keywords: str = Field(default='', max_length=255, description='Необязательные ключевые слова через запятую.')
    canonical_url: AnyHttpUrl | None = Field(default=None, description='Необязательный абсолютный canonical URL, начинающийся с http:// или https://.')
    robots: Literal['index,follow', 'noindex,follow', 'index,nofollow', 'noindex,nofollow'] | None = Field(default=None, description='Необязательное содержимое meta robots; null или пропуск оставляет поле пустым.')
    og_title: str = Field(default='', max_length=255, description='Необязательный заголовок Open Graph.')
    og_description: str = Field(default='', description='Необязательное описание Open Graph.')
    is_published_en: bool = Field(default=False, description='Публикует английскую версию по /en/. Для публикации обязательны title_en и description_en; русский текст не используется как перевод.')
    title_en: str = Field(default='', max_length=255, description='Английский заголовок материала.')
    humanurl_en: str | None = Field(default=None, max_length=255, description='Английское ЧПУ без слешей. Если пусто, формируется из title_en с устранением дублей среди английских адресов.')
    description_en: str = Field(default='', max_length=500, description='Английское краткое описание для карточки и метаданных.')
    text_en: str = Field(default='', description='Английский полный текст в Markdown.')
    seo_title_en: str = Field(default='', max_length=255, description='Английский SEO title; пустая строка означает использование title_en.')
    seo_description_en: str = Field(default='', description='Английское SEO description.')
    seo_keywords_en: str = Field(default='', max_length=255, description='Английские ключевые слова через запятую.')
    canonical_en: AnyHttpUrl | None = Field(default=None, description='Необязательный абсолютный canonical URL английской версии.')
    og_title_en: str = Field(default='', max_length=255, description='Английский заголовок Open Graph.')
    og_description_en: str = Field(default='', description='Английское описание Open Graph.')


class MaterialUpdateInput(InputModel):
    material_id: int = Field(gt=0, description='ID существующего материала.')
    title: str | None = Field(default=None, min_length=1, max_length=255, description='Новый заголовок. Опустите поле, чтобы не менять его.')
    description: str | None = Field(default=None, min_length=1, max_length=500, description='Новое краткое описание.')
    text: str | None = Field(default=None, description='Новый полный Markdown-текст; пустая строка очищает текст.')
    humanurl: str | None = Field(default=None, max_length=255, description='Новое ЧПУ. Пустая строка или null сбрасывает его на автоматический адрес по заголовку. Опущенное поле не меняет адрес.')
    show_toc: bool | None = Field(default=None, description='Новое значение показа оглавления.')
    seo_title: str | None = Field(default=None, max_length=255, description='Новый SEO title; пустая строка очищает поле.')
    seo_description: str | None = Field(default=None, description='Новое SEO description; пустая строка очищает поле.')
    seo_keywords: str | None = Field(default=None, max_length=255, description='Новые SEO keywords; пустая строка очищает поле.')
    canonical_url: AnyHttpUrl | None = Field(default=None, description='Новый canonical URL. null сбрасывает поле, пропуск сохраняет прежнее значение.')
    robots: Literal['index,follow', 'noindex,follow', 'index,nofollow', 'noindex,nofollow'] | None = Field(default=None, description='Новое meta robots. null сбрасывает поле, пропуск сохраняет прежнее значение.')
    og_title: str | None = Field(default=None, max_length=255, description='Новый Open Graph title; пустая строка очищает поле.')
    og_description: str | None = Field(default=None, description='Новое Open Graph description; пустая строка очищает поле.')
    is_published_en: bool | None = Field(default=None, description='Включает или снимает публикацию английской версии. При включении обязательны title_en и description_en.')
    title_en: str | None = Field(default=None, max_length=255, description='Новый английский заголовок; пустая строка очищает поле.')
    humanurl_en: str | None = Field(default=None, max_length=255, description='Новое английское ЧПУ. Пустая строка или null сбрасывает его на автоматический адрес по title_en; пропуск сохраняет адрес.')
    description_en: str | None = Field(default=None, max_length=500, description='Новое английское краткое описание; пустая строка очищает поле.')
    text_en: str | None = Field(default=None, description='Новый английский Markdown-текст; пустая строка очищает текст.')
    seo_title_en: str | None = Field(default=None, max_length=255, description='Новый английский SEO title; пустая строка очищает поле.')
    seo_description_en: str | None = Field(default=None, description='Новое английское SEO description; пустая строка очищает поле.')
    seo_keywords_en: str | None = Field(default=None, max_length=255, description='Новые английские SEO keywords; пустая строка очищает поле.')
    canonical_en: AnyHttpUrl | None = Field(default=None, description='Новый canonical URL английской версии. null сбрасывает поле, пропуск сохраняет значение.')
    og_title_en: str | None = Field(default=None, max_length=255, description='Новый английский Open Graph title; пустая строка очищает поле.')
    og_description_en: str | None = Field(default=None, description='Новое английское Open Graph description; пустая строка очищает поле.')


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
    alt_text: str | None = Field(default=None, max_length=255, description='Новый alt-текст; пустая строка очищает его. Опущенное поле сохраняет прежнее значение.')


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
    'Возвращает постраничный список материалов с русскими и английскими метаданными и SEO, но без полей text и text_en с Markdown. Используйте query для поиска сразу в переводах, limit и offset для обхода большой базы. Мягко удалённые записи по умолчанию скрыты; include_deleted=true нужен только для последующего восстановления или административного анализа. url_en присутствует только у опубликованного английского перевода. Для получения текстов и чтения одной известной записи используйте material_get.',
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
    'Читает один материал по числовому material_id или по humanurl; нужно передать ровно один из этих идентификаторов. При поиске по ЧПУ language=ru использует humanurl, а language=en — humanurl_en. Возвращает оба Markdown-текста, публичные относительные URL, переводы, SEO/Open Graph-поля и признаки публикации и мягкого удаления. url_en равен null, если английская версия не опубликована. Инструмент работает и с удалёнными записями, чтобы администратор мог проверить их перед восстановлением.',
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
    'Создаёт новый материал. Обязательны русские title и description; text и text_en принимают Markdown. Если humanurl или humanurl_en не заданы, соответствующий адрес автоматически строится из заголовка с транслитерацией и устранением дублей. Английская версия доступна по /en/ только при is_published_en=true; для неё обязательны title_en и description_en, русские значения не подставляются. Поддерживаются show_toc и SEO/Open Graph-поля обоих языков. Файловые обложки инструмент не меняет; изображения сначала загружайте через image_upload_ticket_create.',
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
    'Частично обновляет материал по material_id: изменяются только явно переданные поля. Поддерживаются русские и английские заголовки, описания, Markdown, ЧПУ, оглавление, публикация перевода и SEO/Open Graph-поля; обложки и файлы не изменяются. Пустая строка очищает необязательное текстовое поле. canonical_url, canonical_en и robots сбрасываются через null. is_published_en=false отключает только английский URL и удаляет его из sitemap, не удаляя перевод. После изменения возвращается вся запись; мягкое удаление и восстановление выполняются отдельными инструментами.',
    MaterialUpdateInput,
)
def material_update(data, user):
    item = get_material(data.material_id)
    values = data.model_dump(exclude_unset=True, exclude={'material_id', 'canonical_url', 'canonical_en'})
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
    'Восстанавливает ранее мягко удалённый материал по material_id, очищая признак и дату удаления. Заголовок, ЧПУ, текст и SEO остаются без изменений. Операция идемпотентна: повторный вызов для активной записи просто возвращает её текущее состояние. Публичный URL восстановленной публикации возвращается в ответе.',
    MaterialRestoreInput,
)
def material_restore(data, user):
    item = get_material(data.material_id)
    if item.is_deleted:
        item.is_deleted = False
        item.deleted_at = None
        item.save(update_fields=['is_deleted', 'deleted_at'])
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
    'ОПАСНАЯ ОПЕРАЦИЯ: безвозвратно удалить запись и WebP-файл существующего изображения. Вызывайте только по явной просьбе и после подтверждения пользователя. ВЫЗОВ: {"image_id":123} с числовым ID из image_list/image_get, не с UUID тикета. ПЕРЕД ВЫЗОВОМ: предупредите, что опубликованные Markdown-ссылки на url перестанут работать, и по возможности найдите такие материалы через material_list. Это НЕ мягкое удаление: восстановить запись или файл нельзя, повторно использовать тикет тоже нельзя. РЕЗУЛЬТАТ: id, title, удалённый url и предупреждение. Не используйте image_delete для замены метаданных или удаления материала.',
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
