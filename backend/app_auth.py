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
from fastapi.responses import HTMLResponse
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


# ------------------------------------------- deleting the account without the app (a web page)
#
# Google Play asks for a web address where a customer can delete the account when the app is no longer
# installed. This page does it with the same two calls the app makes (sign in, then delete), so the
# same limits and the same password check apply. It lives under /api/, which robots.txt already keeps
# out of search engines, and it is not part of the website's pages or sitemaps.

DELETE_TEXT = {
    'pt': {
        'title': 'Eliminar a conta da app Glenntek',
        'intro': 'Na app: Conta > Os meus dados > Eliminar a minha conta. Se já não tem a app instalada, pode eliminar a conta nesta página.',
        'gone_title': 'O que é apagado',
        'gone': 'A conta (nome, email, telemóvel e morada), os telemóveis protegidos, as fotografias e as localizações da proteção contra roubo, '
                'os contactos de confiança e o registo do telemóvel para notificações.',
        'kept_title': 'O que fica na loja',
        'kept': 'As encomendas e os pedidos de reparação já feitos ficam na loja, sem ligação à conta, para tratar do pedido e cumprir as '
                'obrigações legais de faturação.',
        'email': 'Email da conta', 'password': 'Palavra-passe',
        'sure': 'Compreendo que a conta é apagada de imediato e que isto não pode ser desfeito.',
        'button': 'Eliminar a minha conta', 'busy': 'A eliminar...',
        'forgot': 'Não se lembra da palavra-passe? Na app, use "Esqueci-me da palavra-passe".',
        'shop': 'Sem a app, contacte a loja:',
        'done': 'A sua conta foi eliminada.',
        'bad': 'Email ou palavra-passe incorretos.', 'many': 'Demasiadas tentativas. Aguarde alguns minutos e tente de novo.',
        'error': 'Não foi possível eliminar a conta. Tente de novo dentro de momentos.', 'other': 'English',
    },
    'en': {
        'title': 'Delete your Glenntek app account',
        'intro': 'In the app: Account > My details > Delete my account. If the app is no longer installed, you can delete the account on this page.',
        'gone_title': 'What is deleted',
        'gone': 'The account (name, email, phone number and address), the protected phones, the photos and locations of theft protection, '
                'the trusted contacts and the phone\'s registration for notifications.',
        'kept_title': 'What the shop keeps',
        'kept': 'Orders and repair requests already made stay with the shop, no longer linked to the account, to handle the request and to '
                'meet the legal invoicing obligations.',
        'email': 'Account email', 'password': 'Password',
        'sure': 'I understand that the account is deleted at once and that this cannot be undone.',
        'button': 'Delete my account', 'busy': 'Deleting...',
        'forgot': 'Forgot the password? In the app, use "I forgot my password".',
        'shop': 'Without the app, contact the shop:',
        'done': 'Your account has been deleted.',
        'bad': 'Wrong email or password.', 'many': 'Too many attempts. Wait a few minutes and try again.',
        'error': 'The account could not be deleted. Please try again in a moment.', 'other': 'Português',
    },
}
DELETE_STYLE = ('body{margin:0;background:#f3f7f6;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1c2b28}'
                'main{max-width:560px;margin:0 auto;padding:22px 16px 40px}.top{display:flex;justify-content:space-between;align-items:center}'
                '.brand{font-weight:800;font-size:20px;color:#1e5a96}.top a{color:#0e5b52;font-size:14px}'
                'h1{font-size:24px;line-height:1.25;color:#093f39;margin:18px 0 8px}h2{font-size:16px;color:#093f39;margin:0 0 4px}'
                'p{line-height:1.5;font-size:15px;margin:0 0 10px}.card{background:#fff;border-radius:14px;padding:16px;margin-top:14px}'
                'label{display:block;font-size:14px;font-weight:600;margin:12px 0 5px}'
                'input[type=email],input[type=password]{width:100%;box-sizing:border-box;font-size:16px;padding:12px;border:1px solid #c9d6d2;border-radius:10px}'
                '.sure{display:flex;gap:10px;align-items:flex-start;font-weight:400;margin-top:16px}.sure input{margin-top:3px;width:18px;height:18px}'
                'button{width:100%;margin-top:16px;background:#b3261e;color:#fff;border:0;font-size:16px;font-weight:700;padding:14px;border-radius:10px}'
                'button:disabled{opacity:.5}.msg{margin-top:12px;font-weight:600}.bad{color:#b3261e}.ok{color:#0e5b52;font-size:18px}small{color:#6b7a77}')
