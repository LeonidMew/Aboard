import os
import hashlib
import uuid
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from .images import generate_cover_variants


def item_cover_upload(instance, filename):
    """Сохраняет файл с хешированным именем, сохраняя расширение."""
    ext = filename.split('.')[-1]
    hash_name = hashlib.sha256(filename.encode('utf-8')).hexdigest()[:16]
    return f'itemcovers/{hash_name}.{ext}'


ROBOTS_CHOICES = [
    ('index,follow', 'index, follow'),
    ('noindex,follow', 'noindex, follow'),
    ('index,nofollow', 'index, nofollow'),
    ('noindex,nofollow', 'noindex, nofollow'),
]

TRANSLITERATION_MAP = str.maketrans({
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
})
RESERVED_HUMANURLS = {'aboard', 'add', 'en', 'feedback', 'moderation', 'scale-images', 'seo'}


def transliterate_to_humanurl(value):
    value = str(value).lower().translate(TRANSLITERATION_MAP).replace('_', '-')
    humanurl = slugify(value)[:255].strip('-')
    if not humanurl:
        humanurl = 'material'
    if humanurl.isdigit() or humanurl in RESERVED_HUMANURLS:
        humanurl = f'material-{humanurl}'[:255].rstrip('-')
    return humanurl


def build_unique_humanurl(value, exclude_pk=None):
    base = transliterate_to_humanurl(value)
    items = Item.objects.exclude(pk=exclude_pk).only('humanurl', 'title')
    existing = {item.url_slug for item in items}
    if base not in existing:
        return base

    number = 2
    while True:
        suffix = f'-{number}'
        humanurl = f'{base[:255 - len(suffix)].rstrip("-")}{suffix}'
        if humanurl not in existing:
            return humanurl
        number += 1


def build_unique_humanurl_en(value, exclude_pk=None):
    base = transliterate_to_humanurl(value)
    items = Item.objects.exclude(pk=exclude_pk).only('humanurl_en', 'title_en')
    existing = {item.url_slug_en for item in items if item.humanurl_en or item.title_en}
    if base not in existing:
        return base

    number = 2
    while True:
        suffix = f'-{number}'
        humanurl = f'{base[:255 - len(suffix)].rstrip("-")}{suffix}'
        if humanurl not in existing:
            return humanurl
        number += 1


