"""Theft protection for phones that run the Glenntek app.

What an Android phone does on its own (see mobile/native-android):
  - after too many wrong unlock attempts it takes a photo with the front and the back camera,
    reads its location and reports here  ->  POST /devices/{id}/intruder
  - it reports when the SIM is removed and when it is switched off or on  ->  /devices/{id}/theft-event
  - it reports where it is  ->  /devices/{id}/ping

What an iPhone does (see mobile/native-ios): Apple lets no app see wrong passcodes, use the camera
behind the lock screen or lock the phone. An iPhone therefore only reports where it is, rings when
its owner marks it as lost, and reports its movement alarm.

On both: the movement alarm ("alarm" event) that the owner switches on before leaving the phone on
a table, and the phone's "passport" (IMEI, serial number, where it was bought) for the police, the
operator and the insurer.

What the owner does from another phone or the same account:
  - mark the phone as lost (it then reports where it is every few seconds, and the trusted contacts
    get its last location), sound the siren, lock the screen, ask for the location, mark it as safe.

Every answer to the phone carries a "state" (siren on or off, lock now), so a phone that is
offline for push messages still follows the owner's last instruction at its next report.

Privacy: photos and locations belong to the customer. They are shown to the customer, and
to the trusted contacts the customer names, through a link that stops working after 30 days.
The shop's admin panel has no access to them. Everything is deleted after 90 days.
"""
import base64
import logging
import re
import secrets
from datetime import timedelta
from html import escape
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field, field_validator

from app_auth import customer, valid_phone
from app_common import allow, fail, iso, new_id, sha, site_url, utc
from app_mail import layout, mail_configured, send_mail
from app_media import BadImage, delete_images, load_image, save_image
from app_push import notify_customer, push_configured, send_command
from db import db

router = APIRouter(prefix='/api/app')
log = logging.getLogger('glenntek.app.devices')

MAX_DEVICES = 5
MAX_CONTACTS = 5
PHOTO_BYTES = 1_500_000        # one photo, after decoding
VIEW_DAYS = 30                 # how long the link in an alert email works
KEEP_DAYS = 90                 # after this, captures and their photos are deleted
TRAIL_DAYS = 30
CONSENT_VERSION = '2026-12'


# --------------------------------------------------------------------- models

