#!/usr/bin/env python3
"""Site check for the built static site (dist/).

Fails (exit 1) when:
  - a required output file is missing or empty
  - an HTML file does not parse, or a JSON-LD block is not valid JSON
  - sitemap-index.xml / sitemap-0.xml is invalid XML, lists the 404 page, or lacks a required URL
  - a [BOOKING_URL] placeholder remains
  - a non-404 page carries noindex
  - retired v2.0 brand tokens appear (#2F7FD1, #E3A344, #0B1F2E, #163A56, Space Grotesk)
  - banned rg-rules section 2 / doctrine phrases appear
  - internal bot names appear
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

POSTS = [
    "build-vs-buy-ai-agents-revops",
    "cuban-custom-revops-embed",
    "fractional-ai-gtm-embed",
    "grok-bot-for-business",
    "gtm-engineer-vs-agency-vs-full-time",
    "per-task-automation-billing",
]

REQUIRED = [
    "index.html",
    "404.html",
    "_headers",
    "_redirects",
    "robots.txt",
    "llms.txt",
    "favicon.ico",
    "js/webmcp.js",
    "js/rb2b-consent.js",
    "sitemap-index.xml",
    "sitemap-0.xml",
    "platform.html",
    "founder.html",
    "platform/architecture.html",
    "insights/index.html",
] + [f"insights/{p}/index.html" for p in POSTS]

RETIRED_OUTPUTS = [
    "guide.html",
    "forecast-accuracy.html",
    "churn-prediction.html",
    "lead-routing.html",
    "how-we-run.html",
    "how-we-run/index.html",
    "sitemap.xml",
]

TEXT_EXT = {".html", ".txt", ".xml", ".js", ".css", ".svg", ""}

RETIRED_TOKENS = ["#2F7FD1", "#E3A344", "#0B1F2E", "#163A56", "Space Grotesk"]
BANNED_PHRASES = [
    "data never leaves",
    "zero egress",
    "SOC 2",
    "14 days",
    "$20K CapEx",
    "book a demo",
    "not the product being bought",
    "not the product you’re buying",
    "not the product you're buying",
    "/how-we-run",
]
BOT_NAMES = [
    "Jethro", "Bezalel", "Oholiab", "Hiram", "Solomon", "Baruch", "Daniel",
    "Uri", "Ezra", "Ezekiel", "Tertius", "Issachar", "Habakkuk",
]

SITEMAP_URLS = [
    "https://www.revenue-growth.ai/",
    "https://www.revenue-growth.ai/platform",
    "https://www.revenue-growth.ai/founder",
    "https://www.revenue-growth.ai/platform/architecture",
    "https://www.revenue-growth.ai/privacy-policy",
    "https://www.revenue-growth.ai/insights/",
] + [f"https://www.revenue-growth.ai/insights/{p}/" for p in POSTS]

errors = []


def err(msg):
    errors.append(msg)


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ld = []
        self._in_ld = False
        self._buf = []
        self.noindex = False
        self.has_html = False
        self.has_title = False
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.has_html = True
        if tag == "title":
            self._in_title = True
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self._in_ld = True
            self._buf = []
        if tag == "meta" and (a.get("name") or "").lower() in ("robots", "googlebot"):
            if "noindex" in (a.get("content") or "").lower():
                self.noindex = True

    def handle_endtag(self, tag):
        if tag == "script" and self._in_ld:
            self._in_ld = False
            self.ld.append("".join(self._buf))
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_ld:
            self._buf.append(data)
        if self._in_title and data.strip():
            self.has_title = True


def walk_text_files():
    for base, _dirs, files in os.walk(DIST):
        for f in files:
            path = os.path.join(base, f)
            ext = os.path.splitext(f)[1].lower()
            if f in ("_headers", "_redirects") or ext in TEXT_EXT:
                yield path


def main():
    if not os.path.isdir(DIST):
        print("site-check: dist/ is missing; run npm run build first")
        return 1

    for rel in REQUIRED:
        p = os.path.join(DIST, rel)
        if not os.path.isfile(p):
            err(f"missing required file: dist/{rel}")
        elif os.path.getsize(p) == 0:
            err(f"empty required file: dist/{rel}")

    for rel in RETIRED_OUTPUTS:
        if os.path.exists(os.path.join(DIST, rel)):
            err(f"retired file still built: dist/{rel}")

    html_count = 0
    ld_count = 0
    for path in walk_text_files():
        rel = os.path.relpath(path, DIST)
        try:
            text = open(path, encoding="utf-8").read()
        except UnicodeDecodeError:
            continue
        low = text.lower()

        if "[booking_url]" in low:
            err(f"{rel}: [BOOKING_URL] placeholder remains")
        for tok in RETIRED_TOKENS:
            if tok.lower() in low:
                err(f"{rel}: retired v2.0 token {tok}")
        for phrase in BANNED_PHRASES:
            # _redirects must name the retired /how-we-run URL as a 301 source.
            if phrase == "/how-we-run" and rel == "_redirects":
                continue
            if phrase.lower() in low:
                err(f"{rel}: banned phrase '{phrase}'")
        for name in BOT_NAMES:
            if re.search(r"\b" + re.escape(name) + r"\b", text):
                err(f"{rel}: internal bot name '{name}'")

        if path.endswith(".html"):
            html_count += 1
            parser = PageParser()
            try:
                parser.feed(text)
                parser.close()
            except Exception as exc:  # noqa: BLE001
                err(f"{rel}: HTML parse error: {exc}")
                continue
            if not parser.has_html:
                err(f"{rel}: missing <html> element")
            if not parser.has_title:
                err(f"{rel}: missing <title>")
            if parser._in_ld:
                err(f"{rel}: unclosed JSON-LD script block")
            for i, block in enumerate(parser.ld):
                ld_count += 1
                try:
                    json.loads(block)
                except json.JSONDecodeError as exc:
                    err(f"{rel}: JSON-LD block {i + 1} invalid: {exc}")
            if parser.noindex and rel != "404.html":
                err(f"{rel}: noindex on a non-404 page")
            if rel == "index.html" and 'id="book-a-working-session"' not in text:
                err("index.html: missing #book-a-working-session booking section")
            if rel == "index.html" and "formspree.io/f/xaqgzqpe" not in text:
                err("index.html: booking form is not wired to Formspree")
            if rel != "404.html" and "#book-a-working-session" not in text:
                err(f"{rel}: no booking CTA to #book-a-working-session")

    # Sitemaps
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    try:
        idx = ET.parse(os.path.join(DIST, "sitemap-index.xml")).getroot()
        children = [e.text or "" for e in idx.findall("s:sitemap/s:loc", ns)]
        if not any(c.endswith("/sitemap-0.xml") for c in children):
            err("sitemap-index.xml does not reference sitemap-0.xml")
    except (ET.ParseError, OSError) as exc:
        err(f"sitemap-index.xml invalid: {exc}")
    try:
        sm = ET.parse(os.path.join(DIST, "sitemap-0.xml")).getroot()
        entries = {}
        for u in sm.findall("s:url", ns):
            loc = (u.findtext("s:loc", default="", namespaces=ns) or "").strip()
            entries[loc] = (u.findtext("s:lastmod", default="", namespaces=ns) or "").strip()
        for url in SITEMAP_URLS:
            if url not in entries:
                err(f"sitemap-0.xml missing {url}")
            elif not entries[url]:
                err(f"sitemap-0.xml has no lastmod for {url}")
        for loc in entries:
            if "/404" in loc:
                err(f"sitemap-0.xml lists the 404 page: {loc}")
            if any(x in loc for x in ("how-we-run", "guide.html", "forecast-accuracy", "churn-prediction", "lead-routing")):
                err(f"sitemap-0.xml lists a retired URL: {loc}")
    except (ET.ParseError, OSError) as exc:
        err(f"sitemap-0.xml invalid: {exc}")

    # Redirects sanity
    try:
        redirects = open(os.path.join(DIST, "_redirects"), encoding="utf-8").read()
        for rule in ["/how-we-run /platform 301", "/guide.html /platform 301", "/sitemap.xml /sitemap-index.xml 301"]:
            if rule not in redirects:
                err(f"_redirects missing rule: {rule}")
    except OSError:
        pass

    if errors:
        print(f"site-check: FAIL ({len(errors)} problem(s))")
        for e in errors:
            print("  - " + e)
        return 1
    print(f"site-check: PASS ({html_count} HTML files, {ld_count} JSON-LD blocks, {len(REQUIRED)} required files present)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
