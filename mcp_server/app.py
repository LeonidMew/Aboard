import json
import logging
from uuid import UUID

from asgiref.sync import sync_to_async
from django.conf import settings
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError

from account.models import MCPAPIKey
from .images import ImageUploadError, upload_ticket_image
from .tools import TOOLS, ToolError, call_tool, serialize_image, tool_definitions


logger = logging.getLogger(__name__)

PROTOCOL_VERSION = '2025-06-18'
SUPPORTED_PROTOCOL_VERSIONS = {'2024-11-05', '2025-03-26', '2025-06-18'}
SERVER_INFO = {'name': 'aboard', 'title': 'Aboard Materials MCP', 'version': '1.0.0'}
INSTRUCTIONS = (
    'Работайте с материалами через material_* и с изображениями через image_*. '
    'Для загрузки сначала создайте тикет, затем выполните HTTP PUT исходного файла на upload_url. '
    'Все материалы и изображения общие для администраторов; тикеты доступны только их владельцу. '
    'Удаление материала обратимое, удаление изображения — нет.'
)

mcp_app = FastAPI(
    title='Aboard MCP',
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    redirect_slashes=False,
)


@mcp_app.middleware('http')
async def mcp_response_headers(request, call_next):
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


def rpc_error(request_id, code, message, data=None, status_code=200):
    error = {'code': code, 'message': message}
    if data is not None:
        error['data'] = data
    return JSONResponse({'jsonrpc': '2.0', 'error': error, 'id': request_id}, status_code=status_code)


def tool_error(request_id, message, details=None):
    result = {'error': message}
    if details:
        result['details'] = details
    return JSONResponse({
        'jsonrpc': '2.0',
        'result': {
            'content': [{'type': 'text', 'text': json.dumps(result, ensure_ascii=False)}],
            'structuredContent': result,
            'isError': True,
        },
        'id': request_id,
    })


def extract_api_key(request):
    authorization = request.headers.get('Authorization', '')
    if authorization:
        scheme, _, value = authorization.partition(' ')
        if scheme.lower() != 'bearer' or not value.strip():
            return None
        return value.strip()
    return request.headers.get('X-MCP-API-Key')


async def authenticate_request(request):
    raw_key = extract_api_key(request)
    api_key = await sync_to_async(MCPAPIKey.authenticate, thread_sensitive=True)(raw_key)
    if api_key is None:
        return None
    request.state.mcp_user = api_key.user
    return api_key


def unauthorized():
    return JSONResponse(
        {'jsonrpc': '2.0', 'error': {'code': -32001, 'message': 'Нужен действительный MCP API-ключ активного суперпользователя.'}, 'id': None},
        status_code=401,
        headers={'WWW-Authenticate': 'Bearer realm="aboard-mcp"'},
    )


async def handle_initialize(params):
    requested_version = params.get('protocolVersion')
    protocol_version = requested_version if requested_version in SUPPORTED_PROTOCOL_VERSIONS else PROTOCOL_VERSION
    return {
        'protocolVersion': protocol_version,
        'capabilities': {'tools': {'listChanged': False}},
        'serverInfo': SERVER_INFO,
        'instructions': INSTRUCTIONS,
    }


