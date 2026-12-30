# Django SMS Sender

**IT 120 – Integrative Programming and Technologies · Group Laboratory: Build a Django Application for Sending SMS**

A Django web app where a user enters a recipient phone number and a message, and the app sends the SMS through the **TextBee** SMS gateway. TextBee uses an Android phone with a SIM as the sender, so it works in the Philippines (unlike Twilio). The app validates input, handles provider and network errors, and keeps a history of every sending attempt.

- **Demo video:** `https://youtu.be/Z6Ic1GxrudQ`
- **Repository:** `github.com/Urataroll/django-sms-sender`

## 1. Application Objectives

- **Purpose:** let a user send SMS messages from a browser through an external SMS API.
- **Users:** anyone with access to the app, for example students or staff sending notifications to authorized test numbers.
- **SMS functionality:** compose, validate, submit to TextBee, show the result, and log the attempt.

## 2. Group Members and Responsibilities

| Member | Responsibility |
|---|---|
| Elebeth Rollorata | Django project setup, views, URLs, application logic, TextBee integration, documentation |
| Jasper Yaun | UI and templates, forms, validation, user feedback, character counter and preview, testing, demo video |

Both members tested the application and can explain the whole system.

## 3. SMS Workflow

1. The user opens the app (`/`).
2. The user enters a recipient number and composes a message.
3. The server validates both (required, phone format, maximum 480 characters).
4. Valid phone numbers are normalized to E.164 (`09171234567` becomes `+639171234567`).
5. `services.send_sms()` calls the TextBee API using the API key from the environment.
6. The result is shown as a success or error message and saved to the history table.
7. Success means **"submitted to the gateway"**, never "delivered". Delivery is not verified.

## 4. Main Features

- SMS form with a recipient field, a message field, and a **Send SMS** button
- Server-side validation with friendly error messages
- Error handling for: missing or empty fields, invalid number, missing or wrong credentials, network errors, timeouts, and provider rejections or server errors
- **Additional features:** live character counter with SMS-part count, live message preview, and a **message history dashboard** (`/history/`) showing total, submitted and failed counts
- Security: secrets kept in `.env`, CSRF protection, credentials never shown in the UI, and Post/Redirect/Get to prevent double sends when refreshing

## 5. Technologies and Dependencies

Python 3.12 or newer, Django 6.1, `requests`, `python-dotenv`, SQLite, HTML/CSS/JavaScript, and the TextBee API. Exact versions are in `requirements.txt`.

## 6. Project Structure

```
sms_project/            # settings, root urls, wsgi/asgi
sms_app/
  forms.py              # SMSForm + phone normalization/validation
  services.py           # TextBee API integration + error handling
  views.py  urls.py     # send page and history page
  models.py             # SMSLog (history)
  admin.py              # admin view of the history
  tests.py              # 18 automated tests
  templates/sms_app/    # base.html, send.html, history.html
  static/sms_app/       # style.css
manage.py  requirements.txt  .env.example  .gitignore
```

## 7. Installation and Setup

Requires **Python 3.12 or newer**.

```bash
git clone <github.com/Urataroll/django-sms-sender>
cd sms_project

python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate

pip install -r requirements.txt

# Windows:      copy .env.example .env
# macOS/Linux:  cp .env.example .env

python manage.py migrate
```

Generate a Django secret key and paste it into `.env` as `DJANGO_SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

## 8. Configuring the SMS Provider (TextBee)

1. Create an account at <https://textbee.dev> and sign in.
2. Install the **TextBee Android app** on a phone with a SIM, and make sure the SIM has **load or SMS credit**. Grant the app its SMS permissions.
3. In the dashboard, add or register your device by scanning the QR code with the app. Confirm the device shows as online.
4. Copy your **API key** and **Device ID** from the dashboard. If your dashboard has no key yet, generate one there.
5. Put both in your local `.env`:
   ```
   TEXTBEE_API_KEY=your-api-key
   TEXTBEE_DEVICE_ID=your-device-id
   ```
6. Keep the phone connected to the internet while sending.

**Never commit `.env`.** It is listed in `.gitignore`, and only `.env.example` (placeholders) is in the repository. If a key is ever exposed, revoke it in the TextBee dashboard and create a new one.

*TextBee's dashboard and endpoints may change. Check their current docs if setup differs.*

## 9. Running the Application

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The history page is at <http://127.0.0.1:8000/history/>. Stop the server with `Ctrl + C`.

Use only **authorized test recipients**, such as your own or your teammates' numbers, and follow the SMS provider's messaging policies.

## 10. Testing Procedures and Results

### Automated tests

```bash
python manage.py test
```

**18 tests, all passing.** The TextBee API is mocked, so no real SMS is sent.

| # | Test case | Expected result | Result |
|---|---|---|---|
| 1 | Valid number and message | Request sent; shown as "submitted, delivery not confirmed" | Pass |
| 2 | Empty phone number | Rejected with validation message | Pass |
| 3 | Empty or whitespace message | Rejected with validation message | Pass |
| 4 | Invalid phone number (`abc`, `12345`) | Validation error; provider not called | Pass |
| 5 | PH formats (`09…`, `+639…`, `639…`) | Normalized to `+639…` | Pass |
| 6 | Message over 480 characters | Rejected | Pass |
| 7 | Missing credentials | "SMS provider is not configured" message | Pass |
| 8 | Wrong API key (401/403) | Credentials error; key not exposed | Pass |
| 9 | Network error or timeout | Understandable failure message | Pass |
| 10 | Provider rejection (4xx) or server error (5xx) | Failure message with safe detail | Pass |
| 11 | Successful response | Says *submitted*, not *delivered* | Pass |
| 12 | CSRF token missing | 403 | Pass |
| 13 | History page | Shows attempts and counts | Pass |

A bug found during testing was fixed: truncated numbers such as `+63917123` were wrongly accepted. Numbers starting with `+63` must now match a valid Philippine mobile format.

## 11. Known Limitations

- Delivery status is not tracked. The app only confirms that TextBee accepted the message. A message can still fail on the gateway phone, for example when the SIM has no load.
- Requires the TextBee Android phone to be online, with signal and SIM load.
- No user login. The app is intended for local and classroom use and is not production-hardened.
- Message history is stored in local SQLite and includes message text and phone numbers.
- Messages are limited to 480 characters.
- Uses the Django development server only.
