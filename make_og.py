"""One 1200x630 link-preview image per city page and guide, in the site's clay look."""
import json, pathlib, html
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).parent
db = json.loads((ROOT / "data/listings.json").read_text(encoding="utf-8"))
cities = [c for c in db["cities"] if len([l for l in c["listings"] if not l.get("hidden")]) >= 8]
CSS = """@font-face{font-family:F;src:url(public/fonts/fraunces-latin-900-normal.woff2)}@font-face{font-family:I;src:url(public/fonts/inter-latin.woff2);font-weight:100 900}
body{margin:0;width:1200px;height:630px;background:#FBF8F5;color:#262220;font-family:I;padding:64px 84px;box-sizing:border-box;position:relative}
.k{font-size:24px;font-weight:700;color:#A8703F;letter-spacing:.04em;text-transform:uppercase;margin-bottom:18px}
h1{font:900 92px/1.02 F;margin:0 0 20px}.m{font-size:30px;color:#7A7067;margin-bottom:30px}
.c{display:flex;gap:12px;flex-wrap:wrap}.c span{background:#fff;border:2px solid #E3D5C3;border-radius:16px;padding:10px 18px;font-size:24px;font-weight:700}
.u{position:absolute;bottom:44px;left:84px;font-size:24px;color:#A8703F;font-weight:700}"""
def page(kicker, title, meta, chips):
    c = "".join(f"<span>{html.escape(x)}</span>" for x in chips)
    return f"<!doctype html><html><head><style>{CSS}</style></head><body><div class=k>{kicker}</div><h1>{html.escape(title)}</h1><div class=m>{meta}</div><div class=c>{c}</div><div class=u>aiconsultants.withmagic.ai</div></body></html>"
jobs = [(c["slug"], page("Local AI Consultants", f"{c['name']} AI Consultants", f"{len(c['listings'])} checked by hand · free to browse",
                         [l["business"] for l in sorted(c["listings"], key=lambda l: l["business"].lower())][:4])) for c in cities]
jobs += [("guide-prices", page("Guide", "What AI consultants charge", "Real published prices from local consultants", ["First projects", "Monthly plans", "Bigger builds"])),
         ("guide-questions", page("Guide", "Questions to ask before you hire one", "7 plain questions, and what a good answer sounds like", []))]
tmp = ROOT / "og_tmp.html"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 630})
    for slug, h in jobs:
        tmp.write_text(h, encoding="utf-8"); pg.goto(tmp.resolve().as_uri()); pg.wait_for_timeout(300)
        pg.screenshot(path=str(ROOT / f"public/og/{slug}.png"))
    b.close()
tmp.unlink()
print(len(jobs), "images")
