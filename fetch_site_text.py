"""Copy the text of each listed consultant's key public pages (home + up to 3 of services/solutions/about/pricing/
industries) into data/site_text.json, cut into ~250-word chunks for the smart search. Respects robots.txt.
Run weekly after weekly_check.py:  python fetch_site_text.py"""
import json, pathlib, re, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 (compatible; aiconsultants.withmagic.ai directory bot)"}
KEY = re.compile(r"service|solution|about|pricing|price|industr|what-we-do|offer", re.I)
WORDS = 250


def lid(city, business):
    return city + "/" + re.sub(r"[^a-z0-9]+", "-", business.lower()).strip("-")


def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20)
    if "html" not in r.headers.get("Content-Type", "html"):
        return ""
    return r.read(800000).decode("utf-8", "ignore")


_robots = {}


def allowed(url):
    """Google's rule: obey robots.txt only when it loads (HTTP 200); a 4xx/5xx or error means no rules."""
    base = urljoin(url, "/robots.txt")
    if base not in _robots:
        rp = None
        try:
            r = urllib.request.urlopen(urllib.request.Request(base, headers=UA), timeout=15)
            if r.status == 200:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(r.read(200000).decode("utf-8", "ignore").splitlines())
        except Exception:
            rp = None
        _robots[base] = rp
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(UA["User-Agent"], url)


def page_text(html):
    s = BeautifulSoup(html, "html.parser")
    for t in s(["script", "style", "noscript", "nav", "footer", "header", "form", "svg", "iframe", "title", "head"]):
        t.decompose()
    # end headings, list items and buttons as their own sentence, so a quote never glues a heading onto body text
    for t in s.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "li", "button", "dt", "th"]):
        txt = t.get_text(" ").strip()
        if txt and txt[-1] not in ".!?:":
            t.append(". ")
    for a in s.find_all("a"):
        if re.search(r"skip to (main )?content", a.get_text(" "), re.I):
            a.decompose()
    t = re.sub(r"\s+", " ", s.get_text(" ")).strip()
    t = re.sub(r"\s+([.!?,:;])", r"\1", t)        # "calls ." -> "calls."
    t = re.sub(r"([.!?:])(\s*[.!?])+", r"\1", t)  # "done.." -> "done."
    return t, s


def chunks(text):
    w = text.split()
    return [" ".join(w[i:i + WORDS]) for i in range(0, len(w), WORDS) if len(w[i:i + WORDS]) >= 25]


def one(item):
    city, l = item
    out, host = [], urlparse(l["url"]).netloc
    try:
        if not allowed(l["url"]):
            return l["business"], [], "robots"
        html = get(l["url"])
        text, soup = page_text(html)
        pages = [(l["url"], text)]
        links = []
        for a in soup.find_all("a", href=True):
            u = urljoin(l["url"], a["href"]).split("#")[0]
            if urlparse(u).netloc == host and KEY.search(u) and u not in links and u.rstrip("/") != l["url"].rstrip("/"):
                links.append(u)
        for u in links[:3]:
            try:
                if allowed(u):
                    pages.append((u, page_text(get(u))[0]))
            except Exception:
                pass
        seen = set()
        for u, t in pages:
            for c in chunks(t):
                if c[:120] in seen:
                    continue
                seen.add(c[:120])
                out.append({"id": lid(city, l.get("lid_name", l["business"])), "city": city, "url": u, "text": c})
        return l["business"], out, ""
    except Exception as e:
        return l["business"], [], type(e).__name__


def main():
    d = json.load(open(ROOT / "data" / "listings.json", encoding="utf-8"))
    items = [(c["slug"], l) for c in d["cities"] for l in c["listings"] if l.get("strikes", 0) < 2 and not l.get("hidden")]
    allc, fails = [], []
    with ThreadPoolExecutor(8) as ex:
        for (city, l), (name, cs, err) in zip(items, ex.map(one, items)):
            # every listing stays searchable: its own listing text is always one chunk
            own = f"{l['business']}. {l['what']}. Serves: {', '.join(l.get('serves') or [])}. Town: {l.get('area', '')}."
            allc.append({"id": lid(city, l.get("lid_name", l["business"])), "city": city, "url": l["url"], "text": own, "own": True})
            allc += cs
            if err or not cs:
                fails.append(f"{name} ({err or 'no text'})")
    (ROOT / "data" / "site_text.json").write_text(json.dumps(allc, ensure_ascii=False), encoding="utf-8")
    print(f"{len(items)} listings, {len(allc)} chunks, {len(fails)} with no text: {'; '.join(fails)[:400]}")


if __name__ == "__main__":
    main()
