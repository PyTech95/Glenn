"""Customer accounts for the mobile app.

A customer signs in with email and password and gets a token. The app sends it as
"Authorization: Bearer <token>" on every request; the phone's own protection service
(Android) uses the same token to report an intruder. Tokens are kept as hashes, so a
copy of the database cannot be used to sign in.

Admins of the website are a different thing: they use the cookie session in auth.py.
"""
import asyncio
import hmac
import re
import secrets
from datetime import timedelta
from html import escape
from typing import Literal

import bcrypt
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from pymongo.errors import DuplicateKeyError

from app_common import allow, aware, clean, fail, iso, new_id, sha, utc
from app_mail import layout, mail_configured, send_mail
from auth import rate_limit
from db import db

router = APIRouter(prefix='/api/app')

SESSION_DAYS = 180
RESET_MINUTES = 30
CONSENT_VERSION = '2026-12'
PHONE = re.compile(r'\+?[\d\s()\-]{7,24}')
# Compared against when the email is unknown, so that a wrong email takes as long as a wrong password.
_DUMMY_HASH = bcrypt.hashpw(b'glenntek-no-such-account', bcrypt.gensalt())


def _hash(password):
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def _check(password, password_hash):
    return bcrypt.checkpw(password.encode()[:72], password_hash.encode() if isinstance(password_hash, str) else password_hash)


def valid_phone(value):
    value = (value or '').strip()
    if value and not PHONE.fullmatch(value):
        raise ValueError('Número de telefone inválido')
    return value


class Address(BaseModel):
    line1: str = Field(default='', max_length=160)
    line2: str = Field(default='', max_length=160)
    postal_code: str = Field(default='', max_length=8)
    city: str = Field(default='', max_length=80)

    @field_validator('postal_code')
    @classmethod
    def postal_valid(cls, value):
        if value and not re.fullmatch(r'\d{4}-\d{3}', value):
            raise ValueError('Use o formato 0000-000')
        return value


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    phone: str = Field(default='', max_length=24)
    language: Literal['pt', 'en'] = 'pt'
    consent: bool
    marketing_consent: bool = False

    @field_validator('phone')
    @classmethod
    def phone_valid(cls, value):
        return valid_phone(value)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class ProfileInput(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=24)
    language: Literal['pt', 'en'] | None = None
    marketing_consent: bool | None = None
    address: Address | None = None
    my_brand: str | None = Field(default=None, max_length=40)
    my_model: str | None = Field(default=None, max_length=60)

    @field_validator('phone')
    @classmethod
    def phone_valid(cls, value):
        return None if value is None else valid_phone(value)


