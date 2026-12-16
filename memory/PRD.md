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
- User provided the real logo (teal/blue/green tablet+leaf mark, wordmark "Glenntek"). Replaced the CSS-drawn logo with the real mark: `public/images/logo-mark.png` (header, transparent bg), `public/images/logo-mark-light.png` (white/mint for dark footer), `public/favicon.png`.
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
