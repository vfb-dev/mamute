from unittest.mock import patch

from django.db import DatabaseError
from django.test import SimpleTestCase, override_settings
from fastapi.testclient import TestClient

from backend.asgi import application
from .apps import check_production


@override_settings(
    ALLOWED_HOSTS=['app.example.com'],
    VOICE_ORIGINS=['https://app.example.com'],
    CLERK_ISSUER='https://clerk.example.com',
    CLERK_WEBHOOK_SECRET='whsec_dGVzdA==',
    AI_PROVIDER='gemini',
    GEMINI_API_KEY='test-only',
    OPENAI_API_KEY='',
)
class DeploymentTests(SimpleTestCase):
    def test_valid_settings(self):
        self.assertEqual(check_production(None), [])

    def test_invalid_settings(self):
        cases = [
            ('ALLOWED_HOSTS', ['https://app.example.com'], 'plans.E001'),
            ('VOICE_ORIGINS', ['http://localhost:5173'], 'plans.E002'),
            ('CLERK_ISSUER', 'https://dev.clerk.accounts.dev', 'plans.E003'),
            ('CLERK_WEBHOOK_SECRET', '', 'plans.E004'),
            ('AI_PROVIDER', 'openai', 'plans.E005'),
        ]
        for setting, value, expected in cases:
            with self.subTest(setting=setting), self.settings(**{setting: value}):
                self.assertIn(expected, [error.id for error in check_production(None)])

    @patch('backend.asgi.connection')
    def test_readiness_does_not_disclose_database_errors(self, connection):
        client = TestClient(application)
        self.assertEqual(client.get('/healthz').status_code, 204)
        connection.cursor.side_effect = DatabaseError('private details')
        response = client.get('/healthz')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b'')
        self.assertEqual(connection.close.call_count, 2)
