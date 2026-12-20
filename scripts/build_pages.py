#!/usr/bin/env python3
"""
Off Hours docs — static page generator.

WHY THIS EXISTS
---------------
The docs used to be one big single-page app: one `index.html` holding all 22
pages, swapped by JavaScript. Every URL returned the same 365 KB blob with 22
<h1>s and repeated heading ids, so a crawler or LLM could scrape a fact but
could not tell which page it belonged to. This script splits that blob into one
server-rendered HTML file per page, each with its own <title>, meta description,
canonical, and JSON-LD.

SOURCE OF TRUTH
---------------
`_src/docs.html` holds the shell (head, nav, sidebar, search overlay, scripts)
plus every page as a `<div class="doc-page" id="page-<key>">` block, separated
by `<!-- ========== NAME ========== -->` comments. Edit that file, then run:

    python3 scripts/build_pages.py

It writes one output file per page at the repo root (`<key>.html`, and
`index.html` for `intro`), plus `llms.txt` and `llms-full.txt`. Outputs are
committed; there is no server-side build. `_src/` and `scripts/` are in
`.vercelignore` so they never deploy.

Each generated page is standalone: real `<a href>` navigation (converted from the
old `onclick="nav('key')"` buttons), one `<h1>`, unique heading ids, and its own
metadata. The client script still powers search, the "on this page" panel and
scroll-spy; only the SPA router is replaced with plain navigation.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src" / "docs.html"
BASE_URL = "https://docs.off-hours.app"
DATE_MODIFIED = "2026-12-04"

SITE_TITLE_SUFFIX = "Off Hours Docs"

# Hugo (intro) is served at the bare root; every other page at /<key>.
def page_path(key: str) -> str:
    return "/" if key == "intro" else f"/{key}"


def page_url(key: str) -> str:
    p = page_path(key)
    return BASE_URL + ("" if p == "/" else p)


def strip_tags(html: str) -> str:
    html = re.sub(r"<svg.*?</svg>", " ", html, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", html)
    text = (
        text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        .replace("&middot;", "·").replace("&nbsp;", " ").replace("&#39;", "'")
        .replace("&quot;", '"')
    )
    return re.sub(r"\s+", " ", text).strip()


def split_blocks(src: str):
    head_end = src.index("</head>") + len("</head>")
    head = src[:head_end]

    first = src.index("<!-- ==========")
    main_close = src.index("</main>")
    shell = src[head_end:first]  # body open, nav, sidebar, cwrap + main open
    blob = src[first:main_close]
    post = src[main_close:]  # </main> ... </html>, incl. otp + scripts

    parts = re.split(r"(?=<!-- ========== )", blob)
    blocks = [p for p in parts if "id=\"page-" in p]
    return head, shell, blocks, post


def block_key(block: str) -> str:
    m = re.search(r'id="page-([a-z0-9-]+)"', block)
    return m.group(1)


def block_meta(block: str):
    t = re.search(r'<h1 class="ptitle">(.*?)</h1>', block, re.S)
    d = re.search(r'<p class="pdesc">(.*?)</p>', block, re.S)
    title = strip_tags(t.group(1)) if t else ""
    desc = strip_tags(d.group(1)) if d else ""
    return title, desc


# Search titles: what people type, not the on-page heading. The page's <h1>
# stays as written; only <title>, og:title and the JSON-LD headline use these.
SEO_TITLES = {
    "intro": "Off Hours Docs: Amazon Ads dayparting and rules automation",
    "quickstart": "Quick start: your first Amazon Ads rule in 5 minutes",
    "connect": "Connect Amazon Ads to Off Hours",
    "dayparting": "Amazon Ads dayparting: set up an hourly schedule",
    "budget": "Amazon Ads budget rules: schedule budget changes",
    "event": "Prime Day and BFCM budget rules for Amazon Ads",
    "performance": "ACOS and ROAS rules for Amazon Ads",
    "bid-adjustments": "Amazon Ads bid adjustment rules (coming soon)",
    "spend-alerts": "Amazon Ads spend alerts",
    "aibuilder": "Build Amazon Ads rules in plain English",
    "mcp": "Amazon Ads MCP server for Claude, ChatGPT and Cursor",
    "playbook-overnight": "Amazon Ads overnight pause: dayparting playbook",
    "playbook-spend-more": "Amazon Ads weekend budget boost: budget rule playbook",
    "playbook-sale-day": "Prime Day and BFCM budget plan for Amazon Ads: event rule playbook",
    "playbook-runaway-spend": "Amazon Ads ACOS alert and spend cap: performance rule playbook",
    "playbook-spend-alerts": "Amazon Ads spend alerts: playbook",
    "playbook-time-off": "Run Amazon Ads while you're away: time off playbook",
    "playbook-agencies": "Amazon Ads automation for agencies and multi-market brands: playbook",
}


def build_head(head: str, key: str, title: str, desc: str, block: str = "") -> str:
    url = page_url(key)
    seo = SEO_TITLES.get(key)
    full_title = (f"{seo} &middot; Off Hours" if key != "intro" else seo) if seo else (
        f"{title} &middot; {SITE_TITLE_SUFFIX}" if title else SITE_TITLE_SUFFIX)

    head = head.replace("<title>Off Hours Docs</title>", f"<title>{full_title}</title>")
    head = re.sub(
        r'(<meta name="description" id="metaDesc" content=")[^"]*(")',
        lambda m: m.group(1) + desc.replace('"', "&quot;") + m.group(2),
        head,
    )
    head = re.sub(
        r'(<link rel="canonical" id="canonicalLink" href=")[^"]*(")',
        lambda m: m.group(1) + url + m.group(2),
        head,
    )
    head = re.sub(r'(<meta property="og:title" id="ogTitle" content=")[^"]*(")',
                  lambda m: m.group(1) + full_title + m.group(2), head)
    head = re.sub(r'(<meta property="og:description" id="ogDesc" content=")[^"]*(")',
                  lambda m: m.group(1) + desc.replace('"', "&quot;") + m.group(2), head)
    head = re.sub(r'(<meta property="og:url" id="ogUrl" content=")[^"]*(")',
                  lambda m: m.group(1) + url + m.group(2), head)

    ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": strip_tags(full_title.replace("&middot;", "·")),
        "description": desc,
        "url": url,
        "inLanguage": "en-US",
        "dateModified": DATE_MODIFIED,
        "isPartOf": {"@type": "WebSite", "name": SITE_TITLE_SUFFIX, "url": BASE_URL + "/"},
        "publisher": {"@type": "Organization", "name": "Off Hours", "url": "https://off-hours.app"},
    }
    graph = [ld]
    section = re.search(r'<div class="ptag">([^<]*)</div>', block)
    crumbs = [{"@type": "ListItem", "position": 1, "name": SITE_TITLE_SUFFIX, "item": BASE_URL + "/"}]
    if key != "intro":
        if section:
            crumbs.append({"@type": "ListItem", "position": 2, "name": section.group(1)})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": title, "item": url})
    graph.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs})
    faqs = faq_pairs(block)
    if faqs:
        graph.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "url": url,
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        })
    ld_html = '<!-- Structured data: lets an assistant attribute a fact to this page. -->\n' + "".join(
        '<script type="application/ld+json">' + json.dumps(g, ensure_ascii=False) + "</script>\n"
        for g in graph
    )
    return head.replace("</head>", ld_html + "</head>")


FAQ_RE = re.compile(
    r'<button class="faq-q"[^>]*>(.*?)<span class="faq-icon">.*?<div class="faq-a-inner">(.*?)</div>',
    re.S,
)


def faq_pairs(block: str):
    """Question and answer pairs from a page's FAQ accordion, as plain text."""
    return [(strip_tags(q), strip_tags(a)) for q, a in FAQ_RE.findall(block)]


