"""End-to-end check against the published GitHub Pages site."""
import sys
from playwright.sync_api import sync_playwright

CH = "/root/.cache/ms-playwright/chromium-1217/chrome-linux64/chrome"
SITE = "https://pointcommunity.github.io/pointyouth/"
SHOTS = "/root/work/ym-docs-1797125047/"
fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    bad = []
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    resp = pg.goto(SITE, wait_until="networkidle")
    check("index returns 200", resp.status == 200, str(resp.status))
    pg.wait_for_timeout(2500)
    check("title is Documents", pg.inner_text("h1").strip() == "Documents")
    check("philosophy document is listed", pg.locator(".row").count() == 1)
    check("row is the philosophy document",
          "Youth Ministry Philosophy" in pg.inner_text(".row"))
    check("count reads 1 document", pg.inner_text("#status").strip() == "1 document",
          pg.inner_text("#status"))
    check("footer names the church",
          "point community church" in pg.inner_text(".foot").lower())
    pg.screenshot(path=SHOTS + "live-phone.png")

    def search(q):
        pg.fill("#q", q)
        pg.wait_for_timeout(500)
        return pg.locator(".row").count()

    check("live search by body word", search("prayer") == 1)
    check("live search by hidden tag", search("stewardship") == 1)
    check("hidden-tag hit still shows the blurb",
          pg.locator(".snip").count() == 1 and pg.locator(".snip mark").count() == 0,
          pg.inner_text(".snip") if pg.locator(".snip").count() else "no snippet")
    pg.fill("#q", "creed")
    pg.wait_for_timeout(450)
    check("live search 'creed' finds it in the document body",
          pg.locator(".row").count() == 1 and pg.locator(".snip mark").count() > 0,
          pg.inner_text(".snip") if pg.locator(".snip").count() else "no snippet")
    pg.screenshot(path=SHOTS + "live-search-creed.png")
    check("live search miss", search("baptism") == 0)
    pg.fill("#q", "")
    pg.wait_for_timeout(300)

    # open the document from the index
    with pg.expect_navigation(wait_until="load"):
        pg.click(".row")
    check("document link opens the right page",
          "Youth Ministry Philosophy" in pg.title(), pg.title())
    check("document page rendered its body copy",
          "prayer" in pg.inner_text("body").lower())
    doc_shot = SHOTS + "live-document.png"
    pg.screenshot(path=doc_shot, full_page=False)

    # desktop grid
    desk = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    desk.goto(SITE, wait_until="networkidle")
    desk.wait_for_timeout(1500)
    desk.screenshot(path=SHOTS + "live-desktop.png")

    real = [e for e in errs if "favicon" not in e.lower()]
    real_http = [f"{s} {u}" for s, u in bad if "favicon.ico" not in u]
    check("no console errors on the live site", not real, "; ".join(real[:2]))
    check("no failed requests on the live site", not real_http, "; ".join(real_http[:3]))
    b.close()

print("\nRESULT:", "all checks passed" if not fails else f"{len(fails)} failed: {fails}")
sys.exit(1 if fails else 0)
