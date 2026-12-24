# ServiceApp SEO Publisher

Builds the Americas landing pages (generate_landing.py: service pages,
country hubs, AI Receptionist and Presupuesto pages for South America) plus
the existing Docs SEO pages (generate_docs_seo.py), and writes one absolute
sitemap.xml, robots.txt and seo-publisher-report.md into _site.

## Build behavior
- Deterministic and free: no AI provider, no Serper/Qwen. The Docs
  live-suggestion search is off unless DOCS_SEO_LIVE_SEARCH=1 is set.
- Landing pages carry canonical, hreflang (true language equivalents only),
  Open Graph/Twitter metadata and JSON-LD from the generator itself.
- All pre-existing BR/MX landing slugs are preserved.
- Sitemap URLs are absolute and deduplicated; robots.txt points at the
  sitemap on the public base URL.

## Configuration
Optional environment / Actions variables (verified values only):
- SERVICEAPP_LANDING_PUBLIC_BASE_URL — default https://www.serviceapp.mobi.
- SERVICEAPP_GA_MEASUREMENT_ID — GA4 ID (G-…); unset means no GA snippet.
- SERVICEAPP_WHATSAPP_PHONE_BR — verified Brazilian WhatsApp number for BR
  pages; unset means the verified +34 627 193 784 Business number is used.

## Publishing note
The deploy workflow publishes _site to GitHub Pages, but canonicals point at
www.serviceapp.mobi. The same _site must also be published to the www host
(S3/CloudFront) for pages to exist at their canonical URLs. This build does
not verify Google indexing, rankings, analytics events or conversions.
