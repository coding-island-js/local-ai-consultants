"""Smart search checks on the LIVE site: results, keyboard, home page, accessibility (axe), screenshots.
python tests/test_smart_search.py  -> prints PASS/FAIL lines; screenshots in qa/"""
import json, pathlib, urllib.request
from playwright.sync_api import sync_playwright

SITE = "https://aiconsultants.withmagic.ai"
QA = pathlib.Path(__file__).parent.parent / "qa"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 qa"
AXE = urllib.request.urlopen("https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js").read().decode()
res = []
ok = lambda name, cond, extra="": res.append(("PASS" if cond else "FAIL") + f"  {name} {extra}")

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, tag in [(375, 812, "phone"), (1440, 900, "desktop")]:
        pg = b.new_page(viewport={"width": w, "height": h}, user_agent=UA)
        pg.goto(SITE + "/dallas/?src=qa")
        # keyboard: Tab reaches the search box first among controls after the crumb link
        tabs = 0
        for tabs in range(1, 8):
            pg.keyboard.press("Tab")
            if pg.evaluate("document.activeElement && document.activeElement.id") == "ask-q":
                break
        ok(f"[{tag}] Tab reaches search box", pg.evaluate("document.activeElement.id") == "ask-q", f"({tabs} tabs)")
        pg.keyboard.type("plumbing company that needs help answering calls after hours")
        visible = pg.locator("li[data-serves]:not([hidden])").count()
        ok(f"[{tag}] typing a sentence does not empty the list", visible > 5, f"({visible} visible)")
        pg.keyboard.press("Enter")
        pg.wait_for_selector("#ask-results:not([hidden]) .ask-list li", timeout=20000)
        n = pg.locator(".ask-list > li").count()
        ok(f"[{tag}] smart results shown", 1 <= n <= 5, f"({n})")
        ok(f"[{tag}] every result has a why line", pg.locator(".ask-list .why").count() == n)
        ok(f"[{tag}] status announced", "found" in pg.inner_text("#ask-status"), repr(pg.inner_text("#ask-status")))
        sw = pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        ok(f"[{tag}] no sideways scroll", sw)
        el = pg.locator("form.ask-form")
        pg.screenshot(path=str(QA / f"search_{tag}.png"), clip={**el.bounding_box(), "height": min(900, pg.locator('#ask-results').bounding_box()['y'] + 520 - el.bounding_box()['y'])})
        pg.add_script_tag(content=AXE)
        v = pg.evaluate("async () => (await axe.run(document, {runOnly: ['wcag2a','wcag2aa','wcag22aa']})).violations.map(x => [x.id, x.impact, x.nodes.length])")
        bad = [x for x in v if x[1] in ("serious", "critical")]
        ok(f"[{tag}] axe: no serious/critical issues", not bad, json.dumps(v))
        pg.keyboard.press("Shift+Tab")
        pg.focus("#ask-q"); pg.keyboard.press("Escape")
        ok(f"[{tag}] Escape clears results", pg.locator("#ask-results").is_hidden())
        pg.close()
    pg = b.new_page(viewport={"width": 375, "height": 812}, user_agent=UA)
    pg.goto(SITE + "/?src=qa")
    pg.locator("button.eg").first.click()
    pg.wait_for_selector("#ask-results:not([hidden]) .ask-list li", timeout=20000)
    n = pg.locator(".ask-list > li").count()
    ok("[home] example chip returns results across cities", n >= 1, f"({n})")
    ok("[home] result links to its city page", pg.locator(".ask-list a[href^='/']").count() >= 1)
    pg.screenshot(path=str(QA / "search_home_phone.png"), full_page=False)
    pg.goto(SITE + "/san-diego/?src=qa&ask=" + "xqzv blorp wibble flarn")
    pg.wait_for_timeout(4000)
    ok("[no match] honest message", "No strong match" in pg.inner_text("#ask-status"), repr(pg.inner_text("#ask-status")))
    b.close()
print("\n".join(res))
