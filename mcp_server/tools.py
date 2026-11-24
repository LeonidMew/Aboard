import json
from dataclasses import dataclass
from typing import Any, Callable, Literal
from uuid import UUID

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator

from aboard.models import (
    Item,
    MCPImage,
    MCPUploadTicket,
    build_unique_humanurl,
)


class InputModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class MaterialListInput(InputModel):
    query: str = Field(default='', description='Необязательная подстрока для поиска в заголовке и описании; регистр не учитывается.')
    include_deleted: bool = Field(default=False, description='True добавляет в выдачу мягко удалённые материалы. По умолчанию возвращаются только опубликованные.')
    limit: int = Field(default=20, ge=1, le=100, description='Максимальное число материалов в ответе, от 1 до 100.')
    offset: int = Field(default=0, ge=0, description='Сколько записей пропустить для постраничного обхода.')


class MaterialGetInput(InputModel):
    material_id: int | None = Field(default=None, gt=0, description='Числовой ID материала. Укажите либо его, либо humanurl.')
    humanurl: str | None = Field(default=None, min_length=1, max_length=255, description='ЧПУ материала без начального и конечного слеша. Укажите либо его, либо material_id.')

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


class MaterialDeleteInput(InputModel):
    material_id: int = Field(gt=0, description='ID материала, который нужно мягко удалить.')


class MaterialRestoreInput(InputModel):
    material_id: int = Field(gt=0, description='ID ранее мягко удалённого материала.')


class ImageTicketCreateInput(InputModel):
    title: str = Field(min_length=1, max_length=255, description='Обязательный человекочитаемый заголовок. Из него создаются ЧПУ файла и начальный alt-текст; русские буквы транслитерируются.')
    filename: str = Field(min_length=1, max_length=255, description='Исходное имя файла с расширением .jpg, .jpeg, .png или .webp. Путь каталога не нужен и будет отброшен.')
    file_size: int = Field(gt=0, le=settings.MCP_IMAGE_MAX_UPLOAD_BYTES, description='Точный размер исходного файла в байтах. При загрузке он сверяется с телом запроса.')


class ImageTicketGetInput(InputModel):
    ticket_id: UUID = Field(description='UUID тикета, возвращённый image_upload_ticket_create.')


class ImageListInput(InputModel):
    query: str = Field(default='', description='Необязательная подстрока для поиска по заголовку, ЧПУ, alt-тексту и исходному имени файла.')
    limit: int = Field(default=20, ge=1, le=100, description='Максимальное число изображений в ответе, от 1 до 100.')
    offset: int = Field(default=0, ge=0, description='Сколько записей пропустить для постраничного обхода.')


class ImageGetInput(InputModel):
    image_id: int = Field(gt=0, description='Числовой ID изображения из ответа загрузки или image_list.')


class ImageUpdateInput(InputModel):
    image_id: int = Field(gt=0, description='ID существующего изображения.')
    title: str | None = Field(default=None, min_length=1, max_length=255, description='Новый заголовок. ЧПУ и URL файла намеренно остаются прежними, чтобы не ломать публикации.')
    alt_text: str | None = Field(default=None, max_length=255, description='Новый alt-текст; пустая строка очищает его. Опущенное поле сохраняет прежнее значение.')


class ImageDeleteInput(InputModel):
    image_id: int = Field(gt=0, description='ID изображения, запись и WebP-файл которого нужно безвозвратно удалить.')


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


def serialize_item(item):
    return {
        'id': item.pk,
        'title': item.title,
        'humanurl': item.url_slug,
        'description': item.description,
        'text': item.text,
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
        'is_deleted': item.is_deleted,
        'deleted_at': item.deleted_at.isoformat() if item.deleted_at else None,
        'created_at': item.created_at.isoformat(),
    }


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
        'title': ticket.title,
        'filename': ticket.original_filename,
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
    'Возвращает постраничный список материалов с полными данными, включая Markdown и SEO. Используйте query для поиска, limit и offset для обхода большой базы. Мягко удалённые записи по умолчанию скрыты; include_deleted=true нужен только для последующего восстановления или административного анализа. Для чтения одной известной записи эффективнее material_get.',
    MaterialListInput,
)
def material_list(data, user):
    items = Item.objects.all()
    if not data.include_deleted:
        items = items.filter(is_deleted=False)
    if data.query:
        items = items.filter(Q(title__icontains=data.query) | Q(description__icontains=data.query))
    total = items.count()
    selected = list(items[data.offset:data.offset + data.limit])
    return {'items': [serialize_item(item) for item in selected], 'total': total, 'limit': data.limit, 'offset': data.offset}


@tool(
    'material_get',
    'Читает один материал по числовому material_id или по humanurl; нужно передать ровно один из этих идентификаторов. Возвращает текст Markdown, публичный относительный URL, SEO/Open Graph-поля и признак мягкого удаления. Инструмент работает и с удалёнными записями, чтобы администратор мог проверить их перед восстановлением.',
    MaterialGetInput,
)
def material_get(data, user):
    if data.material_id is not None:
        item = get_material(data.material_id)
    else:
        item = Item.objects.filter(humanurl=data.humanurl).first()
        if item is None:
            item = next((candidate for candidate in Item.objects.filter(humanurl__isnull=True) if candidate.url_slug == data.humanurl), None)
        if item is None:
            raise ToolError(f'Материал с ЧПУ «{data.humanurl}» не найден.')
    return serialize_item(item)


