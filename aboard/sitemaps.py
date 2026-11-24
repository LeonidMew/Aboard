from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Item


class HomeSitemap(Sitemap):
    changefreq = 'daily'
    priority = 1.0

    def items(self):
        return ['item_list']

    def location(self, item):
        return reverse(item)


class ItemSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Item.objects.filter(is_deleted=False).exclude(robots__startswith='noindex')
