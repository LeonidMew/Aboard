import os
import hashlib
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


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
RESERVED_HUMANURLS = {'aboard', 'add', 'feedback', 'moderation', 'seo'}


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


class Item(models.Model):
    title = models.CharField("Заголовок", max_length=255)
    humanurl = models.SlugField(
        "ЧПУ (адрес страницы)",
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        help_text="Оставьте пустым, чтобы использовать заголовок. Русский текст автоматически транслитерируется.",
    )
    description = models.CharField("Описание", max_length=500)
    cover = models.FileField("Обложка", upload_to=item_cover_upload, blank=True, null=True)
    text = models.TextField("Текст", blank=True)
    show_toc = models.BooleanField("Показывать оглавление", default=False)
    seo_title = models.CharField("SEO title", max_length=255, blank=True, help_text="Заголовок страницы для поисковых систем.")
    seo_description = models.TextField("SEO description", blank=True, help_text="Краткое описание страницы для результатов поиска.")
    seo_keywords = models.CharField("SEO keywords", max_length=255, blank=True, help_text="Ключевые слова через запятую.")
    canonical_url = models.URLField("Canonical URL", blank=True, help_text="Полный предпочтительный адрес страницы, включая https://.")
    robots = models.CharField("Robots", max_length=50, blank=True, choices=ROBOTS_CHOICES)
    og_title = models.CharField("Open Graph title", max_length=255, blank=True)
    og_description = models.TextField("Open Graph description", blank=True)
    og_image = models.ImageField("Open Graph image", upload_to=item_cover_upload, blank=True, null=True, help_text="Рекомендуемый размер: 1200 × 630 пикселей.")
    is_deleted = models.BooleanField("Удалён", default=False, db_index=True)
    deleted_at = models.DateTimeField("Дата удаления", blank=True, null=True)
    created_at = models.DateTimeField("Дата", default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Элемент'
        verbose_name_plural = 'Элементы'

    @property
    def url_slug(self):
        return self.humanurl or transliterate_to_humanurl(self.title)

    def get_absolute_url(self):
        return reverse('item_detail', kwargs={'humanurl': self.url_slug})

    def save(self, *args, **kwargs):
        if self._state.adding:
            self.humanurl = build_unique_humanurl(self.humanurl or self.title, exclude_pk=self.pk)
        elif self.humanurl:
            self.humanurl = transliterate_to_humanurl(self.humanurl)
        else:
            self.humanurl = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class HomePageSEO(models.Model):
    seo_title = models.CharField("SEO title", max_length=255, blank=True, help_text="Заголовок главной страницы для поисковых систем.")
    seo_description = models.TextField("SEO description", blank=True, help_text="Краткое описание главной страницы для результатов поиска.")
    seo_keywords = models.CharField("SEO keywords", max_length=255, blank=True, help_text="Ключевые слова через запятую.")
    canonical_url = models.URLField("Canonical URL", blank=True, help_text="Полный предпочтительный адрес главной страницы, включая https://.")
    robots = models.CharField("Robots", max_length=50, blank=True, choices=ROBOTS_CHOICES)
    og_title = models.CharField("Open Graph title", max_length=255, blank=True)
    og_description = models.TextField("Open Graph description", blank=True)
    og_image = models.ImageField("Open Graph image", upload_to=item_cover_upload, blank=True, null=True, help_text="Рекомендуемый размер: 1200 × 630 пикселей.")

    class Meta:
        verbose_name = 'SEO главной страницы'
        verbose_name_plural = 'SEO главной страницы'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return 'SEO главной страницы'


class Comment(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='comments', verbose_name="Элемент")
    author_name = models.CharField("Имя", max_length=100, blank=True)
    author_email = models.EmailField("Email", blank=True)
    text = models.TextField("Текст", max_length=4096)
    created_at = models.DateTimeField("Дата", default=timezone.now)
    is_approved = models.BooleanField("Одобрен", default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return f'{self.author_name} — {self.item.title}'