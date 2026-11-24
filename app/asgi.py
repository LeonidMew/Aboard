"""
ASGI config for app project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application
from django.conf import settings
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

django_application = get_asgi_application()
if settings.DEBUG:
    from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
    django_application = ASGIStaticFilesHandler(django_application)

from mcp_server.app import mcp_app


media_application = Starlette(routes=[
    Mount(settings.MEDIA_URL.rstrip('/'), app=StaticFiles(directory=settings.MEDIA_ROOT, check_dir=False), name='media'),
])


async def application(scope, receive, send):
    if scope['type'] == 'http':
        path = scope.get('path', '')
        if path == '/mcp' or path.startswith('/mcp/'):
            await mcp_app(scope, receive, send)
            return
        if path.startswith(settings.MEDIA_URL):
            await media_application(scope, receive, send)
            return
    await django_application(scope, receive, send)
