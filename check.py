#!/usr/bin/env python3
"""Check-script voor de one-pager van Zink en Koper Werken Stijn.

Verifieert de done-when-criteria statisch (geen browser in de sandbox):
secties renderen, nav-anchors resolvable, geen externe resources behalve
Google Fonts, placeholder-markering, responsive-metadata en CTA-knop.

Gebruik: python3 check.py
Exit-code 0 = alle checks groen, 1 = minstens één check gefaald.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(ROOT, "index.html")
CSS = os.path.join(ROOT, "style.css")

ALLOWED_EXTERNAL = ("fonts.googleapis.com", "fonts.gstatic.com")
REQUIRED_IDS = ["hero", "diensten", "over", "faq", "contact"]
ALLOWED_DATA_SECTIONS = {
    "hero", "services", "reviews", "about", "faq", "contact",
    "page-header", "text", "team", "pricing", "gallery", "cta",
    "posts", "form", "map",
}

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


class PageParser(HTMLParser):
    VOID = {"meta", "link", "br", "img", "hr", "input", "source", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.ids = set()
        self.nav_hrefs = []
        self.all_hrefs = []
        self.imgs = []
        self.scripts_src = []
        self.stylesheets = []
        self.h1_count = 0
        self.title = ""
        self._in_title = False
        self.lang = None
        self.has_viewport = False
        self.data_sections = []
        self.cta_hrefs = []
        self.nav_toggle = False
        self.has_header = False
        self.has_footer = False
        self.has_main = False
        self.logo_svg = False
        self.comments = []
        self.skip_link = False
        self.has_canonical = False
        self.has_description = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "meta" and a.get("name") == "viewport":
            self.has_viewport = True
        if tag == "meta" and a.get("name") == "description":
            self.has_description = True
        if tag == "link":
            rel = (a.get("rel") or "").lower()
            if "stylesheet" in rel:
                self.stylesheets.append(a.get("href", ""))
            elif "canonical" in rel:
                self.has_canonical = True
            else:
                self.all_hrefs.append(a.get("href", ""))
        if tag == "a":
            href = a.get("href", "")
            self.all_hrefs.append(href)
            if href.startswith("#"):
                self.nav_hrefs.append(href[1:])
                if href == "#main":
                    self.skip_link = True
            if href.startswith(("tel:", "mailto:")):
                self.cta_hrefs.append(href)
        if tag == "img":
            self.imgs.append((a.get("src", ""), a.get("alt"), "assets/" in a.get("src", "")))
        if tag == "script" and a.get("src"):
            self.scripts_src.append(a["src"])
        if tag == "h1":
            self.h1_count += 1
        if tag == "title":
            self._in_title = True
        if "data-section" in a:
            self.data_sections.append(a["data-section"])
        if tag == "header":
            self.has_header = True
        if tag == "footer":
            self.has_footer = True
        if tag == "main":
            self.has_main = True
        if tag == "button" and ("nav" in (a.get("class") or "")):
            self.nav_toggle = True
        if tag == "svg" and "logo" in (a.get("class") or "").lower():
            self.logo_svg = True
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"mismatch </{tag}> stack={self.stack[-3:]}")
        else:
            self.stack.pop()
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data

    def handle_comment(self, data):
        self.comments.append(data)


def main():
    html_exists = os.path.isfile(INDEX)
    css_exists = os.path.isfile(CSS)
    check("index.html bestaat", html_exists)
    check("style.css bestaat", css_exists)
    if not (html_exists and css_exists):
        report()
        return

    raw = open(INDEX, encoding="utf-8").read()
    css = open(CSS, encoding="utf-8").read()

    p = PageParser()
    p.feed(raw)
    check("HTML parseert zonder tag-mismatches", not p.errors, "; ".join(p.errors[:3]))
    check("Alle tags correct gesloten", not p.stack, str(p.stack))
    check('html heeft lang="nl"', p.lang == "nl", f"lang={p.lang}")
    check("Precies één <h1>", p.h1_count == 1, f"h1={p.h1_count}")
    check("<title> gevuld", p.title.strip() != "", repr(p.title))
    check("Viewport meta aanwezig (responsive)", p.has_viewport)
    check("Meta description aanwezig (SEO)", p.has_description)
    check("Canonical link aanwezig (SEO)", p.has_canonical)
    check("<main> aanwezig", p.has_main)
    check("<header> aanwezig", p.has_header)
    check("<footer> aanwezig", p.has_footer)
    check("Skip-link naar #main aanwezig", p.skip_link)

    check("Google Fonts geladen", any("fonts.googleapis.com" in h for h in p.all_hrefs + p.stylesheets))
    check("Lokale stylesheet style.css gekoppeld", "style.css" in p.stylesheets)

    for rid in REQUIRED_IDS:
        check(f"Sectie id=\"{rid}\" aanwezig", rid in p.ids)

    missing_anchors = [h for h in p.nav_hrefs if h and h != "main" and h not in p.ids]
    check("Alle nav-anchors resolvable naar sectie-ids", not missing_anchors, str(missing_anchors))

    bad_sections = [s for s in p.data_sections if s not in ALLOWED_DATA_SECTIONS]
    check("data-section labels uit vaste lijst", not bad_sections, str(bad_sections))

    check("CTA is tel:/mailto:-link", len(p.cta_hrefs) >= 1, str(p.cta_hrefs))
    check("Hamburger-knop aanwezig voor mobiel", p.nav_toggle)
    check("Logo SVG in header", p.logo_svg)

    no_alt = [src for src, alt, _ in p.imgs if alt is None]
    check("Elke <img> heeft een alt-tekst", not no_alt, str(no_alt))
    missing_imgs = [src for src, _, _ in p.imgs if not src.startswith(("http", "data:")) and not os.path.isfile(os.path.join(ROOT, src))]
    check("Alle lokale afbeeldingen bestaan in assets/", not missing_imgs, str(missing_imgs))

    external = []
    for ref in p.all_hrefs + p.scripts_src + [s for s in p.stylesheets] + [i[0] for i in p.imgs]:
        if ref.startswith(("http://", "https://")) and not any(dom in ref for dom in ALLOWED_EXTERNAL):
            external.append(ref)
    check("Geen externe resources behalve Google Fonts", not external, str(external))
    check("Geen externe scripts", not p.scripts_src, str(p.scripts_src))

    vervang = [c for c in p.comments if "VERVANG" in c.upper()]
    check("Placeholder-teksten gemarkeerd met VERVANG-opmerkingen (>=5)", len(vervang) >= 5, f"{len(vervang)} gevonden")
    todo = re.findall(r"TODO", css, re.IGNORECASE)
    check("Placeholder-styling gemarkeerd met TODO in CSS (>=3)", len(todo) >= 3, f"{len(todo)} gevonden")

    check(":root bevat kleurentokens", all(t in css for t in ("--color-primary", "--color-accent", "--color-bg", "--color-text")))
    check("Smooth scroll via CSS", "scroll-behavior: smooth" in css)
    check("Sticky header", "position: sticky" in css)
    check("Breakpoint rond 768px (min-width)", bool(re.search(r"min-width:\s*7[56]\dpx", css)))
    check("Breakpoint rond 1100px (min-width)", bool(re.search(r"min-width:\s*(109\d|110\d|111\d)px", css)))
    check("Aspect-ratio containers voor afbeeldingen", "aspect-ratio" in css)
    check("prefers-reduced-motion gerespecteerd", "prefers-reduced-motion" in css)

    report()


def report():
    failed = 0
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  -> {detail}" if (detail and not ok) else ""))
        failed += 0 if ok else 1
    print(f"\n{len(results) - failed}/{len(results)} checks geslaagd")
    if failed:
        print("Handmatige testlijst (browser): console schoon bij laden, nav-anchors scrollen, rendering op 360px / 768px / 1440px.")
        sys.exit(1)


if __name__ == "__main__":
    main()
