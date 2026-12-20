import asyncio
import importlib
import json
import re
import sys
import types
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blog_articles_1 import ARTICLES_1
from blog_articles_2 import ARTICLES_2
from fakes import Database
from models import PageInput
from richtext import LINK, blocks, to_html
from service_seo import BLOG_SEO, SERVICE_SEO

ARTICLES = ARTICLES_1 + ARTICLES_2
PUBLIC = Path(__file__).resolve().parents[2] / 'frontend' / 'public'
run = asyncio.run


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setenv('SITE_URL', 'https://glenntek.pt')
    monkeypatch.setenv('FRONTEND_ORIGIN', 'https://glenntek.pt')
    db = Database()
    monkeypatch.setitem(sys.modules, 'db', types.SimpleNamespace(db=db, now=lambda: '2026-12-17T12:00:00+00:00'))
    for name in ('seed', 'seo'):
        monkeypatch.delitem(sys.modules, name, raising=False)
    seed, seo = importlib.import_module('seed'), importlib.import_module('seo')
    yield types.SimpleNamespace(db=db, seed=seed, seo=seo)
    for name in ('seed', 'seo'):
        sys.modules.pop(name, None)


def test_one_article_per_day_from_1_to_15_december():
    assert [a['date'] for a in ARTICLES] == [f'2026-12-{d:02d}' for d in range(1, 16)]
    assert len({a['slug'] for a in ARTICLES}) == 15


@pytest.mark.parametrize('article', ARTICLES, ids=lambda a: a['slug'])
def test_article_is_complete(article):
    PageInput(**{k: v for k, v in article.items() if k != 'date'}, kind='blog', status='published', noindex=False, verified=True)
    assert (PUBLIC / article['image'].lstrip('/')).is_file()
    for suffix in ('', '_en'):
        text = article['content' + suffix]
        assert len(text.split()) > 280
        assert [k for k, _ in blocks(text)].count('h2') >= 4
        assert len(article['seo_title' + suffix]) <= 62
        assert 100 <= len(article['seo_description' + suffix]) <= 165
        assert all(f[k + suffix].strip() for f in article['faqs'] for k in ('q', 'a'))
    assert [k for k, _ in blocks(article['content'])] == [k for k, _ in blocks(article['content_en'])]


@pytest.mark.parametrize('slug,seo', {**SERVICE_SEO, **BLOG_SEO}.items(), ids=lambda v: v if isinstance(v, str) else '')
def test_service_titles_and_descriptions_fit_search_results(slug, seo):
    for suffix in ('', '_en'):
        assert len(seo['seo_title' + suffix]) <= 62
        assert 100 <= len(seo['seo_description' + suffix]) <= 165


def test_titles_are_unique(site):
    run(site.seed.seed())
    pages = [p for p in site.db.pages.docs if site.seo.indexable(p)]
    for key in ('seo_title', 'seo_title_en', 'seo_description', 'seo_description_en'):
        values = [p[key] for p in pages]
        assert all(values) and len(values) == len(set(values)), key


def test_every_internal_link_works(site):
    run(site.seed.seed())
    known = {'/' + p['slug'] + '/' for p in site.db.pages.docs if p['status'] == 'published'} | {f'/{s}/' for s in site.seo.STATIC}
    for page in site.db.pages.docs:
        for suffix in ('', '_en'):
            for _, href in LINK.findall(page.get('content' + suffix) or ''):
                assert href in known, (page['slug'], href)


def test_update_keeps_edited_texts_and_runs_once(site):
    db, seed = site.db, site.seed
    run(db.meta.update_one({'id': 'seed-v1'}, {'$set': {}}, upsert=True))
    run(seed.add_page({'slug': 'reparacao-iphone', 'kind': 'service', 'status': 'published', 'title': 'x', 'content': seed.device_text('iPhone'), 'content_en': 'Edited by the team'}))
    run(seed.add_page({'slug': 'reparacao-tablet', 'kind': 'service', 'status': 'published', 'title': 'x', 'seo_title': 'Chosen by the team', 'content': seed.device_text('Tablet')}))
    run(seed.seed())
    iphone = run(db.pages.find_one({'slug': 'reparacao-iphone'}))
    assert iphone['content'] == SERVICE_SEO['reparacao-iphone']['content'] and iphone['content_en'] == 'Edited by the team'
    assert iphone['noindex'] is False
    assert run(db.pages.find_one({'slug': 'reparacao-tablet'}))['seo_title'] == 'Chosen by the team'
    run(db.pages.update_one({'slug': 'reparacao-iphone'}, {'$set': {'noindex': True, 'content': 'New'}}))
    db.pages.docs = [p for p in db.pages.docs if p['slug'] != ARTICLES[0]['slug']]
    run(seed.seed())
    iphone = run(db.pages.find_one({'slug': 'reparacao-iphone'}))
    assert iphone['noindex'] is True and iphone['content'] == 'New'
    assert run(db.pages.find_one({'slug': ARTICLES[0]['slug']})) is None


def test_public_pages_are_indexable_and_private_ones_are_not(site):
    run(site.seed.seed())
    robots = lambda path: run(site.seo.document_data(path))['meta']['robots']
    for path in ('/', '/en/', '/blog/', '/reparacoes', '/reparacao-iphone/', '/en/recuperacao-de-dados/', '/blog/telemovel-nao-carrega/', '/reparacao-iphone/ecra/'):
        assert robots(path).startswith('index, follow'), path
    for path in ('/admin', '/orcamento/', '/privacidade/', '/nao-existe/', '/campanhas/google-reparacao/'):
        assert robots(path).startswith('noindex'), path
    run(site.db.pages.update_one({'slug': 'porto'}, {'$set': {'status': 'published', 'noindex': False}}))
    assert robots('/porto/').startswith('noindex'), 'a place needs its facts confirmed first'


