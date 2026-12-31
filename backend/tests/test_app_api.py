"""Mobile-app API: accounts, shop, repair requests and theft protection.

Runs the real backend on an in-memory database (see app_env.py):

    cd backend && pip install -r requirements-dev.txt && pytest tests/test_app_api.py
"""
import base64
import os
import re

import pytest
from fastapi.testclient import TestClient

from tests import app_env

server = app_env.load_server()
outbox = app_env.Outbox()
outbox.install()
import db as database  # noqa: E402  (the in-memory copy loaded above)

ORIGIN = os.environ['FRONTEND_ORIGIN'].split(',')[0]
ADMIN = {'email': 'owner@example.com', 'password': 'a-long-admin-password', 'setup_token': os.environ['ADMIN_SETUP_TOKEN']}
PASSWORD = 'correct-horse-9'


@pytest.fixture(scope='module')
def client():
    with TestClient(server.app, base_url='https://testserver') as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def fresh(client):
    """Each test starts with empty outboxes, no rate-limit history and both channels switched on."""
    outbox.clear()
    outbox.mail_on = outbox.push_on = True
    client.portal.call(database.db.rate_limits.delete_many, {})
    client.cookies.clear()
    yield


def run(client, function, *args):
    return client.portal.call(function, *args)


def bearer(token):
    return {'Authorization': f'Bearer {token}'}


_count = iter(range(1, 10_000))


def signup(client, name='Ana Costa', language='pt'):
    email = f'cliente{next(_count)}@example.com'
    response = client.post('/api/app/auth/register', json={'name': name, 'email': email, 'password': PASSWORD,
                                                           'phone': '+351 912 345 678', 'language': language, 'consent': True})
    assert response.status_code == 201, response.text
    data = response.json()
    return {'email': email, 'token': data['token'], 'auth': bearer(data['token']), 'id': data['user']['id']}


def admin_login(client):
    """Signs the admin in (creating the account the first time) and returns the headers for changes."""
    status = client.get('/api/auth/status').json()
    path = '/api/auth/setup' if status['setup_required'] else '/api/auth/login'
    response = client.post(path, json=ADMIN, headers={'Origin': ORIGIN})
    assert response.status_code == 200, response.text
    return {'Origin': ORIGIN, 'X-CSRF-Token': response.json()['csrf']}


