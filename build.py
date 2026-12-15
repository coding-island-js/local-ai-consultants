"""Builds the static site from data/listings.json.

python build.py  ->  public/index.html (city list) + public/<city>/index.html + sitemap.xml
"""
import json, html, datetime, pathlib, csv, re as _re
BOUNCED = {"support@aiconsulting.nyc", "hello@byteflows.com", "james@san-diego-ai.com"}
EMAILS = {r["business"]: r["email"].strip() for r in csv.DictReader(open(pathlib.Path(__file__).parent / "research" / "contacts_2026-10-16.csv", encoding="utf-8"))
          if r.get("email", "").strip() and r["email"].strip().lower() not in BOUNCED}
from urllib.parse import urlsplit, urlunsplit

ROOT = pathlib.Path(__file__).parent
PUB = ROOT / "public"
SITE = "https://aiconsultants.withmagic.ai"
ORDER = [("los-angeles", "Los Angeles"), ("orange-county", "Orange County"), ("san-diego", "San Diego"), ("san-francisco", "San Francisco"),
         ("new-york", "New York"), ("chicago", "Chicago"), ("dallas", "Dallas"), ("austin", "Austin"), ("miami", "Miami"), ("philadelphia", "Philadelphia")]
MIN_LISTINGS = 5  # Raj 12/15 plan: publish a city page at 5+ hand-checked local consultants
data = json.loads((ROOT / "data/listings.json").read_text(encoding="utf-8"))
for _c in data["cities"]:
    _c["listings"] = [l for l in _c["listings"] if not l.get("hidden")]  # weekly_check.py hides dead sites
e = html.escape
TASKS = [("calls", "Answer my calls"), ("leads", "Follow up with leads"), ("chatbots", "Website chatbot"), ("docs", "Paperwork and data entry"),
         ("training", "Train my team"), ("strategy", "AI plan for my business"), ("custom", "Build something custom")]
TASK_LABEL = dict(TASKS)


def short_price(p):
    """Tag next to the name: '$1,000+', '$297/mo', '$50/hr'. Full wording stays in the opened row."""
    import re as _r
    nums = _r.findall(r"\$[\d,]+", p)
    if not nums: return p
    if "setup" in p and "month" in p: return nums[0] + " + " + nums[-1] + "/mo"
    if "month" in p: return nums[0] + "/mo"
    if "hour" in p: return nums[0] + "/hr"
    if (" to " in p and len(nums) > 1) or _r.search(r"from|starts|\+", p, _r.I): return "from " + nums[0]
    return nums[0]


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def utm(url, slug):
    s = urlsplit(url)
    q = (s.query + "&" if s.query else "") + f"utm_source=aiconsultants.withmagic.ai&utm_medium=directory&utm_campaign={slug}"
    return urlunsplit((s.scheme, s.netloc, s.path or "/", q, ""))


