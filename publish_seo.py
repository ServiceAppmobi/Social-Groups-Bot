#!/usr/bin/env python3
"""Build ServiceApp landing + Docs SEO pages and write sitemap/robots/report.

Landing pages (generate_landing.py) already carry canonical, hreflang,
Open Graph, Twitter and JSON-LD metadata, so this publisher does not
post-process HTML and no longer injects /nr-browser.js (the file was never
copied into _site, so every enriched page referenced a missing script).
It merges landing URLs from _site/landing-manifest.json with the existing
Docs SEO URLs (generate_docs_seo.py, unchanged) into one absolute sitemap.

Deterministic and free: no AI provider, no Serper/Qwen, and the Docs
live-suggestion search stays off unless DOCS_SEO_LIVE_SEARCH=1 is set
explicitly by the workflow (default in deploy-pages.yml is now "0").
"""
from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
DEFAULT_BASE = "https://www.serviceapp.mobi"


def main() -> int:
    os.chdir(ROOT)
    import generate_landing
    generate_landing.main()
    base = (os.getenv("SERVICEAPP_LANDING_PUBLIC_BASE_URL") or DEFAULT_BASE).rstrip("/")

    manifest = json.loads((SITE / "landing-manifest.json").read_text(encoding="utf-8"))
    landing_pages = manifest["pages"]
    landing_urls = [f"{base}/{p['path']}" for p in landing_pages]

    from generate_docs_seo import generate_docs_seo
    docs_result = generate_docs_seo(base)
    docs_urls = list(docs_result["indexable_urls"])

    urls = list(dict.fromkeys(landing_urls + docs_urls + [
        "https://docs.serviceapp.mobi/", "https://serviceapp.mobi/", f"{base}/"]))
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap.extend(f"<url><loc>{escape(u)}</loc></url>" for u in urls)
    sitemap.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")

    by_kind_country = Counter((p["kind"], p["country"]) for p in landing_pages)
    lines = ["# ServiceApp SEO Publisher", "",
             f"- Landing pages: {len(landing_pages)}",
             f"- Docs SEO/FAQ/Smart-Links pages: {len(docs_urls)}",
             f"- Docs Smart Link redirects (not in sitemap): {len(docs_result['redirect_urls'])}",
             f"- Sitemap URLs: {len(urls)}",
             f"- Public base URL: {base}", "", "## Landing pages by kind/country", ""]
    lines += [f"- {kind} {cc}: {n}" for (kind, cc), n in sorted(by_kind_country.items())]
    lines += ["", "- Canonical/hreflang/OG/JSON-LD are emitted by generate_landing.py.",
              "- This build does not verify Google indexing, rankings, analytics or conversions.",
              "- Deploying _site to GitHub Pages does not update www.serviceapp.mobi; "
              "canonicals point at www, so the same _site must be published to the www host "
              "(S3/CloudFront) for the new pages to exist at their canonical URLs."]
    (SITE / "seo-publisher-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SEO Publisher complete: {len(landing_pages)} landing pages, "
          f"{len(docs_urls)} Docs pages, {len(urls)} sitemap URLs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
