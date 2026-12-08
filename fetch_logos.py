"""Download each listing's own site icon, resize to 64px PNG, host it ourselves (no third-party requests from visitors)."""
import json, re, io, pathlib, urllib.request, concurrent.futures as cf
from urllib.parse import urljoin, urlsplit
from PIL import Image
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/130"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def get(u, n=400000):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read(n)
def icon(url):
    cands = []
    try:
        html = get(url).decode("utf-8", "ignore")
        for m in re.finditer(r'<link[^>]+>', html, re.I):
            tag = m.group(0)
            if re.search(r'rel=["\'][^"\']*(apple-touch-icon|icon)[^"\']*["\']', tag, re.I):
                h = re.search(r'href=["\']([^"\']+)', tag, re.I)
                if h:
                    sz = re.search(r'sizes=["\'](\d+)', tag); size = int(sz.group(1)) if sz else (180 if "apple" in tag.lower() else 32)
                    cands.append((size, urljoin(url, h.group(1))))
    except Exception: pass
    cands.sort(reverse=True); cands.append((16, urljoin(url, "/favicon.ico")))
    for _, u in cands:
        if u.lower().endswith(".svg") or u.startswith("data:"): continue
        try:
            im = Image.open(io.BytesIO(get(u, 2000000)))
            if hasattr(im, "n_frames") and getattr(im, "format", "") == "ICO":
                im = max((im.ico.getimage(s) for s in im.ico.sizes()), key=lambda i: i.size[0]) if hasattr(im, "ico") else im
            im = im.convert("RGBA")
            if im.size[0] < 16: continue
            return im.resize((64, 64), Image.LANCZOS)
        except Exception: continue
    return None
db = json.loads(pathlib.Path("data/listings.json").read_text(encoding="utf-8"))
L = [l for c in db["cities"] for l in c["listings"]]
SKIP_LOGOS = {"RAM AI", "SP AI Consultancy", "Evolve Local AI", "Ashar Advisory"}  # builder-default or blank icons, use letter badge
def work(l):
    if l["business"] in SKIP_LOGOS: return l["business"], ""
    im = icon(l["url"]); name = slug(l["business"]) + ".png"
    if im: im.save(f"public/logos/{name}"); return l["business"], name
    return l["business"], ""
with cf.ThreadPoolExecutor(12) as ex: res = dict(ex.map(work, L))
for l in L: l["logo"] = res.get(l["business"], "")
pathlib.Path("data/listings.json").write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
print("logos:", sum(1 for v in res.values() if v), "of", len(L), "| missing:", [k for k, v in res.items() if not v])