def head(title, desc, path, ld, og="/og.png"):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#FFFFFF">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/fraunces-latin-900-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">{json.dumps(ld)}</script>
</head>
<body>
<main class="w">
"""


FOOT = """<p class="guide-link"><a href="/guides/ai-consultant-prices/">What do AI consultants charge? See real prices &#8594;</a></p>
<p class="guide-link"><a href="/guides/questions-to-ask/">Questions to ask before you hire one &#8594;</a></p>
<footer>
<p><b>Is this you? Or do you want to be on the list?</b> Email me at <a href="mailto:raj@withmagic.ai?subject=AI%20consultants%20list">raj@withmagic.ai</a>. Listing is free.</p>
<p>I'm Raj, and I live in LA. I put this list together, and I also do <a href="https://ai.withmagic.ai/?utm_source=aiconsultants.withmagic.ai&amp;utm_medium=footer" target="_blank" rel="noopener">AI work for local businesses&nbsp;&#8599;</a>. Nobody pays to be on it. I check every listing against the person's own website.</p>
<p><a href="/about/">About</a> · <a href="/how-its-built/">How this is built</a> · <a href="/changes/">Changes to the list</a> · <a href="/privacy.html">Privacy</a></p>
</footer>
</main>
<script src="/app.js" defer></script>
</body>
</html>
"""


EXAMPLES = ["Plumber, missed calls", "Law firm, documents", "Restaurant, online orders"]


def _free_first():
    """Domains whose own site offers a free first step (db400 research, verbatim-quote checked). Positive label only."""
    out = set()
    for f in (ROOT / "db400" / "records").glob("*.json"):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("is_ai_consultant") and r.get("free_first_step"):
            out.add(f.stem)
    return out


FREE_FIRST = _free_first()
STUDY = json.loads((ROOT / "db400" / "study_numbers.json").read_text(encoding="utf-8"))


def dom(url):
    return urlsplit(url).netloc.lower().removeprefix("www.")


def lid(slug, business):
    return slug + "/" + _re.sub(r"[^a-z0-9]+", "-", business.lower()).strip("-")


def ask_box(city_slug="", city_name=""):
    where = f"in {e(city_name)}" if city_name else "in any city"
    egs = "".join(f'<button type="button" class="eg">{e(x)}</button>' for x in EXAMPLES)
    return ('\n<form class="ask-form" role="search" data-city="' + e(city_slug) + '" novalidate>'
            '<label for="ask-q" class="ask-label">Describe what you need</label>'
            '<div class="ask-row"><input id="ask-q" class="find" type="search" name="ask" autocomplete="off" enterkeyhint="search" '
            'placeholder="e.g. dentist, missed calls" aria-describedby="ask-hint">'
            '<button type="submit" class="ask-btn">Search</button></div>'
            '<p id="ask-hint" class="ask-hint">Describe the task in a sentence and we&#8217;ll find the best matches ' + where + '.</p>'
            '<div class="ask-eg" role="group" aria-label="Example searches"><span class="eg-l">Try:</span>' + egs + '</div></form>'
            '\n<a class="skip" href="#ask-results" hidden>Skip to results</a>'
            '<p id="ask-status" class="ask-status" role="status" aria-live="polite"></p>'
            '\n<section id="ask-results" class="ask-results" tabindex="-1" aria-labelledby="ask-h" hidden>'
            '<div class="ask-top"><h2 id="ask-h" class="sec">Best matches</h2><button type="button" class="ask-clear">Clear</button></div>'
            '<ul class="list ask-list"></ul></section>')


def city_page(c):
    slug, name = c["slug"], c["name"]
    ls = c["listings"]
    n = len(ls)
    any_verified = any(x["verified"] for x in ls)
    counts = {}
    for x in ls:
        for s in x["serves"]:
            counts[s] = counts.get(s, 0) + 1
    chips = sorted([s for s, k in counts.items() if k >= 2], key=lambda s: (-counts[s], s))
    tcount = {}
    for x in ls:
        for t in x.get("tasks", []):
            tcount[t] = tcount.get(t, 0) + 1
    task_chips = [(k, lab) for k, lab in TASKS if tcount.get(k, 0) >= 2]
    order_line = ("✓ Confirmed means they approved their own details."
                  if any_verified else "Listed A to Z.")
    key_html = ""
    updated = max([c["checked"]] + [x.get("verified_on", "") for x in ls])
    items, rows, pos = [], "", 0
    for area in c["areas"]:
        group = sorted([x for x in ls if x["area"] == area], key=lambda x: (not x["verified"], x["business"].lower()))
        if not group:
            continue
        rows += (f'\n<h2 class="sec">{e(area)}</h2>' if len(c["areas"]) > 1 else '') + '\n<ul class="list">'
        for x in group:
            pos += 1
            items.append({"@type": "ListItem", "position": pos, "item": {"@type": "ProfessionalService", "name": x["business"],
                          "url": x["url"], "description": x["what"], "areaServed": x["city"]}})
            check = ""
            tags = "|".join(x["serves"] + [TASK_LABEL[t] for t in x.get("tasks", []) if t in TASK_LABEL])
            logo = (f'<img class="lg" src="/logos/{e(x["logo"])}" alt="" width="40" height="40" loading="lazy">' if x.get("logo")
                    else f'<span class="lg lg-t" aria-hidden="true">{e(x["business"][0])}</span>')
            town = f'{e(x["city"])} · ' if x.get("city") else ""
            pills = "".join(['<span class="pill pill-ok">&#10003; Confirmed</span>' if x["verified"] else "",
                             f'<span class="pill pill-price">{e(short_price(x["price"]))}</span>' if x.get("price") else "",
                             '<span class="pill pill-free">Free first call</span>' if dom(x["url"]) in FREE_FIRST else "",
                             '<span class="pill pill-p">Case study</span>' if x.get("proof") else ""])
            pricetag = ""
            more = "".join([
                f'<p class="vfnote">&#10003; {e(x["person"].split(" and ")[0] if x["person"] else x["business"])} confirmed this listing on {nice_date(x.get("verified_on") or c["checked"])}.</p>' if x["verified"] else "",
                f'<p><b>Who:</b> {e(x["person"])}</p>' if x["person"] else "",
                (f'<p><b>Proof:</b> {e(x["proof"][0])}'
                 + '</p>'
                 + (f'<a class="src" href="{e(x["proof_src"])}" target="_blank" rel="noopener" data-cs="{e(x["business"])}">Read the case study &#8599;</a>' if x.get("proof_src") else "")) if x.get("proof") else "",
                f'<p><b>Serves:</b> {e(", ".join(s.lower() for s in x["serves"]))}</p>' if x["serves"] else "",
                f'<p><b>Price:</b> {e(x["price"])}</p>' if x.get("price") else "",
                f'<div class="acts"><a class="visit" href="{e(utm(x["url"], slug))}" target="_blank" rel="noopener" data-name="{e(x["business"])}">Visit website &#8599;</a>'
                + (f'<a class="visit mail" href="mailto:{e(EMAILS[x["business"]])}" data-name="{e(x["business"])}">Email</a>' if x["business"] in EMAILS else "") + '</div>',
                f'<p class="chk">Checked {nice_date(x["last_ok"])}: their website is working and describes AI work for businesses.</p>' if x.get("last_ok") else ""])
            vf = ' class="vf"' if x["verified"] else ""
            find = " ".join([x["business"], x["what"], x.get("city", ""), x["person"] or "", tags.replace("|", " ")]).lower()
            rows += (f'\n<li data-lid="{e(lid(slug, x.get("lid_name", x["business"])))}" data-v="{1 if x["verified"] else 0}" data-serves="{e(tags)}" data-find="{e(find)}"><details{vf}><summary class="row">{logo}<span class="mid">'
                     f'<span class="nl"><span class="b">{e(x["business"])}{check}</span>{pricetag}</span><span class="d">{town}{e(x["what"])}</span>'
                     f'{"<span class=pills>" + pills + "</span>" if pills else ""}</span></summary>'
                     f'<div class="more">{more}</div></details></li>')
        rows += "\n</ul>"
    chip_html = ask_box(slug, name)
    if chips or task_chips:
        opts = [lab for _, lab in task_chips] + chips
        first, rest = opts[:2], opts[2:]
        btn = lambda v, cls="": f'<button type="button" class="chip{cls}" data-serves="{e(v)}">{e(v)}</button>'
        chip_html += ('\n<p class="ask">What do you need?</p><div class="chips" role="group" aria-label="Filter the list">'
                     + btn("", " on").replace(">"+"</button>", ">All</button>") + "".join(btn(v) for v in first)
                     + "".join(btn(v, " extra") for v in rest)
                     + (f'<button type="button" class="chip more" aria-expanded="false">More</button>' if rest else "") + "</div>")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": f"{name} AI Consultants", "url": f"{SITE}/{slug}/", "dateModified": updated},
        {"@type": "ItemList", "name": f"AI consultants in {name}", "numberOfItems": n, "itemListElement": items}]}
    faq = [
        ("Why hire an AI consultant?",
         "About 3 in 4 small business owners already use AI tools or are trying them out. The most common thing holding them back is not knowing enough about how to use them (Bluevine, 2026). An AI consultant sets the tools up for the work you already do, like answering calls, following up with leads or entering invoices, and shows your team how to use them."),
        (f"How do I pick an AI consultant in {name}?",
         "Ask to see something they built for a business like yours. Ask who keeps it running after setup. Then start with one small task and see how it goes before you sign up for more."),
        ("How was this list made?",
         f"Every person here is based in the {name} area, and their own website says they set up AI for businesses. Each listing was checked by hand on {nice_date(c['checked'])}. Nobody paid to be listed."),
    ]
    faq_html = '\n<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h" class="sec">Questions</h2>' + "".join(
        f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>"
    ld["@graph"].append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    out = head(f"{name} AI Consultants: {n} checked by hand",
               f"{n} local AI consultants in {name}, each checked against their own website. Tap a name to visit. Updated {nice_date(updated)}.",
               f"/{slug}/", ld, og=f"/og/{slug}.png")
    out += f"""<header>
