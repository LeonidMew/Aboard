<div align="center">
  <img src="aboard/static/aboard/i/leonidmew.png" alt="LeonidMew" width="560">
  <h1>Aboard</h1>
  <p><strong>Персональный сайт-публикации на Django</strong></p>
  <p>Материалы, Markdown, комментарии и SEO — в одном аккуратном проекте.</p>
  <p>Python 3.15 · Django 6.1 · SQLite · Bootstrap 5 · Docker · Dokku</p>
</div>

---

## Возможности

- Публикации с обложками, Markdown-текстом и автоматическим оглавлением.
- Адаптивный интерфейс на Bootstrap с локальными CSS и JavaScript.
- SEO-поля для материалов и главной страницы: Open Graph, Twitter Card, canonical URL и JSON-LD.
- Комментарии с премодерацией и email-уведомлениями.
- Мягкое удаление и восстановление материалов без потери данных.
- Форма обратной связи, вход по email и восстановление пароля.

## Быстрый запуск

Требуется **Python 3.15.2**.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Откройте [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Управление

Войдите через ссылку **«Админ»** в подвале сайта. Суперпользователю доступны создание и редактирование материалов, SEO главной страницы, модерация комментариев, удаление и восстановление публикаций.

## Структура проекта

```text
aboard/    # Материалы, комментарии, SEO и шаблоны сайта
account/   # Пользователи и аутентификация
formapp/   # Общие формы, шаблоны и статика
app/       # Настройки Django и маршрутизация
```

## Проверка

```bash
python manage.py check
python manage.py test
```

## Production

В проекте есть `Dockerfile` и `Procfile` для запуска через Docker или Dokku. При развёртывании автоматически применяются миграции и собирается статика.

Перед публикацией настройте `SECRET_KEY`, `ALLOWED_HOSTS`, SMTP и установите `DEBUG_PROD=False`, `STATIC_PROD=True`.

---

<div align="center">
  <sub>LeonidMew · Python · Django · AI</sub>
</div>
