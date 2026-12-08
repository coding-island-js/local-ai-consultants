import sys, time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8810/chicago/"
OUT = r"C:\Users\raj\Projects\la-ai-consultants\concepts\themes"

results = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    for n in range(1, 8):
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(BASE, wait_until="networkidle")
        page.add_style_tag(path=f"{OUT}\\theme{n}.css")
        page.wait_for_timeout(1200)

        # count fully visible listing names
        visible = page.evaluate("""
        () => {
          const vh = window.innerHeight, vw = window.innerWidth;
          const els = Array.from(document.querySelectorAll('summary .b'));
          let count = 0;
          for (const el of els) {
            const r = el.getBoundingClientRect();
            if (r.top >= 0 && r.bottom <= vh && r.left >= 0 && r.right <= vw && r.width > 0 && r.height > 0) count++;
          }
          const hscroll = document.documentElement.scrollWidth > window.innerWidth + 1;
          return {count, hscroll, total: els.length};
        }
        """)
        page.screenshot(path=f"{OUT}\\theme{n}.png")
        results.append((n, visible))
        page.close()
    browser.close()

for n, v in results:
    print(f"theme{n}: visible_names={v['count']}/{v['total']}  hscroll={v['hscroll']}")
