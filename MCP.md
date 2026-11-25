# MCP API Aboard

MCP-сервер позволяет ИИ-агентам управлять материалами, их английскими переводами и каталогом изображений. Работает в общем ASGI-приложении с Django.

## Подключение

- Endpoint: `POST /mcp`.
- Протокол: stateless Streamable HTTP, JSON-RPC 2.0, ответы `application/json`.
- Аутентификация: `Authorization: Bearer <MCP API-ключ>`; также поддерживается `X-MCP-API-Key`.
- Ключ создаёт суперпользователь на `/mcp-key/`. Полное значение показывается один раз, в БД хранится только SHA-256.
- Поддерживаются методы `initialize`, `ping`, `tools/list`, `tools/call` и уведомление `notifications/initialized`.

Заголовки запроса:

```http
Content-Type: application/json
Accept: application/json, text/event-stream
Authorization: Bearer <MCP API-ключ>
```

Все инструменты вызываются через `tools/call`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "material_get",
    "arguments": {"material_id": 1}
  }
}
```

Доступ к материалам и изображениям общий для администраторов. Тикеты загрузки доступны только владельцу. Не передавайте API-ключ в query string.

## Двуязычные материалы

Русская версия использует `title`, `description`, `text`, `humanurl`, `canonical_url` и обычные SEO/Open Graph-поля. Английская версия имеет отдельные значения:

- `is_published_en` — публикует или скрывает английский URL;
- `title_en`, `description_en`, `text_en`;
- `humanurl_en` — отдельный ЧПУ без `/en/` и слешей;
- `canonical_en`;
- `seo_title_en`, `seo_description_en`, `seo_keywords_en`;
- `og_title_en`, `og_description_en`.

Для включения `is_published_en=true` обязательны `title_en` и `description_en`. Если `humanurl_en` пуст, он формируется из `title_en`; конфликты получают числовой суффикс. Не копируйте русский текст в поля перевода вместо перевода.

Публичный `url` всегда русский. `url_en` возвращается только при `is_published_en=true`; после снятия перевода с публикации он равен `null`, но введённые английские поля сохраняются. Мягкое удаление `is_deleted` скрывает обе версии.

## Инструменты материалов

### `material_list`

Возвращает постраничный список с русскими и английскими метаданными и SEO, но без `text` и `text_en`.

Аргументы:

- `query` — поиск без учёта регистра в русских и английских заголовках и описаниях;
- `include_deleted` — включает мягко удалённые записи, по умолчанию `false`;
- `limit` — от 1 до 100, по умолчанию 20;
- `offset` — число пропускаемых записей, по умолчанию 0.

Ответ содержит `items`, `total`, `limit`, `offset`.

### `material_get`

Возвращает одну запись, включая оба Markdown-текста. Передайте ровно один идентификатор:

- `material_id` — числовой ID; или
- `humanurl` — ЧПУ без слешей.

При поиске по ЧПУ аргумент `language="ru"` использует `humanurl`, `language="en"` — `humanurl_en`. Язык не ограничивает поля ответа: возвращаются обе версии. Удалённые материалы доступны для административной проверки.

Пример чтения английского адреса:

```json
{"humanurl": "my-article", "language": "en"}
```

### `material_create`

Создаёт материал. Обязательны русские `title` и `description`. Поддерживаются текст, ЧПУ, оглавление, robots, canonical и SEO/Open Graph обоих языков. Обложки и файлы инструмент не загружает.

Пример:

```json
{
  "title": "Мой материал",
  "description": "Краткое описание",
  "text": "# Русский текст",
  "humanurl": "moy-material",
  "title_en": "My article",
  "description_en": "Short summary",
  "text_en": "# English text",
  "humanurl_en": "my-article",
  "is_published_en": true,
  "seo_title_en": "My article — LeonidMew",
  "canonical_en": "https://example.com/en/my-article/"
}
```

`canonical_url`, `canonical_en` должны быть абсолютными HTTP/HTTPS URL или `null`. `robots` принимает `index,follow`, `noindex,follow`, `index,nofollow`, `noindex,nofollow` либо `null`/пустое значение.

### `material_update`

Частично обновляет запись по обязательному `material_id`: меняются только явно переданные поля. Поддерживаются все текстовые поля обеих версий, ЧПУ, `show_toc` и `is_published_en`. Файлы не изменяются.

Пустая строка очищает необязательное текстовое поле. `canonical_url`, `canonical_en` и `robots` сбрасываются через `null`. Пустой `humanurl` или `humanurl_en` сбрасывает явный адрес на автоматический по соответствующему заголовку.

Пример публикации перевода:

```json
{
  "material_id": 42,
  "title_en": "Updated English title",
  "description_en": "Updated English summary",
  "text_en": "Updated **Markdown** text",
  "is_published_en": true
}
```

Пример снятия перевода с публикации без удаления:

```json
{"material_id": 42, "is_published_en": false}
```

### `material_delete`

Мягко удаляет материал по `material_id`. Запись, переводы, Markdown и файлы остаются, но анонимные посетители получают 404 на обеих версиях, а материал исчезает из списка и sitemap. Операция идемпотентна. Это не физическое удаление.

### `material_restore`

Восстанавливает мягко удалённый материал по `material_id`, очищая признак и дату удаления. Состояние `is_published_en`, тексты, ЧПУ и SEO сохраняются. Операция идемпотентна.

## Загрузка нового изображения

Новое изображение загружается только пользователем через одноразовую Django-форму. Не отправляйте байты, Base64, multipart, HTTP PUT/POST от имени ИИ.

1. Вызовите `image_upload_ticket_create` с `arguments={}`.
2. Покажите пользователю `upload_url`, добавив схему и хост MCP endpoint. Пользователь открывает ссылку в браузере, входит как владелец тикета, указывает заголовок и выбирает JPEG, PNG или WebP.
3. После подтверждения пользователя вызовите `image_upload_ticket_get` с UUID `ticket_id`.
4. При `status=used` возьмите числовой `image_id` и вызовите `image_get`.
5. Вставьте готовое поле `markdown` в `text` или `text_en` через material create/update.

Тикет действует 10 минут. Не создавайте дубль, пока текущий тикет имеет `status=active`.

### `image_upload_ticket_create`

Аргументов нет: только пустой объект `{}`. Не передавайте title, filename, file_size или содержимое файла. Возвращает `ticket_id`, относительный `upload_url`, `expires_at`, `status=active`, `image_id=null` и инструкции.

### `image_upload_ticket_get`

Принимает UUID `ticket_id`, не числовой `image_id` и не slug. Ничего не загружает и не изменяет.

- `active` — форма ещё не завершена; покажите ту же ссылку и ждите пользователя;
- `expired` — ссылка недействительна; создайте новый тикет;
- `used` — загрузка успешна; используйте числовой `image_id` для `image_get`.

До успешной формы `title`, `filename`, `file_size` и `image_id` могут быть `null`.

## Каталог изображений

Поддерживаются JPEG, PNG и WebP без анимации, до 20 MiB. EXIF-ориентация применяется, изображения шире 416 px уменьшаются без увеличения маленьких. Результат сохраняется как WebP в `/media/mcpimages/<slug>.webp`.

### `image_list`

Ищет уже загруженные изображения. Аргументы:

- `query` — поиск по title, slug, alt_text и исходному имени;
- `limit` — от 1 до 100, по умолчанию 20;
- `offset` — пропуск записей, по умолчанию 0.

Возвращает `images`, `total`, `limit`, `offset`. Используйте числовой `id` как `image_id` в остальных инструментах.

### `image_get`

Принимает числовой `image_id`. Возвращает title, slug, alt_text, относительный `url`, готовый `markdown`, размеры, MIME-типы и SHA-256. Только читает запись, не возвращает байты файла.

### `image_update`

Принимает `image_id` и хотя бы одно поле `title` или `alt_text`. Непереданные значения сохраняются, пустой `alt_text` очищается. Slug и URL намеренно не меняются, чтобы опубликованные Markdown-ссылки продолжали работать. Для замены файла создайте новую загрузку.

### `image_delete`

Безвозвратно удаляет запись и WebP-файл по числовому `image_id`. Вызывайте только по явной просьбе и после подтверждения пользователя. Опубликованные ссылки на этот URL перестанут работать. Это не мягкое удаление: восстановить файл или повторно использовать тикет нельзя.

## Ошибки

- Ошибки JSON-RPC возвращаются в объекте `error` с кодом и сообщением.
- Несоответствие аргументов Pydantic inputSchema даёт `-32602`.
- Ошибки предметной операции возвращаются как результат инструмента с `isError=true` и `structuredContent.error`.
- Для актуальных аргументов и подробных описаний используйте `tools/list`: схема в ответе является источником истины для клиента.