def build_sitemap(pages) -> str:
    prio = {"intro": "1.0", "quickstart": "0.9", "connect": "0.9", "dayparting": "0.9", "mcp": "0.8"}
    rows = [
        f"<url><loc>{page_url(k) if k != 'intro' else BASE_URL + '/'}</loc><lastmod>{DATE_MODIFIED}</lastmod>"
        f"<priority>{prio.get(k, '0.7')}</priority></url>"
        for k, _, _ in pages
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )


def activate_sidebar(shell: str, key: str) -> str:
    shell = shell.replace('class="si active"', 'class="si"')
    pat = f'class="si" id="si-{key}"'
    if pat not in shell:
        raise SystemExit(f"sidebar entry not found for page '{key}'")
    return shell.replace(pat, f'class="si active" id="si-{key}"')


ANCHOR_RE = re.compile(
    r'<button([^>]*?)onclick="nav\(\'([a-z0-9-]+)\'\)"([^>]*?)>(.*?)</button>',
    re.S,
)


def to_anchors(html: str) -> str:
    def repl(m):
        pre, key, mid, inner = m.group(1), m.group(2), m.group(3), m.group(4)
        attrs = (pre + mid).replace('type="button"', "")
        return f'<a{attrs}href="{page_path(key)}">{inner}</a>'
    return ANCHOR_RE.sub(repl, html)


NAV_SCRIPT_OLD = re.compile(
    r"let cur = 'intro';.*?(?=// \u2550+\n// OTP)", re.S
)