DELETE_SCRIPT = """
var form=document.getElementById('f'),msg=document.getElementById('m'),btn=document.getElementById('b'),T=window.TEXT;
function say(text,ok){msg.textContent=text;msg.className='msg '+(ok?'ok':'bad');}
async function post(path,body,token){
  var headers={'Content-Type':'application/json'};if(token)headers.Authorization='Bearer '+token;
  var answer=await fetch('/api/app'+path,{method:'POST',headers:headers,body:JSON.stringify(body)});
  var data={};try{data=await answer.json();}catch(e){}
  return {status:answer.status,data:data};
}
form.addEventListener('submit',async function(event){
  event.preventDefault();btn.disabled=true;btn.textContent=T.busy;say('',false);
  var password=form.password.value;
  try{
    var signin=await post('/auth/login',{email:form.email.value.trim(),password:password});
    if(signin.status===401||signin.status===422){say(T.bad,false);}
    else if(signin.status===429){say(T.many,false);}
    else if(signin.status!==200){say(T.error,false);}
    else{
      var gone=await post('/me/delete',{password:password},signin.data.token);
      if(gone.status===200){form.style.display='none';say(T.done,true);return;}
      say(gone.status===429?T.many:T.error,false);
    }
  }catch(e){say(T.error,false);}
  btn.disabled=false;btn.textContent=T.button;
});
"""


@router.get('/delete-account', response_class=HTMLResponse)
async def delete_account_page(lang: str = ''):
    import json
    lang = 'en' if lang == 'en' else 'pt'
    text = DELETE_TEXT[lang]
    phone = ''
    try:
        from app_config import store_info      # here, not at the top: app_config loads modules that load this one
        phone = (await store_info()).get('phone', '')
    except Exception:
        pass
    shop = f'<p>{escape(text["shop"])} <a href="tel:{escape(phone.replace(" ", ""), quote=True)}">{escape(phone)}</a></p>' if phone else ''
    other = '' if lang == 'en' else '?lang=en'
    words = {key: text[key] for key in ('busy', 'button', 'bad', 'many', 'error', 'done')}
    html = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{escape(text["title"])}</title><style>{DELETE_STYLE}</style></head><body><main>'
            f'<div class="top"><div class="brand">Glenntek</div><a href="/api/app/delete-account{other}">{text["other"]}</a></div>'
            f'<h1>{escape(text["title"])}</h1><p>{escape(text["intro"])}</p>'
            f'<div class="card"><h2>{escape(text["gone_title"])}</h2><p>{escape(text["gone"])}</p>'
            f'<h2>{escape(text["kept_title"])}</h2><p>{escape(text["kept"])}</p></div>'
            f'<div class="card"><form id="f" autocomplete="on"><label for="email">{escape(text["email"])}</label>'
            f'<input id="email" name="email" type="email" required maxlength="150" autocomplete="username">'
            f'<label for="password">{escape(text["password"])}</label>'
            f'<input id="password" name="password" type="password" required maxlength="72" autocomplete="current-password">'
            f'<label class="sure"><input type="checkbox" required> <span>{escape(text["sure"])}</span></label>'
            f'<button id="b" type="submit">{escape(text["button"])}</button></form><div id="m" class="msg" role="status"></div></div>'
            f'<div class="card"><p>{escape(text["forgot"])}</p>{shop}</div>'
            f'<script>window.TEXT={json.dumps(words).replace("<", chr(92) + "u003c")};{DELETE_SCRIPT}</script></main></body></html>')
    return HTMLResponse(html, headers={'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow', 'Referrer-Policy': 'no-referrer'})