class DeviceInput(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    platform: Literal['android', 'ios'] = 'android'
    model: str = Field(default='', max_length=80)
    lock_threshold: int = Field(default=3, ge=2, le=5)
    siren_on_intruder: bool = True
    siren_on_sim: bool = True
    lost_message: str = Field(default='', max_length=160)
    contact_phone: str = Field(default='', max_length=24)
    consent: bool = False
    # The phone's "passport": what the police, the operator and the insurer ask for after a theft.
    imei: str = Field(default='', max_length=20)
    imei2: str = Field(default='', max_length=20)
    serial: str = Field(default='', max_length=40)
    purchase_date: str = Field(default='', max_length=10)
    purchase_store: str = Field(default='', max_length=80)
    passport_notes: str = Field(default='', max_length=500)

    @field_validator('contact_phone')
    @classmethod
    def phone_valid(cls, value):
        return valid_phone(value)

    @field_validator('imei', 'imei2')
    @classmethod
    def imei_valid(cls, value):
        digits = re.sub(r'[\s/-]', '', value or '')
        if digits and not re.fullmatch(r'\d{14,17}', digits):
            raise ValueError('O IMEI tem 15 algarismos. Marque *#06# no telemóvel para o ver.')
        return digits

    @field_validator('purchase_date')
    @classmethod
    def date_valid(cls, value):
        if value and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            raise ValueError('Use a data no formato AAAA-MM-DD')
        return value


class PingInput(BaseModel):
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    accuracy: float | None = Field(default=None, ge=0, le=1_000_000)
    battery: int | None = Field(default=None, ge=0, le=100)
    protection_ready: bool | None = None
    app_version: str | None = Field(default=None, max_length=20)
    os: str | None = Field(default=None, max_length=40)
    push_token: str | None = Field(default=None, min_length=20, max_length=400)   # the phone's current push address
    siren_stopped: bool = False     # the owner unlocked the phone and silenced the siren on it
    siren_sounding: bool = False    # the phone started its siren by itself (wrong PINs or SIM removed, perhaps with no connection)
    on_alert: bool = False          # the phone went on alert by itself and its report about why may not have arrived yet


class IntruderInput(BaseModel):
    photo_base64: str | None = Field(default=None, max_length=2_200_000)
    photo_back_base64: str | None = Field(default=None, max_length=2_200_000)
    attempt_count: int = Field(default=1, ge=0, le=50)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    # unlock: wrong PIN or pattern · sim: SIM removed · trail: repeated while the phone is on alert · test: "Test capture" in the app
    source: Literal['unlock', 'sim', 'trail', 'test'] = 'unlock'
    late: bool = False              # kept on the phone while it had no connection and sent afterwards


class TheftEventInput(BaseModel):
    # alarm: the movement alarm the owner had switched on went off (phone picked up or unplugged)
    type: Literal['sim_removed', 'power_off', 'device_booted', 'alarm'] = 'sim_removed'
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    late: bool = False              # kept on the phone while it had no connection and sent afterwards


class SirenInput(BaseModel):
    active: bool = True


class ContactInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    phone: str = Field(default='', max_length=24)

    @field_validator('phone')
    @classmethod
    def phone_valid(cls, value):
        return valid_phone(value)


# -------------------------------------------------------------------- helpers

DEVICE_FIELDS = ('id', 'name', 'platform', 'model', 'lock_threshold', 'siren_on_intruder', 'siren_on_sim', 'lost_message',
                 'contact_phone', 'locked', 'siren_active', 'created_at', 'last_seen', 'last_lat', 'last_lng', 'last_accuracy',
                 'last_located_at', 'last_battery', 'protection_ready', 'app_version', 'os',
                 'imei', 'imei2', 'serial', 'purchase_date', 'purchase_store', 'passport_notes')


def public_device(device):
    out = {key: device.get(key) for key in DEVICE_FIELDS}
    out['locked'] = bool(device.get('locked'))
    out['siren_active'] = bool(device.get('siren_active'))
    out['has_push'] = bool(device.get('push_token'))
    return out


def device_state(device, lock_now=False):
    """What the phone has to do now. It is part of every answer the phone gets."""
    return {'locked': bool(device.get('locked')), 'siren_active': bool(device.get('siren_active')), 'lock_now': bool(lock_now),
            'lost_message': device.get('lost_message', ''), 'contact_phone': device.get('contact_phone', ''),
            'threshold': device.get('lock_threshold', 3), 'siren_on_intruder': device.get('siren_on_intruder', True),
            'siren_on_sim': device.get('siren_on_sim', True)}


def public_event(event):
    return {'id': event['id'], 'device_id': event['device_id'], 'device_name': event.get('device_name', ''),
            'attempt_count': event.get('attempt_count', 0), 'source': event.get('source', 'unlock'),
            'latitude': event.get('latitude'), 'longitude': event.get('longitude'),
            'has_photo': bool(event.get('photo_front')), 'has_photo_back': bool(event.get('photo_back')),
            'triggered_lock': bool(event.get('triggered_lock')), 'created_at': event['created_at']}


async def own_device(device_id, user):
    device = await db.devices.find_one({'id': device_id[:60], 'customer_id': user['id']})
    if not device:
        fail(404, 'device_not_found', 'Dispositivo não encontrado')
    return device


async def reporting_phone(device_id: str, request: Request):
    """Dependency for the reports a protected phone sends by itself: (owner, device).

    The phone proves who it is with the key it was given when it was protected (header X-Device-Key).
    That key does not depend on the account's sign-in: when the owner of a stolen phone changes the
    account's password, which signs every phone out, the stolen phone must go on reporting.
    The key dies with the device (removed from the account, or the account deleted).
    Without a key the signed-in customer is taken, as for every other address.
    """
    key = request.headers.get('x-device-key', '')
    if key and len(key) <= 200:
        device = await db.devices.find_one({'id': device_id[:60], 'key_hash': sha(key)})
        owner = await db.customers.find_one({'id': device['customer_id'], 'active': True}, {'_id': 0, 'password_hash': 0}) if device else None
        if owner:
            return owner, device
    user = await customer(request)
    return user, await own_device(device_id, user)


def _decode_photo(text):
    """The phone sends a JPEG as base64, with or without the "data:" prefix. A broken photo is dropped, the report stays."""
    if not text:
        return None
    if text.startswith('data:'):
        text = text.split(',', 1)[-1]
    try:
        raw = base64.b64decode(text, validate=True)
    except Exception:
        return None
    return raw if raw and len(raw) <= PHOTO_BYTES else None


async def _store_photo(text, owner_id, expires):
    raw = _decode_photo(text)
    if not raw:
        return None
    try:
        return await save_image(raw, 'intruder', owner_id=owner_id, max_side=1280, quality=82, expires=expires)
    except BadImage:
        return None


def _maps(latitude, longitude):
    return f'https://www.google.com/maps?q={latitude},{longitude}'


async def erase_device_data(device_id):
    events = await db.intruder_events.find({'device_id': device_id}, {'photo_front': 1, 'photo_back': 1}).to_list(5000)
    await delete_images([e.get(side) for e in events for side in ('photo_front', 'photo_back')])
    await db.intruder_events.delete_many({'device_id': device_id})
    await db.theft_events.delete_many({'device_id': device_id})
    await db.device_pings.delete_many({'device_id': device_id})


async def erase_customer_devices(customer_id):
    """Used when an account is deleted."""
    async for device in db.devices.find({'customer_id': customer_id}, {'id': 1}):
        await erase_device_data(device['id'])
    await db.devices.delete_many({'customer_id': customer_id})
    await db.trusted_contacts.delete_many({'customer_id': customer_id})


# --------------------------------------------------------------------- alerts

ALERT_TEXT = {
    # kind: (title pt, title en, text pt, text en)
    'intruder': ('Tentativa de desbloqueio em «{name}»', 'Unlock attempt on "{name}"',
                 'Alguém tentou desbloquear o telemóvel «{name}» com um código errado. Foram tiradas fotografias.',
                 'Someone tried to unlock the phone "{name}" with a wrong code. Photos were taken.'),
    'sim_removed': ('Cartão SIM retirado de «{name}»', 'SIM card removed from "{name}"',
                    'O cartão SIM foi retirado do telemóvel «{name}».', 'The SIM card was removed from the phone "{name}".'),
    'power_off': ('«{name}» foi desligado', '"{name}" was switched off',
                  'O telemóvel «{name}» foi desligado.', 'The phone "{name}" was switched off.'),
    'device_booted': ('«{name}» voltou a ligar', '"{name}" was switched on again',
                      'O telemóvel «{name}» esteve desligado e voltou a ligar.', 'The phone "{name}" was off and has been switched on again.'),
    'lost': ('«{name}» foi marcado como perdido', '"{name}" was marked as lost',
             'O telemóvel «{name}» foi marcado como perdido pelo dono. Se o encontrar ou souber onde está, avise-o.',
             'The phone "{name}" was marked as lost by its owner. If you find it or know where it is, please tell them.'),
    'alarm': ('Alarme de movimento em «{name}»', 'Movement alarm on "{name}"',
              'O alarme de movimento do telemóvel «{name}» disparou: alguém pegou nele ou desligou-o do carregador.',
              'The movement alarm of the phone "{name}" went off: someone picked it up or unplugged it.'),
}


async def _alert(user, device, kind, event):
    """Tells the owner's other phones and, for the serious events, emails the owner and the trusted contacts."""
    english = user.get('language') == 'en'
    title_pt, title_en, text_pt, text_en = ALERT_TEXT[kind]
    title = (title_en if english else title_pt).format(name=device['name'])
    text = (text_en if english else text_pt).format(name=device['name'])
    try:
        # Not to the protected phone itself: whoever is holding it would read the alert.
        await notify_customer(user['id'], title, text, {'type': 'theft', 'kind': kind, 'device_id': device['id'], 'open': '/protection'},
                              skip_token=device.get('push_token'))
    except Exception:
        log.exception('theft push failed')
    in_alert = device.get('locked') or device.get('siren_active')
    if kind in ('power_off', 'device_booted') and not in_alert:
        return      # an ordinary restart: the owner's phones were told, nobody gets an email
    if not mail_configured() or not await allow(f'theft-mail:{device["id"]}:{kind}', 1, 600):
        return
    contacts = await db.trusted_contacts.find({'customer_id': user['id']}, {'_id': 0}).to_list(MAX_CONTACTS)
    lines = [escape(text)]
    button = None
    if kind == 'intruder':
        button = (('See the photos and the location' if english else 'Ver as fotografias e a localização'),
                  f'{site_url()}/api/app/alert/{event["view_token"]}' + ('?lang=en' if english else ''))
        lines.append(escape(f'This link works for {VIEW_DAYS} days.' if english else f'Esta ligação funciona durante {VIEW_DAYS} dias.'))
    elif event.get('latitude') is not None:
        button = (('Open the last location on the map' if english else 'Abrir a última localização no mapa'),
                  _maps(event['latitude'], event['longitude']))
    lines.append(escape(('You receive this message because {who} uses Glenntek phone protection and named you as a trusted contact, '
                         'or because it is your own phone.' if english else
                         'Recebe esta mensagem porque {who} usa a proteção de telemóvel Glenntek e indicou-o como contacto de confiança, '
                         'ou porque o telemóvel é seu.').format(who=user['name'])))
    await send_mail([user['email'], *[c['email'] for c in contacts]], f'Glenntek: {title}',
                    layout(title, lines, button=button, footer='Glenntek · Alverca do Ribatejo'))


# -------------------------------------------------------------------- devices

@router.get('/protection')
async def overview(user=Depends(customer)):
    """Everything the Protection screen shows, in one answer."""
    devices = await db.devices.find({'customer_id': user['id']}).sort('created_at', -1).to_list(MAX_DEVICES)
    events = await db.intruder_events.find({'customer_id': user['id']}).sort('created_at', -1).to_list(50)
    theft = await db.theft_events.find({'customer_id': user['id']}, {'_id': 0, 'customer_id': 0, 'expires_at': 0}).sort('created_at', -1).to_list(50)
    contacts = await db.trusted_contacts.find({'customer_id': user['id']}, {'_id': 0, 'customer_id': 0}).sort('created_at', 1).to_list(MAX_CONTACTS)
    return {'devices': [public_device(d) for d in devices], 'events': [public_event(e) for e in events], 'theft_events': theft,
            'contacts': contacts, 'push': push_configured(), 'mail': mail_configured(),
            'limits': {'devices': MAX_DEVICES, 'contacts': MAX_CONTACTS, 'keep_days': KEEP_DAYS, 'view_days': VIEW_DAYS}}


@router.post('/devices', status_code=201)
async def register_device(body: DeviceInput, user=Depends(customer)):
    if not body.consent:
        fail(422, 'consent_required', 'É necessário aceitar a recolha de fotografias e localização para ativar a proteção.')
    if await db.devices.count_documents({'customer_id': user['id']}) >= MAX_DEVICES:
        fail(409, 'too_many_devices', f'Pode proteger até {MAX_DEVICES} dispositivos. Remova um para adicionar outro.')
    device = {**body.model_dump(exclude={'consent'}), 'id': new_id(), 'customer_id': user['id'], 'locked': False, 'siren_active': False,
              'lock_pending': False, 'push_token': None, 'consent_version': CONSENT_VERSION, 'consent_at': iso(),
              'created_at': iso(), 'last_seen': iso()}
    # The phone's own key for its reports (see reporting_phone). Only its hash is kept; the phone gets it this once.
    key = secrets.token_urlsafe(32)
    device['key_hash'] = sha(key)
    await db.devices.insert_one(dict(device))
    return {**public_device(device), 'device_key': key}


@router.get('/devices')
async def list_devices(user=Depends(customer)):
    devices = await db.devices.find({'customer_id': user['id']}).sort('created_at', -1).to_list(MAX_DEVICES)
    return {'items': [public_device(d) for d in devices]}


@router.put('/devices/{device_id}')
async def update_device(device_id: str, body: DeviceInput, user=Depends(customer)):
    device = await own_device(device_id, user)
    change = body.model_dump(exclude={'consent', 'platform'})
    await db.devices.update_one({'id': device['id']}, {'$set': change})
    return public_device({**device, **change})


@router.delete('/devices/{device_id}')
async def delete_device(device_id: str, user=Depends(customer)):
    device = await own_device(device_id, user)
    if device.get('siren_active'):
        await send_command(device.get('push_token'), {'type': 'device_siren_stop', 'device_id': device['id']}, platform=device.get('platform'))
    await erase_device_data(device['id'])
    await db.devices.delete_one({'id': device['id']})
    return {'ok': True}


@router.post('/devices/{device_id}/ping')
async def ping(device_id: str, body: PingInput, who=Depends(reporting_phone)):
    """The phone says where it is. The answer tells it what to do (see device_state)."""
    user, device = who
    change = {'last_seen': iso(), 'lock_pending': False}
    if body.push_token and body.push_token != device.get('push_token'):
        # Google or Apple gave the phone a new push address: orders must go there from now on.
        platform = 'ios' if device.get('platform') == 'ios' else 'android'
        await db.push_tokens.update_one({'token': body.push_token}, {'$set': {
            'token': body.push_token, 'customer_id': user['id'], 'platform': platform, 'updated_at': iso()}}, upsert=True)
        change['push_token'] = body.push_token
    if body.latitude is not None and body.longitude is not None:
        change.update(last_lat=body.latitude, last_lng=body.longitude, last_accuracy=body.accuracy, last_located_at=iso())
        await db.device_pings.insert_one({'device_id': device['id'], 'customer_id': user['id'], 'latitude': body.latitude,
                                          'longitude': body.longitude, 'accuracy': body.accuracy, 'battery': body.battery,
                                          'at': iso(), 'expires_at': utc() + timedelta(days=TRAIL_DAYS)})
    for key in ('battery', 'protection_ready', 'app_version', 'os'):
        value = getattr(body, key)
        if value is not None:
            change['last_battery' if key == 'battery' else key] = value
    if body.on_alert:
        change['locked'] = True
    if body.siren_stopped:
        change['siren_active'] = False
    elif body.siren_sounding:
        change.update(siren_active=True, locked=True)
    await db.devices.update_one({'id': device['id']}, {'$set': change})
    return {'state': device_state({**device, **change}, lock_now=device.get('lock_pending'))}


@router.get('/devices/{device_id}/state')
async def state(device_id: str, who=Depends(reporting_phone)):
    user, device = who
    return {'state': device_state(device, lock_now=device.get('lock_pending')), 'device': public_device(device)}


@router.get('/devices/{device_id}/trail')
async def trail(device_id: str, hours: int = 24, user=Depends(customer)):
    device = await own_device(device_id, user)
    since = iso(utc() - timedelta(hours=max(1, min(hours, TRAIL_DAYS * 24))))
    points = await db.device_pings.find({'device_id': device['id'], 'at': {'$gte': since}},
                                        {'_id': 0, 'latitude': 1, 'longitude': 1, 'accuracy': 1, 'battery': 1, 'at': 1}).sort('at', -1).to_list(500)
    return {'points': points[::-1]}


async def _command(device, change, data):
    await db.devices.update_one({'id': device['id']}, {'$set': change})
    delivered = await send_command(device.get('push_token'), {**data, 'device_id': device['id']}, platform=device.get('platform'))
    return {'device': public_device({**device, **change}), 'push_sent': bool(delivered)}


@router.post('/devices/{device_id}/siren')
async def siren(device_id: str, body: SirenInput, user=Depends(customer)):
    device = await own_device(device_id, user)
    if body.active:
        return await _command(device, {'siren_active': True}, {'type': 'device_siren', 'lost_message': device.get('lost_message', ''),
                                                             'contact_phone': device.get('contact_phone', '')})
    return await _command(device, {'siren_active': False}, {'type': 'device_siren_stop'})


@router.post('/devices/{device_id}/lock')
async def lock(device_id: str, user=Depends(customer)):
    """Switches the screen off and asks for the PIN again. The phone confirms with /ack; until then every report repeats the order."""
    device = await own_device(device_id, user)
    if device.get('platform') == 'ios':
        fail(409, 'not_supported', 'Um iPhone só pode ser bloqueado pela Apple: use o modo Perdido em icloud.com/find.')
    return await _command(device, {'locked': True, 'lock_pending': True}, {'type': 'device_lock'})


@router.post('/devices/{device_id}/ack')
async def ack(device_id: str, who=Depends(reporting_phone)):
    user, device = who
    await db.devices.update_one({'id': device['id']}, {'$set': {'lock_pending': False, 'last_seen': iso()}})
    return {'ok': True}


@router.post('/devices/{device_id}/locate')
async def locate(device_id: str, user=Depends(customer)):
    """Asks the phone to report its location now. Needs push messages; otherwise the phone reports at its next check-in."""
    device = await own_device(device_id, user)
    delivered = await send_command(device.get('push_token'), {'type': 'device_ping', 'device_id': device['id']}, ttl=300, platform=device.get('platform'))
    return {'push_sent': bool(delivered)}


@router.post('/devices/{device_id}/lost')
async def mark_lost(device_id: str, background: BackgroundTasks, user=Depends(customer)):
    """The owner says the phone is lost or stolen. From its next report on, the phone follows its own movements closely
    (see "locked" in device_state); the owner and the trusted contacts get an email with the last place it reported."""
    device = await own_device(device_id, user)
    event = {'id': new_id(), 'customer_id': user['id'], 'device_id': device['id'], 'device_name': device['name'], 'type': 'lost',
             'latitude': device.get('last_lat'), 'longitude': device.get('last_lng'), 'created_at': iso(),
             'expires_at': utc() + timedelta(days=KEEP_DAYS)}
    if not device.get('locked'):
        await db.theft_events.insert_one(dict(event))
    answer = await _command(device, {'locked': True}, {'type': 'device_ping'})
    if not device.get('locked'):
        background.add_task(_alert, user, {**device, 'locked': True}, 'lost', event)
    return answer


@router.post('/devices/{device_id}/recover')
async def recover(device_id: str, user=Depends(customer)):
    """The phone is safe again: stop the siren and leave the alert."""
    device = await own_device(device_id, user)
    return await _command(device, {'locked': False, 'siren_active': False, 'lock_pending': False}, {'type': 'device_siren_stop'})


# ------------------------------------------------- reports from the phone itself

@router.post('/devices/{device_id}/intruder', status_code=201)
async def report_intruder(device_id: str, body: IntruderInput, background: BackgroundTasks, who=Depends(reporting_phone)):
    user, device = who
    if not await allow(f'intruder:{device["id"]}', 40, 3600):
        fail(429, 'too_many', 'Demasiados registos. Tente mais tarde.')
    if body.source == 'trail' and not body.photo_base64 and not body.photo_back_base64:
        # A follow-up without a photograph adds nothing: the position already arrives with the phone's pings.
        return {'event': None, 'state': device_state(device)}
    keep_until = utc() + timedelta(days=KEEP_DAYS)
    front = await _store_photo(body.photo_base64, user['id'], keep_until)
    back = await _store_photo(body.photo_back_base64, user['id'], keep_until)
    triggered = body.source == 'unlock' and body.attempt_count >= device.get('lock_threshold', 3)
    change = {'last_seen': iso()}
    if body.latitude is not None and body.longitude is not None:
        change.update(last_lat=body.latitude, last_lng=body.longitude, last_located_at=iso())
    if triggered:
        change['locked'] = True
        # A report that arrives hours late must not start a siren the owner has long since silenced.
        if device.get('siren_on_intruder', True) and not body.late:
            change['siren_active'] = True
    await db.devices.update_one({'id': device['id']}, {'$set': change})
    device = {**device, **change}
    event = {'id': new_id(), 'customer_id': user['id'], 'device_id': device['id'], 'device_name': device['name'],
             'attempt_count': body.attempt_count, 'source': body.source, 'latitude': body.latitude, 'longitude': body.longitude,
             'photo_front': front, 'photo_back': back, 'triggered_lock': triggered,
             'view_token': new_id().replace('-', ''), 'view_expires': iso(utc() + timedelta(days=VIEW_DAYS)),
             'created_at': iso(), 'expires_at': keep_until}
    await db.intruder_events.insert_one(dict(event))
    if body.source == 'unlock':
        background.add_task(_alert, user, device, 'intruder', event)
    return {'event': public_event(event), 'state': device_state(device)}


@router.post('/devices/{device_id}/theft-event', status_code=201)
async def report_theft_event(device_id: str, body: TheftEventInput, background: BackgroundTasks, who=Depends(reporting_phone)):
    user, device = who
    if not await allow(f'theft-event:{device["id"]}', 60, 3600):
        fail(429, 'too_many', 'Demasiados registos. Tente mais tarde.')
    latitude, longitude = body.latitude, body.longitude
    if latitude is None or longitude is None:
        # A phone that is being switched off has no time to find out where it is: use the last place it reported.
        latitude, longitude = device.get('last_lat'), device.get('last_lng')
    change = {'last_seen': iso()}
    if body.type == 'sim_removed':
        change['locked'] = True
        if device.get('siren_on_sim', True) and not body.late:
            change['siren_active'] = True
    elif body.type == 'alarm':
        # The phone is already sounding its own siren; it keeps it until the owner stops it.
        change.update(locked=True, siren_active=True)
    await db.devices.update_one({'id': device['id']}, {'$set': change})
    device = {**device, **change}
    event = {'id': new_id(), 'customer_id': user['id'], 'device_id': device['id'], 'device_name': device['name'], 'type': body.type,
             'latitude': latitude, 'longitude': longitude, 'created_at': iso(), 'expires_at': utc() + timedelta(days=KEEP_DAYS)}
    await db.theft_events.insert_one(dict(event))
    background.add_task(_alert, user, device, body.type, event)
    return {'id': event['id'], 'type': body.type, 'state': device_state(device)}


# ------------------------------------------------------------ captures, photos

@router.get('/intruder-events')
async def intruder_events(device_id: str = '', limit: int = 50, user=Depends(customer)):
    query = {'customer_id': user['id']}
    if device_id:
        query['device_id'] = device_id[:60]
    events = await db.intruder_events.find(query).sort('created_at', -1).to_list(max(1, min(limit, 200)))
    return {'items': [public_event(e) for e in events]}


@router.get('/intruder-events/{event_id}/photo/{side}')
async def intruder_photo(event_id: str, side: Literal['front', 'back'], user=Depends(customer)):
    event = await db.intruder_events.find_one({'id': event_id[:60], 'customer_id': user['id']})
    data = await load_image((event or {}).get(f'photo_{side}'), 'intruder')
    if data is None:
        fail(404, 'not_found', 'Fotografia não encontrada')
    return Response(data, media_type='image/jpeg', headers={'Cache-Control': 'private, max-age=86400'})


@router.delete('/intruder-events/{event_id}')
async def delete_intruder_event(event_id: str, user=Depends(customer)):
    event = await db.intruder_events.find_one({'id': event_id[:60], 'customer_id': user['id']})
    if not event:
        fail(404, 'not_found', 'Registo não encontrado')
    await delete_images([event.get('photo_front'), event.get('photo_back')])
    await db.intruder_events.delete_one({'id': event['id']})
    return {'ok': True}


# ----------------------------------------------------------- trusted contacts

@router.get('/contacts')
async def contacts(user=Depends(customer)):
    items = await db.trusted_contacts.find({'customer_id': user['id']}, {'_id': 0, 'customer_id': 0}).sort('created_at', 1).to_list(MAX_CONTACTS)
    return {'items': items}


@router.post('/contacts', status_code=201)
async def add_contact(body: ContactInput, background: BackgroundTasks, user=Depends(customer)):
    email = str(body.email).lower()
    if await db.trusted_contacts.count_documents({'customer_id': user['id']}) >= MAX_CONTACTS:
        fail(409, 'too_many_contacts', f'Pode indicar até {MAX_CONTACTS} contactos de confiança.')
    if await db.trusted_contacts.find_one({'customer_id': user['id'], 'email': email}):
        fail(409, 'contact_exists', 'Este contacto já está na lista.')
    contact = {'id': new_id(), 'customer_id': user['id'], 'name': body.name.strip(), 'email': email, 'phone': body.phone, 'created_at': iso()}
    await db.trusted_contacts.insert_one(dict(contact))
    if mail_configured() and await allow(f'contact-mail:{user["id"]}', 10, 86400):
        english = user.get('language') == 'en'
        title = 'You are a trusted contact' if english else 'É um contacto de confiança'
        text = (('{who} uses Glenntek phone protection and named you as a trusted contact. If someone tries to unlock that phone with a '
                 'wrong code, or removes its SIM card, you receive an email with the photos and the location. If you do not want these '
                 'messages, ask {who} to remove you.') if english else
                ('{who} usa a proteção de telemóvel Glenntek e indicou-o como contacto de confiança. Se alguém tentar desbloquear esse '
                 'telemóvel com um código errado, ou retirar o cartão SIM, recebe um email com as fotografias e a localização. Se não '
                 'quiser receber estas mensagens, peça a {who} que o remova.')).format(who=user['name'])
        background.add_task(send_mail, [email], f'Glenntek: {title}', layout(title, [escape(text)], footer='Glenntek · Alverca do Ribatejo'))
    return {key: value for key, value in contact.items() if key != 'customer_id'}


@router.delete('/contacts/{contact_id}')
async def remove_contact(contact_id: str, user=Depends(customer)):
    result = await db.trusted_contacts.delete_one({'id': contact_id[:60], 'customer_id': user['id']})
    if not result.deleted_count:
        fail(404, 'not_found', 'Contacto não encontrado')
    return {'ok': True}


@router.get('/theft-events')
async def theft_events(user=Depends(customer)):
    items = await db.theft_events.find({'customer_id': user['id']}, {'_id': 0, 'customer_id': 0, 'expires_at': 0}).sort('created_at', -1).to_list(100)
    return {'items': items}


# ---------------------------------------- the page a trusted contact opens from the email

PAGE_TEXT = {
    'pt': {'title': 'Alerta de proteção Glenntek', 'gone': 'Esta ligação já não está disponível.',
           'intro': 'Tentativa de desbloqueio com código errado no telemóvel', 'attempts': 'Tentativas falhadas', 'when': 'Data e hora (Lisboa)',
           'front': 'Câmara frontal', 'back': 'Câmara traseira', 'map': 'Abrir a localização no mapa', 'nomap': 'O telemóvel não indicou a localização.',
           'nophoto': 'Não foi possível tirar fotografias desta vez.',
           'advice': 'Se o telemóvel foi roubado, contacte a polícia e o operador. Não tente recuperá-lo sozinho.',
           'expires': 'Esta página deixa de funcionar 30 dias depois do alerta.'},
    'en': {'title': 'Glenntek protection alert', 'gone': 'This link is no longer available.',
           'intro': 'Unlock attempt with a wrong code on the phone', 'attempts': 'Failed attempts', 'when': 'Date and time (Lisbon)',
           'front': 'Front camera', 'back': 'Back camera', 'map': 'Open the location on the map', 'nomap': 'The phone did not report its location.',
           'nophoto': 'No photos could be taken this time.',
           'advice': 'If the phone was stolen, contact the police and the mobile operator. Do not try to get it back on your own.',
           'expires': 'This page stops working 30 days after the alert.'},
}
PAGE_HEADERS = {'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow', 'Referrer-Policy': 'no-referrer'}
PAGE_STYLE = ('body{margin:0;background:#f3f7f6;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1c2b28}'
              'main{max-width:640px;margin:0 auto;padding:22px 16px 40px}.brand{font-weight:800;font-size:20px;color:#1e5a96}'
              'h1{font-size:22px;line-height:1.25;color:#093f39;margin:18px 0 6px}.card{background:#fff;border-radius:14px;padding:16px;margin-top:14px}'
              'dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0;font-size:15px}dt{color:#6b7a77}dd{margin:0;font-weight:600}'
              '.photos{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}figure{margin:0}'
              'img{width:100%;border-radius:10px;display:block;background:#dfe7e5}figcaption{font-size:13px;color:#6b7a77;margin-top:5px}'
              'a.btn{display:inline-block;background:#0e5b52;color:#fff;text-decoration:none;font-weight:700;padding:13px 18px;border-radius:10px}'
              'p{line-height:1.5;font-size:15px}small{color:#6b7a77}')


def _page(lang, body, status=200):
    text = PAGE_TEXT[lang]
    html = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{text["title"]}</title><style>{PAGE_STYLE}</style></head>'
            f'<body><main><div class="brand">Glenntek</div>{body}</main></body></html>')
    return HTMLResponse(html, status_code=status, headers=PAGE_HEADERS)


