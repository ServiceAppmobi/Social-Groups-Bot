#!/usr/bin/env python3
"""Run the existing ServiceApp landing generator and add production SEO metadata.

The existing page design and copy are preserved. Canonical URLs, Open Graph,
Twitter metadata, WebPage JSON-LD, absolute sitemap URLs and robots.txt are added.
"""
from __future__ import annotations
import json, os, re, runpy
from pathlib import Path
from xml.sax.saxutils import escape

from generate_docs_seo import generate_docs_seo

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
DEFAULT_BASE = "https://www.serviceapp.mobi"

def main() -> int:
    os.chdir(ROOT)
    runpy.run_path(str(ROOT / "generate_landing.py"), run_name="__main__")
    base = (os.getenv("SERVICEAPP_LANDING_PUBLIC_BASE_URL") or DEFAULT_BASE).rstrip("/")
    landing_root = SITE / "landing"
    pages = sorted(landing_root.glob("*/index.html"))
    sitemap_urls = []
    updated = 0
    for page in pages:
        slug = page.parent.name
        canonical = f"{base}/landing/{slug}/"
        html = page.read_text(encoding="utf-8")
        title_match = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
        desc_match = re.search(r'<meta name="description" content="(.*?)">', html, re.I | re.S)
        title = title_match.group(1).strip() if title_match else f"ServiceApp - {slug}"
        description = desc_match.group(1).strip() if desc_match else "ServiceApp local home services marketplace."
        structured = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": description,
            "url": canonical,
            "inLanguage": "pt-BR" if slug.startswith("br-") else "es-MX",
            "isPartOf": {"@type": "WebSite", "name": "ServiceApp", "url": "https://serviceapp.mobi/"},
        }
        metadata = (
            f'<link rel="canonical" href="{canonical}">\n'
            f'<meta property="og:type" content="website">\n'
            f'<meta property="og:title" content="{title}">\n'
            f'<meta property="og:description" content="{description}">\n'
            f'<meta property="og:url" content="{canonical}">\n'
            f'<meta name="twitter:card" content="summary">\n'
            f'<script type="application/ld+json">{json.dumps(structured, ensure_ascii=False)}</script>\n'
            f'<script defer src="/nr-browser.js"></script>\n'
        )
        if 'rel="canonical"' not in html:
            html = html.replace("</head>", metadata + "</head>", 1)
            page.write_text(html, encoding="utf-8")
            updated += 1
        sitemap_urls.append(canonical)

    docs_result = generate_docs_seo(base)
    sitemap_urls.extend(docs_result["indexable_urls"])

    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap.extend(f"<url><loc>{escape(url)}</loc></url>" for url in sitemap_urls)
    sitemap.append(f"<url><loc>{escape('https://docs.serviceapp.mobi/')}</loc></url>")
    sitemap.append(f"<url><loc>{escape('https://serviceapp.mobi/')}</loc></url>")
    sitemap.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    report = SITE / "seo-publisher-report.md"
    report.write_text(
        "# ServiceApp SEO Publisher\n\n"
        f"- Generated app landing pages: {len(pages)}\n"
        f"- Pages enriched with canonical/social/schema metadata: {updated}\n"
        f"- Generated ServiceApp Docs South America SEO/FAQ/Smart-Links pages: {len(docs_result['indexable_urls'])}\n"
        f"- Generated ServiceApp Docs Smart Link redirects: {len(docs_result['redirect_urls'])}\n"
        f"- Sitemap URLs: {len(sitemap_urls) + 2}\n"
        f"- Public base URL: {base}\n"
        "- Existing landing page design and copy were preserved.\n"
        "- This build does not verify Google indexing, search rankings, analytics events or conversions.\n",
        encoding="utf-8")
    print(
        f"SEO Publisher complete: {len(pages)} app pages ({updated} enriched), "
        f"{len(docs_result['indexable_urls'])} Docs SEO/FAQ/Smart-Links pages, "
        f"{len(docs_result['redirect_urls'])} Smart Link redirects."
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
