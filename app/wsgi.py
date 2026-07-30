"""
WSGI config for app project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

application = get_wsgi_application()

from whitenoise import WhiteNoise
application = WhiteNoise(application, root=os.path.join(os.path.dirname(__file__), '..', 'static'))
application.max_age = 365 * 24 * 60 * 60  # 1 год для хешированных файлов
application.add_files(os.path.join(os.path.dirname(__file__), '..', 'static'), prefix='static/')
application.add_files(os.path.join(os.path.dirname(__file__), '..', 'media'), prefix='media/')