class PasswordInput(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class ForgotInput(BaseModel):
    email: EmailStr


class ResetInput(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r'^\d{6}$')
    password: str = Field(min_length=8, max_length=72)


class DeleteInput(BaseModel):
    password: str = Field(min_length=1, max_length=72)


def public_user(user):
    return {'id': user['id'], 'name': user['name'], 'email': user['email'], 'phone': user.get('phone', ''),
            'language': user.get('language', 'pt'), 'marketing_consent': bool(user.get('marketing_consent')),
            'address': user.get('address') or Address().model_dump(),
            'my_brand': user.get('my_brand', ''), 'my_model': user.get('my_model', ''),
            'created_at': user.get('created_at')}


async def _new_session(user, request):
    token = secrets.token_urlsafe(40)
    await db.app_sessions.insert_one({
        'token_hash': sha(token), 'customer_id': user['id'], 'created_at': iso(),
        'expires': utc() + timedelta(days=SESSION_DAYS),
        'agent': request.headers.get('user-agent', '')[:200]})
    return token


def _bearer(request):
    header = request.headers.get('authorization', '')
    return header[7:].strip() if header[:7].lower() == 'bearer ' else ''


async def _session_user(request):
    token = _bearer(request)
    if not token or len(token) > 200:
        return None
    session = await db.app_sessions.find_one({'token_hash': sha(token), 'expires': {'$gt': utc()}})
    if not session:
        return None
    user = await db.customers.find_one({'id': session['customer_id'], 'active': True})
    if not user:
        return None
    # A token that is used stays valid: push its end date forward once it has less than 150 days left.
    if aware(session['expires']) - utc() < timedelta(days=SESSION_DAYS - 30):
        await db.app_sessions.update_one({'token_hash': session['token_hash']},
                                         {'$set': {'expires': utc() + timedelta(days=SESSION_DAYS)}})
    clean(user)
    user['token_hash'] = session['token_hash']
    return user


async def customer(request: Request):
    """Dependency: the signed-in customer, or 401."""
    user = await _session_user(request)
    if not user:
        fail(401, 'auth_required', 'Inicie sessão para continuar')
    return user


async def customer_optional(request: Request):
    """Dependency: the signed-in customer, or None for a guest."""
    return await _session_user(request)


@router.post('/auth/register', status_code=201)
async def register(body: RegisterInput, request: Request):
    await rate_limit(request, 'app-register', 10, 3600)
    if not body.consent:
        fail(422, 'consent_required', 'É necessário aceitar a política de privacidade')
    email = str(body.email).lower()
    user = {'id': new_id(), 'email': email, 'name': body.name.strip(), 'phone': body.phone,
            'password_hash': await asyncio.to_thread(_hash, body.password), 'language': body.language,
            'marketing_consent': body.marketing_consent, 'consent_version': CONSENT_VERSION,
            'active': True, 'created_at': iso(), 'updated_at': iso()}
    try:
        await db.customers.insert_one(dict(user))
    except DuplicateKeyError:
        fail(409, 'email_taken', 'Já existe uma conta com este email. Inicie sessão.')
    return {'token': await _new_session(user, request), 'user': public_user(user)}


@router.post('/auth/login')
async def login(body: LoginInput, request: Request):
    await rate_limit(request, 'app-login', 20, 900)
    email = str(body.email).lower()
    # Per account as well as per address: ten wrong tries lock the account for fifteen minutes.
    if not await allow(f'app-login:{email}', 10, 900):
        fail(429, 'too_many', 'Demasiadas tentativas. Aguarde alguns minutos.')
    user = await db.customers.find_one({'email': email, 'active': True})
    valid = await asyncio.to_thread(_check, body.password, user['password_hash'] if user else _DUMMY_HASH)
    if not user or not valid:
        fail(401, 'bad_credentials', 'Email ou palavra-passe incorretos')
    await db.customers.update_one({'id': user['id']}, {'$set': {'last_login_at': iso()}})
    return {'token': await _new_session(user, request), 'user': public_user(user)}


@router.post('/auth/logout')
async def logout(user=Depends(customer)):
    await db.app_sessions.delete_one({'token_hash': user['token_hash']})
    # The phone stops getting this account's notifications; its protection settings are cleared by the app.
    return {'ok': True}


@router.post('/auth/forgot')
async def forgot(body: ForgotInput, request: Request):
    """Emails a six-digit code. The answer is the same whether or not the account exists."""
    await rate_limit(request, 'app-forgot', 5, 3600)
    if not mail_configured():
        fail(503, 'mail_unavailable', 'A recuperação por email não está disponível. Contacte a loja.')
    email = str(body.email).lower()
    user = await db.customers.find_one({'email': email, 'active': True})
    if user and await allow(f'app-forgot:{email}', 3, 3600):
        code = f'{secrets.randbelow(1000000):06d}'
        await db.customers.update_one({'id': user['id']}, {'$set': {'reset': {
            'code_hash': sha(f'{user["id"]}:{code}'), 'expires': iso(utc() + timedelta(minutes=RESET_MINUTES)), 'tries': 0}}})
        english = user.get('language') == 'en'
        title = 'Your Glenntek code' if english else 'O seu código Glenntek'
        lines = [
            ('Use this code in the Glenntek app to choose a new password:' if english
             else 'Use este código na app Glenntek para escolher uma nova palavra-passe:'),
            f'<span style="font-size:30px;font-weight:bold;letter-spacing:6px;color:#0e5b52">{escape(code)}</span>',
            (f'It is valid for {RESET_MINUTES} minutes. If you did not ask for it, ignore this email.' if english
             else f'É válido durante {RESET_MINUTES} minutos. Se não fez este pedido, ignore este email.')]
        await send_mail([email], title, layout(title, lines, footer='Glenntek · Alverca do Ribatejo'))
    return {'ok': True}


@router.post('/auth/reset')
async def reset(body: ResetInput, request: Request):
    await rate_limit(request, 'app-reset', 20, 3600)
    email = str(body.email).lower()
    user = await db.customers.find_one({'email': email, 'active': True})
    saved = (user or {}).get('reset') or {}
    expired = not saved or saved.get('expires', '') < iso() or saved.get('tries', 0) >= 5
    if expired or not hmac.compare_digest(saved.get('code_hash', ''), sha(f'{user["id"]}:{body.code}')):
        if user and saved:
            await db.customers.update_one({'id': user['id']}, {'$inc': {'reset.tries': 1}})
        fail(400, 'bad_code', 'Código inválido ou expirado. Peça um novo código.')
    await db.customers.update_one({'id': user['id']}, {
        '$set': {'password_hash': await asyncio.to_thread(_hash, body.password), 'updated_at': iso()},
        '$unset': {'reset': ''}})
    # Whoever had the old password is signed out everywhere.
    await db.app_sessions.delete_many({'customer_id': user['id']})
    return {'token': await _new_session(user, request), 'user': public_user(user)}


@router.get('/me')
async def me(user=Depends(customer)):
    return public_user(user)


@router.patch('/me')
async def update_me(body: ProfileInput, user=Depends(customer)):
    change = body.model_dump(exclude_none=True)
    if 'name' in change:
        change['name'] = change['name'].strip()
    if change:
        change['updated_at'] = iso()
        await db.customers.update_one({'id': user['id']}, {'$set': change})
    return public_user({**user, **change})


@router.post('/me/password')
async def change_password(body: PasswordInput, request: Request, user=Depends(customer)):
    await rate_limit(request, 'app-password', 10, 900)
    if not await asyncio.to_thread(_check, body.current_password, user['password_hash']):
        fail(403, 'bad_credentials', 'A palavra-passe atual não está correta')
    await db.customers.update_one({'id': user['id']}, {'$set': {
        'password_hash': await asyncio.to_thread(_hash, body.new_password), 'updated_at': iso()}})
    # Other phones are signed out; this one stays.
    await db.app_sessions.delete_many({'customer_id': user['id'], 'token_hash': {'$ne': user['token_hash']}})
    return {'ok': True}


@router.post('/me/confirm')
async def confirm_owner(body: DeleteInput, request: Request, user=Depends(customer)):
    """Checks the account's password before the app ends theft protection on a phone (switching it off,
    removing the phone, signing out). Whoever grabbed a phone while it was unlocked does not know it."""
    await rate_limit(request, 'app-confirm', 10, 900)
    if not await asyncio.to_thread(_check, body.password, user['password_hash']):
        fail(403, 'wrong_password', 'A palavra-passe não está correta')
    return {'ok': True}


@router.post('/me/delete')
async def delete_me(body: DeleteInput, request: Request, user=Depends(customer)):
    """Deletes the account and what belongs to it. Orders and repair requests stay with the shop, without the account."""
    await rate_limit(request, 'app-delete', 10, 900)
    if not await asyncio.to_thread(_check, body.password, user['password_hash']):
        fail(403, 'bad_credentials', 'A palavra-passe não está correta')
    from app_devices import erase_customer_devices
    await erase_customer_devices(user['id'])
    await db.push_tokens.delete_many({'customer_id': user['id']})
    await db.app_sessions.delete_many({'customer_id': user['id']})
    await db.orders.update_many({'customer_id': user['id']}, {'$set': {'customer_id': None, 'account_deleted': True}})
    await db.leads.update_many({'customer_id': user['id']}, {'$set': {'customer_id': None}})
    await db.customers.delete_one({'id': user['id']})
    return {'ok': True}
