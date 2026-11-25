import hashlib
import io
import warnings
from dataclasses import dataclass

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError

from aboard.models import MCPImage, MCPUploadTicket, build_unique_image_slug


ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP'}


class ImageUploadError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class PreparedImage:
    content: bytes
    original_mime_type: str
    original_size: int
    original_width: int
    original_height: int
    original_sha256: str
    file_size: int
    width: int
    height: int
    sha256: str


def prepare_image(data):
    if not data:
        raise ImageUploadError(_('Файл изображения пуст.'))
    if len(data) > settings.MCP_IMAGE_MAX_UPLOAD_BYTES:
        raise ImageUploadError(_('Размер файла превышает настроенный предел.'), 413)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                if source.format not in ALLOWED_FORMATS:
                    raise ImageUploadError(_('Поддерживаются только JPEG, PNG и WebP.'), 415)
                if getattr(source, 'is_animated', False):
                    raise ImageUploadError(_('Анимированные изображения не поддерживаются.'), 415)
                source.load()
                original_mime_type = Image.MIME.get(source.format, 'application/octet-stream')
                image = ImageOps.exif_transpose(source)
                original_width, original_height = image.size
                if image.width > settings.MCP_IMAGE_MAX_WIDTH:
                    height = round(image.height * settings.MCP_IMAGE_MAX_WIDTH / image.width)
                    image = image.resize((settings.MCP_IMAGE_MAX_WIDTH, max(1, height)), Image.Resampling.LANCZOS)
                if image.mode in {'RGBA', 'LA'} or (image.mode == 'P' and 'transparency' in image.info):
                    image = image.convert('RGBA')
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                output = io.BytesIO()
                image.save(output, format='WEBP', quality=82, method=6)
    except ImageUploadError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageUploadError(_('Не удалось прочитать изображение или оно слишком велико.'), 415) from exc

    content = output.getvalue()
    return PreparedImage(
        content=content,
        original_mime_type=original_mime_type,
        original_size=len(data),
        original_width=original_width,
        original_height=original_height,
        original_sha256=hashlib.sha256(data).hexdigest(),
        file_size=len(content),
        width=image.width,
        height=image.height,
        sha256=hashlib.sha256(content).hexdigest(),
    )


def upload_ticket_image(ticket_id, user, data, title, original_filename):
    title = title.strip()
    original_filename = original_filename.replace('\\', '/').rsplit('/', 1)[-1].strip()
    if not title or len(title) > 255:
        raise ImageUploadError(_('Укажите заголовок длиной от 1 до 255 символов.'))
    if not original_filename or len(original_filename) > 255:
        raise ImageUploadError(_('Укажите имя файла длиной от 1 до 255 символов.'))
    prepared = prepare_image(data)
    with transaction.atomic():
        ticket = MCPUploadTicket.objects.select_for_update().filter(id=ticket_id, user=user).first()
        if ticket is None:
            raise ImageUploadError(_('Тикет не найден или принадлежит другому администратору.'), 404)
        if ticket.used_at is not None:
            raise ImageUploadError(_('Тикет уже использован. Создайте новый тикет.'), 409)
        if ticket.expires_at <= timezone.now():
            raise ImageUploadError(_('Срок действия тикета истёк. Создайте новый тикет.'), 410)

        image = MCPImage(
            ticket=ticket,
            uploaded_by=user,
            title=title,
            slug=build_unique_image_slug(title),
            alt_text=title,
            original_filename=original_filename,
            original_mime_type=prepared.original_mime_type,
            original_size=prepared.original_size,
            original_width=prepared.original_width,
            original_height=prepared.original_height,
            original_sha256=prepared.original_sha256,
            file_size=prepared.file_size,
            width=prepared.width,
            height=prepared.height,
            sha256=prepared.sha256,
        )
        try:
            image.file.save(f'{image.slug}.webp', ContentFile(prepared.content), save=False)
            image.save()
            ticket.title = title
            ticket.original_filename = original_filename
            ticket.expected_size = len(data)
            ticket.used_at = timezone.now()
            ticket.save(update_fields=['title', 'original_filename', 'expected_size', 'used_at'])
        except Exception:
            if image.file:
                image.file.delete(save=False)
            raise
    return image
