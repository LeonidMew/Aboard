from django.http import HttpResponse
from django.urls import reverse


def robots_txt(request):
    lines = [
        'User-agent: *',
        'Disallow: /account/',
        'Disallow: /feedback/',
        'Disallow: /aboard/feedback/',
        'Disallow: /en/feedback/',
        'Disallow: /en/aboard/feedback/',
        '',
        f'Sitemap: {request.build_absolute_uri(reverse("sitemap"))}',
        '',
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain; charset=utf-8')

