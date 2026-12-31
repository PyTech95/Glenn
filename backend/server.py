import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from db import client
from seed import seed
from auth import router as auth_router
from leads import router as leads_router
from cms import router as cms_router
from seo import router as seo_router
from origins import cors_origins
logging.basicConfig(level=logging.INFO)

# Mobile app (see app_*.py): customer accounts, shop, repair requests and theft protection.
# The website comes first: if the app's part cannot be loaded (most likely `pip install -r requirements.txt`
# was skipped after an update), the website starts as always, the app's addresses are off and the log says why.
try:
    import app_seed
    from app_auth import router as app_auth_router
    from app_config import router as app_config_router
    from app_devices import router as app_devices_router
    from app_media import router as app_media_router
    from app_push import router as app_push_router
    from app_repairs import router as app_repairs_router
    from app_shop import router as app_shop_router
    APP_ROUTERS=(app_config_router,app_auth_router,app_push_router,app_media_router,app_shop_router,app_repairs_router,app_devices_router)
except Exception:
    app_seed=None;APP_ROUTERS=()
    logging.exception('THE MOBILE APP API IS OFF. The website is not affected. Usual fix: pip install -r requirements.txt, then restart.')

@asynccontextmanager
async def lifespan(app):
    await seed()
    if app_seed:
        try:
            await app_seed.ensure()
        except Exception:
            logging.exception('Mobile app: its database indexes could not be created. The website is not affected.')
    yield
    client.close()

app=FastAPI(title='Glenntek',docs_url=None,redoc_url=None,lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=cors_origins(),allow_credentials=True,allow_methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS'],allow_headers=['Content-Type','X-CSRF-Token','Authorization'])

def body_limit(path):
    """Requests stay small, except the two that carry pictures: a product photo from the admin panel and an intruder report from a phone."""
    if path=='/api/admin/shop/upload':return 8_500_000
    if path.startswith('/api/app/devices/') and path.endswith('/intruder'):return 5_000_000
    return 100000

@app.middleware('http')
async def security_headers(request:Request,call_next):
    try:
        length=int(request.headers.get('content-length','0'))
    except ValueError:
        return JSONResponse({'detail':'Pedido inválido'},status_code=400)
    limit=body_limit(request.url.path)
    if length>limit or (request.method in {'POST','PUT','PATCH'} and len(await request.body())>limit):
        return JSONResponse({'detail':'Pedido demasiado grande'},status_code=413)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers.setdefault('Referrer-Policy','strict-origin-when-cross-origin')
    response.headers['X-Frame-Options']='DENY'
    if request.url.path.startswith(('/api/admin','/api/auth')):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Robots-Tag']='noindex, nofollow'
    elif request.url.path.startswith('/api/app'):
        # The mobile app's API: private by default; the few answers that may be kept say so themselves.
        response.headers.setdefault('Cache-Control','no-store')
        response.headers['X-Robots-Tag']='noindex, nofollow'
    return response

@app.get('/api/health')
async def health():return {'status':'ok','brand':'Glenntek'}

app.include_router(auth_router)
app.include_router(leads_router)
app.include_router(cms_router)
app.include_router(seo_router)
for app_router in APP_ROUTERS:
    app.include_router(app_router)
