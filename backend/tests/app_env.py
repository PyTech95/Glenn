"""Starts the real backend on an in-memory database, for the mobile-app tests (test_app_*.py).

No server and no MongoDB are needed: `pytest tests/test_app_api.py` is enough.
Emails and push messages are caught in lists instead of being sent.
"""
import io
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def load_server():
    """Imports a fresh copy of the backend whose database lives in memory."""
    import motor.motor_asyncio as motor_asyncio
    from mongomock_motor import AsyncMongoMockClient

    for key, value in {'FRONTEND_ORIGIN': 'https://glenntek.pt', 'SITE_URL': 'https://glenntek.pt',
                       'ADMIN_SETUP_TOKEN': 'test-setup-token', 'EMAIL_FROM_NAME': 'Glenntek'}.items():
        os.environ.setdefault(key, value)
    saved = {key: os.environ.get(key) for key in ('MONGO_URL', 'DB_NAME')}
    os.environ.update(MONGO_URL='mongodb://in-memory', DB_NAME='glenntek_app_test')
    # Other test files may have imported the backend with a real database client: start clean.
    own = {path.stem for path in BACKEND.glob('*.py')}
    for name in [name for name in sys.modules if name in own]:
        del sys.modules[name]
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    real_client = motor_asyncio.AsyncIOMotorClient
    motor_asyncio.AsyncIOMotorClient = AsyncMongoMockClient
    try:
        import server
    finally:
        motor_asyncio.AsyncIOMotorClient = real_client
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return server


class Outbox:
    """Catches what would be sent: emails as (to, subject, html), Android pushes as FCM messages, iPhone pushes as APNs requests."""

    def __init__(self):
        self.mails, self.pushes, self.apns = [], [], []
        self.mail_on = True
        self.push_on = True

    def clear(self):
        self.mails.clear()
        self.pushes.clear()
        self.apns.clear()

    def install(self):
        import app_auth, app_config, app_devices, app_mail, app_push, app_shop

        async def send_mail(to, subject, html):
            app_mail._assert_safe_email(subject, html)     # the same check a real email passes
            self.mails.append((list(to), subject, html))
            return 'sent'

        async def deliver(message):
            self.pushes.append(message)
            return 'ok'

        for module in (app_auth, app_devices, app_shop):
            module.send_mail = send_mail
            module.mail_configured = lambda: self.mail_on
        app_config.mail_configured = lambda: self.mail_on
        async def deliver_apns(token, payload, headers):
            self.apns.append({'token': token, 'payload': payload, 'headers': headers})
            return 'ok'

        self.real_deliver_apns = app_push._deliver_apns
        app_push._deliver = deliver
        app_push._deliver_apns = deliver_apns
        app_push.fcm_configured = app_push.apns_configured = lambda: self.push_on
        for module in (app_push, app_config, app_devices):
            module.push_configured = lambda: self.push_on


def jpeg(width=800, height=600, colour=(30, 120, 110)):
    from PIL import Image
    out = io.BytesIO()
    Image.new('RGB', (width, height), colour).save(out, 'JPEG', quality=80)
    return out.getvalue()


def png_with_alpha(size=300):
    from PIL import Image
    out = io.BytesIO()
    Image.new('RGBA', (size, size), (200, 30, 30, 0)).save(out, 'PNG')
    return out.getvalue()
