"""Tells Bing and other IndexNow search engines when a public page changes.

The key is public by design: it only proves that we control the site, through
the file frontend/public/<key>.txt. To submit every page at once, after a deploy:
    cd backend && python indexnow.py
"""
import asyncio, logging, os
from urllib.parse import urlsplit
import httpx
from dotenv import load_dotenv

KEY = 'fda352bc96ddf5c06154ff09c8cafa7e'

async def submit(urls):
    base = os.environ['SITE_URL'].rstrip('/')
    if not urls or not base.startswith('https://'):
        return None
    body = {'host': urlsplit(base).netloc, 'key': KEY, 'keyLocation': f'{base}/{KEY}.txt', 'urlList': urls[:10000]}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post('https://api.indexnow.org/indexnow', json=body)
        logging.info('IndexNow: %s for %s address(es)', response.status_code, len(urls))
        return response.status_code
    except httpx.HTTPError:
        logging.warning('IndexNow could not be reached; search engines will find the change through the sitemap')
        return None

def page_urls(page):
    base = os.environ['SITE_URL'].rstrip('/')
    urls = [f"{base}/{page['slug']}/"]
    if page.get('title_en') and page.get('content_en'):
        urls.append(f"{base}/en/{page['slug']}/")
    return urls

async def submit_all():
    from db import db
    from seo import NOINDEX_STATIC, STATIC, indexable
    base = os.environ['SITE_URL'].rstrip('/')
    urls = [base + prefix + (f'/{slug}/' if slug else '/') for slug in STATIC if slug not in NOINDEX_STATIC for prefix in ('', '/en')]
    for page in await db.pages.find({'status': 'published'}, {'_id': 0}).to_list(5000):
        if indexable(page):
            urls += page_urls(page)
    print(f'{len(urls)} addresses, answer:', await submit(urls), '(200 or 202 means accepted)')

if __name__ == '__main__':
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    asyncio.run(submit_all())
