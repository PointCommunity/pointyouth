"""Build the document index.

Run from the repo root:  python3 source/build.py

Reads source/index.template.html, inlines source/fonts/embedded.css at the
/* __FONTS__ */ marker, and writes index.html at the repo root.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = HERE / "index.template.html"
OUT = ROOT / "index.html"
FONTS = HERE / "fonts" / "embedded.css"

html = TEMPLATE.read_text()
fonts = FONTS.read_text()

if "/* __FONTS__ */" not in html:
    sys.exit("template is missing the /* __FONTS__ */ marker")

html = html.replace("/* __FONTS__ */", fonts)
OUT.write_text(html)

assert "__FONTS__" not in html
assert "fonts.gstatic.com" not in html
ext = [p for p in ('src="http', "src='http", 'href="http', "href='http", "url(http", "@import") if p in html]
assert not ext, f"external reference slipped in: {ext}"

print(f"wrote {OUT.relative_to(ROOT)}: {len(html)/1024:.1f} KB, fonts inlined from {FONTS.name}")