@tool(
    'material_create',
    'Создаёт новый материал. Обязательны title и description; text принимает Markdown. Если humanurl не задан, адрес автоматически строится из заголовка с транслитерацией и устранением дублей. Поддерживаются show_toc и текстовые SEO/Open Graph-поля. Файловые обложки этот инструмент не меняет; изображения для Markdown сначала загружайте через image_upload_ticket_create. Ответ содержит созданную запись, её ID и URL.',
    MaterialCreateInput,
)
def material_create(data, user):
    values = data.model_dump(exclude={'canonical_url'})
    values['canonical_url'] = str(data.canonical_url) if data.canonical_url else ''
    if not values.get('humanurl'):
        values['humanurl'] = None
    item = Item(**values)
    if item.humanurl:
        item.humanurl = build_unique_humanurl(item.humanurl)
    save_validated(item)
    return serialize_item(item)


@tool(
    'material_update',
    'Частично обновляет материал по material_id: изменяются только явно переданные поля. Поддерживаются заголовок, описание, Markdown, ЧПУ, оглавление и текстовые SEO/Open Graph-поля; обложки и файлы не изменяются. Пустая строка очищает необязательное текстовое поле. canonical_url и robots сбрасываются через null. После изменения возвращается вся запись; мягкое удаление и восстановление выполняются отдельными инструментами.',
    MaterialUpdateInput,
)
def material_update(data, user):
    item = get_material(data.material_id)
    values = data.model_dump(exclude_unset=True, exclude={'material_id', 'canonical_url'})
    if 'canonical_url' in data.model_fields_set:
        values['canonical_url'] = str(data.canonical_url) if data.canonical_url else ''
    if 'humanurl' in values and not values['humanurl']:
        values['humanurl'] = None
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
    'Первый обязательный шаг загрузки изображения. Передайте title (он станет ЧПУ и начальным alt-текстом), исходные filename и file_size. Инструмент не принимает сам файл: он возвращает одноразовый ticket_id, upload_url, срок жизни и параметры HTTP PUT. Затем отправьте исходные байты файла на upload_url с тем же Bearer API-ключом и Content-Type изображения. JPEG, PNG или WebP будет проверен, повёрнут по EXIF, уменьшен до ширины карточки не более 416 px без увеличения маленьких файлов и сохранён как WebP. После успешного PUT повторно использовать тикет нельзя.',
    ImageTicketCreateInput,
)
def image_upload_ticket_create(data, user):
    filename = data.filename.replace('\\', '/').rsplit('/', 1)[-1].strip()
    extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    if extension not in {'jpg', 'jpeg', 'png', 'webp'}:
        raise ToolError('Имя файла должно заканчиваться на .jpg, .jpeg, .png или .webp.')
    ticket = MCPUploadTicket.objects.create(
        user=user,
        title=data.title,
        original_filename=filename,
        expected_size=data.file_size,
    )
    result = serialize_ticket(ticket)
    result.update({
        'upload_url': f'/mcp/uploads/{ticket.pk}',
        'method': 'PUT',
        'headers': {
            'Authorization': 'Bearer <тот же MCP API-ключ>',
            'Content-Type': 'image/jpeg, image/png или image/webp по формату файла',
        },
        'max_width': settings.MCP_IMAGE_MAX_WIDTH,
        'output_format': 'image/webp',
    })
    return result


@tool(
    'image_upload_ticket_get',
    'Проверяет состояние собственного тикета загрузки: active (можно отправлять файл), used (файл уже сохранён) или expired (нужен новый тикет). Возвращает срок действия, ожидаемые имя и размер файла, а после успешной загрузки — image_id. Не создаёт новый тикет и не принимает байты файла.',
    ImageTicketGetInput,
)
def image_upload_ticket_get(data, user):
    ticket = MCPUploadTicket.objects.filter(id=data.ticket_id, user=user).first()
    if ticket is None:
        raise ToolError('Тикет не найден, имеет неверный UUID или принадлежит другому администратору.')
    return serialize_ticket(ticket)


@tool(
    'image_list',
    'Возвращает постраничный каталог всех загруженных через MCP изображений, независимо от того, какой администратор их загрузил. Поддерживает query, limit и offset. Для каждого файла выдаются ID, заголовок, неизменяемый ЧПУ, URL, готовая Markdown-разметка, alt-текст, размеры, MIME-типы, размеры в байтах и SHA-256 исходника и WebP. Используйте image_get для одной известной записи.',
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
    'Читает метаданные одного изображения по image_id. Возвращает публичный относительный URL WebP и готовую строку markdown вида ![alt](url), которую можно вставить в material_create или material_update. Дополнительно содержит alt-текст, ЧПУ, размеры, контрольные суммы и сведения об исходном файле; само содержимое файла не возвращается.',
    ImageGetInput,
)
def image_get(data, user):
    return serialize_image(get_image(data.image_id))


@tool(
    'image_update',
    'Обновляет title и/или alt_text изображения по image_id, изменяя только явно переданные поля. ЧПУ, имя и URL файла намеренно не пересчитываются из нового заголовка: уже вставленные в материалы ссылки должны оставаться рабочими. Сам файл и его размеры не меняются. Ответ содержит обновлённые метаданные и новую готовую Markdown-разметку.',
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
    'Безвозвратно удаляет запись изображения и его WebP-файл по image_id. Связанный тикет сохраняется как история одноразовой загрузки, но повторно использовать его нельзя. Перед вызовом проверьте материалы: URL уже вставленного в Markdown изображения после удаления перестанет работать. Восстановления нет; при случайном удалении потребуется новая загрузка исходника.',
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