def make_product(client, headers, **changes):
    body = {'name': 'Capa de silicone para iPhone 15', 'name_en': 'Silicone case for iPhone 15', 'category': 'capas', 'brand': 'Apple',
            'models': ['iPhone 15'], 'price_cents': 1290, 'stock': 5, 'active': True, **changes}
    response = client.post('/api/admin/shop/products', json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def order_body(product_id, qty=1, **changes):
    return {'items': [{'product_id': product_id, 'qty': qty}], 'name': 'Ana Costa', 'phone': '+351 912 345 678', **changes}


def make_device(client, user, **changes):
    response = client.post('/api/app/devices', json={'name': 'Pixel 8', 'model': 'Google Pixel 8', 'consent': True, **changes}, headers=user['auth'])
    assert response.status_code == 201, response.text
    return response.json()


def photo():
    return 'data:image/jpeg;base64,' + base64.b64encode(app_env.jpeg()).decode()


# ------------------------------------------------------------------- accounts

class TestAccounts:
    def test_password_is_asked_before_protection_is_ended(self, client):
        user = signup(client)
        assert client.post('/api/app/me/confirm', json={'password': PASSWORD}, headers=user['auth']).json() == {'ok': True}
        wrong = client.post('/api/app/me/confirm', json={'password': 'not-the-password'}, headers=user['auth'])
        assert wrong.status_code == 403 and wrong.json()['detail']['code'] == 'wrong_password'
        assert client.post('/api/app/me/confirm', json={'password': PASSWORD}).status_code == 401

    def test_register_and_profile(self, client):
        user = signup(client)
        me = client.get('/api/app/me', headers=user['auth']).json()
        assert me['email'] == user['email'] and me['name'] == 'Ana Costa' and 'password_hash' not in me
        changed = client.patch('/api/app/me', json={'name': 'Ana C.', 'language': 'en', 'my_brand': 'Apple', 'my_model': 'iPhone 15',
                                                     'address': {'line1': 'Rua A 1', 'postal_code': '2615-140', 'city': 'Alverca'}},
                               headers=user['auth']).json()
        assert changed['name'] == 'Ana C.' and changed['language'] == 'en' and changed['address']['city'] == 'Alverca'
        assert client.get('/api/app/me', headers=user['auth']).json()['my_model'] == 'iPhone 15'

    def test_register_rules(self, client):
        base = {'name': 'Rui', 'email': 'rui@example.com', 'password': PASSWORD, 'consent': True}
        assert client.post('/api/app/auth/register', json={**base, 'password': 'short'}).status_code == 422
        assert client.post('/api/app/auth/register', json={**base, 'consent': False}).status_code == 422
        assert client.post('/api/app/auth/register', json={**base, 'email': 'not-an-email'}).status_code == 422
        assert client.post('/api/app/auth/register', json={**base, 'phone': 'abc'}).status_code == 422
        assert client.post('/api/app/auth/register', json=base).status_code == 201
        again = client.post('/api/app/auth/register', json={**base, 'email': 'RUI@example.com'})
        assert again.status_code == 409 and again.json()['detail']['code'] == 'email_taken'

    def test_login_and_wrong_password(self, client):
        user = signup(client)
        good = client.post('/api/app/auth/login', json={'email': user['email'].upper(), 'password': PASSWORD})
        assert good.status_code == 200 and good.json()['token'] != user['token']
        wrong = client.post('/api/app/auth/login', json={'email': user['email'], 'password': 'wrong-password'})
        unknown = client.post('/api/app/auth/login', json={'email': 'nobody@example.com', 'password': 'wrong-password'})
        assert wrong.status_code == unknown.status_code == 401
        assert wrong.json() == unknown.json()          # nothing tells an attacker whether the account exists

    def test_account_locks_after_ten_wrong_passwords(self, client):
        user = signup(client)
        for _ in range(10):
            assert client.post('/api/app/auth/login', json={'email': user['email'], 'password': 'nope-nope'}).status_code == 401
        locked = client.post('/api/app/auth/login', json={'email': user['email'], 'password': PASSWORD})
        assert locked.status_code == 429

    def test_token_is_required_and_checked(self, client):
        assert client.get('/api/app/me').status_code == 401
        assert client.get('/api/app/me', headers=bearer('not-a-real-token')).status_code == 401
        assert client.get('/api/app/me', headers={'Authorization': 'Basic abc'}).status_code == 401
        user = signup(client)
        assert client.post('/api/app/auth/logout', headers=user['auth']).status_code == 200
        assert client.get('/api/app/me', headers=user['auth']).status_code == 401

    def test_tokens_are_stored_hashed(self, client):
        user = signup(client)
        sessions = run(client, database.db.app_sessions.find({}).to_list, 1000)
        assert sessions and all(user['token'] not in str(session) for session in sessions)

    def test_change_password_signs_other_phones_out(self, client):
        user = signup(client)
        other = client.post('/api/app/auth/login', json={'email': user['email'], 'password': PASSWORD}).json()['token']
        bad = client.post('/api/app/me/password', json={'current_password': 'wrong-one', 'new_password': 'brand-new-pass-1'}, headers=user['auth'])
        assert bad.status_code == 403
        ok = client.post('/api/app/me/password', json={'current_password': PASSWORD, 'new_password': 'brand-new-pass-1'}, headers=user['auth'])
        assert ok.status_code == 200
        assert client.get('/api/app/me', headers=user['auth']).status_code == 200
        assert client.get('/api/app/me', headers=bearer(other)).status_code == 401
        assert client.post('/api/app/auth/login', json={'email': user['email'], 'password': 'brand-new-pass-1'}).status_code == 200

    def test_forgot_and_reset(self, client):
        user = signup(client)
        assert client.post('/api/app/auth/forgot', json={'email': 'nobody@example.com'}).json() == {'ok': True}
        assert outbox.mails == []
        assert client.post('/api/app/auth/forgot', json={'email': user['email']}).json() == {'ok': True}
        to, subject, html = outbox.mails[-1]
        assert to == [user['email']]
        code = re.search(r'>(\d{6})<', html).group(1)
        wrong = '000000' if code != '000000' else '111111'
        assert client.post('/api/app/auth/reset', json={'email': user['email'], 'code': wrong, 'password': 'another-pass-22'}).status_code == 400
        done = client.post('/api/app/auth/reset', json={'email': user['email'], 'code': code, 'password': 'another-pass-22'})
        assert done.status_code == 200 and done.json()['token']
        assert client.get('/api/app/me', headers=user['auth']).status_code == 401       # old sessions are gone
        assert client.post('/api/app/auth/reset', json={'email': user['email'], 'code': code, 'password': 'third-pass-333'}).status_code == 400
        assert client.post('/api/app/auth/login', json={'email': user['email'], 'password': 'another-pass-22'}).status_code == 200

    def test_reset_code_stops_after_five_wrong_tries(self, client):
        user = signup(client)
        client.post('/api/app/auth/forgot', json={'email': user['email']})
        code = re.search(r'>(\d{6})<', outbox.mails[-1][2]).group(1)
        wrong = '000000' if code != '000000' else '111111'
        for _ in range(5):
            assert client.post('/api/app/auth/reset', json={'email': user['email'], 'code': wrong, 'password': 'another-pass-22'}).status_code == 400
        assert client.post('/api/app/auth/reset', json={'email': user['email'], 'code': code, 'password': 'another-pass-22'}).status_code == 400

    def test_forgot_without_email_service(self, client):
        outbox.mail_on = False
        response = client.post('/api/app/auth/forgot', json={'email': 'someone@example.com'})
        assert response.status_code == 503 and response.json()['detail']['code'] == 'mail_unavailable'
        assert client.get('/api/app/config').json()['features']['password_reset'] is False

    def test_delete_account(self, client):
        user = signup(client)
        device = make_device(client, user)
        client.post(f'/api/app/devices/{device["id"]}/intruder', json={'photo_base64': photo(), 'attempt_count': 3}, headers=user['auth'])
        assert client.post('/api/app/me/delete', json={'password': 'wrong-password'}, headers=user['auth']).status_code == 403
        assert client.post('/api/app/me/delete', json={'password': PASSWORD}, headers=user['auth']).status_code == 200
        assert client.get('/api/app/me', headers=user['auth']).status_code == 401
        assert client.post('/api/app/auth/login', json={'email': user['email'], 'password': PASSWORD}).status_code == 401
        for collection in ('devices', 'intruder_events', 'app_sessions', 'trusted_contacts'):
            assert run(client, getattr(database.db, collection).count_documents, {'customer_id': user['id']}) == 0
        assert run(client, database.db.media.count_documents, {'owner_id': user['id']}) == 0

    def test_delete_account_web_page(self, client):
        """The web address Google Play asks for: it explains what is deleted and offers the form, in both languages, and stays out of search."""
        page = client.get('/api/app/delete-account')
        assert page.status_code == 200 and page.headers['content-type'].startswith('text/html')
        assert 'noindex' in page.headers['x-robots-tag'] and page.headers['cache-control'] == 'no-store'
        assert 'Eliminar a conta da app Glenntek' in page.text and 'type="password"' in page.text and "'/api/app'+path" in page.text
        assert 'O que é apagado' in page.text and 'O que fica na loja' in page.text
        english = client.get('/api/app/delete-account?lang=en')
        assert english.status_code == 200 and 'Delete your Glenntek app account' in english.text and 'What is deleted' in english.text
        # The page is not one of the website's pages: not in the sitemap, and /api/ is closed to search engines.
        robots = client.get('/api/seo/robots.txt').text
        assert 'Disallow: /api/' in robots and 'Allow: /api/app' not in robots
        for name in ('sitemap.xml', 'sitemap-services.xml', 'sitemap-locations.xml', 'sitemap-service-locations.xml', 'sitemap-blog.xml'):
            sitemap = client.get(f'/api/seo/{name}')
            assert sitemap.status_code == 200 and 'delete-account' not in sitemap.text and '/api/app' not in sitemap.text


# ----------------------------------------------------------------------- shop

class TestShop:
    def test_admin_endpoints_need_the_admin(self, client):
        user = signup(client)
        assert client.get('/api/admin/shop/products').status_code == 401
        assert client.get('/api/admin/shop/orders', headers=user['auth']).status_code == 401       # a customer token is not an admin session
        assert client.post('/api/admin/shop/products', json={'name': 'X', 'price_cents': 100}, headers=user['auth']).status_code == 401

    def test_catalogue_shows_only_products_on_sale(self, client):
        headers = admin_login(client)
        on_sale = make_product(client, headers, name='Capa azul', sku='T-1')
        draft = make_product(client, headers, name='Capa rascunho', active=False)
        client.cookies.clear()
        catalogue = client.get('/api/app/shop/catalog').json()
        ids = [p['id'] for p in catalogue['products']]
        assert on_sale['id'] in ids and draft['id'] not in ids
        shown = next(p for p in catalogue['products'] if p['id'] == on_sale['id'])
        assert shown['max_qty'] == 5 and 'stock' not in shown and 'sku' not in shown
        assert next(c for c in catalogue['categories'] if c['id'] == 'capas')['count'] >= 1 and 'Apple' in catalogue['brands']
        assert client.get(f'/api/app/shop/products/{draft["id"]}').status_code == 404
        assert client.get(f'/api/app/shop/products/{on_sale["id"]}').json()['name'] == 'Capa azul'

    def test_product_rules(self, client):
        headers = admin_login(client)
        base = {'name': 'Cabo', 'category': 'cabos', 'price_cents': 790}
        assert client.post('/api/admin/shop/products', json={**base, 'price_cents': 0}, headers=headers).status_code == 422
        assert client.post('/api/admin/shop/products', json={**base, 'category': 'carros'}, headers=headers).status_code == 422
        assert client.post('/api/admin/shop/products', json={**base, 'compare_at_cents': 500}, headers=headers).status_code == 422
        assert client.post('/api/admin/shop/products', json={**base, 'images': ['00000000-0000-0000-0000-000000000000']}, headers=headers).status_code == 422
        assert client.post('/api/admin/shop/products', json=base).status_code in (401, 403)        # no admin session

    def test_photo_upload_and_public_picture(self, client):
        headers = admin_login(client)
        upload = client.post('/api/admin/shop/upload', files={'file': ('capa.jpg', app_env.jpeg(3000, 2000), 'image/jpeg')}, headers=headers)
        assert upload.status_code == 201, upload.text
        cut_out = client.post('/api/admin/shop/upload', files={'file': ('capa.png', app_env.png_with_alpha(), 'image/png')}, headers=headers)
        assert cut_out.status_code == 201
        not_image = client.post('/api/admin/shop/upload', files={'file': ('virus.jpg', b'<script>alert(1)</script>', 'image/jpeg')}, headers=headers)
        assert not_image.status_code == 422
        product = make_product(client, headers, images=[upload.json()['id'], cut_out.json()['id']])
        client.cookies.clear()
        picture = client.get(product['image_urls'][0])
        assert picture.status_code == 200 and picture.headers['content-type'] == 'image/jpeg' and 'immutable' in picture.headers['cache-control']
        from PIL import Image
        import io
        assert max(Image.open(io.BytesIO(picture.content)).size) == 1200            # made smaller before it is kept
        assert client.get('/api/media/00000000-0000-0000-0000-000000000000').status_code == 404
        # Replacing the photos removes the old ones.
        headers = admin_login(client)
        client.put(f'/api/admin/shop/products/{product["id"]}', json={**{k: product[k] for k in ('name', 'category', 'price_cents', 'stock', 'active')}, 'images': []}, headers=headers)
        assert client.get(product['image_urls'][0]).status_code == 404

    def test_order_is_priced_by_the_server_and_takes_stock(self, client):
        headers = admin_login(client)
        case = make_product(client, headers, price_cents=1290, stock=5)
        glass = make_product(client, headers, name='Película de vidro', name_en='Tempered glass', category='peliculas', price_cents=990, stock=3)
        client.cookies.clear()
        user = signup(client)
        assert client.post('/api/app/shop/orders', json=order_body(case['id'])).status_code == 401
        body = {'items': [{'product_id': case['id'], 'qty': 2}, {'product_id': glass['id'], 'qty': 1}, {'product_id': case['id'], 'qty': 1}],
                'name': 'Ana Costa', 'phone': '+351 912 345 678', 'notes': 'Levanto ao sábado', 'price_cents': 1, 'total_cents': 1}
        response = client.post('/api/app/shop/orders', json=body, headers=user['auth'])
        assert response.status_code == 201, response.text
        order = response.json()
        assert order['total_cents'] == 3 * 1290 + 990 and order['subtotal_cents'] == order['total_cents'] and order['delivery_cents'] == 0
        assert order['number'].startswith('GT-') and order['status'] == 'new' and order['fulfilment'] == 'pickup' and order['payment_method'] == 'store'
        assert {i['product_id']: i['qty'] for i in order['items']} == {case['id']: 3, glass['id']: 1}
        assert 'admin_notes' not in order and 'customer_id' not in order
        catalogue = {p['id']: p for p in client.get('/api/app/shop/catalog').json()['products']}
        assert catalogue[case['id']]['max_qty'] == 2 and catalogue[glass['id']]['max_qty'] == 2
        # The customer gets a confirmation by email.
        assert any(user['email'] in to and order['number'] in subject for to, subject, _ in outbox.mails)

    def test_order_refused_when_stock_runs_out_and_nothing_is_lost(self, client):
        headers = admin_login(client)
        plenty = make_product(client, headers, stock=5)
        scarce = make_product(client, headers, name='Última capa', stock=1)
        client.cookies.clear()
        user = signup(client)
        body = {'items': [{'product_id': plenty['id'], 'qty': 2}, {'product_id': scarce['id'], 'qty': 2}], 'name': 'Ana', 'phone': '912345678'}
        response = client.post('/api/app/shop/orders', json=body, headers=user['auth'])
        assert response.status_code == 409 and response.json()['detail']['code'] == 'out_of_stock'
        assert response.json()['detail']['product_ids'] == [scarce['id']]
        catalogue = {p['id']: p for p in client.get('/api/app/shop/catalog').json()['products']}
        assert catalogue[plenty['id']]['max_qty'] == 5 and catalogue[scarce['id']]['max_qty'] == 1      # nothing was taken
        assert client.get('/api/app/shop/orders', headers=user['auth']).json()['items'] == []

    def test_order_rules(self, client):
        headers = admin_login(client)
        product = make_product(client, headers, stock=50)
        hidden = make_product(client, headers, active=False)
        client.cookies.clear()
        user = signup(client)
        post = lambda body: client.post('/api/app/shop/orders', json=body, headers=user['auth'])
        assert post(order_body(product['id'], qty=11)).status_code == 422
        assert post(order_body(product['id'], qty=0)).status_code == 422
        assert post({**order_body(product['id']), 'items': []}).status_code == 422
        assert post(order_body(product['id'], phone='x')).status_code == 422
        assert post(order_body(hidden['id'])).json()['detail']['code'] == 'unavailable'
        assert post(order_body('no-such-product')).status_code == 409
        too_many = {'items': [{'product_id': product['id'], 'qty': 6}, {'product_id': product['id'], 'qty': 6}], 'name': 'Ana', 'phone': '912345678'}
        assert post(too_many).json()['detail']['code'] == 'too_many_units'
        assert post(order_body(product['id'], fulfilment='delivery')).json()['detail']['code'] == 'delivery_off'

    def test_orders_belong_to_their_customer(self, client):
        headers = admin_login(client)
        product = make_product(client, headers, stock=9)
        client.cookies.clear()
        ana, rui = signup(client), signup(client, name='Rui')
        order = client.post('/api/app/shop/orders', json=order_body(product['id']), headers=ana['auth']).json()
        assert [o['id'] for o in client.get('/api/app/shop/orders', headers=ana['auth']).json()['items']] == [order['id']]
        assert client.get('/api/app/shop/orders', headers=rui['auth']).json()['items'] == []
        assert client.get(f'/api/app/shop/orders/{order["id"]}', headers=rui['auth']).status_code == 404
        assert client.post(f'/api/app/shop/orders/{order["id"]}/cancel', headers=rui['auth']).status_code == 409
        assert client.get(f'/api/app/shop/orders/{order["id"]}', headers=ana['auth']).json()['status'] == 'new'

    def test_customer_cancels_only_before_confirmation(self, client):
        headers = admin_login(client)
        product = make_product(client, headers, stock=4)
        client.cookies.clear()
        user = signup(client)
        first = client.post('/api/app/shop/orders', json=order_body(product['id'], qty=3), headers=user['auth']).json()
        cancelled = client.post(f'/api/app/shop/orders/{first["id"]}/cancel', headers=user['auth'])
        assert cancelled.status_code == 200 and cancelled.json()['status'] == 'cancelled'
        assert client.get(f'/api/app/shop/products/{product["id"]}').json()['max_qty'] == 4        # the stock came back
        assert client.post(f'/api/app/shop/orders/{first["id"]}/cancel', headers=user['auth']).status_code == 409   # and only once
        second = client.post('/api/app/shop/orders', json=order_body(product['id']), headers=user['auth']).json()
        headers = admin_login(client)
        client.patch(f'/api/admin/shop/orders/{second["id"]}', json={'status': 'confirmed', 'admin_notes': '', 'payment_status': 'pending'}, headers=headers)
        client.cookies.clear()
        assert client.post(f'/api/app/shop/orders/{second["id"]}/cancel', headers=user['auth']).status_code == 409

    def test_shop_moves_an_order_on_and_the_customer_is_told(self, client):
        headers = admin_login(client)
        product = make_product(client, headers, stock=4)
        client.cookies.clear()
        user = signup(client, language='en')
        client.post('/api/app/push/register', json={'token': 'fcm-token-' + 'a' * 30, 'platform': 'android'}, headers=user['auth'])
        order = client.post('/api/app/shop/orders', json={**order_body(product['id'], qty=2), 'language': 'en'}, headers=user['auth']).json()
        headers = admin_login(client)
        listed = client.get('/api/admin/shop/orders', params={'search': order['number']}, headers=headers).json()
        assert listed['total'] == 1 and listed['items'][0]['contact']['email'] == user['email']
        outbox.clear()
        ready = client.patch(f'/api/admin/shop/orders/{order["id"]}', json={'status': 'ready', 'admin_notes': 'na prateleira 2', 'payment_status': 'pending'}, headers=headers)
        assert ready.status_code == 200 and ready.json()['status'] == 'ready' and ready.json()['admin_notes'] == 'na prateleira 2'
        assert outbox.pushes and outbox.pushes[-1]['token'].startswith('fcm-token-') and 'ready to collect' in outbox.pushes[-1]['notification']['body']
        assert any('ready to collect' in subject for _, subject, _ in outbox.mails)
        client.cookies.clear()
        mine = client.get(f'/api/app/shop/orders/{order["id"]}', headers=user['auth']).json()
        assert mine['status'] == 'ready' and [h['status'] for h in mine['history']] == ['new', 'ready'] and 'admin_notes' not in mine
        headers = admin_login(client)
        client.patch(f'/api/admin/shop/orders/{order["id"]}', json={'status': 'cancelled', 'admin_notes': '', 'payment_status': 'pending'}, headers=headers)
        assert client.get(f'/api/app/shop/products/{product["id"]}').json()['max_qty'] == 4
        reopened = client.patch(f'/api/admin/shop/orders/{order["id"]}', json={'status': 'new', 'admin_notes': '', 'payment_status': 'pending'}, headers=headers)
        assert reopened.status_code == 409

    def test_delivery_fee_and_free_delivery(self, client):
        headers = admin_login(client)
        product = make_product(client, headers, price_cents=1000, stock=10)
        settings = client.get('/api/admin/shop/settings', headers=headers).json()
        assert settings['delivery_enabled'] is False and settings['pickup_enabled'] is True
        saved = client.put('/api/admin/shop/settings', json={**settings, 'delivery_enabled': True, 'delivery_fee_cents': 490, 'free_delivery_from_cents': 3000}, headers=headers)
        assert saved.status_code == 200
        impossible = client.put('/api/admin/shop/settings', json={**settings, 'delivery_enabled': False, 'pickup_enabled': False}, headers=headers)
        assert impossible.status_code == 422
        client.cookies.clear()
        try:
            assert client.get('/api/app/config').json()['shop']['delivery_fee_cents'] == 490
            user = signup(client)
            address = {'line1': 'Rua das Flores 10', 'postal_code': '2615-140', 'city': 'Alverca do Ribatejo'}
            no_address = client.post('/api/app/shop/orders', json=order_body(product['id'], fulfilment='delivery'), headers=user['auth'])
            assert no_address.json()['detail']['code'] == 'address_required'
            small = client.post('/api/app/shop/orders', json=order_body(product['id'], qty=1, fulfilment='delivery', address=address), headers=user['auth']).json()
            assert small['delivery_cents'] == 490 and small['total_cents'] == 1490 and small['payment_method'] == 'on_delivery' and small['address']['city'] == 'Alverca do Ribatejo'
            large = client.post('/api/app/shop/orders', json=order_body(product['id'], qty=3, fulfilment='delivery', address=address), headers=user['auth']).json()
            assert large['delivery_cents'] == 0 and large['total_cents'] == 3000
        finally:
            headers = admin_login(client)
            client.put('/api/admin/shop/settings', json=settings, headers=headers)

    def test_closed_shop_takes_no_orders(self, client):
        headers = admin_login(client)
        product = make_product(client, headers)
        settings = client.get('/api/admin/shop/settings', headers=headers).json()
        client.put('/api/admin/shop/settings', json={**settings, 'enabled': False}, headers=headers)
        client.cookies.clear()
        try:
            user = signup(client)
            assert client.post('/api/app/shop/orders', json=order_body(product['id']), headers=user['auth']).json()['detail']['code'] == 'shop_closed'
        finally:
            headers = admin_login(client)
            client.put('/api/admin/shop/settings', json=settings, headers=headers)

    def test_example_products_arrive_as_drafts(self, client):
        headers = admin_login(client)
        before = len(client.get('/api/app/shop/catalog').json()['products'])
        added = client.post('/api/admin/shop/samples', headers=headers).json()['added']
        assert added >= 10
        assert client.post('/api/admin/shop/samples', headers=headers).json()['added'] == 0          # not twice
        assert len(client.get('/api/app/shop/catalog').json()['products']) == before                  # none is on sale
        drafts = client.get('/api/admin/shop/products', params={'search': 'EX-'}, headers=headers).json()['items']
        assert len(drafts) == added and all(not d['active'] and d['stock'] == 0 for d in drafts)
        stats = client.get('/api/admin/shop/stats', headers=headers).json()
        assert stats['products_draft'] >= added and 'customers' in stats


# -------------------------------------------------------------------- repairs

class TestRepairs:
    BODY = {'name': 'Ana Costa', 'phone': '+351 912 345 678', 'device': 'iPhone', 'brand': 'Apple', 'model': 'iPhone 13',
            'issue': 'Ecrã', 'description': 'Caiu e o vidro partiu.', 'preferred_contact': 'whatsapp', 'consent': True}

    def test_guest_request_reaches_the_admin_panel(self, client):
        response = client.post('/api/app/repairs', json=self.BODY)
        assert response.status_code == 201 and len(response.json()['reference']) == 8
        headers = admin_login(client)
        leads = client.get('/api/admin/leads', params={'search': 'Ana Costa'}, headers=headers).json()['items']
        lead = next(l for l in leads if l['id'] == response.json()['id'])
        assert lead['context']['source'] == 'app' and lead['status'] == 'new' and 'customer_id' not in lead

    def test_request_needs_consent(self, client):
        assert client.post('/api/app/repairs', json={**self.BODY, 'consent': False}).status_code == 422
        assert client.post('/api/app/repairs', json={**self.BODY, 'website': 'http://spam.example'}).status_code == 422

    def test_signed_in_customer_follows_the_status(self, client):
        user = signup(client, language='en')
        other = signup(client)
        client.post('/api/app/push/register', json={'token': 'fcm-token-' + 'b' * 30}, headers=user['auth'])
        created = client.post('/api/app/repairs', json={**self.BODY, 'language': 'en'}, headers=user['auth']).json()
        mine = client.get('/api/app/repairs', headers=user['auth']).json()['items']
        assert [r['id'] for r in mine] == [created['id']] and mine[0]['status'] == 'new' and mine[0]['reference'] == created['reference']
        assert 'notes' not in mine[0] and 'phone' not in mine[0]
        assert client.get('/api/app/repairs', headers=other['auth']).json()['items'] == []
        assert client.get('/api/app/repairs').status_code == 401
        headers = admin_login(client)
        outbox.clear()
        assert client.patch(f'/api/admin/leads/{created["id"]}', json={'status': 'quote_sent', 'notes': 'interno: 89 €'}, headers=headers).status_code == 200
        assert outbox.pushes and 'quote is ready' in outbox.pushes[-1]['notification']['body']
        outbox.clear()
        client.patch(f'/api/admin/leads/{created["id"]}', json={'status': 'quote_sent', 'notes': 'interno: 85 €'}, headers=headers)
        assert outbox.pushes == []                                                      # same status: no second notification
        client.cookies.clear()
        shown = client.get('/api/app/repairs', headers=user['auth']).json()['items'][0]
        assert shown['status'] == 'quote_sent' and 'interno' not in str(shown) and 'notes' not in shown   # internal notes stay internal

    def test_website_form_is_untouched(self, client):
        lead = client.post('/api/leads', json={'name': 'Teste', 'phone': '+351 912 345 678', 'device': 'iPhone', 'issue': 'Ecrã', 'consent': True})
        assert lead.status_code == 201
        headers = admin_login(client)
        assert client.patch(f'/api/admin/leads/{lead.json()["id"]}', json={'status': 'contacted', 'notes': ''}, headers=headers).status_code == 200
        assert client.patch('/api/admin/leads/no-such-lead', json={'status': 'contacted', 'notes': ''}, headers=headers).status_code == 404
        assert outbox.pushes == []
        stored = run(client, database.db.leads.find_one, {'id': lead.json()['id']})
        assert stored['status'] == 'contacted' and 'status_history' not in stored and 'customer_id' not in stored

    def test_each_step_at_the_shop_is_dated_and_announced(self, client):
        user = signup(client)
        other = signup(client)
        client.post('/api/app/push/register', json={'token': 'fcm-token-' + 'c' * 30}, headers=user['auth'])
        created = client.post('/api/app/repairs', json=self.BODY, headers=user['auth']).json()
        first = client.get(f'/api/app/repairs/{created["id"]}', headers=user['auth']).json()
        assert first['status'] == 'new' and [step['status'] for step in first['history']] == ['new'] and first['history'][0]['at']
        headers = admin_login(client)
        said = []
        for status in ('booked', 'in_repair', 'ready', 'completed'):
            outbox.clear()
            assert client.patch(f'/api/admin/leads/{created["id"]}', json={'status': status, 'notes': 'interno'}, headers=headers).status_code == 200
            said.append(outbox.pushes[-1])
        assert 'está em reparação' in said[1]['notification']['body'] and 'Pode levantá-lo na loja' in said[2]['notification']['body']
        assert said[2]['data']['open'] == f'/repairs/{created["id"]}'
        client.cookies.clear()
        shown = client.get(f'/api/app/repairs/{created["id"]}', headers=user['auth']).json()
        assert shown['status'] == 'completed' and [step['status'] for step in shown['history']] == ['new', 'booked', 'in_repair', 'ready', 'completed']
        assert all(step['at'] for step in shown['history']) and 'interno' not in str(shown)
        assert client.get('/api/app/repairs', headers=user['auth']).json()['items'][0]['history'] == shown['history']
        assert client.get(f'/api/app/repairs/{created["id"]}', headers=other['auth']).status_code == 404     # somebody else's request
        assert client.get(f'/api/app/repairs/{created["id"]}').status_code == 401
        headers = admin_login(client)
        assert client.patch(f'/api/admin/leads/{created["id"]}', json={'status': 'in_the_post', 'notes': ''}, headers=headers).status_code == 422

    def test_request_made_before_signing_in_can_be_added_to_the_account(self, client):
        guest = client.post('/api/app/repairs', json=self.BODY).json()
        from_website = client.post('/api/leads', json={'name': 'Teste', 'phone': '+351 912 345 678', 'device': 'iPhone', 'issue': 'Ecrã', 'consent': True}).json()
        user = signup(client)
        other = signup(client)
        assert client.post('/api/app/repairs/claim', json={'ids': [guest['id']]}).status_code == 401
        assert client.post('/api/app/repairs/claim', json={'ids': []}, headers=user['auth']).status_code == 422
        claimed = client.post('/api/app/repairs/claim', json={'ids': [guest['id'], from_website['id'], 'not-a-request']}, headers=user['auth'])
        assert claimed.status_code == 200 and claimed.json() == {'claimed': 1}          # only the app's own request
        assert [r['id'] for r in client.get('/api/app/repairs', headers=user['auth']).json()['items']] == [guest['id']]
        assert client.post('/api/app/repairs/claim', json={'ids': [guest['id']]}, headers=other['auth']).json() == {'claimed': 0}   # it has an owner now
        assert client.get('/api/app/repairs', headers=other['auth']).json()['items'] == []
        assert 'customer_id' not in run(client, database.db.leads.find_one, {'id': from_website['id']})

    def test_request_from_before_dates_were_kept_still_shows(self, client):
        user = signup(client)
        created = client.post('/api/app/repairs', json=self.BODY, headers=user['auth']).json()
        run(client, database.db.leads.update_one, {'id': created['id']}, {'$unset': {'status_history': ''}})
        shown = client.get(f'/api/app/repairs/{created["id"]}', headers=user['auth']).json()
        assert [step['status'] for step in shown['history']] == ['new'] and shown['history'][0]['at'] == shown['created_at']


# ----------------------------------------------------------- theft protection

class TestProtection:
    def test_register_needs_consent_and_has_a_limit(self, client):
        user = signup(client)
        refused = client.post('/api/app/devices', json={'name': 'Pixel 8'}, headers=user['auth'])
        assert refused.status_code == 422 and refused.json()['detail']['code'] == 'consent_required'
        assert client.post('/api/app/devices', json={'name': 'Pixel 8', 'consent': True}).status_code == 401
        for _ in range(5):
            make_device(client, user)
        sixth = client.post('/api/app/devices', json={'name': 'Mais um', 'consent': True}, headers=user['auth'])
        assert sixth.status_code == 409 and sixth.json()['detail']['code'] == 'too_many_devices'

    def test_devices_belong_to_their_owner(self, client):
        ana, rui = signup(client), signup(client, name='Rui')
        device = make_device(client, ana)
        base = f'/api/app/devices/{device["id"]}'
        for method, path, body in [('post', f'{base}/ping', {'latitude': 1, 'longitude': 1}), ('post', f'{base}/siren', {'active': True}),
                                   ('post', f'{base}/lock', None), ('post', f'{base}/recover', None), ('post', f'{base}/locate', None),
                                   ('post', f'{base}/intruder', {'attempt_count': 3}), ('post', f'{base}/theft-event', {'type': 'sim_removed'}),
                                   ('get', f'{base}/state', None), ('get', f'{base}/trail', None), ('delete', base, None),
                                   ('put', base, {'name': 'Meu agora', 'consent': True})]:
            response = getattr(client, method)(path, headers=rui['auth'], **({'json': body} if body is not None else {}))
            assert response.status_code == 404, (method, path, response.status_code)
        after = client.get(f'{base}/state', headers=ana['auth']).json()
        assert after['device']['name'] == 'Pixel 8' and after['state'] == {**after['state'], 'locked': False, 'siren_active': False}
        assert client.get('/api/app/devices', headers=rui['auth']).json()['items'] == []

    def test_ping_keeps_location_and_trail(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        first = client.post(f'{base}/ping', json={'latitude': 38.899, 'longitude': -9.0386, 'accuracy': 12.5, 'battery': 81, 'protection_ready': True,
                                                 'app_version': '1.0.0', 'os': 'Android 15'}, headers=user['auth'])
        assert first.status_code == 200 and first.json()['state']['siren_active'] is False and first.json()['state']['threshold'] == 3
        client.post(f'{base}/ping', json={'latitude': 38.9, 'longitude': -9.04}, headers=user['auth'])
        client.post(f'{base}/ping', json={'battery': 80}, headers=user['auth'])                    # no location this time
        shown = client.get('/api/app/devices', headers=user['auth']).json()['items'][0]
        assert shown['last_lat'] == 38.9 and shown['last_battery'] == 80 and shown['protection_ready'] is True and shown['os'] == 'Android 15'
        points = client.get(f'{base}/trail', headers=user['auth']).json()['points']
        assert [(p['latitude'], p['longitude']) for p in points] == [(38.899, -9.0386), (38.9, -9.04)]
        assert client.post(f'{base}/ping', json={'latitude': 123, 'longitude': 0}, headers=user['auth']).status_code == 422

    def test_intruder_capture_alerts_and_sounds_the_siren(self, client):
        user = signup(client)
        device = make_device(client, user, lock_threshold=3)
        client.post('/api/app/contacts', json={'name': 'Mãe', 'email': 'mae@example.com'}, headers=user['auth'])
        client.post('/api/app/push/register', json={'token': 'protected-phone-' + 'c' * 30, 'device_id': device['id']}, headers=user['auth'])
        client.post('/api/app/push/register', json={'token': 'second-phone-' + 'd' * 30}, headers=user['auth'])
        outbox.clear()
        base = f'/api/app/devices/{device["id"]}'
        early = client.post(f'{base}/intruder', json={'attempt_count': 2, 'photo_base64': photo()}, headers=user['auth'])
        assert early.status_code == 201 and early.json()['state']['siren_active'] is False and early.json()['event']['triggered_lock'] is False
        assert len([m for m in outbox.mails if 'Pixel 8' in m[1]]) == 1          # every capture after a wrong code is reported
        outbox.clear()
        run(client, database.db.rate_limits.delete_many, {})                       # ...as if ten minutes had passed
        response = client.post(f'{base}/intruder', json={'attempt_count': 3, 'photo_base64': photo(), 'photo_back_base64': photo(),
                                                         'latitude': 38.899, 'longitude': -9.0386}, headers=user['auth'])
        assert response.status_code == 201, response.text
        data = response.json()
        assert data['state']['siren_active'] is True and data['state']['locked'] is True          # the phone starts its siren from this answer
        assert data['event']['has_photo'] and data['event']['has_photo_back'] and data['event']['triggered_lock']
        assert 'view_token' not in data['event'] and 'photo_front' not in data['event']
        # The owner's other phone is told; the protected phone is not (the thief is holding it).
        told = [m['token'] for m in outbox.pushes if 'notification' in m]
        assert told and all(t.startswith('second-phone-') for t in told)
        # One email to the owner and the trusted contact, with a link to the photos.
        alert = [m for m in outbox.mails if 'Pixel 8' in m[1]]
        assert len(alert) == 1 and set(alert[0][0]) == {user['email'], 'mae@example.com'}
        link = re.search(r'href="([^"]+/api/app/alert/[0-9a-f]{32})"', alert[0][2]).group(1)
        page = client.get(link.replace(os.environ['SITE_URL'].rstrip('/'), ''))
        assert page.status_code == 200 and 'Pixel 8' in page.text and page.headers['cache-control'] == 'no-store'
        assert page.headers['x-robots-tag'] == 'noindex, nofollow' and page.headers['referrer-policy'] == 'no-referrer'
        pictures = re.findall(r'<img src="([^"]+)"', page.text)
        assert len(pictures) == 2
        for picture in pictures:
            got = client.get(picture)
            assert got.status_code == 200 and got.headers['content-type'] == 'image/jpeg'
        assert 'maps' in page.text and '38.899' in page.text
        assert client.get('/api/app/alert/' + '0' * 32).status_code == 404
        # The owner sees the capture in the app; another customer does not.
        event_id = data['event']['id']
        assert client.get(f'/api/app/intruder-events/{event_id}/photo/front', headers=user['auth']).status_code == 200
        assert client.get(f'/api/app/intruder-events/{event_id}/photo/back', headers=user['auth']).headers['content-type'] == 'image/jpeg'
        assert client.get(f'/api/app/intruder-events/{event_id}/photo/front').status_code == 401
        assert client.get(f'/api/app/intruder-events/{event_id}/photo/front', headers=signup(client)['auth']).status_code == 404
        assert client.get(f'/api/app/intruder-events/{event_id}/photo/side', headers=user['auth']).status_code == 422
        overview = client.get('/api/app/protection', headers=user['auth']).json()
        assert overview['devices'][0]['siren_active'] and overview['devices'][0]['locked'] and len(overview['events']) == 2
        assert overview['contacts'][0]['email'] == 'mae@example.com' and overview['push'] is True
        # A second wrong code a moment later does not send a second email.
        outbox.clear()
        client.post(f'{base}/intruder', json={'attempt_count': 4, 'photo_base64': photo()}, headers=user['auth'])
        assert [m for m in outbox.mails if 'Pixel 8' in m[1]] == []

    def test_private_photos_are_not_public_media(self, client):
        user = signup(client)
        device = make_device(client, user)
        client.post(f'/api/app/devices/{device["id"]}/intruder', json={'attempt_count': 3, 'photo_base64': photo()}, headers=user['auth'])
        stored = run(client, database.db.media.find_one, {'owner_id': user['id'], 'kind': 'intruder'})
        assert stored and stored.get('expires_at')
        assert client.get(f'/api/media/{stored["id"]}').status_code == 404

    def test_alert_link_expires(self, client):
        user = signup(client)
        device = make_device(client, user)
        client.post(f'/api/app/devices/{device["id"]}/intruder', json={'attempt_count': 3, 'photo_base64': photo()}, headers=user['auth'])
        event = run(client, database.db.intruder_events.find_one, {'customer_id': user['id']})
        assert client.get(f'/api/app/alert/{event["view_token"]}?lang=en').status_code == 200
        run(client, database.db.intruder_events.update_one, {'id': event['id']}, {'$set': {'view_expires': '2020-01-01T00:00:00+00:00'}})
        assert client.get(f'/api/app/alert/{event["view_token"]}').status_code == 404
        assert client.get(f'/api/app/alert/{event["view_token"]}/photo/front').status_code == 404

    def test_test_capture_is_stored_quietly(self, client):
        user = signup(client)
        device = make_device(client, user, lock_threshold=2)
        response = client.post(f'/api/app/devices/{device["id"]}/intruder', json={'attempt_count': 2, 'photo_base64': photo(), 'source': 'test'}, headers=user['auth'])
        assert response.status_code == 201 and response.json()['state'] == {**response.json()['state'], 'siren_active': False, 'locked': False}
        assert response.json()['event']['source'] == 'test' and outbox.mails == [] and outbox.pushes == []

    def test_broken_photo_is_dropped_but_the_report_is_kept(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}/intruder'
        junk = base64.b64encode(b'this is not a picture').decode()
        for bad in ('@@@not-base64@@@', junk):
            response = client.post(base, json={'attempt_count': 3, 'photo_base64': bad, 'photo_back_base64': photo()}, headers=user['auth'])
            assert response.status_code == 201
            assert response.json()['event']['has_photo'] is False and response.json()['event']['has_photo_back'] is True
        assert client.post(base, json={'attempt_count': 99}, headers=user['auth']).status_code == 422

    def test_request_size_limits(self, client):
        user = signup(client)
        device = make_device(client, user)
        big = 'A' * 5_100_000
        assert client.post(f'/api/app/devices/{device["id"]}/intruder', json={'photo_base64': big}, headers=user['auth']).status_code == 413
        assert client.post('/api/app/me', json={'name': 'A' * 120_000}, headers=user['auth']).status_code == 413
        assert client.post(f'/api/app/devices/{device["id"]}/ping', json={'os': 'A' * 120_000}, headers=user['auth']).status_code == 413

    def test_sim_removed_and_power_events(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        client.post(f'{base}/ping', json={'latitude': 38.899, 'longitude': -9.0386}, headers=user['auth'])
        restart = client.post(f'{base}/theft-event', json={'type': 'device_booted'}, headers=user['auth'])
        assert restart.status_code == 201 and restart.json()['state']['siren_active'] is False
        assert outbox.mails == []                                   # an ordinary restart sends no email
        removed = client.post(f'{base}/theft-event', json={'type': 'sim_removed'}, headers=user['auth'])
        assert removed.json()['state'] == {**removed.json()['state'], 'siren_active': True, 'locked': True}
        mail = [m for m in outbox.mails if 'SIM' in m[1]]
        assert len(mail) == 1 and 'google.com/maps?q=38.899,-9.0386' in mail[0][2]      # last known place, as the phone sent none
        outbox.clear()
        client.post(f'{base}/theft-event', json={'type': 'power_off'}, headers=user['auth'])
        assert any('desligado' in m[1] for m in outbox.mails)       # switched off while in alert: now it matters
        events = client.get('/api/app/theft-events', headers=user['auth']).json()['items']
        assert [e['type'] for e in events] == ['power_off', 'sim_removed', 'device_booted'] and events[1]['latitude'] == 38.899
        assert client.post(f'{base}/theft-event', json={'type': 'exploded'}, headers=user['auth']).status_code == 422

    def test_sim_siren_can_be_switched_off(self, client):
        user = signup(client)
        device = make_device(client, user, siren_on_sim=False, siren_on_intruder=False, lock_threshold=2)
        base = f'/api/app/devices/{device["id"]}'
        assert client.post(f'{base}/theft-event', json={'type': 'sim_removed'}, headers=user['auth']).json()['state']['siren_active'] is False
        silent = client.post(f'{base}/intruder', json={'attempt_count': 2}, headers=user['auth']).json()
        assert silent['state']['siren_active'] is False and silent['state']['locked'] is True and silent['event']['triggered_lock'] is True

    def test_remote_siren_lock_and_recover(self, client):
        user = signup(client)
        device = make_device(client, user, lost_message='Telemóvel perdido. Ligue 912 345 678.', contact_phone='912345678')
        base = f'/api/app/devices/{device["id"]}'
        no_push = client.post(f'{base}/siren', json={'active': True}, headers=user['auth']).json()
        assert no_push['push_sent'] is False and no_push['device']['siren_active'] is True      # kept for the phone's next report
        client.post('/api/app/push/register', json={'token': 'protected-phone-' + 'e' * 30, 'device_id': device['id']}, headers=user['auth'])
        client.post('/api/app/push/register', json={'token': 'other-phone-' + 'f' * 30}, headers=user['auth'])
        outbox.clear()
        on = client.post(f'{base}/siren', json={'active': True}, headers=user['auth']).json()
        assert on['push_sent'] is True and on['device']['has_push'] is True
        command = outbox.pushes[-1]
        assert command['token'].startswith('protected-phone-') and 'notification' not in command          # silent, to that phone only
        assert command['data'] == {'type': 'device_siren', 'device_id': device['id'], 'lost_message': 'Telemóvel perdido. Ligue 912 345 678.', 'contact_phone': '912345678'}
        assert command['android']['priority'] == 'HIGH' and len(outbox.pushes) == 1
        # The phone itself: its owner unlocked it and silenced the siren there.
        stopped = client.post(f'{base}/ping', json={'siren_stopped': True}, headers=user['auth']).json()
        assert stopped['state']['siren_active'] is False
        # Lock: repeated to the phone until it confirms.
        client.post(f'{base}/lock', headers=user['auth'])
        assert outbox.pushes[-1]['data']['type'] == 'device_lock'
        assert client.get(f'{base}/state', headers=user['auth']).json()['state']['lock_now'] is True
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state']['lock_now'] is True
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state']['lock_now'] is False      # told once
        client.post(f'{base}/lock', headers=user['auth'])
        client.post(f'{base}/ack', headers=user['auth'])
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state'] == {
            'locked': True, 'siren_active': False, 'lock_now': False, 'lost_message': 'Telemóvel perdido. Ligue 912 345 678.',
            'contact_phone': '912345678', 'threshold': 3, 'siren_on_intruder': True, 'siren_on_sim': True}
        client.post(f'{base}/locate', headers=user['auth'])
        assert outbox.pushes[-1]['data']['type'] == 'device_ping'
        safe = client.post(f'{base}/recover', headers=user['auth']).json()
        assert safe['device']['locked'] is False and safe['device']['siren_active'] is False
        assert outbox.pushes[-1]['data']['type'] == 'device_siren_stop'

    def test_without_push_service_the_state_still_reaches_the_phone(self, client):
        outbox.push_on = False
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        client.post('/api/app/push/register', json={'token': 'protected-phone-' + 'g' * 30, 'device_id': device['id']}, headers=user['auth'])
        assert client.post(f'{base}/siren', json={'active': True}, headers=user['auth']).json()['push_sent'] is False
        assert outbox.pushes == []
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state']['siren_active'] is True
        assert client.get('/api/app/protection', headers=user['auth']).json()['push'] is False

    def test_push_token_follows_the_account_signed_in(self, client):
        ana, rui = signup(client), signup(client, name='Rui')
        token = 'shared-phone-' + 'h' * 30
        client.post('/api/app/push/register', json={'token': token}, headers=ana['auth'])
        client.post('/api/app/push/register', json={'token': token}, headers=rui['auth'])
        owners = run(client, database.db.push_tokens.find({'token': token}).to_list, 10)
        assert [o['customer_id'] for o in owners] == [rui['id']]
        assert client.post('/api/app/push/unregister', json={'token': token}, headers=ana['auth']).status_code == 200
        assert run(client, database.db.push_tokens.count_documents, {'token': token}) == 1          # not Ana's to remove
        client.post('/api/app/push/unregister', json={'token': token}, headers=rui['auth'])
        assert run(client, database.db.push_tokens.count_documents, {'token': token}) == 0
        device = make_device(client, ana)
        client.post('/api/app/push/register', json={'token': token, 'device_id': device['id']}, headers=rui['auth'])
        assert client.get('/api/app/devices', headers=ana['auth']).json()['items'][0]['has_push'] is False   # Rui cannot attach his phone to Ana's device

    def test_stolen_phone_keeps_reporting_after_the_password_is_changed(self, client):
        user = signup(client)
        made = client.post('/api/app/devices', json={'name': 'Pixel 8', 'consent': True}, headers=user['auth']).json()
        key = {'X-Device-Key': made['device_key']}
        base = f'/api/app/devices/{made["id"]}'
        assert len(made['device_key']) >= 40
        listed = client.get('/api/app/devices', headers=user['auth']).json()['items'][0]
        assert 'device_key' not in listed and 'key_hash' not in listed and 'key' not in str(client.get('/api/app/protection', headers=user['auth']).json()['devices'])
        # The owner, on another phone, changes the password after the theft: every other phone is signed out.
        second = client.post('/api/app/auth/login', json={'email': user['email'], 'password': PASSWORD}).json()
        changed = client.post('/api/app/me/password', json={'current_password': PASSWORD, 'new_password': 'outra-palavra-passe'}, headers=bearer(second['token']))
        assert changed.status_code == 200, changed.text
        assert client.get('/api/app/me', headers=user['auth']).status_code == 401                 # the stolen phone's sign-in is gone
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).status_code == 401      # ...and so is a report without the key
        # With its key the phone goes on reporting: position, capture, events, and it learns the owner's orders.
        client.post(f'{base}/siren', json={'active': True}, headers=bearer(second['token']))
        ping = client.post(f'{base}/ping', json={'latitude': 38.9, 'longitude': -9.04}, headers={**user['auth'], **key})
        assert ping.status_code == 200 and ping.json()['state']['siren_active'] is True
        assert client.post(f'{base}/ping', json={'battery': 50}, headers=key).status_code == 200          # the key alone is enough
        assert client.post(f'{base}/intruder', json={'attempt_count': 3, 'photo_base64': photo()}, headers=key).status_code == 201
        assert client.post(f'{base}/theft-event', json={'type': 'sim_removed'}, headers=key).status_code == 201
        assert client.post(f'{base}/ack', headers=key).status_code == 200
        assert client.get(f'{base}/state', headers=key).json()['state']['locked'] is True
        shown = client.get('/api/app/protection', headers=bearer(second['token'])).json()
        assert shown['devices'][0]['last_lat'] == 38.9 and len(shown['events']) == 1
        # The key opens the phone's own reports and nothing else.
        assert client.get('/api/app/devices', headers=key).status_code == 401
        assert client.post(f'{base}/siren', json={'active': False}, headers=key).status_code == 401
        assert client.get('/api/app/intruder-events', headers=key).status_code == 401
        assert client.delete(base, headers=key).status_code == 401
        # A wrong key, or the key of another device, opens nothing.
        other = client.post('/api/app/devices', json={'name': 'Outro', 'consent': True}, headers=bearer(second['token'])).json()
        assert client.post(f'{base}/ping', json={}, headers={'X-Device-Key': 'x' * 43}).status_code == 401
        assert client.post(f'{base}/ping', json={}, headers={'X-Device-Key': other['device_key']}).status_code == 401
        # Removing the device ends its key.
        assert client.delete(base, headers=bearer(second['token'])).status_code == 200
        assert client.post(f'{base}/ping', json={}, headers=key).status_code == 401

    def test_phone_gives_its_new_push_address_with_a_report(self, client):
        user = signup(client)
        made = client.post('/api/app/devices', json={'name': 'Pixel 8', 'consent': True}, headers=user['auth']).json()
        key = {'X-Device-Key': made['device_key']}
        base = f'/api/app/devices/{made["id"]}'
        client.post('/api/app/push/register', json={'token': 'first-address-' + 'a' * 30, 'device_id': made['id']}, headers=user['auth'])
        assert client.post(f'{base}/ping', json={'push_token': 'second-address-' + 'b' * 30}, headers=key).status_code == 200
        outbox.clear()
        client.post(f'{base}/siren', json={'active': True}, headers=user['auth'])
        assert outbox.pushes[-1]['token'].startswith('second-address-')
        assert client.post(f'{base}/ping', json={'push_token': 'short'}, headers=key).status_code == 422
        # An iPhone's address is sent through Apple, also when the phone itself reported it.
        iphone = client.post('/api/app/devices', json={'name': 'iPhone', 'platform': 'ios', 'consent': True}, headers=user['auth']).json()
        client.post(f'/api/app/devices/{iphone["id"]}/ping', json={'push_token': 'AB' * 32}, headers={'X-Device-Key': iphone['device_key']})
        outbox.clear()
        client.post(f'/api/app/devices/{iphone["id"]}/locate', headers=user['auth'])
        assert outbox.pushes == [] and len(outbox.apns) == 1

    def test_phone_that_went_on_alert_by_itself_is_not_told_otherwise(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        # Wrong codes were typed: the phone starts its close watch at once, and its first position report
        # can reach the server before the capture that explains the alert.
        first = client.post(f'{base}/ping', json={'latitude': 38.9, 'longitude': -9.04, 'on_alert': True}, headers=user['auth']).json()
        assert first['state']['locked'] is True and first['state']['siren_active'] is False
        assert client.get('/api/app/devices', headers=user['auth']).json()['items'][0]['locked'] is True
        client.post(f'{base}/recover', headers=user['auth'])
        assert client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state']['locked'] is False

    def test_follow_up_without_a_photograph_is_not_kept(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        empty = client.post(f'{base}/intruder', json={'attempt_count': 0, 'source': 'trail'}, headers=user['auth'])
        assert empty.status_code == 201 and empty.json()['event'] is None and 'siren_active' in empty.json()['state']
        assert client.get('/api/app/intruder-events', headers=user['auth']).json()['items'] == []
        with_photo = client.post(f'{base}/intruder', json={'attempt_count': 0, 'source': 'trail', 'photo_base64': photo()}, headers=user['auth'])
        assert with_photo.json()['event']['has_photo'] is True
        assert len(client.get('/api/app/intruder-events', headers=user['auth']).json()['items']) == 1

    def test_trusted_contacts(self, client):
        user = signup(client)
        added = client.post('/api/app/contacts', json={'name': 'Mãe', 'email': 'Mae@Example.com', 'phone': '912345678'}, headers=user['auth'])
        assert added.status_code == 201 and added.json()['email'] == 'mae@example.com' and 'customer_id' not in added.json()
        assert any(to == ['mae@example.com'] for to, _, _ in outbox.mails)                           # the contact is told what this is
        assert client.post('/api/app/contacts', json={'name': 'Mãe', 'email': 'mae@example.com'}, headers=user['auth']).json()['detail']['code'] == 'contact_exists'
        assert client.post('/api/app/contacts', json={'name': 'X', 'email': 'nope'}, headers=user['auth']).status_code == 422
        for index in range(4):
            assert client.post('/api/app/contacts', json={'name': f'Amigo {index}', 'email': f'amigo{index}@example.com'}, headers=user['auth']).status_code == 201
        assert client.post('/api/app/contacts', json={'name': 'Sexto', 'email': 'sexto@example.com'}, headers=user['auth']).json()['detail']['code'] == 'too_many_contacts'
        other = signup(client)
        assert client.delete(f'/api/app/contacts/{added.json()["id"]}', headers=other['auth']).status_code == 404
        assert client.delete(f'/api/app/contacts/{added.json()["id"]}', headers=user['auth']).status_code == 200
        assert len(client.get('/api/app/contacts', headers=user['auth']).json()['items']) == 4

    def test_removing_a_device_erases_its_captures(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        client.post(f'{base}/intruder', json={'attempt_count': 3, 'photo_base64': photo(), 'photo_back_base64': photo()}, headers=user['auth'])
        client.post(f'{base}/ping', json={'latitude': 1, 'longitude': 1}, headers=user['auth'])
        event = client.get('/api/app/intruder-events', headers=user['auth']).json()['items'][0]
        assert run(client, database.db.media.count_documents, {'owner_id': user['id']}) == 2
        assert client.delete(f'/api/app/intruder-events/{event["id"]}', headers=signup(client)['auth']).status_code == 404
        client.post(f'{base}/intruder', json={'attempt_count': 4, 'photo_base64': photo()}, headers=user['auth'])
        assert client.delete(f'/api/app/intruder-events/{event["id"]}', headers=user['auth']).status_code == 200
        assert run(client, database.db.media.count_documents, {'owner_id': user['id']}) == 1
        assert client.delete(base, headers=user['auth']).status_code == 200
        for collection in ('intruder_events', 'device_pings', 'theft_events', 'devices'):
            assert run(client, getattr(database.db, collection).count_documents, {'customer_id': user['id']}) == 0
        assert run(client, database.db.media.count_documents, {'owner_id': user['id']}) == 0

    def test_device_settings(self, client):
        user = signup(client)
        device = make_device(client, user)
        assert client.post('/api/app/devices', json={'name': 'X', 'consent': True, 'lock_threshold': 1}, headers=user['auth']).status_code == 422
        changed = client.put(f'/api/app/devices/{device["id"]}', json={'name': 'Telemóvel da Ana', 'lock_threshold': 5, 'siren_on_intruder': False,
                                                                       'lost_message': 'Devolver na Glenntek, Alverca', 'contact_phone': '+351 912 345 678'}, headers=user['auth'])
        assert changed.status_code == 200 and changed.json()['lock_threshold'] == 5 and changed.json()['name'] == 'Telemóvel da Ana'
        state = client.get(f'/api/app/devices/{device["id"]}/state', headers=user['auth']).json()['state']
        assert state['threshold'] == 5 and state['siren_on_intruder'] is False and state['lost_message'] == 'Devolver na Glenntek, Alverca'


# ------------------------------------------- iPhone, passport, movement alarm

class TestIphoneAndSharedFeatures:
    def test_iphone_gets_its_notifications_through_apple(self, client):
        user = signup(client, language='en')
        iphone = make_device(client, user, name='iPhone 15', platform='ios')
        apns_token = 'A1B2C3D4' * 8
        registered = client.post('/api/app/push/register', json={'token': apns_token, 'platform': 'ios', 'device_id': iphone['id']}, headers=user['auth'])
        assert registered.json() == {'ok': True, 'push': True}
        client.post('/api/app/push/register', json={'token': 'android-phone-' + 'k' * 30, 'platform': 'android'}, headers=user['auth'])
        outbox.clear()
        base = f'/api/app/devices/{iphone["id"]}'
        # "Mark as lost": the iPhone rings with the app's own siren sound, even if the app is closed.
        on = client.post(f'{base}/siren', json={'active': True}, headers=user['auth']).json()
        assert on['push_sent'] is True and outbox.pushes == [] and len(outbox.apns) == 1
        ring = outbox.apns[0]
        assert ring['token'] == apns_token and ring['headers']['apns-push-type'] == 'alert'
        assert ring['payload']['aps']['sound'] == 'glenntek-siren.wav' and ring['payload']['aps']['interruption-level'] == 'time-sensitive'
        assert ring['payload']['type'] == 'device_siren' and ring['payload']['device_id'] == iphone['id']
        # Asking for the location and stopping are silent wake-ups.
        client.post(f'{base}/locate', headers=user['auth'])
        client.post(f'{base}/recover', headers=user['auth'])
        assert [a['payload']['type'] for a in outbox.apns[1:]] == ['device_ping', 'device_siren_stop']
        assert all(a['headers']['apns-push-type'] == 'background' and a['payload']['aps'] == {'content-available': 1} for a in outbox.apns[1:])
        # An app cannot lock an iPhone: the answer says where it is done.
        locked = client.post(f'{base}/lock', headers=user['auth'])
        assert locked.status_code == 409 and locked.json()['detail']['code'] == 'not_supported'
        # A notification for the customer reaches both phones, each through its own service.
        outbox.clear()
        import app_push
        run(client, app_push.notify_customer, user['id'], 'Your Glenntek order', 'Your order GT-1 is ready.', {'type': 'order', 'open': '/orders/1'})
        assert len(outbox.pushes) == 1 and outbox.pushes[0]['token'].startswith('android-phone-')
        assert len(outbox.apns) == 1 and outbox.apns[0]['payload']['aps']['alert'] == {'title': 'Your Glenntek order', 'body': 'Your order GT-1 is ready.'}
        assert outbox.apns[0]['payload']['open'] == '/orders/1'

    def test_apple_token_is_signed_and_the_other_side_is_tried(self, client):
        """The real sender, with Apple replaced by a stand-in: a correct ES256 token, and sandbox tried after production."""
        import app_push
        import base64
        import json
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
        key = ec.generate_private_key(ec.SECP256R1())
        saved = dict(app_push._apns)
        app_push._apns.update(loaded=True, key=key, key_id='KEY1234567', team_id='TEAM123456', jwt='', jwt_at=0.0)
        calls = []

        class Answer:
            def __init__(self, status, reason=''):
                self.status_code, self.content, self._reason = status, b'{}' if reason else b'', reason

            def json(self):
                return {'reason': self._reason}

        class Apple:
            def __init__(self, **options):
                calls.append(('client', options))

            async def __aenter__(self):
                return self

            async def __aexit__(self, *error):
                return False

            async def post(self, url, json=None, headers=None):
                calls.append((url, json, headers))
                return Answer(400, 'BadDeviceToken') if 'sandbox' not in url else Answer(200)

        real_client = app_push.httpx.AsyncClient
        app_push.httpx.AsyncClient = Apple
        try:
            outcome = run(client, outbox.real_deliver_apns, 'ABCDEF' * 10, {'aps': {'content-available': 1}}, {'apns-push-type': 'background'})
        finally:
            app_push.httpx.AsyncClient = real_client
            app_push._apns.clear()
            app_push._apns.update(saved)
        assert outcome == 'ok'
        assert calls[0] == ('client', {'http2': True, 'timeout': 15})
        urls = [c[0] for c in calls[1:]]
        assert urls == ['https://api.push.apple.com/3/device/' + 'ABCDEF' * 10, 'https://api.sandbox.push.apple.com/3/device/' + 'ABCDEF' * 10]
        headers = calls[1][2]
        assert headers['apns-topic'] == 'pt.glenntek.app' and headers['apns-push-type'] == 'background'
        head, claims, signature = headers['authorization'].removeprefix('bearer ').split('.')
        pad = lambda text: base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))
        assert json.loads(pad(head)) == {'alg': 'ES256', 'kid': 'KEY1234567'} and json.loads(pad(claims))['iss'] == 'TEAM123456'
        raw = pad(signature)
        assert len(raw) == 64
        der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
        key.public_key().verify(der, f'{head}.{claims}'.encode(), ec.ECDSA(hashes.SHA256()))      # raises if the signature is wrong

    def test_device_passport(self, client):
        user = signup(client)
        device = make_device(client, user, imei='35 693803 564380 9', serial='F2LZK1ABCD', purchase_date='2026-03-14',
                             purchase_store='Glenntek Alverca', passport_notes='Fatura n.º 1234')
        assert device['imei'] == '356938035643809' and device['serial'] == 'F2LZK1ABCD' and device['purchase_store'] == 'Glenntek Alverca'
        bad = {'name': 'X', 'consent': True}
        assert client.post('/api/app/devices', json={**bad, 'imei': '12345'}, headers=user['auth']).status_code == 422
        assert client.post('/api/app/devices', json={**bad, 'imei': 'abcdefghijklmno'}, headers=user['auth']).status_code == 422
        assert client.post('/api/app/devices', json={**bad, 'purchase_date': '14/03/2026'}, headers=user['auth']).status_code == 422
        changed = client.put(f'/api/app/devices/{device["id"]}', json={'name': 'Pixel 8', 'imei': '', 'imei2': '356938035643817'}, headers=user['auth']).json()
        assert changed['imei'] == '' and changed['imei2'] == '356938035643817'
        other = signup(client)
        assert client.get('/api/app/devices', headers=other['auth']).json()['items'] == []          # a passport is private too

    def test_phone_reports_its_own_siren_and_late_reports_do_not_restart_it(self, client):
        user = signup(client)
        device = make_device(client, user)
        base = f'/api/app/devices/{device["id"]}'
        # Wrong PINs with no connection: the phone sounds its siren by itself and says so at its next check-in.
        state = client.post(f'{base}/ping', json={'siren_sounding': True}, headers=user['auth']).json()['state']
        assert state['siren_active'] is True and state['locked'] is True and state['siren_on_sim'] is True
        # The owner unlocks the phone, which silences it; the phone reports that.
        state = client.post(f'{base}/ping', json={'siren_stopped': True}, headers=user['auth']).json()['state']
        assert state['siren_active'] is False
        # The capture that could not be uploaded then arrives late: it is stored and alerts, but the siren stays off.
        late = client.post(f'{base}/intruder', json={'attempt_count': 3, 'photo_base64': photo(), 'late': True}, headers=user['auth'])
        assert late.status_code == 201 and late.json()['event']['triggered_lock'] is True
        assert late.json()['state']['siren_active'] is False and late.json()['state']['locked'] is True
        assert any('Tentativa de desbloqueio' in m[1] for m in outbox.mails)
        sim = client.post(f'{base}/theft-event', json={'type': 'sim_removed', 'late': True}, headers=user['auth']).json()
        assert sim['state']['siren_active'] is False
        # The same reports sent at the moment they happen do sound it.
        assert client.post(f'{base}/theft-event', json={'type': 'sim_removed'}, headers=user['auth']).json()['state']['siren_active'] is True

    def test_mark_as_lost(self, client):
        user = signup(client)
        device = make_device(client, user, name='iPhone 15', platform='ios')
        base = f'/api/app/devices/{device["id"]}'
        client.post('/api/app/push/register', json={'token': 'C0FFEE12' * 8, 'platform': 'ios', 'device_id': device['id']}, headers=user['auth'])
        client.post('/api/app/contacts', json={'name': 'Mãe', 'email': 'mae@example.com'}, headers=user['auth'])
        client.post(f'{base}/ping', json={'latitude': 38.8951, 'longitude': -9.0379}, headers=user['auth'])
        outbox.clear()
        lost = client.post(f'{base}/lost', headers=user['auth'])
        assert lost.status_code == 200 and lost.json()['device']['locked'] is True and lost.json()['push_sent'] is True
        # The phone is woken silently; at its next report it learns that it is lost and starts following its own movements.
        assert [a['payload']['type'] for a in outbox.apns] == ['device_ping'] and outbox.apns[0]['headers']['apns-push-type'] == 'background'
        state = client.post(f'{base}/ping', json={}, headers=user['auth']).json()['state']
        assert state['locked'] is True and state['siren_active'] is False
        # Owner and trusted contact get the last known place, once.
        mail = [m for m in outbox.mails if 'marcado como perdido' in m[1]]
        assert len(mail) == 1 and set(mail[0][0]) == {user['email'], 'mae@example.com'} and 'maps?q=38.8951,-9.0379' in mail[0][2]
        client.post(f'{base}/lost', headers=user['auth'])
        events = client.get('/api/app/theft-events', headers=user['auth']).json()['items']
        assert [e['type'] for e in events] == ['lost'] and len([m for m in outbox.mails if 'marcado como perdido' in m[1]]) == 1
        # Somebody else's phone cannot be marked.
        assert client.post(f'{base}/lost', headers=signup(client)['auth']).status_code == 404
        assert client.post(f'{base}/recover', headers=user['auth']).json()['device']['locked'] is False

    def test_movement_alarm(self, client):
        user = signup(client)
        device = make_device(client, user)
        client.post('/api/app/contacts', json={'name': 'Pai', 'email': 'pai@example.com'}, headers=user['auth'])
        outbox.clear()
        response = client.post(f'/api/app/devices/{device["id"]}/theft-event', json={'type': 'alarm', 'latitude': 38.9, 'longitude': -9.04}, headers=user['auth'])
        assert response.status_code == 201
        assert response.json()['state'] == {**response.json()['state'], 'siren_active': True, 'locked': True}
        mail = [m for m in outbox.mails if 'Alarme de movimento' in m[1]]
        assert len(mail) == 1 and set(mail[0][0]) == {user['email'], 'pai@example.com'} and 'maps?q=38.9,-9.04' in mail[0][2]
        assert client.get('/api/app/theft-events', headers=user['auth']).json()['items'][0]['type'] == 'alarm'


# ------------------------------------------------------- configuration, CORS

class TestConfigAndOrigins:
    def test_config_carries_the_shop_contacts(self, client):
        config = client.get('/api/app/config').json()
        assert 'Alverca' in config['store']['address'] and config['store']['phone'] and config['store']['hours']
        assert config['shop']['enabled'] is True and config['features']['theft_protection'] is True
        assert config['legal']['privacy_url'].endswith('/privacidade/')

    def test_app_origin_may_call_the_api(self, client):
        preflight = client.options('/api/app/shop/orders', headers={'Origin': 'https://localhost', 'Access-Control-Request-Method': 'POST',
                                                                    'Access-Control-Request-Headers': 'authorization,content-type'})
        assert preflight.status_code == 200 and preflight.headers['access-control-allow-origin'] == 'https://localhost'
        assert 'authorization' in preflight.headers['access-control-allow-headers'].lower()
        stranger = client.options('/api/app/shop/orders', headers={'Origin': 'https://evil.example', 'Access-Control-Request-Method': 'POST'})
        assert 'access-control-allow-origin' not in stranger.headers

    def test_app_origin_is_not_an_admin_origin(self, client):
        admin_login(client)
        client.cookies.clear()
        response = client.post('/api/auth/login', json=ADMIN, headers={'Origin': 'https://localhost'})
        assert response.status_code == 403

    def test_app_answers_are_not_cached_or_indexed(self, client):
        response = client.get('/api/app/config')
        assert response.headers['cache-control'] == 'no-store' and response.headers['x-robots-tag'] == 'noindex, nofollow'
        assert response.headers['x-frame-options'] == 'DENY'

    def test_website_still_answers(self, client):
        assert client.get('/api/health').json()['status'] == 'ok'
        site = client.get('/api/site').json()
        assert site['pages'] and 'settings' in site
