"""Stamp the shared header and footer into every page, version the CSS links, and rebuild sitemap.xml.

Edit _build/header.html, _build/footer.html or NAV below, then run from the repo root:

    python3 _build/build.py

GitHub Pages serves the files as they are, so commit the pages this changes.
The _build folder starts with an underscore, so it is never published.
"""
import hashlib
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://owaissiddiqi.co.uk"

# (label, link, path prefixes that belong to this section)
NAV = [
    ("Home", "/", ["/"]),
    ("Blog", "/Blogs/", ["/Blogs/"]),
    ("Projects", "/Projects/", ["/Projects/"]),
    ("Learn", "/Learn/", ["/Learn/", "/Quiz/", "/FlashCards/"]),
    ("CV", "/CV/", ["/CV/", "/Experience/"]),
    ("Work with me", "/Work/", ["/Work/"]),
]

HEADER_RE = re.compile(r'<header class="sticky-top">.*?</header>', re.S)
FOOTER_RE = re.compile(r'<footer class="site-foot">.*?</footer>', re.S)


def pages():
    """Every published HTML page, as (file, url path)."""
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT)
        if any(part.startswith((".", "_")) for part in rel.parts):
            continue
        url = "/" + rel.as_posix()
        url = url[: -len("index.html")] if url.endswith("index.html") else url
        yield f, url


def nav_html(url):
    items = []
    for label, href, prefixes in NAV:
        if href == "/":
            here = "page" if url == "/" else None
        else:
            here = "page" if url == href else ("true" if any(url.startswith(p) for p in prefixes) else None)
        current = f' aria-current="{here}"' if here else ""
        cls = "nav-link ul nav-cta" if href == "/Work/" else "nav-link ul"
        items.append(f'        <li class="nav-item"><a class="{cls}" href="{href}"{current}>{label}</a></li>')
    return "\n".join(items)


def last_modified(f):
    out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", str(f)], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return out or datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def css_versions():
    """Short content hash per stylesheet, so browsers refetch a file when it changes."""
    return {c.name: hashlib.sha1(c.read_bytes()).hexdigest()[:8] for c in (ROOT / "css").glob("*.css")}


CSS_LINK_RE = re.compile(r'href="/css/([a-z0-9_-]+\.css)(\?v=[^"]*)?"')


def build():
    versions = css_versions()
    header = (ROOT / "_build/header.html").read_text().rstrip("\n")
    footer = (ROOT / "_build/footer.html").read_text().rstrip("\n")
    changed, entries = [], []
    for f, url in pages():
        html = f.read_text()
        if not HEADER_RE.search(html) or not FOOTER_RE.search(html):
            continue
        new = HEADER_RE.sub(lambda _: header.replace("{{NAV}}", nav_html(url)), html, count=1)
        new = FOOTER_RE.sub(lambda _: footer, new, count=1)
        new = CSS_LINK_RE.sub(lambda m: f'href="/css/{m.group(1)}?v={versions.get(m.group(1), "1")}"', new)
        if new != html:
            f.write_text(new)
            changed.append(url)
        if url.endswith("/") and 'name="robots" content="noindex"' not in new:
            depth = url.strip("/").count("/") + (1 if url != "/" else 0)
            priority = "1.00" if url == "/" else ("0.80" if depth == 1 else "0.64")
            entries.append((url, last_modified(f), priority))
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, mod, pr in entries:
        xml += ["<url>", f"  <loc>{SITE}{url}</loc>", f"  <lastmod>{mod}</lastmod>", f"  <priority>{pr}</priority>", "</url>"]
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n")
    print(f"Updated {len(changed)} page(s); sitemap has {len(entries)} URLs.")
    for u in changed:
        print("  ", u)


if __name__ == "__main__":
    build()