class Item(models.Model):
    title = models.CharField(_("Заголовок"), max_length=255)
    humanurl = models.SlugField(
        _("ЧПУ (адрес страницы)"),
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        help_text=_("Оставьте пустым, чтобы использовать заголовок. Русский текст автоматически транслитерируется."),
    )
    description = models.CharField(_("Описание"), max_length=500)
    cover = models.FileField(_("Обложка"), upload_to=item_cover_upload, max_length=512, blank=True, null=True)
    cover_alt = models.CharField(
        _("Alt-текст обложки"),
        max_length=255,
        blank=True,
        help_text=_("Кратко опишите изображение. Если поле пусто, используется заголовок материала."),
    )
    text = models.TextField(_("Текст"), blank=True)
    show_toc = models.BooleanField(_("Показывать оглавление"), default=False)
    seo_title = models.CharField("SEO title", max_length=255, blank=True, help_text=_("Заголовок страницы для поисковых систем."))
    seo_description = models.TextField("SEO description", blank=True, help_text=_("Краткое описание страницы для результатов поиска."))
    seo_keywords = models.CharField("SEO keywords", max_length=255, blank=True, help_text=_("Ключевые слова через запятую."))
    canonical_url = models.URLField("Canonical URL", blank=True, help_text=_("Полный предпочтительный адрес страницы, включая https://."))
    robots = models.CharField("Robots", max_length=50, blank=True, choices=ROBOTS_CHOICES)
    og_title = models.CharField("Open Graph title", max_length=255, blank=True)
    og_description = models.TextField("Open Graph description", blank=True)
    og_image = models.ImageField("Open Graph image", upload_to=item_cover_upload, blank=True, null=True, help_text=_("Рекомендуемый размер: 1200 × 630 пикселей."))
    is_published_en = models.BooleanField(_("Английская версия опубликована"), default=False, db_index=True)
    title_en = models.CharField(_("Заголовок (EN)"), max_length=255, blank=True)
    humanurl_en = models.SlugField(
        _("ЧПУ английской версии"),
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        help_text=_("Оставьте пустым, чтобы использовать английский заголовок."),
    )
    description_en = models.CharField(_("Описание (EN)"), max_length=500, blank=True)
    cover_alt_en = models.CharField(
        _("Alt-текст обложки (EN)"),
        max_length=255,
        blank=True,
        help_text=_("Кратко опишите изображение. Если поле пусто, используется заголовок материала."),
    )
    text_en = models.TextField(_("Текст (EN)"), blank=True)
    seo_title_en = models.CharField("SEO title (EN)", max_length=255, blank=True)
    seo_description_en = models.TextField("SEO description (EN)", blank=True)
    seo_keywords_en = models.CharField("SEO keywords (EN)", max_length=255, blank=True)
    canonical_en = models.URLField("Canonical URL (EN)", blank=True, help_text=_("Полный предпочтительный адрес английской страницы, включая https://."))
    og_title_en = models.CharField("Open Graph title (EN)", max_length=255, blank=True)
    og_description_en = models.TextField("Open Graph description (EN)", blank=True)
    is_deleted = models.BooleanField(_("Удалён"), default=False, db_index=True)
    deleted_at = models.DateTimeField(_("Дата удаления"), blank=True, null=True)
    created_at = models.DateTimeField(_("Дата"), default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Элемент')
        verbose_name_plural = _('Элементы')

    @property
    def url_slug(self):
        return self.humanurl or transliterate_to_humanurl(self.title)

    @property
    def url_slug_en(self):
        if self.humanurl_en:
            return self.humanurl_en
        return transliterate_to_humanurl(self.title_en) if self.title_en else None

    def get_absolute_url(self):
        return reverse('item_detail', kwargs={'humanurl': self.url_slug})

    def get_absolute_url_en(self):
        return reverse('en:item_detail', kwargs={'humanurl': self.url_slug_en})

    def clean(self):
        super().clean()
        if self.is_published_en:
            errors = {}
            if not self.title_en.strip():
                errors['title_en'] = _('Укажите английский заголовок для публикации перевода.')
            if not self.description_en.strip():
                errors['description_en'] = _('Укажите английское описание для публикации перевода.')
            if errors:
                raise ValidationError(errors)

    def save(self, *args, **kwargs):
        previous_cover_name = None
        if not self._state.adding and self.cover:
            previous_cover_name = Item.objects.filter(pk=self.pk).values_list('cover', flat=True).first()
        if self._state.adding:
            self.humanurl = build_unique_humanurl(self.humanurl or self.title, exclude_pk=self.pk)
            if self.title_en or self.humanurl_en:
                self.humanurl_en = build_unique_humanurl_en(self.humanurl_en or self.title_en, exclude_pk=self.pk)
            else:
                self.humanurl_en = None
        else:
            if self.humanurl:
                self.humanurl = transliterate_to_humanurl(self.humanurl)
            else:
                self.humanurl = None
            if self.humanurl_en:
                self.humanurl_en = transliterate_to_humanurl(self.humanurl_en)
            else:
                self.humanurl_en = None
        super().save(*args, **kwargs)
        update_fields = kwargs.get('update_fields')
        if self.cover and previous_cover_name != self.cover.name and (update_fields is None or 'cover' in update_fields):
            generate_cover_variants(self.cover)

    def __str__(self):
        return self.title


class HomePageSEO(models.Model):
    seo_title = models.CharField("SEO title", max_length=255, blank=True, help_text=_("Заголовок главной страницы для поисковых систем."))
    seo_description = models.TextField("SEO description", blank=True, help_text=_("Краткое описание главной страницы для результатов поиска."))
    seo_keywords = models.CharField("SEO keywords", max_length=255, blank=True, help_text=_("Ключевые слова через запятую."))
    canonical_url = models.URLField("Canonical URL", blank=True, help_text=_("Полный предпочтительный адрес главной страницы, включая https://."))
    robots = models.CharField("Robots", max_length=50, blank=True, choices=ROBOTS_CHOICES)
    og_title = models.CharField("Open Graph title", max_length=255, blank=True)
    og_description = models.TextField("Open Graph description", blank=True)
    og_image = models.ImageField("Open Graph image", upload_to=item_cover_upload, blank=True, null=True, help_text=_("Рекомендуемый размер: 1200 × 630 пикселей."))
    seo_title_en = models.CharField("SEO title (EN)", max_length=255, blank=True)
    seo_description_en = models.TextField("SEO description (EN)", blank=True)
    seo_keywords_en = models.CharField("SEO keywords (EN)", max_length=255, blank=True)
    canonical_en = models.URLField("Canonical URL (EN)", blank=True, help_text=_("Полный предпочтительный адрес английской главной страницы, включая https://."))
    og_title_en = models.CharField("Open Graph title (EN)", max_length=255, blank=True)
    og_description_en = models.TextField("Open Graph description (EN)", blank=True)

    class Meta:
        verbose_name = _('SEO главной страницы')
        verbose_name_plural = _('SEO главной страницы')

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return 'SEO главной страницы'


def mcp_upload_ticket_expiry():
    return timezone.now() + timedelta(minutes=settings.MCP_UPLOAD_TICKET_TTL_MINUTES)


def mcp_image_upload(instance, filename):
    return f'mcpimages/{instance.slug}.webp'


def build_unique_image_slug(value, exclude_pk=None):
    value = str(value).lower().translate(TRANSLITERATION_MAP).replace('_', '-')
    base = slugify(value)[:220].strip('-') or 'image'
    if base.isdigit():
        base = f'image-{base}'
    images = MCPImage.objects.exclude(pk=exclude_pk).values_list('slug', flat=True)
    existing = set(images)
    if base not in existing:
        return base
    number = 2
    while True:
        suffix = f'-{number}'
        slug = f'{base[:255 - len(suffix)].rstrip("-")}{suffix}'
        if slug not in existing:
            return slug
        number += 1


class MCPUploadTicket(models.Model):
    id = models.UUIDField('Тикет', primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mcp_upload_tickets',
        verbose_name='Администратор',
    )
    title = models.CharField('Заголовок изображения', max_length=255, blank=True, default='')
    original_filename = models.CharField('Имя исходного файла', max_length=255, blank=True, default='')
    expected_size = models.PositiveBigIntegerField('Размер файла в байтах', blank=True, null=True)
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    expires_at = models.DateTimeField('Истекает', default=mcp_upload_ticket_expiry)
    used_at = models.DateTimeField('Использован', blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Тикет загрузки MCP'
        verbose_name_plural = 'Тикеты загрузки MCP'

    @property
    def is_expired(self):
        return self.used_at is None and self.expires_at <= timezone.now()

    def __str__(self):
        return f'{self.title} ({self.id})'


class MCPImage(models.Model):
    ticket = models.OneToOneField(
        MCPUploadTicket,
        on_delete=models.PROTECT,
        related_name='image',
        verbose_name='Тикет загрузки',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='mcp_images',
        verbose_name='Загрузил',
    )
    title = models.CharField('Заголовок', max_length=255)
    slug = models.SlugField('ЧПУ файла', max_length=255, unique=True)
    alt_text = models.CharField('Альтернативный текст', max_length=255, blank=True)
    file = models.ImageField('WebP-файл', upload_to=mcp_image_upload)
    original_filename = models.CharField('Имя исходного файла', max_length=255)
    original_mime_type = models.CharField('MIME-тип источника', max_length=100)
    original_size = models.PositiveBigIntegerField('Размер источника в байтах')
    original_width = models.PositiveIntegerField('Ширина источника')
    original_height = models.PositiveIntegerField('Высота источника')
    original_sha256 = models.CharField('SHA-256 источника', max_length=64)
    file_size = models.PositiveBigIntegerField('Размер WebP в байтах')
    width = models.PositiveIntegerField('Ширина WebP')
    height = models.PositiveIntegerField('Высота WebP')
    sha256 = models.CharField('SHA-256 WebP', max_length=64)
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Изображение MCP'
        verbose_name_plural = 'Изображения MCP'

    def __str__(self):
        return self.title


class Comment(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='comments', verbose_name=_("Элемент"))
    author_name = models.CharField(_("Имя"), max_length=100, blank=True)
    author_email = models.EmailField("Email", blank=True)
    text = models.TextField(_("Текст"), max_length=4096)
    created_at = models.DateTimeField(_("Дата"), default=timezone.now)
    is_approved = models.BooleanField(_("Одобрен"), default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return f'{self.author_name} — {self.item.title}'