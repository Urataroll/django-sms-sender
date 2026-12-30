"""TextBee SMS gateway integration.

TextBee turns an Android phone (with the TextBee app) into an SMS gateway.
Docs: https://textbee.dev  |  Endpoint used:
    POST {BASE_URL}/gateway/devices/{DEVICE_ID}/send-sms
    header: x-api-key
    body:   {"recipients": ["+63..."], "message": "..."}

Important: a 2xx reply means the request was ACCEPTED/QUEUED by the provider.
It does NOT prove the SMS was delivered, so we report it as "submitted" only.
"""
from dataclasses import dataclass

import requests
from django.conf import settings


@dataclass
class SMSResult:
    success: bool
    message: str  # safe, user-facing text (never contains credentials)


def _provider_detail(response) -> str:
    """Pull a short, non-sensitive reason from a provider error body."""
    try:
        data = response.json()
        text = data.get("message") or data.get("error") or ""
        if isinstance(text, list):
            text = "; ".join(map(str, text))
        return str(text)[:150]
    except ValueError:
        return ""


def send_sms(recipient: str, message: str) -> SMSResult:
    api_key = settings.TEXTBEE_API_KEY
    device_id = settings.TEXTBEE_DEVICE_ID
    if not api_key or not device_id:
        return SMSResult(False, "SMS service is not configured. Set TEXTBEE_API_KEY and TEXTBEE_DEVICE_ID in the .env file.")

    url = f"{settings.TEXTBEE_BASE_URL}/gateway/devices/{device_id}/send-sms"
    try:
        response = requests.post(
            url,
            json={"recipients": [recipient], "message": message},
            headers={"x-api-key": api_key},
            timeout=settings.SMS_REQUEST_TIMEOUT,
        )
    except requests.exceptions.Timeout:
        return SMSResult(False, "The SMS provider took too long to respond. Please try again.")
    except requests.exceptions.ConnectionError:
        return SMSResult(False, "Could not connect to the SMS provider. Check your internet connection.")
    except requests.exceptions.RequestException:
        return SMSResult(False, "An unexpected network error occurred while contacting the SMS provider.")

    code = response.status_code
    if 200 <= code < 300:
        return SMSResult(True, f"Message submitted to the SMS provider for {recipient}. "
                               "Delivery is not yet confirmed.")
    if code in (401, 403):
        return SMSResult(False, "The SMS provider rejected the API credentials. Check TEXTBEE_API_KEY.")
    if code == 404:
        return SMSResult(False, "SMS device not found. Check TEXTBEE_DEVICE_ID.")
    if code == 429:
        return SMSResult(False, "Too many requests or quota reached. Please wait and try again.")
    if code >= 500:
        return SMSResult(False, "The SMS provider is having problems. Please try again later.")
    detail = _provider_detail(response)
    return SMSResult(False, "The SMS provider rejected the message" + (f": {detail}" if detail else "."))
