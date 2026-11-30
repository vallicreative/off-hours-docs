# Building the docs

The docs are a set of server-rendered static pages, one per URL. They are
generated from a single source file rather than hand-edited page by page.

- **Source of truth:** `_src/docs.html` — the shell (head, nav, sidebar, search
  overlay, scripts) plus every page as a `<div class="doc-page" id="page-<key>">`
  block, separated by `<!-- ========== NAME ========== -->` comments.
- **Generator:** `scripts/build_pages.py`.
- **Outputs (committed, at the repo root):** one `<key>.html` per page
  (`index.html` and `intro.html` for the Introduction), plus `llms.txt` and
  `llms-full.txt` for language models.

To change the docs:

    # edit _src/docs.html
    python3 scripts/build_pages.py
    git add -A && git commit -m "docs: ..."

Each generated page is standalone: one `<h1>`, unique heading ids, its own
`<title>` / meta description / canonical / JSON-LD (`TechArticle`), and real
`<a href>` navigation (the generator converts the old `onclick="nav('key')"`
buttons). `vercel.json` sets `cleanUrls`, so `dayparting.html` is served at
`/dayparting`.

`_src/` and `scripts/` are in `.vercelignore` and never deploy.