<p class="crumb"><a href="/">All cities</a></p>
<h1>{e(name)} AI Consultants</h1>
<p class="meta">{n} listed · Updated <time datetime="{updated}">{nice_date(updated)}</time></p>
<p class="hook">Need help setting up AI for your business? Here are {n} people in {e(name)} who do it, checked by hand. <span>{order_line}</span></p>
</header>{chip_html}{key_html}{rows}{faq_html}
"""
    return out + FOOT


def home(cities):
    rank = {slug: i for i, (slug, _) in enumerate(ORDER)}
    live = sorted([c for c in cities if len(c["listings"]) >= MIN_LISTINGS], key=lambda c: rank.get(c["slug"], 99))
    total = sum(len(c["listings"]) for c in live)
    latest = max(c["checked"] for c in live)
    rows = "".join(f'\n<li><a class="row" href="/{c["slug"]}/"><span><span class="b">{e(c["name"])}</span>'
                   f'<span class="d">{len(c["listings"])} consultants</span></span><span class="c arrow" aria-hidden="true">&#8250;</span></a></li>' for c in live)
    nxt = [n for slug, n in ORDER if slug not in {c["slug"] for c in live}]
    nxt_names = " and ".join(nxt) if len(nxt) < 3 else ", ".join(nxt[:-1]) + " and " + nxt[-1]
    nxt_html = f'\n<p class="next">{nxt_names} {"is" if len(nxt) == 1 else "are"} coming next.</p>' if nxt else ""
    allx = [{"lid": lid(c["slug"], x.get("lid_name", x["business"])), "b": x["business"], "cs": c["slug"], "cn": c["name"], "t": x.get("area", ""),
             "w": x["what"], "v": 1 if x["verified"] else 0, "u": utm(x["url"], c["slug"])} for c in live for x in c["listings"]]
    all_json = ('\n<script type="application/json" id="all-listings">'
                + json.dumps(allx, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "Local AI Consultants", "url": f"{SITE}/", "dateModified": latest}
    out = head("Local AI Consultants, city by city",
               f"{total} local AI consultants across {len(live)} {'city' if len(live) == 1 else 'cities'}, each checked against their own website.",
               "/", ld)
    out += f"""<header>
