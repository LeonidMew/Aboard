import os
import hashlib
from django.db import models
from django.utils import timezone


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


class Item(models.Model):
    title = models.CharField("Заголовок", max_length=255)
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