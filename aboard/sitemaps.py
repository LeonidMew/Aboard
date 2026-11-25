from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Item


class LanguageAlternatesMixin:
    def _urls(self, page, protocol, domain):
        urls = super()._urls(page, protocol, domain)
        for url in urls:
            url['alternates'] = [
                {
                    'lang_code': language,
                    'location': f'{protocol}://{domain}{path}',
                }
                for language, path in self.alternates_for(url['item'])
            ]
        return urls


class HomeSitemap(LanguageAlternatesMixin, Sitemap):
    changefreq = 'daily'
    priority = 1.0

    def items(self):
        return ['ru', 'en']

    def location(self, language):
        return reverse('en:item_list' if language == 'en' else 'item_list')

    def alternates_for(self, language):
        ru_path = reverse('item_list')
        return [('ru', ru_path), ('en', reverse('en:item_list')), ('x-default', ru_path)]


class ItemSitemap(LanguageAlternatesMixin, Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        items = Item.objects.filter(is_deleted=False).exclude(robots__startswith='noindex')
        russian = [(item, 'ru') for item in items]
        english = [(item, 'en') for item in items.filter(is_published_en=True)]
        return russian + english

    def location(self, entry):
        item, language = entry
        return item.get_absolute_url_en() if language == 'en' else item.get_absolute_url()

    def alternates_for(self, entry):
        item, language = entry
        if not item.is_published_en:
            return []
        ru_path = item.get_absolute_url()
        return [('ru', ru_path), ('en', item.get_absolute_url_en()), ('x-default', ru_path)]
