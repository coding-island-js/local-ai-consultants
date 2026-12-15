# Local AI Consultants

Live site: **https://aiconsultants.withmagic.ai**

A free directory of 272 hand-checked AI consultants in 25 US cities. Built and run by [Raj Lakhani](https://ai.withmagic.ai/).

**The 2026 study:** [What AI consultants charge in 2026: 731 websites, 100 cities](https://aiconsultants.withmagic.ai/study/ai-consultant-prices-2026/). The middle paid assessment is about $1,000, the middle first project about $2,500, and only about 3 in 10 consultants post a price.

**Cities:** [Atlanta](https://aiconsultants.withmagic.ai/atlanta/) · [Austin](https://aiconsultants.withmagic.ai/austin/) · [Charleston](https://aiconsultants.withmagic.ai/charleston/) · [Charlotte](https://aiconsultants.withmagic.ai/charlotte/) · [Chicago](https://aiconsultants.withmagic.ai/chicago/) · [Dallas-Fort Worth](https://aiconsultants.withmagic.ai/dallas/) · [Denver](https://aiconsultants.withmagic.ai/denver/) · [Houston](https://aiconsultants.withmagic.ai/houston/) · [Kansas City](https://aiconsultants.withmagic.ai/kansas-city/) · [Knoxville](https://aiconsultants.withmagic.ai/knoxville/) · [Los Angeles](https://aiconsultants.withmagic.ai/los-angeles/) · [Miami](https://aiconsultants.withmagic.ai/miami/) · [Nashville](https://aiconsultants.withmagic.ai/nashville/) · [New York](https://aiconsultants.withmagic.ai/new-york/) · [Orange County](https://aiconsultants.withmagic.ai/orange-county/) · [Orlando](https://aiconsultants.withmagic.ai/orlando/) · [Philadelphia](https://aiconsultants.withmagic.ai/philadelphia/) · [Portland](https://aiconsultants.withmagic.ai/portland/) · [Raleigh](https://aiconsultants.withmagic.ai/raleigh/) · [Sacramento](https://aiconsultants.withmagic.ai/sacramento/) · [San Diego](https://aiconsultants.withmagic.ai/san-diego/) · [San Francisco Bay Area](https://aiconsultants.withmagic.ai/san-francisco/) · [Seattle](https://aiconsultants.withmagic.ai/seattle/) · [Tampa](https://aiconsultants.withmagic.ai/tampa/) · [Wichita](https://aiconsultants.withmagic.ai/wichita/)

**Guides:** [What AI consultants charge](https://aiconsultants.withmagic.ai/guides/ai-consultant-prices/) · [Questions to ask before you hire one](https://aiconsultants.withmagic.ai/guides/questions-to-ask/) · [Blog](https://aiconsultants.withmagic.ai/blog/)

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
