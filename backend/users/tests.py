import json
from base64 import b64encode
from datetime import datetime, timedelta, timezone

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from svix.webhooks import Webhook

from .models import UserProfile


TEST_SIGNING_SECRET = "whsec_" + b64encode(b"local Clerk webhook test key").decode("ascii")


@override_settings(CLERK_WEBHOOK_SECRET=TEST_SIGNING_SECRET)
class ClerkWebhookTests(TestCase):
    def setUp(self):
        self.url = reverse("clerk-webhook")
        self.client = Client(enforce_csrf_checks=True)
        self.user_data = {
            "id": "user_123",
            "first_name": "Jos\u00e9",
            "last_name": "Silva",
            "primary_email_address_id": "idn_primary",
            "email_addresses": [
                {"id": "idn_other", "email_address": "other@example.com"},
                {"id": "idn_primary", "email_address": "primary@example.com"},
            ],
            "image_url": "https://img.clerk.com/" + "a" * 240,
        }

    def payload(self, event_type="user.created", data=None):
        event = {"type": event_type, "data": self.user_data if data is None else data}
        return json.dumps(event, ensure_ascii=False, indent=2)

    def signed_headers(self, payload, timestamp=None):
        timestamp = timestamp or datetime.now(timezone.utc)
        message_id = "msg_user_123"
        return {
            "svix-id": message_id,
            "svix-timestamp": str(int(timestamp.timestamp())),
            "svix-signature": Webhook(TEST_SIGNING_SECRET).sign(message_id, timestamp, payload),
        }

    def post(self, payload, headers):
        return self.client.post(
            self.url,
            data=payload.encode("utf-8"),
            content_type="application/json",
            headers=headers,
            secure=True,
        )

    def test_signed_event_creates_user_and_profile_once(self):
        payload = self.payload()
        headers = self.signed_headers(payload)
        self.assertEqual(self.post(payload, headers).status_code, 204)

        profile = UserProfile.objects.get(clerk_id="user_123")
        self.assertEqual(profile.name, "Jos\u00e9 Silva")
        self.assertEqual(profile.image, self.user_data["image_url"])
        self.assertEqual(profile.user.email, "primary@example.com")
        self.assertFalse(profile.user.has_usable_password())

        profile.name = "Edited locally"
        profile.save(update_fields=["name"])
        self.assertEqual(self.post(payload, headers).status_code, 204)
        profile.refresh_from_db()
        self.assertEqual(profile.name, "Edited locally")
        self.assertEqual(UserProfile.objects.count(), 1)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_rejects_unsigned_changed_and_stale_requests(self):
        payload = self.payload()
        self.assertEqual(self.post(payload, {}).status_code, 400)
        self.assertEqual(self.post(payload + " ", self.signed_headers(payload)).status_code, 400)

        old_timestamp = datetime.now(timezone.utc) - timedelta(minutes=10)
        self.assertEqual(self.post(payload, self.signed_headers(payload, old_timestamp)).status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_signed_non_creation_event_does_not_provision_user(self):
        payload = self.payload(event_type="user.updated")
        self.assertEqual(self.post(payload, self.signed_headers(payload)).status_code, 204)
        self.assertFalse(get_user_model().objects.exists())

    def test_provisions_user_without_name_or_email(self):
        payload = self.payload(data={"id": "user_phone_only"})
        self.assertEqual(self.post(payload, self.signed_headers(payload)).status_code, 204)
        profile = UserProfile.objects.get(clerk_id="user_phone_only")
        self.assertEqual(profile.name, "user_phone_only")
        self.assertEqual(profile.user.email, "")
