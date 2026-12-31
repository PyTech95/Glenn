# Deploying glenntek.pt

The site runs on a server with nginx: nginx serves `frontend/build` and sends `/api` to the backend.
**The order matters:** the backend goes first, because the frontend build asks it for the page texts.

1. `git pull`
2. Restart the backend. On start it adds the new articles, location pages, titles and codes once. It never overwrites texts edited in the admin panel.
3. Check that `https://glenntek.pt/api/seo/paths` answers with a list of addresses.
4. In `frontend`: `yarn install`, then `yarn build` (Node 18 or newer). The last line must say
   `Prerender: 856 pages, robots.txt, llms.txt and sitemaps written.` (the number grows with new content)
   If it says `PRERENDER SKIPPED`, fix the reason it gives and run `yarn prerender`. Do it straight away:
   `yarn build` empties the build folder first, so until the prerender has run the site has no robots.txt, no
   sitemaps and no page text for search engines. For `REACT_APP_BACKEND_URL is not set`:
   `REACT_APP_BACKEND_URL=https://glenntek.pt yarn prerender`
5. In `backend`, with the same environment as the service: `python indexnow.py`. This tells Bing about every page.

## The mobile app

The app for Android and iPhone (`mobile/`) uses this same backend through addresses under `/api/app/`.
Deploying the website as described above also deploys the app's server side. Two things are new:

- before restarting the backend (step 2), install the added Python packages: `pip install -r requirements.txt`.
  If this is forgotten the website still runs, but the app's addresses stay off and the backend's log says
  `THE MOBILE APP API IS OFF`;
- in the nginx `location /api` block add `client_max_body_size 10m;` (photos are larger than nginx's default limit).

What was added and what was changed in existing files: `APP-CHANGES.md`. Push messages, email and building the
apps: `mobile/docs/SETUP.md`.

## One address: send www to the plain domain

`www.glenntek.pt` and `glenntek.pt` both answer with the whole site, so Google sees two copies and may list the www one.
The page sends visitors from www to the plain domain by itself, but search engines trust a redirect made by the server.
In the nginx configuration, take `www.glenntek.pt` out of the `server_name` of the main block and add this one
(keep the two certificate lines that the main block already uses):

    server {
        listen 443 ssl;
        server_name www.glenntek.pt;
        ssl_certificate     /path/from/the/main/block/fullchain.pem;
        ssl_certificate_key /path/from/the/main/block/privkey.pem;
        return 301 https://glenntek.pt$request_uri;
    }

Then `sudo nginx -t && sudo systemctl reload nginx`. Check: `curl -I https://www.glenntek.pt/` must answer `301` with
`Location: https://glenntek.pt/`.

## Keep it fresh

Page texts, the sitemap and robots.txt are files written by `yarn prerender`. Run it after changing content in the
admin panel, or add this line to the server's crontab to do it every hour (change the path):

    15 * * * * cd /path/to/frontend && yarn -s prerender >> /tmp/prerender.log 2>&1

## Location pages

There are 382 of them: the Alverca shop, 33 municipalities, 300 towns and neighbourhoods, and 48 pages for one service in one
municipality (for example `/loures/reparacao-iphone/`). All of them are open to visitors and linked from `/localizacoes/`.
Towns up to 25 km from the shop are open to search engines; the others carry `noindex`. To open more, raise the number in
Admin > Configurações > "Páginas de localidades abertas ao Google", save, and run `yarn prerender`.

## Check after deploying

- `https://glenntek.pt/robots.txt` shows plain text with a `Sitemap:` line, not the website.
- `https://glenntek.pt/sitemap.xml` shows XML and lists `sitemap-locations.xml` and `sitemap-service-locations.xml`.
- `https://glenntek.pt/lisboa/benfica/` opens and its source has the page text.
- In "View source" of `https://glenntek.pt/blog/`, the list of articles is there and robots says `index, follow`.
- `https://glenntek.pt/googlef824a011927ad187.html` and `/BingSiteAuth.xml` open. Keep both files: they prove ownership.

## Codes

| Service | Code | Where it is used |
|---|---|---|
| Google Analytics 4 | G-MYL7TFTTDY | Loads only after the visitor accepts analytics cookies |
| Google Search Console | googlef824a011927ad187.html | `frontend/public` and a meta tag |
| Bing Webmaster Tools | BingSiteAuth.xml | `frontend/public` and a meta tag |

Change them in Admin > Configurações. These codes are public and are not passwords.
