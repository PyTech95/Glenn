import asyncio
import importlib
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_services import DATA_SERVICES
from models import PageInput
from origins import allowed_origins, primary_origin


@pytest.mark.parametrize('configured,expected', [
    ('https://glenntek.com', ['https://glenntek.com', 'https://www.glenntek.com']),
    ('https://www.glenntek.com/', ['https://www.glenntek.com', 'https://glenntek.com']),
    ('https://glenntek.com, https://www.glenntek.com', ['https://glenntek.com', 'https://www.glenntek.com']),
    ('http://localhost:3000', ['http://localhost:3000']),
    ('http://127.0.0.1:3000', ['http://127.0.0.1:3000']),
])
def test_site_works_with_and_without_www(monkeypatch, configured, expected):
    monkeypatch.setenv('FRONTEND_ORIGIN', configured)
    assert allowed_origins() == expected
    assert primary_origin() == expected[0]


@pytest.mark.parametrize('origin', [None, 'null', 'http://glenntek.com', 'https://evil.com', 'https://glenntek.com.evil.com', 'https://admin.glenntek.com'])
def test_other_addresses_stay_blocked(monkeypatch, origin):
    monkeypatch.setenv('FRONTEND_ORIGIN', 'https://glenntek.com')
    assert origin not in allowed_origins()


@pytest.mark.parametrize('page', DATA_SERVICES, ids=lambda p: p['slug'])
def test_data_service_pages_are_valid(page):
    PageInput(**page)
    for key in ('title', 'intro', 'content'):
        assert page[key].strip() and page[key + '_en'].strip()
    assert len(page['content'].split('\n\n')) == len(page['content_en'].split('\n\n'))
    assert all(f[k].strip() for f in page['faqs'] for k in ('q', 'a', 'q_en', 'a_en'))


class FakeCollection:
    def __init__(self):
        self.docs = {}

    async def find_one(self, query):
        return self.docs.get(query['id'])

    async def update_one(self, query, change, upsert=False):
        key = next(iter(query.values()))
        if key in self.docs:
            self.docs[key].update(change.get('$set', {}))
        elif upsert:
            self.docs[key] = {**query, **change.get('$setOnInsert', {}), **change.get('$set', {})}


def test_data_pages_are_added_once_and_never_overwrite_edits(monkeypatch):
    fake = types.SimpleNamespace(pages=FakeCollection(), meta=FakeCollection())
    monkeypatch.setitem(sys.modules, 'db', types.SimpleNamespace(db=fake, now=lambda: '2026-12-16T00:00:00+00:00'))
    monkeypatch.delitem(sys.modules, 'seed', raising=False)
    seed = importlib.import_module('seed')
    fake.pages.docs['remocao-de-virus'] = {'slug': 'remocao-de-virus', 'title': 'Edited by the owner'}
    asyncio.run(seed.seed_data_services())
    assert set(fake.pages.docs) == {p['slug'] for p in DATA_SERVICES}
    assert fake.pages.docs['remocao-de-virus']['title'] == 'Edited by the owner'
    assert fake.pages.docs['recuperacao-de-dados']['status'] == 'published'
    del fake.pages.docs['recuperacao-de-dados']
    asyncio.run(seed.seed_data_services())
    assert 'recuperacao-de-dados' not in fake.pages.docs
    sys.modules.pop('seed', None)
