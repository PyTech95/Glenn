"""Small helpers shared by the mobile-app modules (app_*.py).

The mobile app talks to /api/app/... with a bearer token. These modules sit next to
the website's own modules and use the same database.
"""
import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from db import db


def new_id():
    return str(uuid.uuid4())


def utc():
    return datetime.now(timezone.utc)


def iso(moment=None):
    """Timestamps are kept as ISO text, like the rest of the website's data."""
    return (moment or utc()).isoformat()


def aware(moment):
    """The database returns datetimes without a time zone; they are always UTC."""
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def site_url():
    return os.environ.get('SITE_URL', 'https://glenntek.pt').rstrip('/')


def fail(status, code, message):
    """An error the app can translate: it shows its own text for `code`, or `message` (Portuguese) when it has none."""
    raise HTTPException(status, detail={'code': code, 'message': message})


def clean(doc):
    if doc:
        doc.pop('_id', None)
    return doc


async def allow(key, limit, seconds):
    """True while `key` has been used at most `limit` times in the current window of `seconds`.

    Uses the website's rate_limits collection, which already expires old entries.
    """
    window = int(utc().timestamp()) // seconds
    item = await db.rate_limits.find_one_and_update(
        {'_id': sha(f'{key}:{window}')},
        {'$inc': {'count': 1}, '$setOnInsert': {'expires': utc() + timedelta(seconds=seconds * 2)}},
        upsert=True, return_document=True)
    return item['count'] <= limit


def euros(cents, lang='pt'):
    text = f'{cents / 100:.2f}'
    return f'€{text}' if lang == 'en' else f'{text.replace(".", ",")} €'
