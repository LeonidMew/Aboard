import base64
import os

from django.utils import translation


class SiteLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = 'en' if request.path_info == '/en' or request.path_info.startswith('/en/') else 'ru'
        request.site_language = language
        translation.activate(language)
        response = self.get_response(request)
        response['Content-Language'] = language
        return response


class SeoRobotsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        request.noindex = path.startswith('/account/') or path in {
            '/feedback/', '/aboard/feedback/', '/en/feedback/', '/en/aboard/feedback/',
        }
        response = self.get_response(request)
        if request.noindex:
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response


class CspNonceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Generate a new nonce for each request
        nonce = base64.b64encode(os.urandom(16)).decode('utf-8')

        # Set the nonce on the request so it can be used in templates
        request.csp_nonce = nonce

        response = self.get_response(request)

        # Define the CSP. 'unsafe-inline' is included for styles as it is often
        # required by UI libraries, but it's a good practice to try to remove it
        # if possible.
        csp_policy = [
            "default-src 'self'",
            f"script-src 'self' 'nonce-{nonce}' https://mc.yandex.ru https://mc.yandex.md",
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: https://mc.yandex.ru https://mc.yandex.md",
            "font-src 'self' data:", # font awesome uses data:
            "connect-src 'self' https://mc.yandex.ru https://mc.yandex.md",
            "frame-src 'self' https://mc.yandex.ru https://mc.yandex.md",
        ]
        
        # Add CSP header
        response['Content-Security-Policy'] = "; ".join(csp_policy)

        # Disable caching for pages, but allow caching for static/media files
        path = request.path_info
        if not (path.startswith('/static/') or path.startswith('/media/')):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        
        return response
