import os
import hashlib
from django.db import models
from django.utils import timezone


def item_cover_upload(instance, filename):
    """Сохраняет файл с хешированным именем, сохраняя расширение."""
    ext = filename.split('.')[-1]
    hash_name = hashlib.sha256(filename.encode('utf-8')).hexdigest()[:16]
    return f'itemcovers/{hash_name}.{ext}'


class Item(models.Model):
    title = models.CharField("Заголовок", max_length=255)
    description = models.CharField("Описание", max_length=500)
    cover = models.FileField("Обложка", upload_to=item_cover_upload, blank=True, null=True)
    text = models.TextField("Текст", blank=True)
    show_toc = models.BooleanField("Показывать оглавление", default=False)
    created_at = models.DateTimeField("Дата", default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Элемент'
        verbose_name_plural = 'Элементы'

    def __str__(self):
        return self.title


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