import re

from django import forms
from django.conf import settings


def normalize_phone(raw: str) -> str:
    """Return an E.164 number, or raise ValidationError.

    Accepts Philippine formats (09171234567, 639171234567, +639171234567,
    9171234567) and any other valid international number (+<country><number>).
    """
    cleaned = re.sub(r"[\s\-().]", "", raw or "")
    if not cleaned:
        raise forms.ValidationError("Recipient phone number is required.")
    if re.fullmatch(r"09\d{9}", cleaned):
        return "+63" + cleaned[1:]
    if re.fullmatch(r"639\d{9}", cleaned):
        return "+" + cleaned
    if re.fullmatch(r"9\d{9}", cleaned):
        return "+63" + cleaned
    if re.fullmatch(r"\+[1-9]\d{7,14}", cleaned):
        return cleaned
    raise forms.ValidationError(
        "Invalid phone number. Use a format like 09171234567 or +639171234567."
    )


class SMSForm(forms.Form):
    recipient = forms.CharField(
        label="Recipient phone number",
        max_length=25,
        error_messages={"required": "Recipient phone number is required."},
        widget=forms.TextInput(attrs={"placeholder": "e.g. 09171234567", "autocomplete": "off"}),
    )
    message = forms.CharField(
        label="Message",
        error_messages={"required": "Message cannot be empty."},
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Type your message here..."}),
    )

    def clean_recipient(self):
        return normalize_phone(self.cleaned_data["recipient"])

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if not message:
            raise forms.ValidationError("Message cannot be empty.")
        if len(message) > settings.SMS_MAX_LENGTH:
            raise forms.ValidationError(
                f"Message is too long ({len(message)}/{settings.SMS_MAX_LENGTH} characters)."
            )
        return message
