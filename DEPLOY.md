# Deploying glenntek.pt

The site runs on a server with nginx: nginx serves `frontend/build` and sends `/api` to the backend.
**The order matters:** the backend goes first, because the frontend build asks it for the page texts.

1. `git pull`
2. Restart the backend. On start it adds the new articles, location pages, titles and codes once. It never overwrites texts edited in the admin panel.
3. Check that `https://glenntek.pt/api/seo/paths` answers with a list of addresses.
4. In `frontend`: `yarn install`, then `yarn build` (Node 18 or newer). The last line must say
   `Prerender: 856 pages, robots.txt, llms.txt and sitemaps written.` (the number grows with new content)
   If it says `PRERENDER SKIPPED`, fix the reason it gives and run `yarn prerender`.
5. In `backend`, with the same environment as the service: `python indexnow.py`. This tells Bing about every page.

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
