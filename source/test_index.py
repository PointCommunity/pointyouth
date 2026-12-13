"""Acceptance test for the documents index, run against a local HTTP server on Totodile."""
import json
import re
import sys
import time
from playwright.sync_api import sync_playwright

CH = "/root/.cache/ms-playwright/chromium-1217/chrome-linux64/chrome"
BASE = "http://127.0.0.1:8765/index.html"
fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    errors = []
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(BASE)
    pg.wait_for_timeout(1800)

    # structure
    check("title is Documents", pg.inner_text("h1").strip() == "Documents", pg.inner_text("h1"))
    check("no filter chips rendered", pg.locator(".pill").count() == 0, str(pg.locator(".pill").count()))
    check("search field present", pg.locator("#q").count() == 1)
    check("search field not autofocused",
          pg.evaluate("document.activeElement && document.activeElement.id !== 'q'"),
          pg.evaluate("document.activeElement ? document.activeElement.tagName : 'none'"))
    check("footer names Point Community Church",
          "point community church" in pg.inner_text(".foot").lower(), pg.inner_text(".foot"))
    check("no Grace Church anywhere", "Grace Church" not in pg.content())
    check("one row listed", pg.locator(".row").count() == 1, str(pg.locator(".row").count()))
    check("row links to the document",
          pg.locator(".row").first.get_attribute("href").endswith("youth-ministry-philosophy.html"),
          pg.locator(".row").first.get_attribute("href"))
    check("status line reports one document", pg.inner_text("#status").strip() == "1 document", pg.inner_text("#status"))
    check("footer sits at the bottom of the phone",
          pg.evaluate("document.querySelector('.foot').getBoundingClientRect().top") > 600,
          str(round(pg.evaluate("document.querySelector('.foot').getBoundingClientRect().top"))))

    def search(text):
        pg.fill("#q", text)
        pg.wait_for_timeout(350)
        return pg.locator(".row").count()

    # keyword search across title, body, and hidden tags
    check("search 'philosophy' matches title", search("philosophy") == 1)
    check("search 'prayer' matches body", search("prayer") == 1)
    check("search 'stewardship' matches hidden tag only", search("stewardship") == 1)
    check("tag-only hit falls back to the blurb",
          pg.locator(".snip").count() == 1 and pg.locator(".snip mark").count() == 0,
          pg.inner_text(".snip") if pg.locator(".snip").count() else "no snippet")
    # a word that is only in the document's own copy must produce a marked snippet,
    # including when it also happens to be a tag (the "creed" bug)
    check("search 'bannockburn' proves body copy is indexed",
          (lambda: (search("bannockburn"), pg.locator(".snip mark").count() > 0)[1])())
    check("search 'creed' shows the sentence it matched", (lambda: (
        search("creed"),
        "creed" in (pg.inner_text(".snip") if pg.locator(".snip").count() else "").lower()
        and pg.locator(".snip mark").count() > 0)[1])())
    check("search 'great commission' matches tags", search("great commission") == 1)
    check("description hit highlights the blurb",
          (lambda: (search("families"), pg.locator(".snip mark").count() > 0)[1])())
    check("body-only hit shows a highlighted snippet",
          (lambda: (search("leona"), pg.locator(".snip mark").count() > 0)[1])())
    check("search 'baptism' returns nothing", search("baptism") == 0)
    check("empty state explains the miss", "Nothing matches" in pg.inner_text("#empty"), pg.inner_text("#empty"))
    check("no results hides rows", pg.locator(".row").count() == 0)
    check("clear button appears while searching", pg.locator("#clear").is_visible())
    pg.click("#clear")
    pg.wait_for_timeout(300)
    check("clear button empties the field", pg.input_value("#q") == "")
    check("clearing restores the list", pg.locator(".row").count() == 1)
    check("clear button hides when empty", not pg.locator("#clear").is_visible())
    check("single result reads '1 result'",
          (lambda: (pg.fill("#q", "prayer"), pg.wait_for_timeout(320), pg.inner_text("#status").strip())[2])() == "1 result",
          pg.inner_text("#status"))
    pg.fill("#q", ""); pg.wait_for_timeout(250)

    # tags must never be shown as text
    body_text = pg.inner_text("body").lower()
    check("no tag list visible", "stewardship" not in body_text and "foundations" not in body_text)

    # theme toggle
    theme_before = pg.evaluate("document.documentElement.getAttribute('data-theme')")
    pg.click("#themeToggle")
    theme_after = pg.evaluate("document.documentElement.getAttribute('data-theme')")
    check("theme toggle flips dark to light", theme_before == "dark" and theme_after == "light",
          f"{theme_before}->{theme_after}")
    pg.reload()
    pg.wait_for_timeout(900)
    check("light theme persists across reload",
          pg.evaluate("document.documentElement.getAttribute('data-theme')") == "light")
    pg.evaluate("localStorage.removeItem('ymp-theme')")

    # external references
    ext = re.findall(r'(?:src|href)="https?://[^"]*', pg.content())
    check("no external network references", not ext, "; ".join(ext[:3]) or "none")

    # screenshots
    pg.evaluate("localStorage.removeItem('ymp-theme')")
    pg.reload()
    pg.wait_for_timeout(1400)
    pg.screenshot(path="/root/work/ym-docs-1797125047/index-phone-dark.png")
    pg.fill("#q", "prayer")
    pg.wait_for_timeout(400)
    pg.screenshot(path="/root/work/ym-docs-1797125047/index-phone-search.png")
    pg.fill("#q", "")
    pg.click("#themeToggle")
    pg.wait_for_timeout(300)
    pg.screenshot(path="/root/work/ym-docs-1797125047/index-phone-light.png")

    pg2 = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    pg2.goto(BASE)
    pg2.wait_for_timeout(1400)
    pg2.screenshot(path="/root/work/ym-docs-1797125047/index-desktop-dark.png")

    real = [e for e in errors if "favicon" not in e.lower()]

    # ---- multi-document behaviour, fed by mocked responses so the shipped site stays untouched ----
    fake = [
        {"file": "a-old.html", "title": "Oldest Document", "date": "2026-08",
         "description": "alpha blurb", "tags": ["one"]},
        {"file": "b-new.html", "title": "Newest Document", "date": "2026-12",
         "description": "bravo blurb", "tags": ["two"]},
        {"file": "c-mid.html", "title": "Middle Document", "date": "2026-10",
         "description": "charlie blurb", "tags": ["three"]},
    ]

    def mock(route):
        url = route.request.url
        if url.endswith("documents.json"):
            route.fulfill(status=200, content_type="application/json", body=json.dumps(fake))
        else:
            route.fulfill(status=200, content_type="text/html",
                          body="<html><body><main><h1>Doc</h1><p>body copy here</p></main></body></html>")

    def open_mocked(width, height):
        page = b.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
        page.route("**/documents.json", mock)
        page.route(re.compile(r".*/(a-old|b-new|c-mid)\.html$"), mock)
        page.goto(BASE)
        page.wait_for_timeout(900)
        return page

    def titles(page):
        return page.eval_on_selector_all(".row .txt b", "els => els.map(e => e.textContent)")

    pgm = open_mocked(390, 844)
    check("default order is newest first",
          titles(pgm) == ["Newest Document", "Middle Document", "Oldest Document"], str(titles(pgm)))
    check("sort control reads Newest first", pgm.inner_text("#sortLabel") == "Newest first")
    pgm.click("#sort")
    pgm.wait_for_timeout(350)
    check("sort flips to oldest first",
          titles(pgm) == ["Oldest Document", "Middle Document", "Newest Document"], str(titles(pgm)))
    check("sort control updates its label", pgm.inner_text("#sortLabel") == "Oldest first")
    check("count line stays a plain count", pgm.inner_text("#status").strip() == "3 documents",
          pgm.inner_text("#status"))
    check("count sits on the same row as the sort control",
          pgm.evaluate("Math.abs(document.querySelector('#status').getBoundingClientRect().top - document.querySelector('#sort').getBoundingClientRect().top)") < 40,
          str(round(pgm.evaluate("Math.abs(document.querySelector('#status').getBoundingClientRect().top - document.querySelector('#sort').getBoundingClientRect().top)"))))
    pgm.reload()
    pgm.wait_for_timeout(1000)
    check("refresh returns to newest first", titles(pgm)[0] == "Newest Document", str(titles(pgm)))
    check("sort choice is not remembered in storage",
          pgm.evaluate("Object.keys(localStorage).filter(k => k !== 'ymp-theme').length") == 0)
    pgm.close()

    def row_tops(page):
        return page.eval_on_selector_all(".row", "els => els.map(e => Math.round(e.getBoundingClientRect().top))")

    phone = open_mocked(390, 844)
    check("phone lays out one column", len(set(row_tops(phone))) == 3, str(row_tops(phone)))
    phone.close()

    tablet = open_mocked(820, 1180)
    tops_t = row_tops(tablet)
    check("tablet lays out two columns", len(set(tops_t)) == 2 and tops_t[0] == tops_t[1], str(tops_t))
    tablet.screenshot(path="/root/work/ym-docs-1797125047/index-tablet-grid.png", full_page=False)
    tablet.close()

    desk = open_mocked(1280, 900)
    tops_d = row_tops(desk)
    check("desktop lays out three columns", len(set(tops_d)) == 1 and len(tops_d) == 3, str(tops_d))
    desk.screenshot(path="/root/work/ym-docs-1797125047/index-desktop-grid.png", full_page=False)
    desk.close()

    check("no console errors", not real, "; ".join(real[:3]))
    b.close()

print("\nRESULT:", "all checks passed" if not fails else f"{len(fails)} failed: {fails}")
sys.exit(1 if fails else 0)