def test_article_document_has_dates_schema_and_text(site):
    run(site.seed.seed())
    data = run(site.seo.document_data('/blog/recuperar-fotografias-apagadas/'))
    graph = {str(g['@type']): g for g in data['meta']['graph']['@graph']}
    assert graph['BlogPosting']['datePublished'].startswith('2026-12-05') and graph['BlogPosting']['dateModified'].startswith('2026-12-17')
    assert len(graph['FAQPage']['mainEntity']) == 2 and len(graph['BreadcrumbList']['itemListElement']) == 3
    assert data['meta']['canonical'] == 'https://glenntek.pt/blog/recuperar-fotografias-apagadas/'
    assert {a['lang'] for a in data['meta']['alternates']} == {'pt-PT', 'en', 'x-default'}
    assert '<h1>' in data['body'] and '5 de dezembro de 2026' in data['body'] and 'href="/recuperacao-de-dados/"' in data['body']
    english = run(site.seo.document_data('/en/blog/recuperar-fotografias-apagadas/'))
    assert 'href="/en/recuperacao-de-dados/"' in english['body'] and english['meta']['lang'] == 'en'
    json.loads(re.search(r'id="gt-schema">(.*?)</script>', data['head'])[1])


def test_sitemaps_robots_and_llms(site):
    run(site.seed.seed())
    text = lambda name: run(site.seo.sitemap(name)).body.decode()
    index = text('sitemap.xml')
    assert 'sitemap-services.xml' in index and 'sitemap-blog.xml' in index and 'sitemap-locations.xml' in index and 'sitemap-service-locations.xml' in index
    places = sum(1 for p in site.db.pages.docs if p['kind'] in ('location', 'municipality', 'service_area') and site.seo.indexable(p))
    for name, expected in (('sitemap-services.xml', 18 + 15 * 2), ('sitemap-blog.xml', 18 * 2), ('sitemap-locations.xml', places * 2), ('sitemap-service-locations.xml', 50 * 2)):
        urls = [u.text for u in ET.fromstring(text(name)).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        assert len(urls) == expected and len(set(urls)) == expected, name
        for url in urls:
            data = run(site.seo.document_data(url.removeprefix('https://glenntek.pt')))
            assert data['status'] == 200 and data['meta']['canonical'] == url and data['meta']['robots'].startswith('index')
    robots = run(site.seo.robots()).body.decode()
    assert 'Allow: /api/site' in robots and 'Sitemap: https://glenntek.pt/sitemap.xml' in robots
    llms = run(site.seo.llms()).body.decode()
    assert llms.startswith('# Glenntek') and 'https://glenntek.pt/recuperacao-de-dados/' in llms


def test_text_format_is_safe():
    assert to_html('Hi. <script> & **bold** [x](/a/) [y](javascript:alert) [z](//evil.com)', '/en') == '<p>Hi. &lt;script&gt; &amp; <strong>bold</strong> <a href="/en/a/">x</a> [y](javascript:alert) [z](//evil.com)</p>'
    assert list(blocks('Old heading\n\n- a\n- b')) == [('h2', 'Old heading'), ('ul', ['a', 'b'])]


def test_indexnow_key_file_matches():
    import indexnow
    assert (PUBLIC / f'{indexnow.KEY}.txt').read_text() == indexnow.KEY


def test_codes_are_applied_once_and_can_be_changed(site):
    from site_ids import SITE_IDS
    run(site.seed.seed())
    settings = run(site.db.settings.find_one({'id': 'business'}))
    assert {k: settings[k] for k in SITE_IDS} == SITE_IDS
    head = run(site.seo.document_data('/'))['head']
    assert SITE_IDS['search_console'] in head and SITE_IDS['bing_verification'] in head
    run(site.db.settings.update_one({'id': 'business'}, {'$set': {'ga4_id': ''}}))
    run(site.seed.seed())
    assert run(site.db.settings.find_one({'id': 'business'}))['ga4_id'] == ''
    assert (PUBLIC / 'googlef824a011927ad187.html').read_text() == 'google-site-verification: googlef824a011927ad187.html'
    assert SITE_IDS['bing_verification'] in (PUBLIC / 'BingSiteAuth.xml').read_text()
    from models import SettingsInput
    SettingsInput(**SITE_IDS)


def test_shop_offer_page_is_public_and_listed_once(site):
    run(site.seed.seed())
    run(site.seed.seed())
    paths = run(site.seo.paths())['paths']
    assert paths.count('/loja-digi-alverca/') == 1 and paths.count('/en/loja-digi-alverca/') == 1
    assert not any(p.startswith('/campanhas') for p in paths)
    assert 'https://glenntek.pt/loja-digi-alverca/' in run(site.seo.sitemap('sitemap-services.xml')).body.decode()
    assert 'loja-digi-alverca' in run(site.seo.llms()).body.decode()
    page = run(site.db.pages.find_one({'slug': 'loja-digi-alverca'}, {'_id': 0}))
    assert len(page['seo_title']) <= 60 and len(page['seo_description']) <= 160
