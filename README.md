# Local AI Consultants

Live site: **https://aiconsultants.withmagic.ai**

A free directory of AI consultants in Los Angeles, Orange County, San Diego, San Francisco, New York,
Chicago, Dallas, Austin, Miami and Philadelphia. Built and run by [Raj Lakhani](https://github.com/coding-island-js).

**How listings are checked:** every consultant's own website is visited by hand before it's added, and
checked again automatically every week (`weekly_check.py`) — if a site goes down or stops mentioning AI
for two weeks running, the listing is hidden until it's working again.

**Nobody pays to be listed.** There's no sponsored placement and no paid tier; a listing is either a real,
working AI consultant in that city or it isn't on the page.

This repository is the public, read-only mirror of the site's code and data — the static pages (`public/`),
the Cloudflare Worker (`src/`), the build scripts, and the listings data itself (`data/listings.json`). It's
synced automatically from the private build repo after every deploy (see `sync_public.py` in that repo), so
what you see here is always what's actually live. Research notes, contact lists and screenshots used to put
the directory together stay in the private repo and are never copied here.

---

## How it's built (ops notes)

Cloudflare Worker (static assets + `/api/submit`, `/api/event`) + D1 `la-ai-consultants`. New submissions ping Telegram.
Running this yourself needs your own Cloudflare account and IDs — copy `wrangler.example.toml` to `wrangler.toml`
and fill in your own `database_id` / `namespace_id` (the real ones aren't in this repo).

- Deploy: `npx wrangler deploy`, then `python sync_public.py` (private repo only) mirrors the allowlisted files here.
- Read submissions: `npx wrangler d1 execute la-ai-consultants --remote --command "SELECT * FROM submissions ORDER BY id DESC"`
- Funnel: `... --command "SELECT name,kind,count(*) FROM events GROUP BY 1,2"`
- Adding a listing: edit `public/index.html` (card in its area, "Checked <date>"), bump "Updated" date + sitemap lastmod + JSON-LD dateModified.
- Re-check every listing every 90 days; remove what can't be checked.
- After adding a city: `python make_og.py` (link-preview image per city + guides), then build + deploy.
