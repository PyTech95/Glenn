"""What the mobile app needs to know when it starts: the shop's contacts, how the shop sells and what is switched on.

Contacts come from the website's own data, so they are edited in one place (Admin > Configurações
and the page of the Alverca shop).
"""
import os

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr, Field

from app_common import site_url
from app_mail import mail_configured
from app_push import push_configured
from db import db

router = APIRouter(prefix='/api/app')

SHOP_PAGE = 'vila-franca-de-xira/alverca-do-ribatejo'
APP_VERSION = '1.0.0'


class ShopSettings(BaseModel):
    enabled: bool = True
    pickup_enabled: bool = True
    delivery_enabled: bool = False
    delivery_fee_cents: int = Field(default=0, ge=0, le=100_000)
    free_delivery_from_cents: int = Field(default=0, ge=0, le=10_000_000)
    pickup_note: str = Field(default='Pagamento na loja, no levantamento.', max_length=300)
    pickup_note_en: str = Field(default='Pay in the shop when you collect.', max_length=300)
    delivery_note: str = Field(default='A loja contacta-o para combinar o pagamento e a entrega.', max_length=300)
    delivery_note_en: str = Field(default='The shop contacts you to arrange payment and delivery.', max_length=300)
    order_email: EmailStr | None = None
    order_emails_to_customer: bool = True


async def shop_settings():
    saved = await db.settings.find_one({'id': 'shop'}, {'_id': 0, 'id': 0}) or {}
    return ShopSettings(**{k: v for k, v in saved.items() if k in ShopSettings.model_fields}).model_dump(mode='json')


async def store_info():
    """The shop's address, phone and hours, as shown on the website."""
    settings = await db.settings.find_one({'id': 'business'}, {'_id': 0}) or {}
    page = await db.pages.find_one({'slug': SHOP_PAGE}, {'_id': 0}) or \
        await db.pages.find_one({'kind': 'location', 'physical': True}, {'_id': 0}) or {}
    phone = settings.get('phone') or page.get('phone', '')
    return {
        'name': settings.get('business_name') or 'Glenntek',
        'address': settings.get('address') or page.get('address', ''),
        'phone': phone,
        'whatsapp': settings.get('whatsapp') or '',
        'email': settings.get('email') or '',
        'hours': settings.get('business_hours') or page.get('hours', ''),
        'hours_en': page.get('hours_en', '') if not settings.get('business_hours') else settings['business_hours'],
        'opening_hours': page.get('opening_hours', ''),
        'maps_url': page.get('maps_url', ''),
        'lat': page.get('lat'), 'lon': page.get('lon'),
    }


@router.get('/config')
async def app_config():
    base = site_url()
    return {
        'store': await store_info(),
        'shop': await shop_settings(),
        'features': {'push': push_configured(), 'password_reset': mail_configured(), 'theft_protection': True},
        'legal': {'privacy_url': f'{base}/privacidade/', 'terms_url': f'{base}/termos/', 'website': base},
        'app': {'latest_version': os.environ.get('APP_LATEST_VERSION', APP_VERSION),
                'min_version': os.environ.get('APP_MIN_VERSION', '1.0.0'),
                'download_url': os.environ.get('APP_DOWNLOAD_URL', '')},
    }
