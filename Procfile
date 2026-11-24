web: gunicorn app.asgi:application --worker-class uvicorn.workers.UvicornWorker --workers 4 --bind 0.0.0.0:$PORT
release: sh -c "python manage.py migrate --noinput && python manage.py collectstatic --noinput"
