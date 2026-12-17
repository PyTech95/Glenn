import asyncio
import importlib
import json
import re
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakes import Database
from location_pages import PLACES, SHOP_SLUG, build_pages, build_service_pages
from models import PageInput, SettingsInput
from richtext import blocks

PLACE_PAGES = list(build_pages())
SERVICE_PAGES = list(build_service_pages())
PAGES = PLACE_PAGES + SERVICE_PAGES
run = asyncio.run
words = lambda text: set(re.findall(r'\w+', text.lower()))


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setenv('SITE_URL', 'https://glenntek.pt')
    monkeypatch.setenv('FRONTEND_ORIGIN', 'https://glenntek.pt')
    db = Database()
    monkeypatch.setitem(sys.modules, 'db', types.SimpleNamespace(db=db, now=lambda: '2026-12-18T12:00:00+00:00'))
    monkeypatch.setitem(sys.modules, 'auth', types.SimpleNamespace(admin=lambda: None))
    names = ('seed', 'seo', 'cms')
    for name in names:
        monkeypatch.delitem(sys.modules, name, raising=False)
    seed, seo, cms = (importlib.import_module(name) for name in names)
    yield types.SimpleNamespace(db=db, seed=seed, seo=seo, cms=cms)
    for name in names:
        sys.modules.pop(name, None)


def test_there_is_one_page_per_place():
    kinds = [p['kind'] for p in PLACE_PAGES]
    assert len(PAGES) == len({p['slug'] for p in PAGES}) and len(PLACE_PAGES) >= 300
    assert len(SERVICE_PAGES) == 4 * len({p['municipality'] for p in SERVICE_PAGES}) == 48
    assert kinds.count('location') == 1 and kinds.count('municipality') == 33
    assert all(p['distance_km'] <= 51 for p in PAGES)
    for key in ('title', 'title_en', 'seo_title', 'seo_title_en', 'seo_description', 'seo_description_en', 'content', 'content_en'):
        values = [p[key] for p in PAGES]
        assert all(values) and len(set(values)) == len(values), key


def test_texts_fit_and_have_no_leftovers():
    for page in PAGES:
        PageInput(**{**{k: v for k, v in page.items() if k in PageInput.model_fields}, 'noindex': False})
        for suffix in ('', '_en'):
            assert len(page['seo_title' + suffix]) <= 62, page['slug']
            assert 100 <= len(page['seo_description' + suffix]) <= 165, page['slug']
            assert [k for k, _ in blocks(page['content' + suffix])].count('h2') >= 4
        assert not re.search(r'[{}]|None| {2}', ' '.join(v for v in page.values() if isinstance(v, str))), page['slug']


def test_portuguese_prepositions():
    by_slug = {p['slug']: p for p in PAGES}
    assert 'no Barreiro' in by_slug['barreiro']['title'] and 'na Amadora' in by_slug['amadora']['title'] and 'nas Avenidas Novas' in by_slug['lisboa/avenidas-novas']['title']
    assert 'do Barreiro' in by_slug['barreiro']['coverage'] and 'em Sintra' in by_slug['sintra']['title']
    for page in PAGES:
        assert not re.search(r'\b(As|Os) [A-Z][\w ]+ fica |com (O|A|Os|As) (?!dos )[A-Z]| de (o|a|os|as) [A-Z]', page['content']), page['slug']


def test_every_page_says_where_the_shop_is():
    for page in PAGES:
        for suffix in ('', '_en'):
            assert 'Avenida Cidade de Alverca' in page['content' + suffix] + page['coverage' + suffix] + page.get('address', '')


def test_pages_pass_the_rules_of_the_admin_panel(site):
    """Every page could be saved again by the team with indexing on: length, coverage, questions and similarity."""
    run(site.seed.seed())
    local = [(p['slug'], words(p['content'])) for p in PAGES]
    for i, (slug, mine) in enumerate(local):
        assert all(len(mine & other) / len(mine | other) <= .85 for _, other in local[:i]), slug
    for doc in [d for d in site.db.pages.docs if d['kind'] in ('location', 'municipality', 'service_area', 'service_location') and d['status'] == 'published'][::40]:
        run(site.cms.validate_publication({**PageInput(**{k: v for k, v in doc.items() if k in PageInput.model_fields}).model_dump(), 'noindex': False}, doc['id']))


