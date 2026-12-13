# Youth Ministry Documents

A place to read the documents we hand out. One page lists them, one file per document.

Live site: https://pointcommunity.github.io/pointyouth/

## Adding a document

1. Drop the HTML file into the root of this repo. Name it in lower case with hyphens,
   e.g. `parent-letter.html`.
2. Add one entry to `documents.json`:

```json
{
  "file": "parent-letter.html",
  "title": "A Letter to Parents",
  "date": "2027-01",
  "description": "One sentence that tells someone what the document is.",
  "tags": ["parents", "letter", "expectations"]
}
```

3. Commit and push. GitHub Pages serves it within a minute.

## About the tags

Tags are never shown on the site. They exist so the search box can find a document by a
word that only appears in its tags, and so the collection can be filtered or grouped later
without editing the documents themselves.

## About the search

Search reads the documents themselves, not just the list. When someone types, the page
fetches each document and indexes its title, headings, and body copy, so a phrase buried
in the middle of a document will find it. That means the site must be served over the web
(Pages does this) — opening `index.html` straight from a folder will show a message
instead of the list.

## About the sort

Newest first on every page load. The sort control flips to oldest first for that visit
only; nothing is remembered, so a refresh always returns to newest first.

## Changing the page itself

`index.html` is generated. Edit `source/index.template.html`, then from the repo root:

```sh
python3 source/build.py
```

That inlines the fonts and writes `index.html`. The page makes no external requests.

`source/test_index.py` runs the behaviour checks (search, sort, grid columns, theme) with
Playwright against a local server:

```sh
python3 -m http.server 8765 &
python3 source/test_index.py
```
