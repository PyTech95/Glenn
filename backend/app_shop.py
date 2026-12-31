"""The accessories shop of the mobile app: cases, screen protectors, chargers and the like.

Customers browse the catalogue and place an order; by default they collect and pay in the
Alverca shop. Home delivery can be switched on in Admin > Loja e app. Prices are kept in
cents. Stock is taken at the moment the order is placed and given back if it is cancelled.

Admin endpoints (/api/admin/shop/...) use the website's admin session.
"""
import logging
import re
from html import escape
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field, field_validator, model_validator

from app_auth import Address, customer, valid_phone
from app_common import allow, clean, euros, fail, iso, new_id, site_url
from app_config import ShopSettings, shop_settings, store_info
from app_mail import layout, send_mail
from app_media import BadImage, delete_images, media_url, save_image
from app_push import notify_customer
from auth import admin
from db import db

router = APIRouter(prefix='/api')
log = logging.getLogger('glenntek.app.shop')

MAX_QTY = 10          # of one product in one order
MAX_LINES = 20
PAGE = 30

CATEGORIES = [
    {'id': 'capas', 'name': 'Capas', 'name_en': 'Cases'},
    {'id': 'peliculas', 'name': 'Películas e vidros', 'name_en': 'Screen protectors'},
    {'id': 'carregadores', 'name': 'Carregadores', 'name_en': 'Chargers'},
    {'id': 'cabos', 'name': 'Cabos', 'name_en': 'Cables'},
    {'id': 'audio', 'name': 'Áudio', 'name_en': 'Audio'},
    {'id': 'suportes', 'name': 'Suportes', 'name_en': 'Holders and stands'},
    {'id': 'outros', 'name': 'Outros acessórios', 'name_en': 'Other accessories'},
]
CATEGORY_IDS = tuple(c['id'] for c in CATEGORIES)

ORDER_STATUS = ('new', 'confirmed', 'ready', 'shipped', 'completed', 'cancelled')
# What the customer is told when the shop moves an order on: (Portuguese, English).
STATUS_TEXT = {
    'confirmed': ('A sua encomenda {n} foi confirmada.', 'Your order {n} has been confirmed.'),
    'ready': ('A sua encomenda {n} está pronta para levantar na loja.', 'Your order {n} is ready to collect at the shop.'),
    'shipped': ('A sua encomenda {n} foi enviada.', 'Your order {n} has been sent.'),
    'completed': ('Encomenda {n} concluída. Obrigado!', 'Order {n} completed. Thank you!'),
    'cancelled': ('A sua encomenda {n} foi cancelada.', 'Your order {n} has been cancelled.'),
}


# ------------------------------------------------------------------ catalogue

class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    name_en: str = Field(default='', max_length=120)
    description: str = Field(default='', max_length=3000)
    description_en: str = Field(default='', max_length=3000)
    category: Literal[CATEGORY_IDS] = 'capas'
    brand: str = Field(default='', max_length=40)
    models: list[str] = Field(default_factory=list, max_length=60)
    color: str = Field(default='', max_length=40)
    sku: str = Field(default='', max_length=40)
    price_cents: int = Field(ge=1, le=500_000)
    compare_at_cents: int | None = Field(default=None, ge=1, le=500_000)
    stock: int = Field(default=0, ge=0, le=100_000)
    images: list[str] = Field(default_factory=list, max_length=6)
    active: bool = False
    featured: bool = False
    position: int = Field(default=100, ge=0, le=100_000)

    @field_validator('models')
    @classmethod
    def tidy_models(cls, values):
        tidy = [v.strip()[:60] for v in values if v and v.strip()]
        return list(dict.fromkeys(tidy))

    @field_validator('images')
    @classmethod
    def image_ids(cls, values):
        if any(not re.fullmatch(r'[0-9a-f-]{36}', v) for v in values):
            raise ValueError('Imagem inválida')
        return values

    @model_validator(mode='after')
    def price_makes_sense(self):
        if self.compare_at_cents is not None and self.compare_at_cents <= self.price_cents:
            raise ValueError('O preço anterior tem de ser maior do que o preço atual')
        return self