<p class="kicker">Free &middot; independent &middot; checked by hand</p>
<h1>Find a local AI consultant, checked by hand.</h1>
<p class="meta">{total} listed in {len(live)} cities · Updated <time datetime="{latest}">{nice_date(latest)}</time></p>
<p class="hook">Real AI consultants, checked against their own websites, in {len(live)} cities. Nobody pays to be listed.</p>
</header>{ask_box()}{all_json}
<div class="kpi"><div><b>{STUDY["consultants"]}</b><span>studied for our price study</span></div><div><b>100</b><span>US cities</span></div><div><b>${STUDY["assessment_price"]["median"]:,.0f}</b><span>typical paid assessment</span></div></div>
<a class="studylink" href="/study/ai-consultant-prices-2026/">What do AI consultants charge? <span>See the 2026 study &#8594;</span></a>
<h2 class="sec">Pick your city</h2>
<ul class="list cities">{rows}
</ul>{nxt_html}
"""
    return out + FOOT, live


page, live = home(data["cities"])
(PUB / "index.html").write_text(page, encoding="utf-8", newline="\n")
urls = [("/", max(c["checked"] for c in live))]
for c in live:
    d = PUB / c["slug"]
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(city_page(c), encoding="utf-8", newline="\n")
    urls.append((f"/{c['slug']}/", c["checked"]))
(PUB / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                 + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls) + "</urlset>\n",
                                 encoding="utf-8", newline="\n")
print("built:", ", ".join(f"{c['name']} ({len(c['listings'])})" for c in live))

# llms.txt: plain summary for AI answer engines
lines = ["# Local AI Consultants", "",
         "> A free list of local AI consultants, city by city. Every listing is checked against the consultant's own website. "
         "Nobody pays to be listed. Run by Raj Lakhani (raj@withmagic.ai).", ""]
for c in live:
    lines.append(f"## {c['name']} ({len(c['listings'])} consultants, updated {c['checked']})")
    lines.append(f"Page: {SITE}/{c['slug']}/")
    for x in sorted(c["listings"], key=lambda x: x["business"].lower()):
        who = f" ({x['person']})" if x["person"] else ""
        serves = f" Serves: {', '.join(s.lower() for s in x['serves'])}." if x["serves"] else ""
        lines.append(f"- {x['business']}{who}, {x['city']}: {x['what']}.{serves} {x['url']}")
    lines.append("")
(PUB / "llms.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")

# Guide: what AI consultants charge, built from the published prices in data/listings.json
import re as _re, statistics as _st
def _num(s):
    m = _re.search(r"\$([\d,]+)", s); return int(m.group(1).replace(",", "")) if m else None
SKIP = ("website",)  # not an AI service price. "Plans from $49 a month" counts: a real AI chatbot plan (checked 12/8)
rows_m, rows_s, rows_b, rows_h = [], [], [], []
city_of = {}
for c in live:
    for x in c["listings"]:
        pr = x.get("price", ""); n = _num(pr)
        if not pr or n is None or any(k in pr.lower() for k in SKIP) or (n < 200 and "hour" not in pr and "month" not in pr): continue
        r = (x["business"], c["name"], c["slug"], pr, x["what"], n)
        if "setup" in pr and "month" in pr:
            mm = _re.search(r"\$([\d,]+) a month", pr); r = r[:5] + (int(mm.group(1).replace(",", "")),); rows_m.append(r)
        elif "month" in pr: rows_m.append(r)
        elif "hour" in pr: rows_h.append(r)
        elif n >= 3000: rows_b.append(r)
        else: rows_s.append(r)
allp = rows_m + rows_s + rows_b + rows_h
latest = max(c["checked"] for c in live)
total = sum(len(c["listings"]) for c in live)
def med(rs): return int(_st.median([r[5] for r in rs])) if rs else 0
def lo_hi(rs): ns = sorted(r[5] for r in rs); return (ns[0], ns[-1]) if ns else (0, 0)
def table(rs):
    return '<table class="pt"><tr><th>Consultant</th><th>Price</th></tr>' + "".join(
        f'<tr><td><a href="/{s}/">{e(b)}</a><span>{e(city)} · {e(w)}</span></td><td>{e(p)}</td></tr>' for b, city, s, p, w, _ in sorted(rs, key=lambda r: r[5])) + "</table>"
s_lo, s_hi = lo_hi(rows_s); m_lo, m_hi = lo_hi(rows_m)
ans = (f"Among the {len(allp)} consultants on this list who publish a price, a first project usually costs ${s_lo:,} to ${s_hi:,}, "
       f"and the middle price is about ${med(rows_s):,}. Ongoing AI help, like a phone line that answers your calls, runs ${m_lo:,} to ${m_hi:,} a month. "
       f"Bigger custom builds start at about ${lo_hi(rows_b)[0]:,}.")
faq = [("How much does an AI consultant cost?", ans),
       ("Why don't most AI consultants publish a price?", f"Most price each job after a first call. On this list, {total - len(allp)} of {total} do not show a price on their website."),
       ("What should I ask before I pay?", "Ask what is included, who keeps it running after setup, and whether there is a monthly fee on top of the first project.")]
ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "Article", "headline": "What AI consultants charge", "datePublished": latest, "dateModified": latest,
     "author": {"@type": "Person", "name": "Raj Lakhani"}, "mainEntityOfPage": f"{SITE}/guides/ai-consultant-prices/"},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
g = head(f"What AI consultants charge: real prices from {len(live)} cities",
         f"Real published prices from {len(allp)} local AI consultants. First projects, monthly plans and bigger builds, with names and cities.",
         "/guides/ai-consultant-prices/", ld, og="/og/guide-prices.png")
g += f"""<header>
<p class="crumb"><a href="/">All cities</a></p>
<h1>What AI consultants charge</h1>
<p class="meta">Real prices from {len(allp)} consultants · Updated <time datetime="{latest}">{nice_date(latest)}</time></p>
</header>
<article class="guide">
<p class="answer">{e(ans)}</p>
<p>These numbers come from the consultants' own websites. I checked each one by hand for this list. Tap a name to see everyone in that city.</p>
<h2>First projects</h2>
<p>This is usually an audit, a workshop or one setup, like an AI that answers your calls. Most land between ${s_lo:,} and ${s_hi:,}.</p>
{table(rows_s)}
<h2>Monthly plans</h2>
<p>A monthly price usually means they run the AI for you and keep it working.</p>
{table(rows_m)}
<h2>Bigger builds</h2>
<p>Custom software and full plans for a whole business start higher.</p>
{table(rows_b)}
{"<h2>By the hour</h2>" + table(rows_h) if rows_h else ""}
<h2>Before you pay</h2>
<p>Ask what is included, who keeps it running after setup, and whether there is a monthly fee on top of the first project. Then start with one small job.</p>
<p>Most consultants price each job after a first call. On this list, {total - len(allp)} of {total} do not show a price on their website. That doesn't make them better or worse. It just means you ask.</p>
</article>
"""
g += FOOT.split("</p>\n", 1)[1]
(PUB / "guides" / "ai-consultant-prices").mkdir(parents=True, exist_ok=True)
(PUB / "guides" / "ai-consultant-prices" / "index.html").write_text(g, encoding="utf-8", newline="\n")
sm = (PUB / "sitemap.xml").read_text(encoding="utf-8").replace("</urlset>", f"<url><loc>{SITE}/guides/ai-consultant-prices/</loc><lastmod>{latest}</lastmod></url></urlset>")
(PUB / "sitemap.xml").write_text(sm, encoding="utf-8", newline="\n")
print("guide:", len(allp), "prices |", ans)

# Guide: questions to ask before you hire one
QA = [
    ("What have you built for a business like mine?",
     "Ask to see it working, not a slide deck. A short video or a live demo is enough. If they have nothing for a business like yours, that isn't a deal breaker, but you'll be their first."),
    ("What does it cost after setup?",
     f"Many consultants charge a monthly fee to run what they build. Among the consultants on this list who publish a price, monthly plans run ${m_lo:,} to ${m_hi:,}. Ask what the monthly fee covers and how you cancel."),
    ("What happens when the AI gets something wrong?",
     "It will, sometimes. A good answer is that a person on your team checks its work before anything reaches a customer, at least at the start."),
    ("Where does my data go?",
     "Ask which AI company processes your files and customer messages, and whether that company can use them to train its models. If you handle health or financial records, ask for that answer in writing."),
    ("Who keeps it running, and who owns it?",
     "Ask who fixes it when it breaks, and whether the accounts are in your name. Ask whether you can still use what they built after you stop working together."),
    ("Can we start with one small task?",
     f"Starting small is normal. On this list, a first project usually costs ${s_lo:,} to ${s_hi:,}. Pick the task that eats the most hours each week and start there."),
    ("How will we know it worked?",
     "Agree on one number before you start, like hours saved each week or calls answered after closing time. Check that number after a month."),
]
qa_ans = "Ask what they built for a business like yours, what it costs after setup, and what happens when the AI gets something wrong. Those three answers tell you most of what you need to know."
ldq = {"@context": "https://schema.org", "@graph": [
    {"@type": "Article", "headline": "Questions to ask before you hire an AI consultant", "datePublished": latest, "dateModified": latest,
     "author": {"@type": "Person", "name": "Raj Lakhani"}, "mainEntityOfPage": f"{SITE}/guides/questions-to-ask/"},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in QA]}]}
g2 = head("Questions to ask before you hire an AI consultant",
          "Seven plain questions to ask an AI consultant before you pay, with what a good answer sounds like.",
          "/guides/questions-to-ask/", ldq, og="/og/guide-questions.png")
city_links = " · ".join(f'<a href="/{c["slug"]}/">{e(c["name"])}</a>' for c in live)
g2 += f"""<header>
<p class="crumb"><a href="/">All cities</a></p>
<h1>Questions to ask before you hire an AI consultant</h1>
<p class="meta">7 questions · Updated <time datetime="{latest}">{nice_date(latest)}</time></p>
</header>
<article class="guide">
<p class="answer">{e(qa_ans)}</p>
""" + "".join(f"<h2>{i}. {e(q)}</h2><p>{e(a)}</p>" for i, (q, a) in enumerate(QA, 1)) + f"""
<h2>Find someone near you</h2>
<p>{city_links}</p>
</article>
"""
g2 += FOOT.replace('<p class="guide-link"><a href="/guides/questions-to-ask/">Questions to ask before you hire one &#8594;</a></p>\n', "")
(PUB / "guides" / "questions-to-ask").mkdir(parents=True, exist_ok=True)
(PUB / "guides" / "questions-to-ask" / "index.html").write_text(g2, encoding="utf-8", newline="\n")
sm = (PUB / "sitemap.xml").read_text(encoding="utf-8").replace("</urlset>", f"<url><loc>{SITE}/guides/questions-to-ask/</loc><lastmod>{latest}</lastmod></url></urlset>")
(PUB / "sitemap.xml").write_text(sm, encoding="utf-8", newline="\n")


# Changes log: data/changes.json is written by weekly_check.py (and by hand for launches)
chg_path = ROOT / "data/changes.json"
chg = json.loads(chg_path.read_text(encoding="utf-8")) if chg_path.exists() else []
items_c = "".join(f'<li><time datetime="{e(x["date"])}">{nice_date(x["date"])}</time><span>{e(x["text"])}</span></li>' for x in sorted(chg, key=lambda x: x["date"], reverse=True))
g3 = head("Changes to the list", "Every listing added, removed or changed on Local AI Consultants, with the date and the reason.", "/changes/",
          {"@context": "https://schema.org", "@type": "WebPage", "name": "Changes to the list", "url": f"{SITE}/changes/", "dateModified": latest})
g3 += f"""<header>
<p class="crumb"><a href="/">All cities</a></p>
<h1>Changes to the list</h1>
<p class="lede">Every listing added, removed or changed, with the date and the reason. A computer checks every consultant's website each Monday. If a site is down or no longer describes AI work two weeks in a row, the listing comes off and shows up here.</p>
</header>
<ul class="log">{items_c}</ul>
"""
g3 += FOOT
(PUB / "changes").mkdir(exist_ok=True)
(PUB / "changes" / "index.html").write_text(g3, encoding="utf-8", newline="\n")
sm = (PUB / "sitemap.xml").read_text(encoding="utf-8").replace("</urlset>", f"<url><loc>{SITE}/changes/</loc><lastmod>{latest}</lastmod></url></urlset>")
(PUB / "sitemap.xml").write_text(sm, encoding="utf-8", newline="\n")


# ---- About + How it's built (10/20) ----
n_listings = sum(len(c["listings"]) for c in live)
n_chunks = len(json.loads((ROOT / "data" / "vector_ids.json").read_text())) if (ROOT / "data" / "vector_ids.json").exists() else 0
n_ok = sum(1 for c in live for x in c["listings"] if x["verified"])


def simple_page(path, title, desc, h1, body):
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": f"{SITE}{path}", "dateModified": latest,
          "author": {"@type": "Person", "name": "Raj Lakhani", "url": "https://codingraj.withmagic.ai"}}
    out = head(title, desc, path, ld) + f'<header>\n<p class="crumb"><a href="/">All cities</a></p>\n<h1>{e(h1)}</h1>\n</header>\n<div class="prose">{body}</div>\n'
    d = PUB / path.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    foot = FOOT[FOOT.index("<footer>"):]  # no "prices / questions" guide links on About / How it's built
    (d / "index.html").write_text(out + foot, encoding="utf-8", newline="\n")
    sm = (PUB / "sitemap.xml").read_text(encoding="utf-8").replace("</urlset>", f"<url><loc>{SITE}{path}</loc><lastmod>{latest}</lastmod></url></urlset>")
    (PUB / "sitemap.xml").write_text(sm, encoding="utf-8", newline="\n")


simple_page("/about/", "About this list", "Who runs this directory of local AI consultants, how listings are picked and checked, and why it is free.",
            "About this list", f"""
