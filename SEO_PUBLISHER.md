# ServiceApp SEO Publisher

This extends the existing generate_landing.py and the existing GitHub Pages deployment; it does not create a second landing-page system.

## Build behavior
- Runs the existing 175-page BR/MX generator.
- Adds canonical URLs, Open Graph and Twitter metadata, and WebPage JSON-LD.
- Rebuilds sitemap.xml with absolute URLs (the previous generator emitted relative sitemap paths).
- Writes robots.txt with an explicit sitemap URL and a build report.
- Preserves the existing visual layout and copy.

## Configuration
Optional repository Actions variable:
- SERVICEAPP_LANDING_PUBLIC_BASE_URL — public GitHub Pages base URL, defaulting to https://serviceappmobi.github.io/Social-Groups-Bot.

The deploy workflow continues to deploy the same _site directory. This is a build-time SEO enhancement, not proof of Google indexing or ranking.
