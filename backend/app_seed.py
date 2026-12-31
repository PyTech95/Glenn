"""Database indexes for the mobile-app collections, and a set of example products.

`ensure()` runs every time the backend starts. It only creates what is missing.
The example products are added only when someone presses "Adicionar exemplos" in
Admin > Loja e app, and always as drafts: not on sale and with no stock.
"""
from db import db


async def ensure():
    await db.customers.create_index('id', unique=True)
    await db.customers.create_index('email', unique=True)
    await db.app_sessions.create_index('token_hash', unique=True)
    await db.app_sessions.create_index('expires', expireAfterSeconds=0)
    await db.app_sessions.create_index('customer_id')
    await db.push_tokens.create_index('token', unique=True)
    await db.push_tokens.create_index('customer_id')
    await db.products.create_index('id', unique=True)
    await db.products.create_index('active')
    await db.orders.create_index('id', unique=True)
    await db.orders.create_index('number', unique=True)
    await db.orders.create_index([('customer_id', 1), ('created_at', -1)])
    await db.leads.create_index('customer_id', sparse=True)
    await db.devices.create_index('id', unique=True)
    await db.devices.create_index('customer_id')
    await db.device_pings.create_index([('device_id', 1), ('at', -1)])
    await db.device_pings.create_index('expires_at', expireAfterSeconds=0)
    await db.intruder_events.create_index('id', unique=True)
    await db.intruder_events.create_index('view_token', unique=True)
    await db.intruder_events.create_index([('customer_id', 1), ('created_at', -1)])
    await db.intruder_events.create_index('expires_at', expireAfterSeconds=0)
    await db.theft_events.create_index([('customer_id', 1), ('created_at', -1)])
    await db.theft_events.create_index('expires_at', expireAfterSeconds=0)
    await db.trusted_contacts.create_index('customer_id')
    await db.media.create_index('id', unique=True)
    # Only private pictures carry expires_at; product photos stay until the product is deleted.
    await db.media.create_index('expires_at', expireAfterSeconds=0)


