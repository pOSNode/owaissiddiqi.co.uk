"""Stamp the shared header and footer into every page, version the CSS links, add SEO tags and structured data,
and rebuild sitemap.xml and robots.txt.

Edit _build/header.html, _build/footer.html or NAV below, then run from the repo root:

    python3 _build/build.py

GitHub Pages serves the files as they are, so commit the pages this changes.
The _build folder starts with an underscore, so it is never published.
"""
import hashlib
import html
import json
import re
import subprocess
from urllib.parse import quote
from xml.sax.saxutils import escape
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
        if rel.name == "index.html":
            url = url[: -len("index.html")]
        yield f, quote(url)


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


TODAY = datetime.now(timezone.utc).date().isoformat()


def changed_since_commit(f):
    """True if the file has uncommitted changes or is not tracked yet."""
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", str(f)], cwd=ROOT, capture_output=True).returncode == 0
    if not tracked:
        return True
    return subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(f)], cwd=ROOT).returncode != 0


def last_modified(f):
    """Day the page last changed. A page edited but not yet committed counts as today,
    so building before a commit gives the same date the commit will."""
    if changed_since_commit(f):
        return TODAY
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(f)], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return out or TODAY


# Pages that should not appear in search results
NOINDEX = {"/404.html", "/Quiz/game.html", "/Quiz/end.html", "/Quiz/highscores.html"}

PERSON = {
    "@type": "Person",
    "@id": SITE + "/#owais",
    "name": "Owais Siddiqi",
    "url": SITE + "/",
    "image": SITE + "/img/og-card.jpg",
    "jobTitle": "Data Scientist",
    "description": "Data scientist in bioinformatics and computational biology, building machine learning models and sequencing pipelines for genomic, proteomic and clinical data.",
    "sameAs": ["https://www.linkedin.com/in/owaissidd/", "https://github.com/pOSNode"],
    "alumniOf": [
        {"@type": "CollegeOrUniversity", "name": "Imperial College London"},
        {"@type": "CollegeOrUniversity", "name": "Queen Mary University of London"},
    ],
    "knowsAbout": ["Bioinformatics", "Computational biology", "Machine learning", "RNA-seq",
                   "Next-generation sequencing", "Nextflow", "Python", "Liquid biopsy", "Cancer vaccines"],
    "address": {"@type": "PostalAddress", "addressLocality": "London", "addressCountry": "GB"},
}
LD_RE = re.compile(r'\n?<script type="application/ld\+json" data-build>.*?</script>', re.S)


def git_date(f, first=False):
    """First-published or last-modified day for a page, from git."""
    if not first:
        return last_modified(f)
    out = subprocess.run(["git", "log", "--diff-filter=A", "--follow", "--format=%cs", "--", str(f)],
                         cwd=ROOT, capture_output=True, text=True).stdout.strip().splitlines()
    return out[-1] if out else TODAY


