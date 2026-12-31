"""Push notifications to the mobile app.

Two kinds of message:
  - a notification the customer sees (order ready, repair status, intruder alert);
  - a command to one protected phone (sound the siren, lock the screen, send its location now).

Android phones are reached through Firebase Cloud Messaging (FCM):
    FCM_SERVICE_ACCOUNT_FILE   path of the service-account JSON from the Firebase console
                               (Project settings > Service accounts > Generate new private key)

iPhones are reached through Apple's own service (APNs), with no Firebase in the app:
    APNS_KEY_FILE              path of the .p8 key from developer.apple.com (Keys > Apple Push Notifications service)
    APNS_KEY_ID                the key's 10-character id
    APNS_TEAM_ID               your Apple developer team id
    APNS_BUNDLE_ID             the app's bundle id (default pt.glenntek.app)

Without these nothing is sent and the rest of the app keeps working; a protected phone
then gets its commands on its next check-in.
"""
import asyncio
import base64
import json
import logging
import os
import time

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app_auth import customer
from app_common import iso
from db import db

router = APIRouter(prefix='/api/app')
log = logging.getLogger('glenntek.app.push')

FCM_SCOPE = 'https://www.googleapis.com/auth/firebase.messaging'
ALERT_CHANNEL = 'glenntek_alerts'      # the Android app creates this notification channel when it starts
SIREN_SOUND = 'glenntek-siren.wav'     # the iPhone app writes this sound into its own folder at first start
APNS_HOSTS = ('https://api.push.apple.com', 'https://api.sandbox.push.apple.com')
_fcm = {'loaded': False, 'credentials': None, 'project': None}
_apns = {'loaded': False, 'key': None, 'key_id': '', 'team_id': '', 'jwt': '', 'jwt_at': 0.0}


# ------------------------------------------------------------- Android (FCM)

def _fcm_load():
    if _fcm['loaded']:
        return
    _fcm['loaded'] = True
    path = os.environ.get('FCM_SERVICE_ACCOUNT_FILE', '').strip()
    raw = os.environ.get('FCM_SERVICE_ACCOUNT_JSON', '').strip()
    try:
        if path and os.path.exists(path):
            with open(path, encoding='utf-8') as handle:
                info = json.load(handle)
        elif raw:
            info = json.loads(raw)
        else:
            return
        from google.oauth2 import service_account
        _fcm['credentials'] = service_account.Credentials.from_service_account_info(info, scopes=[FCM_SCOPE])
        _fcm['project'] = info['project_id']
    except Exception:
        log.exception('FCM service account could not be read; push to Android is off')


def fcm_configured():
    _fcm_load()
    return _fcm['credentials'] is not None


def _fcm_access_token():
    credentials = _fcm['credentials']
    if not credentials.valid:
        from google.auth.transport.requests import Request
        credentials.refresh(Request())
    return credentials.token


async def _deliver(message):
    """Sends one FCM message. Returns 'ok', 'gone' (the token no longer exists) or 'error'. Tests replace this."""
    try:
        token = await asyncio.to_thread(_fcm_access_token)
        async with httpx.AsyncClient(timeout=15) as client:
            result = await client.post(f'https://fcm.googleapis.com/v1/projects/{_fcm["project"]}/messages:send',
                                       headers={'Authorization': f'Bearer {token}'}, json={'message': message})
        if result.status_code == 200:
            return 'ok'
        if result.status_code == 404 or (result.status_code == 400 and 'registration token' in result.text.lower()):
            return 'gone'
        log.warning('FCM answered %s: %s', result.status_code, result.text[:300])
    except Exception:
        log.exception('FCM send failed')
    return 'error'


# --------------------------------------------------------------- iPhone (APNs)

def _apns_load():
    if _apns['loaded']:
        return
    _apns['loaded'] = True
    path = os.environ.get('APNS_KEY_FILE', '').strip()
    raw = os.environ.get('APNS_KEY_P8', '').strip().replace('\\n', '\n')
    key_id, team_id = os.environ.get('APNS_KEY_ID', '').strip(), os.environ.get('APNS_TEAM_ID', '').strip()
    try:
        if path and os.path.exists(path):
            with open(path, 'rb') as handle:
                pem = handle.read()
        elif raw:
            pem = raw.encode()
        else:
            return
        if not key_id or not team_id:
            log.warning('APNS_KEY_ID and APNS_TEAM_ID are needed with the .p8 key; push to iPhone is off')
            return
        from cryptography.hazmat.primitives import serialization
        _apns.update(key=serialization.load_pem_private_key(pem, password=None), key_id=key_id, team_id=team_id)
    except Exception:
        log.exception('APNs key could not be read; push to iPhone is off')


def apns_configured():
    _apns_load()
    return _apns['key'] is not None


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()


def _apns_jwt():
    """Apple accepts one signed token for up to an hour; a new one is made every 45 minutes."""
    if _apns['jwt'] and time.time() - _apns['jwt_at'] < 2700:
        return _apns['jwt']
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    issued = int(time.time())
    head = _b64(json.dumps({'alg': 'ES256', 'kid': _apns['key_id']}, separators=(',', ':')).encode())
    claims = _b64(json.dumps({'iss': _apns['team_id'], 'iat': issued}, separators=(',', ':')).encode())
    r, s = decode_dss_signature(_apns['key'].sign(f'{head}.{claims}'.encode(), ec.ECDSA(hashes.SHA256())))
    _apns.update(jwt=f'{head}.{claims}.{_b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))}', jwt_at=float(issued))
    return _apns['jwt']