<p>I'm Raj Lakhani. I live in LA and teach an AI class for local business owners. People kept asking me who they could hire to set up AI, so I started this list, city by city.</p>
<h2>How a consultant gets listed</h2>
<p>Every listing is based in its city, and its own website says it sets up AI for businesses. I write each listing only from what that website says.</p>
<h2>How the list stays current</h2>
<p>Once a week, a program visits every listed website. If a site is down or no longer talks about AI work two weeks in a row, the listing comes off. Every change is on the <a href="/changes/">changes page</a>.</p>
<h2>What "Confirmed" means</h2>
<p>The consultant read their own listing and told me it is right. {n_ok} of {n_listings} have done that so far.</p>
<h2>Who pays</h2>
<p>Nobody. Being listed is free, and nobody can pay to move up. I also do AI work for local businesses, so I'm open about that in the footer.</p>
<p>Curious how the search works? <a href="/how-its-built/">See how this is built</a>.</p>""")

simple_page("/how-its-built/", "How this directory is built", "The Cloudflare stack behind the smart search: Workers, Workers AI, Vectorize, AI Gateway and D1, with the cost guards.",
            "How this is built", f"""
<p>When you describe what you need, the search finds consultants whose own websites match it. It runs on Cloudflare and costs about nothing to run.</p>
<h2>What happens when you search</h2>
<ol class="flow">
<li><b>Your question</b> goes to a small program on Cloudflare Workers.</li>
<li><b>Workers AI</b> turns your question into a list of numbers that captures its meaning.</li>
<li><b>Vectorize</b> compares those numbers with {n_chunks:,} pieces of text taken from the consultants' own websites, and finds the closest ones in your city.</li>
<li><b>The Worker</b> keeps the best match for each consultant.</li>
<li><b>You see</b> the 3 to 5 best matches, with the closest first.</li>
</ol>
<p>No AI writes the answers. The search only ranks the people already on the list, using what their own websites say.</p>
<h2>What keeps it current</h2>
<p>Once a week, a program checks every listed website, copies the text of its key pages (home, services, about, pricing) and updates the search. It skips any site that asks crawlers not to visit.</p>
<h2>What each Cloudflare product does</h2>
<ul>
<li><b>Workers:</b> serves the pages and runs the search.</li>
<li><b>Workers AI</b> (bge-base-en-v1.5): turns text into meaning numbers.</li>
<li><b>Vectorize:</b> finds the closest matches, filtered by city.</li>
<li><b>AI Gateway:</b> sits in front of Workers AI for caching and logs.</li>
<li><b>D1:</b> stores page visits and the daily search count.</li>
</ul>
<h2>How the cost stays near zero</h2>
<ul>
<li>{n_listings} consultants and {n_chunks:,} text pieces fit well inside Cloudflare's free monthly amounts.</li>
<li>Short searches use a plain word filter in your browser, which costs nothing.</li>
<li>Each visitor gets up to 10 smart searches a minute, and the whole site 200 a day. After that it falls back to the word filter.</li>
<li>Automated visitors skip the AI step entirely.</li>
</ul>
<h2>Built by</h2>
<p>Built by Raj Lakhani. More of my work: <a href="https://codingraj.withmagic.ai/?utm_source=aiconsultants.withmagic.ai&amp;utm_medium=how-its-built" target="_blank" rel="noopener">codingraj.withmagic.ai&nbsp;&#8599;</a></p>""")

import study  # study page from db400/study_numbers.json
study.render(head, FOOT, PUB, SITE)