def public_product(product):
    """What the app may see: never the exact stock, only how many one customer can still order."""
    return {
        'id': product['id'], 'name': product['name'], 'name_en': product.get('name_en') or product['name'],
        'description': product.get('description', ''), 'description_en': product.get('description_en') or product.get('description', ''),
        'category': product['category'], 'brand': product.get('brand', ''), 'models': product.get('models', []),
        'color': product.get('color', ''), 'price_cents': product['price_cents'],
        'compare_at_cents': product.get('compare_at_cents'), 'max_qty': max(0, min(product.get('stock', 0), MAX_QTY)),
        'images': [media_url(i) for i in product.get('images', [])], 'featured': bool(product.get('featured')),
    }


@router.get('/app/shop/catalog')
async def catalog():
    """Every product on sale, in one answer: the catalogue is small and the app filters it on the phone."""
    products = await db.products.find({'active': True}, {'_id': 0}).to_list(1000)
    products.sort(key=lambda p: (not p.get('featured'), p.get('position', 100), p['name'].lower()))
    counts = {}
    for product in products:
        counts[product['category']] = counts.get(product['category'], 0) + 1
    brands = sorted({p['brand'] for p in products if p.get('brand')}, key=str.lower)
    return {'categories': [{**c, 'count': counts.get(c['id'], 0)} for c in CATEGORIES],
            'brands': brands, 'products': [public_product(p) for p in products], 'max_qty': MAX_QTY}


@router.get('/app/shop/products/{product_id}')
async def product(product_id: str):
    found = await db.products.find_one({'id': product_id[:60], 'active': True}, {'_id': 0})
    if not found:
        fail(404, 'not_found', 'Produto não encontrado')
    return public_product(found)


# --------------------------------------------------------------------- orders

class OrderLine(BaseModel):
    product_id: str = Field(min_length=1, max_length=60)
    qty: int = Field(ge=1, le=MAX_QTY)


class OrderInput(BaseModel):
    items: list[OrderLine] = Field(min_length=1, max_length=MAX_LINES)
    fulfilment: Literal['pickup', 'delivery'] = 'pickup'
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=24)
    address: Address | None = None
    notes: str = Field(default='', max_length=500)
    language: Literal['pt', 'en'] = 'pt'

    @field_validator('phone')
    @classmethod
    def phone_valid(cls, value):
        return valid_phone(value)


def public_order(order):
    hidden = ('_id', 'admin_notes', 'customer_id', 'account_deleted')
    return {key: value for key, value in order.items() if key not in hidden}


async def _next_number():
    counter = await db.counters.find_one_and_update({'_id': 'order'}, {'$inc': {'seq': 1}}, upsert=True, return_document=True)
    return f'GT-{1000 + counter["seq"]}'


async def _give_back(items):
    for item in items:
        await db.products.update_one({'id': item['product_id']}, {'$inc': {'stock': item['qty']}})


async def _announce_order(order):
    """Tells the shop about a new order and confirms it to the customer. Runs after the answer is sent."""
    settings = await db.settings.find_one({'id': 'business'}, {'_id': 0}) or {}
    shop = await shop_settings()
    store = await store_info()
    english = order['language'] == 'en'
    lang = 'en' if english else 'pt'
    rows = ''.join(f'{item["qty"]} × {escape(item["name_en"] if english else item["name"])} · {euros(item["price_cents"] * item["qty"], lang)}<br>'
                   for item in order['items'])
    total = f'<strong>Total: {euros(order["total_cents"], lang)}</strong>'
    to_shop = shop.get('order_email') or (settings.get('admin_email') if settings.get('email_notifications') else None)
    if to_shop:
        title = f'Nova encomenda {order["number"]}'
        how = 'Levantamento na loja' if order['fulfilment'] == 'pickup' else 'Entrega ao domicílio'
        await send_mail([to_shop], f'Glenntek: {title.lower()}', layout(title, [
            f'{escape(order["contact"]["name"])} · {escape(order["contact"]["phone"])}', rows + total, how],
            button=('Abrir no painel', f'{site_url()}/admin/shop'), footer='Enviado pela app Glenntek.'))
    if shop.get('order_emails_to_customer') and order['contact'].get('email'):
        if order['fulfilment'] == 'pickup':
            where = (f'Collect at: {escape(store["address"])}. {escape(store["hours_en"] or store["hours"])}' if english
                     else f'Levantamento em: {escape(store["address"])}. {escape(store["hours"])}')
            note = shop['pickup_note_en'] if english else shop['pickup_note']
        else:
            where = ('Delivery to the address you gave.' if english else 'Entrega na morada indicada.')
            note = shop['delivery_note_en'] if english else shop['delivery_note']
        title = (f'Order {order["number"]} received' if english else f'Encomenda {order["number"]} recebida')
        intro = ('Thank you. We will let you know when it is ready.' if english else 'Obrigado. Avisamos quando estiver pronta.')
        await send_mail([order['contact']['email']], f'Glenntek: {title}',
                        layout(title, [intro, rows + total, where, escape(note)], footer='Glenntek · Alverca do Ribatejo'))


