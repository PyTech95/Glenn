"""The website comes first: it must start and answer even when the mobile app's part of the backend cannot load.

That happens when an update is deployed without `pip install -r requirements.txt` (the app needs a few more
packages than the website). Each check runs in its own Python process, so it starts as a real server would.
"""
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent

# {before} runs before the backend is imported, {after} right after, {inside} once the server has started.
CHECK = '''
import sys
{before}
from tests import app_env
server = app_env.load_server()
{after}
from fastapi.testclient import TestClient
SITE = {{'Origin': 'https://glenntek.pt'}}
with TestClient(server.app, base_url='https://testserver') as client:
{inside}
    # the website's own addresses
    assert client.get('/api/health').status_code == 200
    assert client.get('/api/site').json()['settings']
    assert 'Sitemap:' in client.get('/api/seo/robots.txt').text
    assert len(client.get('/api/seo/paths').json()['paths']) > 100
    lead = client.post('/api/leads', headers=SITE, json={{'name': 'Maria Teste', 'phone': '+351 912 345 678',
                       'device': 'Smartphone', 'issue': 'Ecrã partido', 'consent': True}})
    assert lead.status_code == 201, lead.text
    # the admin can still work on a request that once came from the app
    import db as database
    client.portal.call(database.db.leads.update_one, {{'id': lead.json()['id']}}, {{'$set': {{'customer_id': 'a-customer'}}}})
    session = client.post('/api/auth/setup', headers=SITE, json={{'email': 'owner@example.com',
                          'password': 'a-long-admin-password', 'setup_token': 'test-setup-token'}})
    assert session.status_code == 200, session.text
    changed = client.patch('/api/admin/leads/' + lead.json()['id'], json={{'status': 'contacted', 'notes': ''}},
                           headers={{**SITE, 'X-CSRF-Token': session.json()['csrf']}})
    assert changed.status_code == 200, changed.text
print('WEBSITE-OK')
'''


def website(before='', after='', inside='    pass'):
    code = CHECK.format(before=before, after=after, inside=inside)
    return subprocess.run([sys.executable, '-c', code], cwd=BACKEND, capture_output=True, text=True, timeout=120)


def test_website_and_app_start_together():
    result = website(inside="    assert len(server.APP_ROUTERS) == 7 and client.get('/api/app/config').status_code == 200")
    assert 'WEBSITE-OK' in result.stdout, result.stderr[-2000:]
    assert 'THE MOBILE APP API IS OFF' not in result.stderr


def test_website_starts_when_an_app_package_is_missing():
    result = website(before="sys.modules['PIL'] = None   # as if pillow had never been installed",
                     inside="    assert server.APP_ROUTERS == () and client.get('/api/app/config').status_code == 404")
    assert 'WEBSITE-OK' in result.stdout, result.stderr[-2000:]
    assert 'THE MOBILE APP API IS OFF' in result.stderr


def test_website_starts_when_the_app_indexes_cannot_be_created():
    result = website(after="async def broken():\n    raise RuntimeError('no permission to create indexes')\nserver.app_seed.ensure = broken")
    assert 'WEBSITE-OK' in result.stdout, result.stderr[-2000:]
    assert 'indexes could not be created' in result.stderr