async def _shared_event(token):
    event = await db.intruder_events.find_one({'view_token': token[:64]}) if token else None
    return event if event and event.get('view_expires', '') > iso() else None


def _lisbon(stamp):
    from datetime import datetime
    moment = datetime.fromisoformat(stamp)
    try:
        from zoneinfo import ZoneInfo
        return moment.astimezone(ZoneInfo('Europe/Lisbon')).strftime('%d/%m/%Y %H:%M')
    except Exception:
        return moment.strftime('%d/%m/%Y %H:%M UTC')


@router.get('/alert/{token}', response_class=HTMLResponse)
async def alert_page(token: str, request: Request, lang: str = ''):
    lang = 'en' if lang == 'en' else 'pt'
    text = PAGE_TEXT[lang]
    event = await _shared_event(token)
    if not event:
        return _page(lang, f'<h1>{text["title"]}</h1><div class="card"><p>{text["gone"]}</p></div>', 404)
    photos = ''.join(f'<figure><img src="/api/app/alert/{escape(event["view_token"], quote=True)}/photo/{side}" alt="{text[side]}">'
                     f'<figcaption>{text[side]}</figcaption></figure>'
                     for side in ('front', 'back') if event.get(f'photo_{side}'))
    photos = f'<div class="photos">{photos}</div>' if photos else f'<p>{text["nophoto"]}</p>'
    if event.get('latitude') is not None:
        place = f'<a class="btn" href="{_maps(event["latitude"], event["longitude"])}" rel="noopener noreferrer">{text["map"]}</a>'
    else:
        place = f'<p>{text["nomap"]}</p>'
    body = (f'<h1>{text["intro"]} «{escape(event.get("device_name", ""))}»</h1>'
            f'<div class="card"><dl><dt>{text["when"]}</dt><dd>{_lisbon(event["created_at"])}</dd>'
            f'<dt>{text["attempts"]}</dt><dd>{int(event.get("attempt_count", 0))}</dd></dl></div>'
            f'<div class="card">{photos}</div><div class="card">{place}</div>'
            f'<div class="card"><p>{text["advice"]}</p><small>{text["expires"]}</small></div>')
    return _page(lang, body)


@router.get('/alert/{token}/photo/{side}')
async def alert_photo(token: str, side: Literal['front', 'back']):
    event = await _shared_event(token)
    data = await load_image((event or {}).get(f'photo_{side}'), 'intruder')
    if data is None:
        return Response(status_code=404, headers=PAGE_HEADERS)
    return Response(data, media_type='image/jpeg', headers=PAGE_HEADERS)