@router.post('/app/shop/orders', status_code=201)
async def create_order(body: OrderInput, request: Request, background: BackgroundTasks, user=Depends(customer)):
    if not await allow(f'app-order:{user["id"]}', 10, 3600):
        fail(429, 'too_many', 'Demasiadas encomendas seguidas. Tente mais tarde.')
    shop = await shop_settings()
    if not shop['enabled']:
        fail(403, 'shop_closed', 'A loja online está fechada de momento.')
    if body.fulfilment == 'pickup' and not shop['pickup_enabled']:
        fail(422, 'pickup_off', 'O levantamento na loja não está disponível.')
    if body.fulfilment == 'delivery':
        if not shop['delivery_enabled']:
            fail(422, 'delivery_off', 'A entrega ao domicílio não está disponível.')
        if not body.address or not (body.address.line1 and body.address.postal_code and body.address.city):
            fail(422, 'address_required', 'Indique a morada completa para a entrega.')

    wanted = {}
    for line in body.items:
        wanted[line.product_id] = wanted.get(line.product_id, 0) + line.qty
    if any(qty > MAX_QTY for qty in wanted.values()):
        fail(422, 'too_many_units', f'Máximo de {MAX_QTY} unidades por produto.')
    products = {p['id']: p async for p in db.products.find({'id': {'$in': list(wanted)}, 'active': True}, {'_id': 0})}
    missing = [pid for pid in wanted if pid not in products]
    if missing:
        raise HTTPException(409, detail={'code': 'unavailable', 'message': 'Um dos produtos já não está disponível.', 'product_ids': missing})

    # Take the stock one product at a time. If one has run out, give back what was taken and stop.
    taken = []
    for pid, qty in wanted.items():
        result = await db.products.update_one({'id': pid, 'active': True, 'stock': {'$gte': qty}}, {'$inc': {'stock': -qty}})
        if not result.modified_count:
            await _give_back(taken)
            raise HTTPException(409, detail={'code': 'out_of_stock', 'message': f'Sem stock suficiente: {products[pid]["name"]}.', 'product_ids': [pid]})
        taken.append({'product_id': pid, 'qty': qty})

    items = [{'product_id': pid, 'qty': qty, 'name': products[pid]['name'], 'name_en': products[pid].get('name_en') or products[pid]['name'],
              'price_cents': products[pid]['price_cents'], 'image': (media_url(products[pid]['images'][0]) if products[pid].get('images') else '')}
             for pid, qty in wanted.items()]
    subtotal = sum(item['price_cents'] * item['qty'] for item in items)
    delivery = 0
    if body.fulfilment == 'delivery':
        free_from = shop['free_delivery_from_cents']
        delivery = 0 if free_from and subtotal >= free_from else shop['delivery_fee_cents']
    now = iso()
    order = {
        'id': new_id(), 'number': await _next_number(), 'customer_id': user['id'], 'status': 'new',
        'items': items, 'subtotal_cents': subtotal, 'delivery_cents': delivery, 'total_cents': subtotal + delivery, 'currency': 'EUR',
        'fulfilment': body.fulfilment, 'address': body.address.model_dump() if body.fulfilment == 'delivery' else None,
        'contact': {'name': body.name.strip(), 'phone': body.phone, 'email': user['email']},
        'payment_method': 'store' if body.fulfilment == 'pickup' else 'on_delivery', 'payment_status': 'pending',
        'notes': body.notes.strip(), 'admin_notes': '', 'language': body.language,
        'history': [{'status': 'new', 'at': now}], 'created_at': now, 'updated_at': now,
    }
    try:
        await db.orders.insert_one(dict(order))
    except Exception:
        await _give_back(taken)
        raise
    background.add_task(_announce_order, order)
    return public_order(order)


@router.get('/app/shop/orders')
async def my_orders(user=Depends(customer)):
    orders = await db.orders.find({'customer_id': user['id']}).sort('created_at', -1).to_list(100)
    return {'items': [public_order(o) for o in orders]}


