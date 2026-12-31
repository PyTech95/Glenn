"""Repair requests sent from the mobile app.

They are stored as the same "leads" the website form creates, so the team handles them in
Admin > Pedidos de orçamento like any other request (their origin shows as "app"). When the
customer is signed in the request is tied to the account, and the app shows its status.
"""
import uuid

from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from pydantic import BaseModel, Field

from app_auth import customer, customer_optional
from app_common import fail
from app_push import notify_customer
from auth import rate_limit
from db import db, now
from leads import notify
from models import LeadInput

router = APIRouter(prefix='/api/app')

# What the customer is told when the team changes the status in the admin panel: (Portuguese, English).
STATUS_TEXT = {
    'contacted': ('A loja respondeu ao seu pedido de reparação.', 'The shop has replied to your repair request.'),
    'quote_sent': ('O orçamento da sua reparação está pronto.', 'Your repair quote is ready.'),
    'booked': ('A sua reparação está marcada.', 'Your repair is booked.'),
    'in_repair': ('O seu equipamento está em reparação.', 'Your device is being repaired.'),
    'ready': ('O seu equipamento está pronto. Pode levantá-lo na loja.', 'Your device is ready. You can collect it at the shop.'),
    'completed': ('A sua reparação está concluída. Obrigado!', 'Your repair is complete. Thank you!'),
}
SHOWN = ('id', 'device', 'brand', 'model', 'issue', 'description', 'status', 'created_at', 'updated_at')
CLAIM_DAYS = 60     # a request made without an account can be added to one for this long


def public_repair(lead):
    """What the customer sees of a request. The team's internal notes are never part of it."""
    item = {key: lead.get(key, '') for key in SHOWN}
    item['reference'] = lead['id'][:8].upper()
    # When each step was reached. Requests from before this was recorded only know when they were made.
    history = lead.get('status_history') or [{'status': 'new', 'at': lead.get('created_at', '')}]
    item['history'] = [{'status': step.get('status', ''), 'at': step.get('at', '')} for step in history][-30:]
    return item


@router.post('/repairs', status_code=201)
async def create_repair(body: LeadInput, request: Request, background: BackgroundTasks, user=Depends(customer_optional)):
    await rate_limit(request, 'enquiry', 5, 600)
    if body.website:
        fail(422, 'invalid', 'Não foi possível validar o pedido')
    lead_id = str(uuid.uuid4())
    made = now()
    doc = {**body.model_dump(mode='json', exclude={'website'}), 'id': lead_id, 'status': 'new', 'notes': '',
           'created_at': made, 'updated_at': made, 'notification_status': 'pending', 'consent_version': '2026-01',
           'status_history': [{'status': 'new', 'at': made}]}
    doc['context'] = {'source': 'app', 'device': body.device, 'brand': body.brand, 'model': body.model}
    if user:
        doc['customer_id'] = user['id']
        doc['email'] = doc.get('email') or user['email']
    await db.leads.insert_one(doc)
    background.add_task(notify, lead_id)
    return {'id': lead_id, 'reference': lead_id[:8].upper(), 'status': 'received'}


@router.get('/repairs')
async def my_repairs(user=Depends(customer)):
    leads = await db.leads.find({'customer_id': user['id']}, {'_id': 0}).sort('created_at', -1).to_list(100)
    return {'items': [public_repair(lead) for lead in leads]}


@router.get('/repairs/{repair_id}')
async def my_repair(repair_id: str, user=Depends(customer)):
    lead = await db.leads.find_one({'id': repair_id, 'customer_id': user['id']}, {'_id': 0})
    if not lead:
        fail(404, 'repair_not_found', 'Pedido não encontrado')
    return public_repair(lead)


class ClaimInput(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=10)


@router.post('/repairs/claim')
async def claim_repairs(body: ClaimInput, request: Request, user=Depends(customer)):
    """Adds requests made on this phone before signing in to the account, so they can be followed.

    The id of a request is long, random and only ever given to the phone that made it, so knowing it is the proof.
    Only requests from the app that belong to nobody yet can be claimed.
    """
    await rate_limit(request, 'repair-claim', 10, 600)
    since = (datetime.now(timezone.utc) - timedelta(days=CLAIM_DAYS)).isoformat()
    result = await db.leads.update_many(
        {'id': {'$in': [str(item)[:64] for item in body.ids]}, 'context.source': 'app', 'created_at': {'$gte': since},
         '$or': [{'customer_id': {'$exists': False}}, {'customer_id': None}]},
        {'$set': {'customer_id': user['id']}})
    return {'claimed': result.modified_count}


async def tell_customer(lead, status):
    """Called from the admin panel (leads.py) when the status of a request made in the app changes."""
    if status not in STATUS_TEXT or not lead.get('customer_id'):
        return
    english = lead.get('language') == 'en'
    title = 'Your repair at Glenntek' if english else 'A sua reparação na Glenntek'
    await notify_customer(lead['customer_id'], title, STATUS_TEXT[status][1 if english else 0],
                          {'type': 'repair', 'repair_id': lead['id'], 'open': f"/repairs/{lead['id']}"})