@mcp_app.api_route('/mcp', methods=['POST'])
@mcp_app.api_route('/mcp/', methods=['POST'])
async def mcp_endpoint(request: Request):
    if await authenticate_request(request) is None:
        return unauthorized()

    content_type = request.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
    if content_type != 'application/json':
        return rpc_error(None, -32600, 'Content-Type должен быть application/json.', status_code=415)
    accept = request.headers.get('Accept', '')
    if accept and '*/*' not in accept and not {'application/json', 'text/event-stream'}.issubset(set(accept.replace(' ', '').split(','))):
        return rpc_error(None, -32600, 'Accept должен разрешать application/json и text/event-stream.', status_code=406)

    content_length = request.headers.get('Content-Length')
    if content_length and content_length.isdigit() and int(content_length) > settings.MCP_MAX_JSON_RPC_BYTES:
        return rpc_error(None, -32600, 'JSON-RPC запрос слишком велик.', status_code=413)
    body = await request.body()
    if len(body) > settings.MCP_MAX_JSON_RPC_BYTES:
        return rpc_error(None, -32600, 'JSON-RPC запрос слишком велик.', status_code=413)
    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return rpc_error(None, -32700, 'Некорректный JSON.')
    if not isinstance(payload, dict):
        return rpc_error(None, -32600, 'Ожидался один JSON-RPC 2.0 объект; пакетные запросы не поддерживаются.')

    request_id = payload.get('id')
    is_notification = 'id' not in payload
    if payload.get('jsonrpc') != '2.0' or not isinstance(payload.get('method'), str):
        return rpc_error(request_id, -32600, 'Нужны jsonrpc="2.0" и строковый method.')
    method = payload['method']
    params = payload.get('params', {})
    if not isinstance(params, dict):
        return rpc_error(request_id, -32602, 'params должен быть объектом.')

    if is_notification:
        return Response(status_code=202)

    if method == 'initialize':
        result = await handle_initialize(params)
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': tool_definitions()}
    elif method == 'tools/call':
        name = params.get('name')
        arguments = params.get('arguments', {})
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return rpc_error(request_id, -32602, 'tools/call требует строковый name и объект arguments.')
        if name not in TOOLS:
            return rpc_error(request_id, -32602, f'Неизвестный инструмент: {name}. Сначала вызовите tools/list.')
        try:
            result = await sync_to_async(call_tool, thread_sensitive=True)(name, arguments, request.state.mcp_user)
        except ValidationError as exc:
            return rpc_error(request_id, -32602, 'Аргументы инструмента не соответствуют inputSchema.', json.loads(exc.json()))
        except ToolError as exc:
            return tool_error(request_id, exc.message, exc.details)
        except Exception:
            logger.exception('Ошибка MCP-инструмента %s', name)
            return tool_error(request_id, 'Внутренняя ошибка при выполнении инструмента. Подробности записаны в журнал сервера.')
    else:
        return rpc_error(request_id, -32601, f'Метод {method} не поддерживается.')

    return JSONResponse({'jsonrpc': '2.0', 'result': result, 'id': request_id})


@mcp_app.api_route('/mcp', methods=['GET', 'DELETE'])
@mcp_app.api_route('/mcp/', methods=['GET', 'DELETE'])
async def mcp_session_endpoint(request: Request):
    if await authenticate_request(request) is None:
        return unauthorized()
    return rpc_error(
        None,
        -32601,
        'Сервер stateless и не открывает SSE-сессии: используйте POST с JSON-RPC. Ответы возвращаются как application/json.',
        status_code=405,
    )


@mcp_app.put('/mcp/uploads/{ticket_id}')
async def upload_image(ticket_id: UUID, request: Request):
    if await authenticate_request(request) is None:
        return unauthorized()
    mime_type = request.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
    if mime_type not in {'image/jpeg', 'image/png', 'image/webp'}:
        return JSONResponse({'detail': 'Content-Type должен быть image/jpeg, image/png или image/webp.'}, status_code=415)
    content_length = request.headers.get('Content-Length')
    if content_length and content_length.isdigit() and int(content_length) > settings.MCP_IMAGE_MAX_UPLOAD_BYTES:
        return JSONResponse({'detail': 'Размер файла превышает настроенный предел.'}, status_code=413)

    chunks = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > settings.MCP_IMAGE_MAX_UPLOAD_BYTES:
            return JSONResponse({'detail': 'Размер файла превышает настроенный предел.'}, status_code=413)
        chunks.append(chunk)
    try:
        image = await sync_to_async(upload_ticket_image, thread_sensitive=True)(
            ticket_id,
            request.state.mcp_user,
            b''.join(chunks),
        )
    except ImageUploadError as exc:
        return JSONResponse({'detail': exc.message}, status_code=exc.status_code)
    except (ValueError, TypeError):
        return JSONResponse({'detail': 'Некорректный UUID тикета.'}, status_code=400)
    except Exception:
        logger.exception('Ошибка загрузки изображения MCP по тикету %s', ticket_id)
        return JSONResponse({'detail': 'Не удалось сохранить изображение. Подробности записаны в журнал сервера.'}, status_code=500)
    result = serialize_image(image)
    result['ticket_id'] = str(image.ticket_id)
    return JSONResponse(result, status_code=201)
