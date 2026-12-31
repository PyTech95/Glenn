# What the mobile app added to this repository

The website keeps working exactly as before. This file lists every existing file that was touched, so the change
can be reviewed line by line, and everything that is new.

## The website and its SEO

Nothing that search engines see was changed: no page, no text, no route, no title, no sitemap or robots rule, and
nothing in `frontend/prerender.js`, `backend/seo.py` or `backend/cms.py`. The app's addresses all start with
`/api/`, which `robots.txt` already keeps out of search engines; they also answer with `X-Robots-Tag: noindex`.

This was checked three ways, comparing the code as it was before the app with the code in this repository:

1. **The built website.** Both versions were built (`yarn build`, which also writes the ready-made page for every
   address), each against its own server started on an empty test database that the site fills by itself. All 859
   HTML pages came out the same. The only differences in them: the file name of the site's main script, which
   changes with every build, and on the blog pages the moment at which each test database was filled. `robots.txt`, `llms.txt` and the five sitemaps are byte for byte the same, and so is the site's
   stylesheet. The new admin page is in the part of the code that only loads inside `/admin`.
2. **The server's answers.** 1 344 requests to the website's own addresses (the SEO data of each of the 861 page
   addresses, every page's content, the sitemap, the quote form, the admin panel's routes) were sent to both
   versions. 1 335 answers are identical. Of the other 9, eight are the intended change: a page loaded inside the
   app (`https://localhost`, `capacitor://localhost`) may now call the API, and the `Authorization` header is
   accepted; the admin panel still refuses those two origins. The ninth is a cookie's expiry time, because the two
   runs were a few seconds apart.
3. **The website's own tests** for pages, SEO and data (`tests/test_locations.py`, `tests/test_seo_and_blog.py`,
   `tests/test_origins_and_data_services.py`): 69 passed before and after. (`tests/test_glenntek_api.py` needs the
   live server and its database, so it was not run.)

## Existing files that were changed

| File | Change |
|---|---|
| `backend/server.py` | Loads the app's routers and creates the app's database indexes on start. If that part cannot load (a missing package, for example) the website starts without it and the log says so. Accepts the `Authorization` header and the app's two origins. Lets two addresses receive larger requests (a product photo from the admin, a capture from a phone); every other address keeps the 100 kB limit. Marks `/api/app/` answers as not cacheable and not indexable. The `Referrer-Policy` header is now added only when an answer does not carry its own (the page that shows captures to a trusted contact asks for a stricter one). The website's own routes are as they were. |
| `backend/origins.py` | Adds the app's origins (`https://localhost` on Android, `capacitor://localhost` on iPhone) for browser-style access. The admin panel still accepts the website's own origin only. |
| `backend/leads.py` | A few lines in `update_lead`: when the shop changes the status of a repair request that was made in the app by a signed-in customer, the date of the step is kept and that customer gets a notification. Requests from the website behave as before. |
| `backend/models.py` | One line: a request can also be "Em reparação" (`in_repair`) and "Pronto para levantar" (`ready`), so that a repair can be followed in the app while the device is at the shop. |
| `frontend/src/admin/Dashboard.jsx` | One line: the names of those two states, which the admin panel's lists and filters use. |
| `backend/requirements.txt` | Four packages added: `pillow` (photos), `google-auth` (Android push), `h2` and `cryptography` (iPhone push). |
| `frontend/src/admin/AdminApp.jsx` | One menu entry and one route: "Loja e app". |
| `DEPLOY.md` | A short section pointing here and to the app's setup guide. |

## New files

| Where | What |
|---|---|
| `backend/app_*.py` | The app's API: accounts, shop, repairs, theft protection, push, email, photos. |
| `backend/dev_local.py`, `backend/requirements-dev.txt` | Runs the whole API on your computer with a throw-away database, for working on the app. Never used on the server. |
| `backend/tests/test_app_api.py`, `test_app_failsafe.py`, `app_env.py`, `__init__.py` | 68 tests: the app's API, and that the website still starts when the app's part cannot load. |
| `frontend/src/admin/Shop.jsx`, `shop.css` | The admin page "Loja e app": orders, products, shop settings. |
| `mobile/` | The app itself. Start with `mobile/README.md`. |
| `.github/workflows/app-*.yml` | Builds the Android app, compiles the iPhone app and runs the tests at GitHub. |

## The database

**New collections:** `customers`, `app_sessions`, `push_tokens`, `products`, `orders`, `counters` (the order
number), `devices`, `device_pings`, `intruder_events`, `theft_events`, `trusted_contacts`, `media`.

**The website's own collections** are used like this, and not otherwise:

| Collection | What the app does with it |
|---|---|
| `pages`, `settings` (the `business` document) | Read only, to show the shop's address, phone and hours in the app. |
| `settings` | One new document, `shop`, holds the settings of the page "Loja e app". The `business` document is never written. |
| `leads` | A repair request made in the app is stored here like one from the website, with `context.source = "app"`, the date of each step (`status_history`) and, when the customer is signed in, their id (`customer_id`, with an index). That is why it shows up in "Pedidos de orçamento" without any change to that page. Requests from the website get none of these fields. |
| `rate_limits` | The app's sign-in and request limits are counted here, next to the website's; entries expire by themselves as before. |

## Taking it out again

Put the eight files of the first table back to their previous version (`git checkout <commit before the app> -- <file>`)
and delete the new files. The new collections can stay in the database or be dropped; the website does not read them.