@router.get('/app/shop/orders/{order_id}')
async def my_order(order_id: str, user=Depends(customer)):
    order = await db.orders.find_one({'id': order_id[:60], 'customer_id': user['id']})
    if not order:
        fail(404, 'not_found', 'Encomenda não encontrada')
    return public_order(order)


@router.post('/app/shop/orders/{order_id}/cancel')
async def cancel_my_order(order_id: str, user=Depends(customer)):
    """A customer can cancel only while the shop has not confirmed the order yet."""
    now = iso()
    result = await db.orders.update_one(
        {'id': order_id[:60], 'customer_id': user['id'], 'status': 'new'},
        {'$set': {'status': 'cancelled', 'updated_at': now}, '$push': {'history': {'status': 'cancelled', 'at': now, 'by': 'customer'}}})
    if not result.modified_count:
        fail(409, 'cannot_cancel', 'Esta encomenda já não pode ser cancelada na app. Contacte a loja.')
    order = await db.orders.find_one({'id': order_id[:60]})
    await _give_back(order['items'])
    return public_order(order)


# ---------------------------------------------------------------------- admin

class OrderUpdate(BaseModel):
    status: Literal[ORDER_STATUS]
    admin_notes: str = Field(default='', max_length=5000)
    payment_status: Literal['pending', 'paid'] = 'pending'


def _admin_product(product):
    clean(product)
    product['image_urls'] = [media_url(i) for i in product.get('images', [])]
    return product


async def _check_images(ids):
    if ids and await db.media.count_documents({'id': {'$in': ids}, 'kind': 'product'}) != len(set(ids)):
        raise HTTPException(422, 'Uma das imagens já não existe. Carregue-a de novo.')


@router.get('/admin/shop/products')
async def admin_products(search: str = '', category: str = '', user=Depends(admin)):
    query = {}
    if category:
        query['category'] = category
    if search:
        pattern = {'$regex': re.escape(search[:100]), '$options': 'i'}
        query['$or'] = [{'name': pattern}, {'sku': pattern}, {'brand': pattern}, {'models': pattern}]
    products = await db.products.find(query).sort('updated_at', -1).to_list(2000)
    return {'items': [_admin_product(p) for p in products], 'categories': CATEGORIES}


@router.post('/admin/shop/products', status_code=201)
async def admin_create_product(body: ProductInput, user=Depends(admin)):
    await _check_images(body.images)
    doc = {**body.model_dump(), 'id': new_id(), 'created_at': iso(), 'updated_at': iso()}
    await db.products.insert_one(dict(doc))
    return _admin_product(doc)


@router.put('/admin/shop/products/{product_id}')
async def admin_update_product(product_id: str, body: ProductInput, user=Depends(admin)):
    before = await db.products.find_one({'id': product_id})
    if not before:
        raise HTTPException(404, 'Produto não encontrado')
    await _check_images(body.images)
    await db.products.update_one({'id': product_id}, {'$set': {**body.model_dump(), 'updated_at': iso()}})
    await delete_images([i for i in before.get('images', []) if i not in body.images])
    return _admin_product(await db.products.find_one({'id': product_id}))


@router.delete('/admin/shop/products/{product_id}')
async def admin_delete_product(product_id: str, user=Depends(admin)):
    before = await db.products.find_one({'id': product_id})
    if not before:
        raise HTTPException(404, 'Produto não encontrado')
    await db.products.delete_one({'id': product_id})
    await delete_images(before.get('images', []))
    return {'ok': True}


@router.post('/admin/shop/upload', status_code=201)
async def admin_upload(file: UploadFile = File(...), user=Depends(admin)):
    raw = await file.read()
    if not raw or len(raw) > 8_000_000:
        raise HTTPException(413, 'A imagem é demasiado grande (máximo 8 MB).')
    try:
        media_id = await save_image(raw, 'product', max_side=1200)
    except BadImage:
        raise HTTPException(422, 'O ficheiro não é uma imagem válida (use JPG, PNG ou WebP).')
    return {'id': media_id, 'url': media_url(media_id)}


