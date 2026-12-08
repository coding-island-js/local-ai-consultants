# Smart search: spec (2026-10-20, approved by Raj in chat)

## Goal
A visitor describes their need in a sentence and gets the 3-5 best-matching consultants, each with a real quote
from that consultant's own site. Home page = all cities. City page = that city. Cost: $0 within free tiers.

## Where
- Home: new box at the top of the page. City pages: the existing `input.find` box is upgraded in place.
- Label above the box (visible, dark): "Describe what you need". Placeholder (gray #6B6B6B, normal weight):
  "e.g. dental office, missing calls". Button with the word "Search".
- Under the box: 3 example chips (buttons): "Plumbing, after-hours calls", "Law firm, client documents",
  "Restaurant, online orders". Click/Enter fills the box and searches.

## Behavior
- Typing still live-filters the list by keywords (existing behavior, free).
- Enter or Search button: if the query has 3+ words -> smart search (POST /api/search). Else keyword filter only.
- Results: a "Best matches for '<query>'" section ABOVE the full list: 3-5 normal cards (same markup), each with
  "Why this match: \"<quote>\" (from their site ↗)" linking to the source page. Full list stays below.
- Ranking: Confirmed first (same as the city lists), then best meaning (Raj 10/20).
- Clear button (and Escape in the box) removes the section and resets the filter.
- Query kept in the URL (?ask=) so Back restores it.

## States (every one decided)
| State | What the visitor sees |
|---|---|
| Empty | label, box, placeholder, chips |
| Loading | "Finding matches..." line (no layout jump: space reserved) |
| Results | "Best matches for '…'" + 3-5 cards + Clear; live region: "5 best matches found" |
| No strong match (top score < threshold) | "No strong match. Here's everyone in <city>, or try describing the task." |
| Limit reached / error / offline | silently falls back to keyword filter; note: "Showing keyword results." |

## Accessibility (WCAG 2.2 AA)
- `<form role="search">`, real `<label for>`; Tab order: skip link, box, button, chips, results.
- Enter submits, Escape clears, visible focus ring (2px, high contrast) on every control.
- "Skip to results" link appears after a search; results heading gets focus target (tabindex=-1).
- `aria-live="polite"` status line for counts and fallbacks. Cards remain `<details><summary>` (Enter/Space).
- Contrast >= 4.5:1 (placeholder included). Touch targets >= 44px. Input font >= 16px (no iOS zoom).
  `enterkeyhint="search"`. Highlight fade disabled under `prefers-reduced-motion`.

## Backend (Cloudflare)
- Weekly (PC, weekly_check): fetch home + up to 3 key pages (links matching services|solutions|about|pricing|
  industries) per listing; respect robots.txt; strip boilerplate; chunk ~300 words; save data/site_text.json.
- Embed chunks with Workers AI @cf/baai/bge-base-en-v1.5 (768 dims) and upsert into Vectorize index
  `aiconsultants-chunks` (metadata: slug, city, url, quote<=220 chars). Delete vectors of hidden listings.
- POST /api/search {q, city?}: validate 10-200 chars; per-IP limit 10/minute (rate-limit binding) + global 200/day (D1 counter row);
  embed q via AI binding (through AI Gateway); Vectorize topK 20 with city filter; group by listing; return top 5
  {slug, score, quote, url}. Any failure -> {fallback:true}.
- No LLM text generation. Quotes only.

## Pages
- /how-its-built/: diagram (question -> Worker -> Workers AI -> Vectorize -> results), each product's job, real
  numbers, cost guards, "Built by Raj Lakhani" + codingraj.withmagic.ai. Footer + About link to it.
- /about/: who runs it, why, how listings are picked and checked weekly, free to be listed.

## Done when
3 real test searches return sensible matches; keyboard-only run passes; axe scan 0 serious issues;
375px + 1440px screenshots look right; live bytes verified; usage shows $0.