def test_near_places_open_first_and_the_limit_can_be_raised(site):
    run(site.seed.seed())
    areas = [d for d in site.db.pages.docs if d['kind'] == 'service_area']
    assert {d['distance_km'] <= 25 for d in areas if site.seo.indexable(d)} == {True}
    assert all(site.seo.indexable(d) for d in site.db.pages.docs if d['kind'] == 'municipality' and d['status'] == 'published')
    robots = lambda path: run(site.seo.document_data(path))['meta']['robots']
    assert robots('/loures/bucelas/').startswith('index') and robots('/cascais/parede/').startswith('noindex')
    run(site.cms.update_settings(SettingsInput(local_index_km=60)))
    assert robots('/cascais/parede/').startswith('index') and robots('/en/cascais/parede/').startswith('index')
    run(site.cms.update_settings(SettingsInput(local_index_km=10)))
    assert robots('/cascais/parede/').startswith('noindex') and robots('/loures/camarate/').startswith('noindex') and robots('/loures/').startswith('index')


def test_update_runs_once_and_keeps_the_work_of_the_team(site):
    db, seed = site.db, site.seed
    run(db.meta.update_one({'id': 'seed-v1'}, {'$set': {}}, upsert=True))
    run(seed.add_page({'slug': 'sintra', 'kind': 'municipality', 'title': 'Sintra', 'municipality': 'Sintra'}))
    run(seed.add_page({'slug': 'loures', 'kind': 'municipality', 'title': 'Loures', 'intro': 'Written by the team', 'municipality': 'Loures'}))
    run(seed.seed())
    assert run(db.pages.find_one({'slug': 'sintra'}))['status'] == 'published'
    assert run(db.pages.find_one({'slug': 'loures'}))['intro'] == 'Written by the team'
    db.pages.docs = [p for p in db.pages.docs if p['slug'] != 'loures/bucelas']
    run(db.pages.update_one({'slug': 'loures/camarate'}, {'$set': {'title': 'New'}}))
    run(seed.seed())
    assert run(db.pages.find_one({'slug': 'loures/bucelas'})) is None
    assert run(db.pages.find_one({'slug': 'loures/camarate'}))['title'] == 'New'


def test_the_site_data_stays_small(site):
    run(site.seed.seed())
    pages = run(site.cms.public_site())['pages']
    assert not [p for p in pages if p['kind'] in ('service_area', 'service_location')]
    assert len([p for p in pages if p['kind'] in ('municipality', 'location')]) == 34
    run(site.db.pages.update_one({'slug': 'loures'}, {'$set': {'status': 'draft'}}))
    assert [p for p in run(site.cms.public_site())['pages'] if p['slug'] == 'loures/bucelas'], 'a place without a municipality page is listed directly'


def test_search_finds_places_by_name_and_postcode(site):
    run(site.seed.seed())
    find = lambda q: [(r['city'], (r['page'] or {}).get('slug')) for r in run(site.cms.search_locations(q))['results']]
    assert find('povoa de santa iria')[0] == ('Póvoa de Santa Iria', 'vila-franca-de-xira/povoa-de-santa-iria')
    assert find('Sintra')[0] == ('Sintra', 'sintra')
    assert ('Vialonga', 'vila-franca-de-xira/vialonga') in find('2625-160')
    assert find('Porto')[0] == ('Porto', None)


def test_structured_data(site):
    run(site.seed.seed())
    graph = lambda path: {g['@type'] if isinstance(g['@type'], str) else g['@type'][0]: g for g in run(site.seo.document_data(path))['meta']['graph']['@graph']}
    shop = graph(f'/{SHOP_SLUG}/')['LocalBusiness']
    assert shop['address']['postalCode'] == '2615-140' and shop['address']['addressLocality'] == 'Alverca do Ribatejo' and shop['name'] == 'Glenntek Alverca'
    place = graph('/lisboa/lumiar/')
    assert place['Service']['areaServed']['name'] == 'Lumiar' and 'LocalBusiness' not in place
    assert [i['name'] for i in place['BreadcrumbList']['itemListElement']][:3] == ['Início', 'Localizações', 'Lisboa']
    local = graph('/loures/reparacao-iphone/')
    assert local['Service']['name'] == 'Reparação de iPhone em Loures' and [i['name'] for i in local['BreadcrumbList']['itemListElement']] == ['Início', 'Localizações', 'Loures', 'Reparação de iPhone em Loures']
    body = run(site.seo.document_data('/localizacoes/'))['body']
    assert 'href="/lisboa/"' in body and 'href="/lisboa/lumiar/"' not in body