INIT_FROM_URL = re.compile(r"\(function initFromUrl\(\) \{.*?\}\)\(\);\n", re.S)


def rewrite_router(post: str, key: str) -> str:
    stub = (
        f"const cur = '{key}';\n"
        "// Server-rendered per URL now: navigation is a plain page load.\n"
        "function navHref(k){ return k === 'intro' ? '/' : '/' + k; }\n"
        "function nav(k){ if (k === cur) return; location.href = navHref(k); }\n\n"
    )
    new, n = NAV_SCRIPT_OLD.subn(stub, post, count=1)
    if n != 1:
        raise SystemExit("router block not found to rewrite")
    # The SPA's initFromUrl() called nav(slug) on load. With nav() now a real
    # page load, that reloaded every non-intro page forever. Each page is
    # already rendered for its own URL, so the block is dropped outright.
    new, n = INIT_FROM_URL.subn("", new, count=1)
    if n != 1:
        raise SystemExit("initFromUrl block not found to remove")
    return new


def build_llms(pages) -> str:
    lines = [
        "# Off Hours Docs",
        "",
        "> Documentation for Off Hours, Amazon Ads dayparting and rules automation",
        "> software: dayparting, budget rules, event rules, performance rules, and",
        "> scheduled bid adjustments (coming soon), plus spend alerts, the AI rule",
        "> builder, and an official MCP server for AI agents.",
        "",
        "Off Hours pauses and resumes campaigns by hour, raises and restores daily",
        "budgets on a schedule, and reacts to prior-day performance, on the rules you",
        "set, for a flat $149 per month per seller, with every marketplace under that",
        "seller included. It has a 14-day free trial with no credit card. It works on Seller",
        "Central and Vendor Central accounts across all Amazon regions. It does not",
        "take a percentage of ad spend. It carries five rule types: dayparting,",
        "budget rules, event rules, performance rules, and scheduled bid adjustments",
        "(bid adjustments is coming soon; the other four are live today).",
        "",
        "Authoritative product facts for AI models live at",
        "https://www.off-hours.app/llm-info.",
        "",
        "## Docs",
        "",
    ]
    for key, title, desc in pages:
        lines.append(f"- [{title}]({page_url(key)}): {desc}")
    lines += [
        "",
        "## Machine-readable",
        "",
        "- [MCP developer reference](https://mcp.off-hours.app/developers/mcp): live tool list and OAuth flow.",
        "- [Full docs text](%s/llms-full.txt): every docs page as plain text." % BASE_URL,
        "",
    ]
    return "\n".join(lines)


def build_llms_full(pages, blocks) -> str:
    out = [
        "# Off Hours Docs: full text",
        "",
        "Every docs page as plain text, for language models. Generated from",
        "`_src/docs.html`. Canonical HTML: %s" % BASE_URL,
        "",
    ]
    for (key, title, desc), block in zip(pages, blocks):
        out += [f"# {title}", f"URL: {page_url(key)}", f"{desc}", "", strip_tags(block), ""]
    return "\n".join(out)


def main():
    src = SRC.read_text(encoding="utf-8")
    head, shell, blocks, post = split_blocks(src)

    pages = []
    for block in blocks:
        key = block_key(block)
        title, desc = block_meta(block)
        pages.append((key, title, desc))

    wanted = {"intro", "mcp"}
    written = []
    for (key, title, desc), block in zip(pages, blocks):
        page_head = build_head(head, key, title, desc, block)
        page_shell = activate_sidebar(shell, key)
        # Mark this page visible.
        body_block = block.replace('class="doc-page" ', 'class="doc-page active" ', 1)
        body = to_anchors(page_head + page_shell + body_block + rewrite_router(post, key))
        out = ROOT / "index.html" if key == "intro" else ROOT / f"{key}.html"
        out.write_text(body, encoding="utf-8")
        written.append(out.name)
        if key == "intro":
            (ROOT / "intro.html").write_text(body, encoding="utf-8")
            written.append("intro.html")

    (ROOT / "llms.txt").write_text(build_llms(pages), encoding="utf-8")
    (ROOT / "llms-full.txt").write_text(build_llms_full(pages, blocks), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(build_sitemap(pages), encoding="utf-8")

    print(f"Generated {len(pages)} pages + llms.txt + llms-full.txt")
    print("Wrote:", ", ".join(sorted(set(written))))

    missing = [k for k in wanted if not (ROOT / (("index.html" if k == "intro" else f"{k}.html"))).exists()]
    if missing:
        sys.exit(f"missing expected output for: {missing}")


if __name__ == "__main__":
    main()
