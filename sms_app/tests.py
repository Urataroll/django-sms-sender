from unittest.mock import MagicMock, patch

import requests
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import SMSForm
from .models import SMSLog

CREDS = dict(TEXTBEE_API_KEY="test-key", TEXTBEE_DEVICE_ID="test-device")


def fake_response(status=201, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body if body is not None else {"data": {}}
    return r


class FormValidationTests(TestCase):
    def test_empty_phone_rejected(self):
        self.assertIn("recipient", SMSForm({"recipient": "", "message": "hi"}).errors)

    def test_empty_message_rejected(self):
        self.assertIn("message", SMSForm({"recipient": "09171234567", "message": ""}).errors)

    def test_whitespace_message_rejected(self):
        self.assertIn("message", SMSForm({"recipient": "09171234567", "message": "   "}).errors)

    def test_invalid_phone_rejected(self):
        for bad in ["abc", "12345", "0817123456", "+0123456789"]:
            self.assertIn("recipient", SMSForm({"recipient": bad, "message": "hi"}).errors, bad)

    def test_ph_formats_normalized(self):
        for good in ["09171234567", "0917 123 4567", "639171234567", "+639171234567", "9171234567"]:
            f = SMSForm({"recipient": good, "message": "hi"})
            self.assertTrue(f.is_valid(), good)
            self.assertEqual(f.cleaned_data["recipient"], "+639171234567")

    def test_message_too_long_rejected(self):
        self.assertIn("message", SMSForm({"recipient": "09171234567", "message": "x" * 481}).errors)


@override_settings(**CREDS)
class SendViewTests(TestCase):
    def post(self, phone="09171234567", message="Hello"):
        return self.client.post(reverse("send"), {"recipient": phone, "message": message}, follow=True)

    def test_form_page_loads(self):
        self.assertContains(self.client.get(reverse("send")), "Send SMS")

    @patch("sms_app.services.requests.post", return_value=fake_response(201))
    def test_success_says_submitted_not_delivered(self, mock_post):
        resp = self.post()
        self.assertContains(resp, "submitted")
        self.assertContains(resp, "not yet confirmed")
        self.assertEqual(SMSLog.objects.get().status, "submitted")
        sent = mock_post.call_args.kwargs["json"]
        self.assertEqual(sent["recipients"], ["+639171234567"])

    @patch("sms_app.services.requests.post")
    def test_invalid_input_never_calls_provider(self, mock_post):
        self.assertContains(self.post(phone="bad"), "Invalid phone number")
        self.assertContains(self.post(message=""), "Message cannot be empty")
        mock_post.assert_not_called()
        self.assertEqual(SMSLog.objects.count(), 0)

    @override_settings(TEXTBEE_API_KEY="", TEXTBEE_DEVICE_ID="")
    def test_missing_credentials(self):
        self.assertContains(self.post(), "not configured")
        self.assertEqual(SMSLog.objects.get().status, "failed")

    @patch("sms_app.services.requests.post", return_value=fake_response(401))
    def test_wrong_credentials_hide_secret(self, _):
        resp = self.post()
        self.assertContains(resp, "rejected the API credentials")
        self.assertNotContains(resp, "test-key")

    @patch("sms_app.services.requests.post", side_effect=requests.exceptions.ConnectionError)
    def test_network_error(self, _):
        self.assertContains(self.post(), "Could not connect")

    @patch("sms_app.services.requests.post", side_effect=requests.exceptions.Timeout)
    def test_timeout(self, _):
        self.assertContains(self.post(), "took too long")

    @patch("sms_app.services.requests.post", return_value=fake_response(400, {"message": "Invalid recipient"}))
    def test_provider_rejection(self, _):
        self.assertContains(self.post(), "rejected the message: Invalid recipient")

    @patch("sms_app.services.requests.post", return_value=fake_response(500))
    def test_provider_server_error(self, _):
        self.assertContains(self.post(), "having problems")

    def test_history_page(self):
        SMSLog.objects.create(recipient="+639171234567", message="Hi", status="failed", detail="x")
        resp = self.client.get(reverse("history"))
        self.assertContains(resp, "+639171234567")
        self.assertEqual(resp.context["failed"], 1)

    def test_csrf_enforced(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post(reverse("send"), {"recipient": "09171234567", "message": "x"}).status_code, 403)
