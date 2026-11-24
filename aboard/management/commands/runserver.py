import uvicorn
from django.contrib.staticfiles.management.commands.runserver import Command as StaticFilesRunserverCommand
from django.db import connections
from django.utils import autoreload


class Command(StaticFilesRunserverCommand):
    help = 'Запускает ASGI-сервер разработки Django + FastAPI MCP.'

    def inner_run(self, *args, **options):
        autoreload.raise_last_exception()
        if not options['skip_checks']:
            self.stdout.write('Performing system checks...\n\n')
            self.check(display_num_errors=True)
        self.check_migrations()
        for connection in connections.all(initialized_only=True):
            connection.close()

        self.stdout.write(
            f'Starting ASGI development server at http://{self.addr}:{self.port}/\n'
            'Django and FastAPI MCP are available on the same address.\n'
            'Quit the server with CONTROL-C.'
        )
        uvicorn.run(
            'app.asgi:application',
            host=self.addr,
            port=int(self.port),
            log_level='info',
            access_log=True,
        )
