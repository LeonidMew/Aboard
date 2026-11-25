FROM python:3.15.2-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# build-essential/pkg-config/default-libmysqlclient-dev — на случай, если pip
# соберёт mysqlclient (он в requirements.txt) из исходников: не для каждой
# версии Python есть готовые wheel.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       default-libmysqlclient-dev \
       pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Каталоги БД и медиа. На Dokku сюда монтируется storage (INSTALLDJANGODOKKU.md,
# раздел 3); без монтирования — просто создаём пустые для docker run.
RUN mkdir -p /app/database /app/media

# Статика должна быть в образе: release-контейнер Dokku не подходит для её сборки.
RUN STATIC_PROD=True python manage.py collectstatic --noinput

EXPOSE 5000

# Дефолт для docker run вне Dokku. У Dokku Procfile приоритетнее CMD:
# web/release берутся оттуда (release применяет миграции).
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn app.asgi:application --worker-class uvicorn.workers.UvicornWorker --workers 4 --bind 0.0.0.0:${PORT:-5000}"]