def meta(page, prop):
    m = re.search(r'<meta (?:name|property)="' + re.escape(prop) + r'" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else ""


def card_dates():
    """Publish date of each post, as shown on its card on the blog page."""
    blog = (ROOT / "Blogs/index.html").read_text()
    dates = {}
    for card in blog.split('<div class="col-md-6 col-lg-4 post')[1:]:
        d = re.search(r'<time datetime="([^"]*)"', card)
        h = re.search(r'href="(/Blogs/[^"]+/)"', card)
        if d and h:
            dates[h.group(1)] = d.group(1)
    return dates


CARD_DATES = card_dates()


def structured_data(f, url, page):
    """JSON-LD describing the page: who Owais is, and each blog post as an article."""
    if url == "/":
        graph = [{"@type": "WebSite", "@id": SITE + "/#site", "url": SITE + "/", "name": "Owais Siddiqi",
                  "publisher": {"@id": PERSON["@id"]}, "inLanguage": "en-GB"}, PERSON]
    elif url in ("/CV/", "/Experience/", "/Work/"):
        graph = [{"@type": "ProfilePage", "url": SITE + url, "name": meta(page, "og:title"),
                  "mainEntity": {"@id": PERSON["@id"]}}, PERSON]
    elif url.startswith("/Blogs/") and url != "/Blogs/":
        graph = [{"@type": "BlogPosting", "headline": meta(page, "og:title"), "description": meta(page, "description"),
                  "image": meta(page, "og:image"), "url": SITE + url, "mainEntityOfPage": SITE + url,
                  "datePublished": CARD_DATES.get(url, git_date(f, first=True)),
                  "dateModified": max(CARD_DATES.get(url, ""), git_date(f)),
                  "author": {"@id": PERSON["@id"]}, "inLanguage": "en-GB"}, PERSON]
    else:
        return ""
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return '\n<script type="application/ld+json" data-build>\n' + data.replace("</", "<\\/") + "\n</script>"


def seo(f, url, page):
    """Canonical link, noindex where needed, and structured data."""
    if url in NOINDEX:
        if 'name="robots"' not in page:
            page = page.replace("</title>", '</title>\n<meta name="robots" content="noindex">', 1)
    else:
        tag = f'<link rel="canonical" href="{SITE}{url}">'
        if 'rel="canonical"' in page:
            page = re.sub(r'<link rel="canonical" href="[^"]*">', lambda _: tag, page, count=1)
        else:
            page = page.replace("</title>", "</title>\n" + tag, 1)
        page = re.sub(r'<meta property="og:url" content="[^"]*">',
                      lambda _: f'<meta property="og:url" content="{SITE}{url}">', page, count=1)
    page = re.sub(r"\n+</head>", "\n</head>", LD_RE.sub("", page), count=1)
    ld = structured_data(f, url, page) if url not in NOINDEX else ""
    return page.replace("\n</head>", ld + "\n</head>", 1) if ld else page


def css_versions():
    """Short content hash per stylesheet, so browsers refetch a file when it changes."""
    return {c.name: hashlib.sha1(c.read_bytes()).hexdigest()[:8] for c in (ROOT / "css").glob("*.css")}


def js_versions():
    return {j.name: hashlib.sha1(j.read_bytes()).hexdigest()[:8] for j in (ROOT / "js").glob("*.js")}


JS_LINK_RE = re.compile(r'src="/js/([a-z0-9_-]+\.js)(\?v=[^"]*)?"')


CSS_LINK_RE = re.compile(r'href="/css/([a-z0-9_-]+\.css)(\?v=[^"]*)?"')


def build():
    versions = css_versions()
    jsv = js_versions()
    header = (ROOT / "_build/header.html").read_text().rstrip("\n")
    footer = (ROOT / "_build/footer.html").read_text().rstrip("\n")
    changed, entries = [], []
    for f, url in pages():
        html = f.read_text()
        if not HEADER_RE.search(html) or not FOOTER_RE.search(html):
            print(f"  warning: {url} has no shared header or footer, so it was skipped")
            continue
        new = HEADER_RE.sub(lambda _: header.replace("{{NAV}}", nav_html(url)), html, count=1)
        new = FOOTER_RE.sub(lambda _: footer, new, count=1)
        new = CSS_LINK_RE.sub(lambda m: f'href="/css/{m.group(1)}?v={versions.get(m.group(1), "1")}"', new)
        new = JS_LINK_RE.sub(lambda m: f'src="/js/{m.group(1)}?v={jsv.get(m.group(1), "1")}"', new)
        new = seo(f, url, new)
        if new != html:
            f.write_text(new)
            changed.append(url)
        if url.endswith("/") and 'name="robots" content="noindex"' not in new:
            depth = url.strip("/").count("/") + (1 if url != "/" else 0)
            priority = "1.00" if url == "/" else ("0.80" if depth == 1 else "0.64")
            entries.append((url, last_modified(f), priority))
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, mod, pr in entries:
        xml += ["<url>", f"  <loc>{escape(SITE + url)}</loc>", f"  <lastmod>{mod}</lastmod>", f"  <priority>{pr}</priority>", "</url>"]
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Updated {len(changed)} page(s); sitemap has {len(entries)} URLs.")
    for u in changed:
        print("  ", u)


if __name__ == "__main__":
    build()
