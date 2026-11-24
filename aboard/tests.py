import io
import tempfile
from pathlib import Path

from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from fastapi.testclient import TestClient
from PIL import Image

from account.models import CustomUser, MCPAPIKey
from app.asgi import application as asgi_application
from mcp_server.app import mcp_app
from .models import Item, MCPImage, MCPUploadTicket


class MCPTestCase(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mcp_client = TestClient(mcp_app)

    @classmethod
    def tearDownClass(cls):
        cls.mcp_client.close()
        super().tearDownClass()

    def setUp(self):
        self.user = CustomUser.objects.create_superuser(email='admin@example.com', password='secret')
        self.raw_key, self.api_key = MCPAPIKey.issue_for_user(self.user)
        self.headers = {
            'Authorization': f'Bearer {self.raw_key}',
            'Accept': 'application/json, text/event-stream',
        }
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=Path(self.media_dir.name))
        self.media_override.enable()

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def rpc(self, method, params=None, api_key='default', request_id=1):
        headers = {'Accept': 'application/json, text/event-stream'}
        if api_key == 'default':
            headers['Authorization'] = f'Bearer {self.raw_key}'
        elif api_key is not None:
            headers['Authorization'] = f'Bearer {api_key}'
        payload = {'jsonrpc': '2.0', 'method': method, 'id': request_id}
        if params is not None:
            payload['params'] = params
        return self.mcp_client.post('/mcp', json=payload, headers=headers)

    def call_tool(self, name, arguments=None, api_key='default'):
        response = self.rpc('tools/call', {'name': name, 'arguments': arguments or {}}, api_key=api_key)
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertNotIn('error', payload, response.text)
        return payload['result']

    def tool_data(self, name, arguments=None):
        result = self.call_tool(name, arguments)
        self.assertFalse(result['isError'], result)
        return result['structuredContent']

    def create_ticket(self, title, filename, content):
        return self.tool_data('image_upload_ticket_create', {
            'title': title,
            'filename': filename,
            'file_size': len(content),
        })

    def upload(self, ticket, content, content_type='image/png', api_key=None):
        headers = {'Content-Type': content_type}
        if api_key:
            headers['Authorization'] = f'Bearer {api_key}'
        else:
            headers['Authorization'] = f'Bearer {self.raw_key}'
        return self.mcp_client.put(ticket['upload_url'], content=content, headers=headers)

    @staticmethod
    def image_bytes(width=900, height=450, image_format='PNG', color=(20, 120, 220, 180)):
        mode = 'RGBA' if image_format == 'PNG' else 'RGB'
        if mode == 'RGB' and len(color) == 4:
            color = color[:3]
        output = io.BytesIO()
        Image.new(mode, (width, height), color).save(output, format=image_format)
        return output.getvalue()

    def test_authentication_initialize_and_tool_descriptions(self):
        self.assertEqual(self.rpc('initialize', api_key=None).status_code, 401)
        self.assertEqual(self.rpc('initialize', api_key='not-a-key').status_code, 401)

        response = self.rpc('initialize', {
            'protocolVersion': '2025-06-18',
            'capabilities': {},
            'clientInfo': {'name': 'test-client', 'version': '1.0'},
        })
        self.assertEqual(response.status_code, 200)
        result = response.json()['result']
        self.assertEqual(result['protocolVersion'], '2025-06-18')
        self.assertEqual(result['serverInfo']['name'], 'aboard')
        self.assertIn('tools', result['capabilities'])

        tools = self.rpc('tools/list').json()['result']['tools']
        expected = {
            'material_list', 'material_get', 'material_create', 'material_update',
            'material_delete', 'material_restore', 'image_upload_ticket_create',
            'image_upload_ticket_get', 'image_list', 'image_get', 'image_update', 'image_delete',
        }
        self.assertEqual({item['name'] for item in tools}, expected)
        for item in tools:
            self.assertGreater(len(item['description']), 250, item['name'])
            self.assertEqual(item['inputSchema']['type'], 'object', item['name'])
            self.assertIn('properties', item['inputSchema'], item['name'])

    def test_json_rpc_errors_and_initialized_notification(self):
        response = self.rpc('unknown/method')
        self.assertEqual(response.json()['error']['code'], -32601)
        response = self.rpc('tools/call', {'name': 'material_get', 'arguments': {}})
        self.assertEqual(response.json()['error']['code'], -32602)
        response = self.mcp_client.post(
            '/mcp',
            content='{bad json',
            headers={**self.headers, 'Content-Type': 'application/json'},
        )
        self.assertEqual(response.json()['error']['code'], -32700)
        response = self.mcp_client.post('/mcp', json={
            'jsonrpc': '2.0',
            'method': 'notifications/initialized',
        }, headers=self.headers)
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.content, b'')

    def test_key_is_single_hashed_and_regenerable(self):
        old_key = self.raw_key
        new_key, regenerated = MCPAPIKey.issue_for_user(self.user)
        self.assertEqual(MCPAPIKey.objects.filter(user=self.user).count(), 1)
        self.assertEqual(regenerated.pk, self.api_key.pk)
        self.assertNotEqual(old_key, new_key)
        self.assertNotIn(new_key, regenerated.key_hash)
        self.assertIsNone(MCPAPIKey.authenticate(old_key))
        self.assertIsNotNone(MCPAPIKey.authenticate(new_key))
        self.assertEqual(self.rpc('ping', api_key=old_key).status_code, 401)
        self.assertEqual(self.rpc('ping', api_key=new_key).json()['result'], {})

        self.user.is_superuser = False
        self.user.save()
        self.assertIsNone(MCPAPIKey.authenticate(new_key))
        with self.assertRaises(ValueError):
            MCPAPIKey.issue_for_user(self.user)

    def test_material_full_lifecycle(self):
        created = self.tool_data('material_create', {
            'title': 'Первый материал',
            'description': 'Описание публикации',
            'text': '# Заголовок\n\nТекст **Markdown**.',
            'show_toc': True,
            'seo_title': 'SEO заголовок',
            'canonical_url': 'https://example.com/first/',
            'robots': 'index,follow',
        })
        self.assertEqual(created['humanurl'], 'pervyy-material')
        self.assertEqual(created['url'], '/pervyy-material/')
        self.assertEqual(created['seo_title'], 'SEO заголовок')
        self.assertFalse(created['is_deleted'])

        fetched = self.tool_data('material_get', {'humanurl': 'pervyy-material'})
        self.assertEqual(fetched['id'], created['id'])
        updated = self.tool_data('material_update', {
            'material_id': created['id'],
            'title': 'Обновлённый материал',
            'text': 'Новый текст',
            'canonical_url': None,
            'og_title': 'OG title',
        })
        self.assertEqual(updated['title'], 'Обновлённый материал')
        self.assertEqual(updated['humanurl'], 'pervyy-material')
        self.assertEqual(updated['canonical_url'], '')
        self.assertEqual(updated['og_title'], 'OG title')

        listed = self.tool_data('material_list', {'query': 'Обновлённый'})
        self.assertEqual(listed['total'], 1)
        self.assertEqual(listed['items'][0]['id'], created['id'])

        deleted = self.tool_data('material_delete', {'material_id': created['id']})
        self.assertTrue(deleted['item']['is_deleted'])
        self.assertIsNotNone(deleted['item']['deleted_at'])
        self.assertEqual(self.tool_data('material_list')['total'], 0)
        self.assertEqual(self.tool_data('material_list', {'include_deleted': True})['total'], 1)

        restored = self.tool_data('material_restore', {'material_id': created['id']})
        self.assertFalse(restored['item']['is_deleted'])
        self.assertIsNone(restored['item']['deleted_at'])
        self.assertEqual(self.tool_data('material_list')['total'], 1)

    def test_material_validation_and_missing_record_are_tool_errors(self):
        response = self.rpc('tools/call', {
            'name': 'material_create',
            'arguments': {'title': 'Только заголовок'},
        })
        self.assertEqual(response.json()['error']['code'], -32602)

        result = self.call_tool('material_get', {'material_id': 999999})
        self.assertTrue(result['isError'])
        self.assertIn('не найден', result['structuredContent']['error'])

    def test_image_upload_catalog_update_and_delete(self):
        content = self.image_bytes()
        ticket = self.create_ticket('Схема работы', 'diagram.png', content)
        self.assertEqual(ticket['status'], 'active')
        self.assertEqual(ticket['method'], 'PUT')
        self.assertEqual(ticket['max_width'], 416)

        response = self.upload(ticket, content)
        self.assertEqual(response.status_code, 201, response.text)
        uploaded = response.json()
        self.assertEqual(uploaded['slug'], 'shema-raboty')
        self.assertEqual(uploaded['url'], '/media/mcpimages/shema-raboty.webp')
        self.assertEqual((uploaded['width'], uploaded['height']), (416, 208))
        self.assertEqual((uploaded['original_width'], uploaded['original_height']), (900, 450))
        self.assertEqual(uploaded['mime_type'], 'image/webp')
        self.assertEqual(uploaded['original_mime_type'], 'image/png')
        image = MCPImage.objects.get(pk=uploaded['id'])
        self.assertTrue(Path(image.file.path).is_file())
        with Image.open(image.file.path) as stored:
            self.assertEqual(stored.format, 'WEBP')
            self.assertEqual(stored.size, (416, 208))

        ticket_status = self.tool_data('image_upload_ticket_get', {'ticket_id': ticket['ticket_id']})
        self.assertEqual(ticket_status['status'], 'used')
        self.assertEqual(ticket_status['image_id'], uploaded['id'])
        self.assertEqual(self.upload(ticket, content).status_code, 409)

        fetched = self.tool_data('image_get', {'image_id': uploaded['id']})
        self.assertEqual(fetched['markdown'], '![Схема работы](/media/mcpimages/shema-raboty.webp)')
        listed = self.tool_data('image_list', {'query': 'shema'})
        self.assertEqual(listed['total'], 1)

        updated = self.tool_data('image_update', {
            'image_id': uploaded['id'],
            'title': 'Новый заголовок',
            'alt_text': 'Понятное описание схемы',
        })
        self.assertEqual(updated['slug'], 'shema-raboty')
        self.assertEqual(updated['url'], uploaded['url'])
        self.assertEqual(updated['markdown'], '![Понятное описание схемы](/media/mcpimages/shema-raboty.webp)')

        deleted = self.tool_data('image_delete', {'image_id': uploaded['id']})
        self.assertIn('безвозвратно', deleted['message'])
        self.assertFalse(MCPImage.objects.filter(pk=uploaded['id']).exists())
        self.assertFalse(Path(image.file.path).exists())

    def test_small_image_is_not_upscaled_and_duplicate_slug_is_suffixed(self):
        content = self.image_bytes(width=120, height=80)
        first_ticket = self.create_ticket('Одинаковый заголовок', 'small.png', content)
        first = self.upload(first_ticket, content).json()
        self.assertEqual((first['width'], first['height']), (120, 80))

        second_ticket = self.create_ticket('Одинаковый заголовок', 'small.png', content)
        second = self.upload(second_ticket, content).json()
        self.assertNotEqual(first['slug'], second['slug'])
        self.assertTrue(second['slug'].endswith('-2'))

    def test_jpeg_and_webp_sources_are_converted_to_webp(self):
        cases = (('JPEG', 'source.jpg', 'image/jpeg'), ('WEBP', 'source.webp', 'image/webp'))
        for image_format, filename, mime_type in cases:
            with self.subTest(image_format=image_format):
                content = self.image_bytes(width=200, height=100, image_format=image_format)
                ticket = self.create_ticket(f'Формат {image_format}', filename, content)
                response = self.upload(ticket, content, content_type=mime_type)
                self.assertEqual(response.status_code, 201, response.text)
                uploaded = response.json()
                self.assertEqual(uploaded['original_mime_type'], mime_type)
                self.assertEqual(uploaded['mime_type'], 'image/webp')
                self.assertTrue(uploaded['url'].endswith('.webp'))

    def test_upload_rejects_size_mismatch_expiry_other_user_and_invalid_image(self):
        content = self.image_bytes(width=20, height=20)
        mismatch = self.create_ticket('Размер', 'size.png', content)
        response = self.upload(mismatch, content + b'x')
        self.assertEqual(response.status_code, 400)

        expired = self.create_ticket('Просроченный', 'expired.png', content)
        MCPUploadTicket.objects.filter(pk=expired['ticket_id']).update(expires_at=timezone.now() - timezone.timedelta(seconds=1))
        self.assertEqual(self.upload(expired, content).status_code, 410)
        status = self.tool_data('image_upload_ticket_get', {'ticket_id': expired['ticket_id']})
        self.assertEqual(status['status'], 'expired')

        other_user = CustomUser.objects.create_superuser(email='other@example.com', password='secret')
        other_key, _ = MCPAPIKey.issue_for_user(other_user)
        foreign = self.create_ticket('Чужой тикет', 'foreign.png', content)
        self.assertEqual(self.upload(foreign, content, api_key=other_key).status_code, 404)

        invalid_content = b'not an image'
        invalid = self.create_ticket('Не изображение', 'invalid.png', invalid_content)
        self.assertEqual(self.upload(invalid, invalid_content).status_code, 415)
        self.assertFalse(MCPImage.objects.exists())

    def test_key_management_page(self):
        response = self.client.get('/mcp-key/')
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.user)
        response = self.client.get('/mcp-key/')
        self.assertContains(response, self.api_key.prefix)
        self.assertNotContains(response, self.raw_key)
        response = self.client.post('/mcp-key/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Сохраните ключ сейчас')
        self.assertEqual(MCPAPIKey.objects.filter(user=self.user).count(), 1)

    def test_combined_asgi_application_serves_mcp_and_django(self):
        client = TestClient(asgi_application)
        response = client.post('/mcp', json={'jsonrpc': '2.0', 'method': 'ping', 'id': 7}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], 7)
        self.assertEqual(client.get('/').status_code, 200)
        client.close()
