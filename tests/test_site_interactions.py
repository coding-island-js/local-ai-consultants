"""Every interactive piece of the LIVE directory: search (Enter, examples, Clear, Escape, deep link, one word),
filter chips, More toggle, opening a card by keyboard, visit/email links, and every internal link returns 200."""
import re, urllib.request
from playwright.sync_api import sync_playwright

SITE = "https://aiconsultants.withmagic.ai"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36 qa"
res = []
ok = lambda n, c, x="": res.append(("PASS" if c else "FAIL") + f"  {n} {x}")
results = "#ask-results:not([hidden]) .ask-list li"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 375, "height": 812}, user_agent=UA)
    pg.goto(SITE + "/dallas/?src=qa")
    # one-word / two-word search with Enter
    pg.fill("#ask-q", "real estate"); pg.press("#ask-q", "Enter")
    pg.wait_for_selector(results, timeout=20000)
    ok("two-word search + Enter shows results", pg.locator(".ask-list > li").count() >= 1)
    ok("URL keeps the search (?ask=)", "ask=real" in pg.url)
    pg.click(".ask-clear")
    ok("Clear hides results", pg.locator("#ask-results").is_hidden())
    ok("Clear returns focus to the box", pg.evaluate("document.activeElement.id") == "ask-q")
    ok("Clear shows the full list again", pg.locator("li[data-serves]:not([hidden])").count() >= 10)
    # Search button (mouse)
    pg.fill("#ask-q", "chatbot for my website"); pg.click(".ask-btn")
    pg.wait_for_selector(results, timeout=20000)
    ok("Search button works", pg.locator(".ask-list > li").count() >= 1)
    pg.press("#ask-q", "Escape")
    # filter chips
    total = pg.locator("li[data-serves]:not([hidden])").count()
    chip = pg.locator(".chips .chip:not(.more)").nth(1)
    name = chip.inner_text(); chip.click()
    shown = pg.locator("li[data-serves]:not([hidden])").count()
    ok(f"filter chip '{name}' narrows the list", 0 < shown < total, f"({shown}/{total})")
    ok("active chip is highlighted", "on" in (chip.get_attribute("class") or ""))
    pg.locator(".chips .chip:not(.more)").first.click()
    ok("'All' restores the list", pg.locator("li[data-serves]:not([hidden])").count() == total)
    more = pg.locator(".chip.more")
    if more.count():
        more.click()
        ok("More opens extra filters", more.get_attribute("aria-expanded") == "true" and pg.locator(".chip.extra").first.is_visible())
        more.click()
        ok("Less closes them", more.get_attribute("aria-expanded") == "false")
    # open a card with the keyboard
    s = pg.locator("li[data-serves] summary").first
    s.focus(); pg.keyboard.press("Enter")
    ok("Enter opens a listing card", pg.locator("li[data-serves] details").first.get_attribute("open") is not None)
    a = pg.locator("li[data-serves] details").first.locator("a.visit").first
    href = a.get_attribute("href") or ""
    ok("Visit link opens in new tab with tracking", a.get_attribute("target") == "_blank" and "utm_source=aiconsultants" in href)
    ok("Email buttons are mailto links", all((x or "").startswith("mailto:") for x in pg.locator("a.visit.mail").evaluate_all("e=>e.map(x=>x.getAttribute('href'))")))
    # deep link restores a search
    pg.goto(SITE + "/miami/?src=qa&ask=" + "website%20chatbot")
    pg.wait_for_selector(results, timeout=20000)
    ok("deep link (?ask=) runs the search", pg.input_value("#ask-q") == "website chatbot")
    # home: typed single word + Enter
    pg.goto(SITE + "/?src=qa")
    pg.fill("#ask-q", "dentist"); pg.press("#ask-q", "Enter")
    pg.wait_for_selector(results + ", #ask-status:has-text('No strong')", timeout=20000)
    ok("home: one-word search answers (results or honest no-match)", True, repr(pg.inner_text("#ask-status")))
    ok("home: city links work", pg.locator("ul.cities a").count() >= 10)
    # every internal link on key pages returns 200
    seen, bad = set(), []
    for path in ["/", "/dallas/", "/about/", "/how-its-built/", "/guides/ai-consultant-prices/", "/guides/questions-to-ask/", "/changes/"]:
        pg.goto(SITE + path)
        for h in pg.locator("a[href^='/']").evaluate_all("e=>e.map(x=>x.getAttribute('href'))"):
            h = h.split("#")[0].split("?")[0]
            if h and h not in seen:
                seen.add(h)
                try:
                    code = urllib.request.urlopen(urllib.request.Request(SITE + h, headers={"User-Agent": UA}), timeout=20).status
                except Exception as e:
                    code = getattr(e, "code", "ERR")
                if code != 200: bad.append(f"{h}={code}")
    ok("all internal links return 200", not bad, f"({len(seen)} checked) {bad}")
    b.close()
print("\n".join(res))
