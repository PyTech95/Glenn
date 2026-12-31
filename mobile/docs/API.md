# The app's API

Everything the app uses lives under `/api/app/` on the website's own server (`backend/app_*.py`).
The website's existing addresses are unchanged. The fields of each request are the model classes at the top of
each `app_*.py` file; with `python dev_local.py` running in `backend/`, `http://localhost:8001/openapi.json`
lists them all in machine-readable form.

A customer signs in and receives a token; the app sends it as `Authorization: Bearer <token>`.
Errors come as `{"detail": {"code": "...", "message": "..."}}`; the app shows its own words for each code.

All addresses below start with `/api/app` unless they are written in full.

## Accounts (`app_auth.py`)

| | |
|---|---|
| `POST /auth/register`, `/auth/login`, `/auth/logout` | Create an account, sign in, sign out |
| `POST /auth/forgot`, `/auth/reset` | Six-digit code by email, valid 30 minutes; set a new password with it |
| `GET /me`, `PATCH /me` | The customer's details, language and own phone model |
| `POST /me/password` | Change the password (signs the customer's other phones out) |
| `POST /me/confirm` | Checks the account's password. The app asks it before protection is switched off on a phone, the phone is removed, or the phone is signed out |
| `POST /me/delete` | Delete the account with its devices, captures, locations and contacts. Orders and repair requests stay with the shop, without the account |
| `GET /delete-account` | A web page (not JSON) that deletes the account without the app: the address Google Play asks for. `?lang=en` for English |
| `POST /push/register`, `/push/unregister` | The phone's push address (`app_push.py`) |

## Shop (`app_shop.py`), repairs (`app_repairs.py`), shop details (`app_config.py`)

| | |
|---|---|
| `GET /config` | The shop's address and hours, whether orders are open, which services are set up |
| `GET /shop/catalog`, `/shop/products/{id}` | Categories and the products on sale; one product |
| `POST /shop/orders` | Places an order. Prices are taken from the server, never from the phone; stock is reserved |
| `GET /shop/orders`, `/shop/orders/{id}` | The customer's orders |
| `POST /shop/orders/{id}/cancel` | Possible until the shop confirms the order; the stock goes back |
| `POST /repairs`, `GET /repairs` | A repair request (it lands in the admin panel next to the website's); the customer's own requests |
| `GET /repairs/{id}` | One request with its `history`: the date of each step the shop recorded |
| `POST /repairs/claim` | Adds requests made on this phone before signing in to the account, by their ids |
| `GET /api/media/{id}` | A product photo (`app_media.py`) |

## Theft protection (`app_devices.py`)

| | |
|---|---|
| `GET /protection` | Everything the Protection screen shows: devices, contacts, the latest captures and alerts |
| `GET /devices`, `POST /devices` | The protected phones; protect this phone. The answer to `POST` carries `device_key`, once |
| `PUT /devices/{id}`, `DELETE /devices/{id}` | Change a phone's settings and "passport"; remove it with all its data |
| `POST /devices/{id}/lost`, `/recover` | Mark as lost; mark as safe |
| `POST /devices/{id}/siren`, `/lock`, `/locate` | The owner's orders: siren on or off, lock the screen (Android), report the position now |
| `GET /devices/{id}/state`, `/devices/{id}/trail` | What the phone must be doing now; where it has been (up to 30 days) |
| `POST /devices/{id}/ping`, `/intruder`, `/theft-event`, `/ack` | Reports from the phone itself: position, capture, event, "lock done". The first three answer with the `state` the phone must obey. These four and `/state` are also accepted with the header `X-Device-Key` alone |
| `GET /intruder-events`, `DELETE /intruder-events/{id}` | The captures; delete one |
| `GET /intruder-events/{id}/photo/{front or back}` | A capture's photo, for its owner only |
| `GET /theft-events` | The alerts (SIM removed, switched off, marked as lost...) |
| `GET /contacts`, `POST /contacts`, `DELETE /contacts/{id}` | Trusted contacts (up to 5) |
| `GET /alert/{token}`, `/alert/{token}/photo/{front or back}` | The page a trusted contact opens from the alert email, and its photos. Works for 30 days |

## The shop's side (`/api/admin/shop/...`, admin session)

| | |
|---|---|
| `GET`, `POST /api/admin/shop/products`; `PUT`, `DELETE .../products/{id}` | The products |
| `POST /api/admin/shop/upload` | A product photo (up to 8 MB; stored resized) |
| `POST /api/admin/shop/samples` | Adds the example products as drafts |
| `GET /api/admin/shop/orders`, `PATCH .../orders/{id}` | The orders; confirm, ready, completed, cancelled |
| `GET`, `PUT /api/admin/shop/settings` | The shop settings of the page "Loja e app" |
| `GET /api/admin/shop/stats` | A few counts for that page |

Used by the admin page "Loja e app" (`frontend/src/admin/Shop.jsx`). Nothing from theft protection is available
to the admin.

## The phone's own key

A protected phone reports by itself for months, and its owner may change the account's password in the meantime:
after a theft that is the sensible thing to do, and it signs every phone out. So that the stolen phone does not
fall silent at that very moment, each protected phone gets a key of its own when it is protected (`device_key`
in the answer to `POST /devices`; the server keeps only its hash). The phone sends it as `X-Device-Key` with its
reports. The key opens those reports and nothing else, and it ends when the device is removed from the account.
