"""Runs the whole API on your own computer with a throw-away database in memory.

For working on the mobile app without MongoDB and without touching the live site:

    cd backend
    pip install -r requirements-dev.txt
    python dev_local.py            # http://localhost:8001

Then, in another terminal:  cd mobile && npm run dev

Everything is lost when you stop it. On each start it creates:
  - the example products, on sale and with stock;
  - a customer:  demo@glenntek.pt  /  glenntek-demo
    with one protected phone, two captures (drawn pictures) and a SIM alert;
  - an admin:    admin@glenntek.pt /  glenntek-admin-demo   (http://localhost:3000/admin, if you run the website too)

NEVER use this file on the server: it has fixed passwords and keeps nothing.
"""
import io
import os
import sys
from contextlib import asynccontextmanager

os.environ.setdefault('MONGO_URL', 'mongodb://in-memory')
os.environ.setdefault('DB_NAME', 'glenntek_local')
os.environ.setdefault('FRONTEND_ORIGIN', 'http://localhost:3000')
os.environ.setdefault('SITE_URL', 'http://localhost:8001')
os.environ.setdefault('ADMIN_SETUP_TOKEN', 'local-setup-token')
os.environ.setdefault('EMAIL_FROM_NAME', 'Glenntek')
os.environ.setdefault('APP_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,https://localhost,capacitor://localhost')

import motor.motor_asyncio as motor_asyncio  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

motor_asyncio.AsyncIOMotorClient = AsyncMongoMockClient

import uvicorn  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import server  # noqa: E402
from app_auth import _hash  # noqa: E402
from app_common import iso, new_id, utc  # noqa: E402
from app_media import save_image  # noqa: E402
from app_seed import SAMPLE_PRODUCTS  # noqa: E402
from app_shop import ProductInput  # noqa: E402
from db import db  # noqa: E402


def drawing(label, colour):
    """A stand-in for a camera photo: a silhouette on a plain background."""
    image = Image.new('RGB', (960, 1280), colour)
    draw = ImageDraw.Draw(image)
    draw.ellipse((330, 300, 630, 620), fill=(235, 238, 236))
    draw.rounded_rectangle((210, 660, 750, 1280), radius=160, fill=(235, 238, 236))
    draw.text((40, 40), label, fill=(255, 255, 255))
    out = io.BytesIO()
    image.save(out, 'JPEG', quality=82)
    return out.getvalue()


async def demo_data():
    from datetime import timedelta
    if await db.customers.find_one({'email': 'demo@glenntek.pt'}):
        return
    for index, sample in enumerate(SAMPLE_PRODUCTS):
        product = {**ProductInput(**sample).model_dump(), 'id': new_id(), 'active': True, 'stock': 12 if index % 5 else 2,
                   'featured': index in (0, 5, 9), 'created_at': iso(), 'updated_at': iso()}
        if index == 1:
            product['compare_at_cents'] = product['price_cents'] + 300
        if index == 3:
            product['stock'] = 0
        await db.products.insert_one(product)
    user = {'id': new_id(), 'email': 'demo@glenntek.pt', 'name': 'Ana Demo', 'phone': '+351 912 345 678',
            'password_hash': _hash('glenntek-demo'), 'language': 'pt', 'marketing_consent': False, 'consent_version': 'local',
            'active': True, 'created_at': iso(), 'updated_at': iso(), 'my_brand': 'Apple', 'my_model': 'iPhone 15'}
    await db.customers.insert_one(user)
    device = {'id': new_id(), 'customer_id': user['id'], 'name': 'Pixel 8 da Ana', 'platform': 'android', 'model': 'Google Pixel 8',
              'lock_threshold': 3, 'siren_on_intruder': True, 'siren_on_sim': True, 'lost_message': 'Telemóvel perdido. Ligue 912 345 678.',
              'contact_phone': '+351 912 345 678', 'locked': False, 'siren_active': False, 'lock_pending': False, 'push_token': None,
              'created_at': iso(utc() - timedelta(days=20)), 'last_seen': iso(utc() - timedelta(minutes=7)), 'last_lat': 38.8990, 'last_lng': -9.0386,
              'last_accuracy': 14, 'last_located_at': iso(utc() - timedelta(minutes=7)), 'last_battery': 76, 'protection_ready': True,
              'app_version': '1.0.0', 'os': 'Android 15'}
    await db.devices.insert_one(device)
    for days, attempts, both in ((2, 3, True), (9, 4, False)):
        keep = utc() + timedelta(days=90)
        front = await save_image(drawing('front camera (demo)', (52, 78, 92)), 'intruder', owner_id=user['id'], max_side=1280, expires=keep)
        back = await save_image(drawing('back camera (demo)', (96, 84, 60)), 'intruder', owner_id=user['id'], max_side=1280, expires=keep) if both else None
        await db.intruder_events.insert_one({
            'id': new_id(), 'customer_id': user['id'], 'device_id': device['id'], 'device_name': device['name'], 'attempt_count': attempts,
            'source': 'unlock', 'latitude': 38.9012, 'longitude': -9.0351, 'photo_front': front, 'photo_back': back, 'triggered_lock': True,
            'view_token': new_id().replace('-', ''), 'view_expires': iso(utc() + timedelta(days=30)),
            'created_at': iso(utc() - timedelta(days=days, hours=3)), 'expires_at': keep})
    await db.theft_events.insert_one({'id': new_id(), 'customer_id': user['id'], 'device_id': device['id'], 'device_name': device['name'],
                                      'type': 'sim_removed', 'latitude': 38.9012, 'longitude': -9.0351,
                                      'created_at': iso(utc() - timedelta(days=9, hours=2)), 'expires_at': utc() + timedelta(days=90)})
    await db.trusted_contacts.insert_one({'id': new_id(), 'customer_id': user['id'], 'name': 'Rui (irmão)', 'email': 'rui@example.com',
                                          'phone': '', 'created_at': iso()})
    await db.admins.update_one({'id': 'owner'}, {'$setOnInsert': {
        'id': 'owner', 'email': 'admin@glenntek.pt', 'password_hash': _hash('glenntek-admin-demo'), 'active': True, 'created_at': iso()}}, upsert=True)


_normal_start = server.app.router.lifespan_context


@asynccontextmanager
async def _start_with_demo(app):
    async with _normal_start(app):      # the website's own seed and indexes first
        await demo_data()
        yield


server.app.router.lifespan_context = _start_with_demo


if __name__ == '__main__':
    if os.environ.get('MONGO_URL') != 'mongodb://in-memory':
        sys.exit('dev_local.py only runs with its own in-memory database. Unset MONGO_URL and try again.')
    print('\n  Glenntek API (local, in memory)   http://localhost:8001/api/health')
    print('  Customer: demo@glenntek.pt / glenntek-demo')
    print('  Admin:    admin@glenntek.pt / glenntek-admin-demo\n')
    uvicorn.run(server.app, host=os.environ.get('HOST', '127.0.0.1'), port=int(os.environ.get('PORT', '8001')), log_level='info')