# Prices are in cents and are only a starting point: check each one before putting the product on sale.
SAMPLE_PRODUCTS = [
    {'sku': 'EX-CAPA-SIL-IP15', 'category': 'capas', 'brand': 'Apple', 'models': ['iPhone 15'], 'color': 'Preto',
     'name': 'Capa de silicone para iPhone 15', 'name_en': 'Silicone case for iPhone 15', 'price_cents': 1290,
     'description': 'Capa de silicone macio com interior em microfibra. Protege os cantos e a câmara.',
     'description_en': 'Soft silicone case with a microfibre lining. Protects the corners and the camera.'},
    {'sku': 'EX-CAPA-TRANSP-IP14', 'category': 'capas', 'brand': 'Apple', 'models': ['iPhone 14', 'iPhone 13'], 'color': 'Transparente',
     'name': 'Capa transparente para iPhone 14 / 13', 'name_en': 'Clear case for iPhone 14 / 13', 'price_cents': 990,
     'description': 'Capa transparente e fina, com cantos reforçados.', 'description_en': 'Thin clear case with reinforced corners.'},
    {'sku': 'EX-CAPA-ANTI-S24', 'category': 'capas', 'brand': 'Samsung', 'models': ['Galaxy S24'], 'color': 'Preto',
     'name': 'Capa antichoque para Samsung Galaxy S24', 'name_en': 'Shockproof case for Samsung Galaxy S24', 'price_cents': 1490,
     'description': 'Capa reforçada com dupla camada para quedas do dia a dia.', 'description_en': 'Reinforced two-layer case for everyday drops.'},
    {'sku': 'EX-CAPA-LIVRO-A55', 'category': 'capas', 'brand': 'Samsung', 'models': ['Galaxy A55', 'Galaxy A54'], 'color': 'Azul',
     'name': 'Capa tipo livro para Samsung Galaxy A55 / A54', 'name_en': 'Wallet case for Samsung Galaxy A55 / A54', 'price_cents': 1390,
     'description': 'Capa tipo livro com espaço para cartões e fecho magnético.', 'description_en': 'Wallet case with card slots and a magnetic clasp.'},
    {'sku': 'EX-CAPA-SIL-RN13', 'category': 'capas', 'brand': 'Xiaomi', 'models': ['Redmi Note 13'], 'color': 'Verde',
     'name': 'Capa de silicone para Xiaomi Redmi Note 13', 'name_en': 'Silicone case for Xiaomi Redmi Note 13', 'price_cents': 990,
     'description': 'Capa de silicone flexível, fácil de colocar e retirar.', 'description_en': 'Flexible silicone case, easy to fit and remove.'},
    {'sku': 'EX-VIDRO-IP15', 'category': 'peliculas', 'brand': 'Apple', 'models': ['iPhone 15', 'iPhone 15 Pro'], 'color': '',
     'name': 'Película de vidro temperado para iPhone 15', 'name_en': 'Tempered glass screen protector for iPhone 15', 'price_cents': 990,
     'description': 'Vidro temperado 9H com cantos arredondados.',
     'description_en': '9H tempered glass with rounded edges.'},
    {'sku': 'EX-VIDRO-PRIV-IP14', 'category': 'peliculas', 'brand': 'Apple', 'models': ['iPhone 14', 'iPhone 13'], 'color': '',
     'name': 'Película de privacidade para iPhone 14 / 13', 'name_en': 'Privacy screen protector for iPhone 14 / 13', 'price_cents': 1490,
     'description': 'Vidro temperado que escurece o ecrã para quem está ao lado.', 'description_en': 'Tempered glass that darkens the screen for people beside you.'},
    {'sku': 'EX-VIDRO-S24', 'category': 'peliculas', 'brand': 'Samsung', 'models': ['Galaxy S24'], 'color': '',
     'name': 'Película de vidro temperado para Samsung Galaxy S24', 'name_en': 'Tempered glass screen protector for Samsung Galaxy S24', 'price_cents': 990,
     'description': 'Vidro temperado 9H compatível com o leitor de impressões digitais.', 'description_en': '9H tempered glass that works with the fingerprint reader.'},
    {'sku': 'EX-VIDRO-CAM-IP15', 'category': 'peliculas', 'brand': 'Apple', 'models': ['iPhone 15', 'iPhone 15 Plus'], 'color': '',
     'name': 'Proteção de câmara em vidro para iPhone 15', 'name_en': 'Glass camera lens protector for iPhone 15', 'price_cents': 790,
     'description': 'Vidro para as lentes da câmara traseira.', 'description_en': 'Glass for the rear camera lenses.'},
    {'sku': 'EX-CARR-USBC-20W', 'category': 'carregadores', 'brand': 'Universal', 'models': [], 'color': 'Branco',
     'name': 'Carregador rápido USB-C 20 W', 'name_en': 'USB-C 20 W fast charger', 'price_cents': 1490,
     'description': 'Carregador de parede USB-C de 20 W. Cabo não incluído.', 'description_en': 'USB-C 20 W wall charger. Cable not included.'},
    {'sku': 'EX-CABO-USBC-1M', 'category': 'cabos', 'brand': 'Universal', 'models': [], 'color': 'Preto',
     'name': 'Cabo USB-C para USB-C 1 m', 'name_en': 'USB-C to USB-C cable 1 m', 'price_cents': 790,
     'description': 'Cabo entrançado de 1 metro para carregamento e dados.', 'description_en': '1 metre braided cable for charging and data.'},
    {'sku': 'EX-CABO-LIGHT-1M', 'category': 'cabos', 'brand': 'Apple', 'models': [], 'color': 'Branco',
     'name': 'Cabo USB-C para Lightning 1 m', 'name_en': 'USB-C to Lightning cable 1 m', 'price_cents': 990,
     'description': 'Cabo de 1 metro para iPhone com ficha Lightning.', 'description_en': '1 metre cable for iPhones with a Lightning port.'},
    {'sku': 'EX-AUR-USBC', 'category': 'audio', 'brand': 'Universal', 'models': [], 'color': 'Branco',
     'name': 'Auriculares com fio USB-C', 'name_en': 'USB-C wired earphones', 'price_cents': 1290,
     'description': 'Auriculares com microfone e comando no cabo.', 'description_en': 'Earphones with a microphone and in-line remote.'},
    {'sku': 'EX-SUP-CARRO', 'category': 'suportes', 'brand': 'Universal', 'models': [], 'color': 'Preto',
     'name': 'Suporte de telemóvel para carro', 'name_en': 'Car phone holder', 'price_cents': 1290,
     'description': 'Suporte para a grelha de ventilação, ajustável a qualquer telemóvel.', 'description_en': 'Air-vent holder that adjusts to any phone.'},
]