@router.post('/admin/shop/samples', status_code=201)
async def admin_samples(user=Depends(admin)):
    """Adds example products as drafts (not on sale, no stock), as a starting point to edit."""
    from app_seed import SAMPLE_PRODUCTS
    added = 0
    for sample in SAMPLE_PRODUCTS:
        if await db.products.find_one({'sku': sample['sku']}):
            continue
        doc = {**ProductInput(**sample).model_dump(), 'active': False, 'stock': 0, 'id': new_id(), 'created_at': iso(), 'updated_at': iso()}
        await db.products.insert_one(doc)
        added += 1
    return {'added': added}


@router.get('/admin/shop/orders')
async def admin_orders(status: str = '', search: str = '', page: int = 1, user=Depends(admin)):
    query = {}
    if status:
        query['status'] = status
    if search:
        pattern = {'$regex': re.escape(search[:100]), '$options': 'i'}
        query['$or'] = [{'number': pattern}, {'contact.name': pattern}, {'contact.phone': pattern}, {'contact.email': pattern}]
    page = max(1, page)
    total = await db.orders.count_documents(query)
    items = await db.orders.find(query, {'_id': 0}).sort('created_at', -1).skip((page - 1) * PAGE).limit(PAGE).to_list(PAGE)
    return {'items': items, 'total': total, 'page': page}


async def _tell_customer(order, status):
    if status not in STATUS_TEXT or not order.get('customer_id'):
        return
    english = order.get('language') == 'en'
    text = STATUS_TEXT[status][1 if english else 0].format(n=order['number'])
    title = 'Your Glenntek order' if english else 'A sua encomenda Glenntek'
    await notify_customer(order['customer_id'], title, text, {'type': 'order', 'order_id': order['id'], 'open': f'/orders/{order["id"]}'})
    shop = await shop_settings()
    if shop.get('order_emails_to_customer') and order['contact'].get('email') and status in ('ready', 'shipped', 'cancelled'):
        await send_mail([order['contact']['email']], f'Glenntek: {text}', layout(title, [escape(text)], footer='Glenntek · Alverca do Ribatejo'))


@router.patch('/admin/shop/orders/{order_id}')
async def admin_update_order(order_id: str, body: OrderUpdate, background: BackgroundTasks, user=Depends(admin)):
    order = await db.orders.find_one({'id': order_id})
    if not order:
        raise HTTPException(404, 'Encomenda não encontrada')
    if order['status'] == 'cancelled' and body.status != 'cancelled':
        raise HTTPException(409, 'Uma encomenda cancelada não pode ser reaberta: o stock já foi devolvido.')
    now = iso()
    change = {'$set': {'status': body.status, 'admin_notes': body.admin_notes, 'payment_status': body.payment_status, 'updated_at': now}}
    changed = body.status != order['status']
    if changed:
        change['$push'] = {'history': {'status': body.status, 'at': now, 'by': 'shop'}}
    await db.orders.update_one({'id': order_id}, change)
    if changed and body.status == 'cancelled':
        await _give_back(order['items'])
    if changed:
        background.add_task(_tell_customer, {**order, 'status': body.status}, body.status)
    return clean(await db.orders.find_one({'id': order_id}))


@router.get('/admin/shop/settings')
async def admin_get_settings(user=Depends(admin)):
    return await shop_settings()


@router.put('/admin/shop/settings')
async def admin_put_settings(body: ShopSettings, user=Depends(admin)):
    if body.delivery_enabled is False and body.pickup_enabled is False and body.enabled:
        raise HTTPException(422, 'Com a loja aberta, tem de existir pelo menos uma forma de receber a encomenda.')
    await db.settings.update_one({'id': 'shop'}, {'$set': {'id': 'shop', **body.model_dump(mode='json')}}, upsert=True)
    return await shop_settings()


@router.get('/admin/shop/stats')
async def admin_stats(user=Depends(admin)):
    """Numbers for the admin page. Nothing personal from the protection feature is shown to the shop."""
    counts = await db.orders.aggregate([{'$group': {'_id': '$status', 'count': {'$sum': 1}}}]).to_list(20)
    return {
        'orders': {row['_id']: row['count'] for row in counts},
        'products_on_sale': await db.products.count_documents({'active': True}),
        'products_draft': await db.products.count_documents({'active': False}),
        'out_of_stock': await db.products.count_documents({'active': True, 'stock': {'$lte': 0}}),
        'customers': await db.customers.count_documents({}),
        'protected_devices': await db.devices.count_documents({}),
        'app_repair_requests': await db.leads.count_documents({'context.source': 'app'}),
    }
