# PRD — GlennTek

## Original problem statement
User uploaded an existing full-stack project (Glanetek-main.zip) and asked to "deploy here / build this". Goal: stand up the existing app in this environment and verify it works end-to-end. No feature/design changes requested.

## What the app is
GlennTek — a bilingual (PT default, /en English) Portuguese device-repair business website.
- Public marketing site: hero, device/repair grids, how-it-works, locations, blog, FAQ, reviews.
- Lead/quote request form (public) → stored in MongoDB.
- CMS: services, repairs, brands, districts, municipalities, blog articles, campaigns, FAQs, reviews.
- SEO: sitemap.xml, robots.txt, per-page meta.
- Protected admin panel at /admin: dashboard, leads management, content manager/page editor, SEO & settings.

## Architecture
- Frontend: React 19 (CRA + CRACO), react-router v7, Tailwind, shadcn/ui. Served on :3000. API via `${REACT_APP_BACKEND_URL}/api`, axios withCredentials + X-CSRF-Token.
- Backend: FastAPI on :8001, routers auth/leads/cms/seo, security-headers middleware, CORS locked to FRONTEND_ORIGIN. Managed by supervisor.
- DB: MongoDB (DB_NAME=glanetek_database). Seed runs on startup (devices, repairs, districts, cities, brands, blog, campaigns, settings).
- Auth: HttpOnly cookie session (`gt_session`) + CSRF token header + Origin check + rate limiting. First-time setup gated by ADMIN_SETUP_TOKEN.

## Environment notes (IMPORTANT)
- The ingress proxy REWRITES the incoming `Origin` header to the internal cluster host `…cluster-5.preview.emergentcf.cloud`. Therefore backend/.env `FRONTEND_ORIGIN` is set to that cluster origin so CORS + auth Origin checks pass. Do NOT change it to the public preview URL or auth/CORS will break.
- `SITE_URL` = public preview URL (used for sitemap/canonical).
- Email notifications intentionally DISABLED (settings.email_notifications=false); EMERGENT_EMAIL_KEY configured for later enablement.
- requirements.txt was replaced with the minimal real dependency set (original was a bloated freeze with a litellm/emergentintegrations conflict; backend doesn't use those).

## Implemented / verified (2026-06)
- Full project copied into /app, env configured, deps installed, services running.
- Admin account created: admin@glenntek.com (see /app/memory/test_credentials.md).
- Testing agent: backend 100% (12/12 pytest), frontend 100% — homepage renders (PT + /en), all key pages 200, lead submission → 201 with confirmation, admin login + dashboard + leads list, SEO endpoints, health.
- Fixed: Footer missing React `key` warning; invalid HTML5 phone `pattern` regex in QuoteForm.
- (2026-06 follow-up) Re-verified with independent Playwright (real Chromium): PT homepage, EN homepage (/en), language toggle and mobile (390px) all render correctly. Earlier "stuck spinner" was a screenshot-tool artifact during service restarts/recompiles.

## Backlog (not requested; optional)
- P2: Configure real business settings (phone/WhatsApp, address, analytics IDs) via admin Settings.

## Brand update (2026-06)
- Logo (client file of 18 Dec 2026), redrawn as vector: `public/images/logo-glenntek.svg` is the master. Header and admin use `logo-line.webp` (mark beside the word), the footer uses `logo-stacked-light.webp` (white, as the footer is dark), search engines get `logo-glenntek.png`, the tab icon is `favicon.png`. The word is Montserrat Bold drawn as shapes, so no extra font loads.
- Theme re-paletted to the logo: primary deep teal `#0e5b52` (buttons, links, accents), dark teal `#093f39`, blue `#1e5a96` (wordmark), leaf green `#5e9c50`; footer/utility bar now deep teal (`#0f3a33`/`#103b35`); Tailwind `--primary`/`--ring` updated.
- Brand renamed GlennTek → Glenntek across frontend, backend (health/emails/SEO/settings default) and DB `settings.business_name`. NOTE: admin password intentionally remains `GlennTek@2026!` (unchanged).
- Verified: PT/EN/mobile screenshots, 12/12 backend tests pass.
- P2: Enable lead email notifications (set admin_email + toggle) if desired.
- P2: Populate real reviews and blog content via CMS.

## Next tasks
- None outstanding. App is deployed and functional.

## Update (2026-12)
- API now accepts the site address with and without `www.` (`backend/origins.py`). `FRONTEND_ORIGIN` may also list several addresses separated by commas. Before this, only one exact address could load the site.
- `frontend/server.js` opens the app when the backend is slow or restarting, instead of answering "Not found". The site also retries loading its data before showing the error page.
- Tablets (768-1000px) use the menu button; the full menu overlapped the logo.
- New services: data transfer, virus removal, data recovery. Section on the home page and on /reparacoes, one page each in PT and EN, footer links, new options in the quote form. Starting text is in `backend/data_services.py`, added once at startup (marker `data-services-v1`), also on existing databases. Edit the live text in the admin panel.

## Update (2026-12-17): SEO, blog and analytics
- Live site is https://glenntek.pt (nginx serves `frontend/build`). See DEPLOY.md for the order of steps.
- `frontend/prerender.js` runs after `yarn build` and writes real HTML for each public page, plus robots.txt, llms.txt and sitemaps. Before this, crawlers without JavaScript saw an empty page and robots.txt/sitemap.xml returned the website.
- Pages are indexable by their own `noindex` setting. Brand, model and place pages still need "verified". `verified_business` now only adds the street address to the search data.
- One-time updates at backend start: `blog-2026-12` (15 articles, PT and EN, `backend/blog_articles_*.py`) and `seo-v1` (titles, descriptions and own texts for service pages, `backend/service_seo.py`).
- Page text format: `## ` headings, `- ` lists, `**bold**`, `[text](/page/)` links.
- IndexNow tells Bing when a page is published or changed. GA4, Search Console and Bing codes are in `backend/site_ids.py`.

## Update (2026-12-18): new home page and location pages
- Home page rebuilt around an animated repair bench (`frontend/src/components/home`, `frontend/src/home.css`). Each device is a set of layers in `public/images/devices`, rendered with one fixed camera, so moving the layers looks like opening the device. `RepairStage` runs the broken > open > new part > closed > working loop, has a pause button and stays still for visitors who ask for reduced motion. `PageVisual` shows the same scene on service and location pages.
- Service-area map: `frontend/src/lib/map.json`, from the official municipality outlines.
- Location pages: `backend/locations.json` (distances, directions, postcodes, neighbours), `location_texts.py`, `local_service_texts.py` and `location_pages.py`. Written to the database once (marker `locations-v1`); after that the texts are edited in the admin panel.
- Shop address, phone and hours come from the Google listing "Glenntek Alverca" and are on the page `/vila-franca-de-xira/alverca-do-ribatejo/`. The call buttons use that phone until a main number is set in Configurações.
- `/api/site` leaves out the places that are reached through their municipality, to keep every visit light.
- `/loja-digi-alverca/` (20 Dec 2026): page for the DIGI services sold in the shop, text in `backend/shop_offers.py`, added once by the seed (`shop-offers-v1`). It is a `campaign` page without a device, drawn by `OfferPage.jsx`: shop address and phone, no repair quote form. The Google Ads campaign `Pesquisa - DIGI Alverca` points here.