async def _deliver_apns(token, payload, headers):
    """Sends one notification to Apple. Returns 'ok', 'gone' or 'error'. Tests replace this.

    A phone running a build made in Xcode has a "sandbox" token and one installed from TestFlight or the
    App Store a production token; Apple refuses a token sent to the wrong side, so the other side is tried once.
    """
    first = 1 if os.environ.get('APNS_SANDBOX', '') == '1' else 0
    try:
        async with httpx.AsyncClient(http2=True, timeout=15) as client:
            for host in (APNS_HOSTS[first], APNS_HOSTS[1 - first]):
                result = await client.post(f'{host}/3/device/{token}', json=payload, headers={
                    **headers, 'authorization': f'bearer {_apns_jwt()}',
                    'apns-topic': os.environ.get('APNS_BUNDLE_ID', 'pt.glenntek.app')})
                if result.status_code == 200:
                    return 'ok'
                reason = (result.json() if result.content else {}).get('reason', '')
                if result.status_code == 400 and reason == 'BadDeviceToken':
                    continue                    # wrong side: try the other one
                if result.status_code == 410 or reason in ('Unregistered', 'DeviceTokenNotForTopic'):
                    return 'gone'
                log.warning('APNs answered %s: %s', result.status_code, reason)
                return 'error'
            return 'gone'                       # refused by both sides: the token is not valid
    except Exception:
        log.exception('APNs send failed')
    return 'error'


# ------------------------------------------------------------------- sending

def push_configured():
    """True when at least one of the two services is set up."""
    return fcm_configured() or apns_configured()


def _text(data):
    return {key: str(value) for key, value in (data or {}).items() if value is not None}


async def _forget(token):
    await db.push_tokens.delete_one({'token': token})
    await db.devices.update_many({'push_token': token}, {'$set': {'push_token': None}})


async def _send(targets, android, iphone):
    """`targets` are push_tokens documents. `android(token)` builds the FCM message; `iphone()` returns (payload, headers) or None."""
    sent, seen = 0, set()
    for target in targets:
        token = target['token']
        if token in seen:
            continue
        seen.add(token)
        if target.get('platform') == 'ios':
            built = iphone() if apns_configured() else None
            outcome = await _deliver_apns(token, *built) if built else 'off'
        else:
            outcome = await _deliver(android(token)) if fcm_configured() else 'off'
        if outcome == 'ok':
            sent += 1
        elif outcome == 'gone':
            await _forget(token)
    return sent


def _apns_command(data):
    """What an iPhone can do with a command. It cannot be locked by an app, so `device_lock` has no iPhone form."""
    kind = data.get('type')
    extra = _text(data)
    if kind == 'device_siren':
        body = data.get('lost_message') or 'Este telemóvel foi marcado como perdido. / This phone was marked as lost.'
        return ({'aps': {'alert': {'title': 'Glenntek', 'body': body}, 'sound': SIREN_SOUND,
                         'interruption-level': 'time-sensitive', 'content-available': 1}, **extra},
                {'apns-push-type': 'alert', 'apns-priority': '10', 'apns-collapse-id': 'glenntek-siren'})
    if kind in ('device_siren_stop', 'device_ping'):
        # A silent wake-up. iOS delivers these when it sees fit, so the app also checks in by itself.
        return ({'aps': {'content-available': 1}, **extra}, {'apns-push-type': 'background', 'apns-priority': '5'})
    return None


async def send_command(token, data, ttl=3600, platform='android'):
    """An order for one phone. On Android it is silent and wakes the app's own service even when the phone is locked."""
    if not token:
        return 0
    target = await db.push_tokens.find_one({'token': token}, {'_id': 0}) or {'token': token, 'platform': platform or 'android'}
    return await _send([target], lambda t: {
        'token': t, 'data': _text(data),
        'android': {'priority': 'HIGH', 'ttl': f'{ttl}s', 'collapse_key': str(data.get('type', 'command'))}},
        lambda: _apns_command(data))


async def notify_customer(customer_id, title, body, data=None, skip_token=None):
    """A notification on every phone where this customer is signed in (except `skip_token`)."""
    targets = [t async for t in db.push_tokens.find({'customer_id': customer_id}, {'_id': 0}) if t['token'] != skip_token]
    payload = _text({**(data or {}), 'title': title, 'message': body})
    return await _send(targets, lambda t: {
        'token': t, 'notification': {'title': title, 'body': body}, 'data': payload,
        'android': {'priority': 'HIGH', 'ttl': '86400s',
                    'notification': {'channel_id': ALERT_CHANNEL, 'sound': 'default', 'visibility': 'PRIVATE'}}},
        lambda: ({'aps': {'alert': {'title': title, 'body': body}, 'sound': 'default'}, **_text(data)},
                 {'apns-push-type': 'alert', 'apns-priority': '10'}))


class TokenInput(BaseModel):
    token: str = Field(min_length=20, max_length=400)
    platform: str = Field(default='android', max_length=20)
    device_id: str | None = Field(default=None, max_length=60)


@router.post('/push/register')
async def register_token(body: TokenInput, user=Depends(customer)):
    """The phone's messages go to the account signed in on it now, and to nobody else."""
    platform = 'ios' if body.platform == 'ios' else 'android'
    await db.push_tokens.update_one({'token': body.token}, {'$set': {
        'token': body.token, 'customer_id': user['id'], 'platform': platform, 'updated_at': iso()}}, upsert=True)
    if body.device_id:
        # The protected phone itself: its commands (siren, lock) are sent to this token only.
        await db.devices.update_one({'id': body.device_id, 'customer_id': user['id']}, {'$set': {'push_token': body.token}})
    return {'ok': True, 'push': apns_configured() if platform == 'ios' else fcm_configured()}


@router.post('/push/unregister')
async def unregister_token(body: TokenInput, user=Depends(customer)):
    await db.push_tokens.delete_one({'token': body.token, 'customer_id': user['id']})
    return {'ok': True}
