#!/usr/bin/env python3
"""Google Search-driven landing page generator for ServiceApp Docs (ES South America & PT-BR Brazil).

Discovers real Google Autocomplete search queries for:
- Spanish (South America): Presupuesto + Garantía + Manual de Uso
- Portuguese (Brazil): Orçamento + Garantia + Manual de Uso

Combines curated high-intent search queries with live Google Autocomplete
suggestions (when DOCS_SEO_LIVE_SEARCH=1), generates indexable SEO landing
pages under `_site/docs/buscar/<slug>/` (ES) and `_site/docs/br/buscar/<slug>/`
(PT-BR) plus a search hub at `_site/docs/buscar/`, and directs all traffic to
https://docs.serviceapp.mobi/ with UTM tracking.

Zero external dependencies (Python 3.9+ stdlib only).
"""
from __future__ import annotations

import html
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
DOCS_SITE = SITE / "docs"
DOCS_APP_URL = "https://docs.serviceapp.mobi/"
DEFAULT_BASE = "https://serviceappmobi.github.io/Social-Groups-Bot"

AUTOCOMPLETE_URL = "https://suggestqueries.google.com/complete/search"

CURATED_ES_QUERIES = [
    "modelo de presupuesto con garantia",
    "presupuesto garantia y manual de uso",
    "modelo de presupuesto de trabajo pdf",
    "certificado de garantia de servicio tecnico",
    "acta de entrega y conformidad de trabajo",
    "modelo de presupuesto aire acondicionado",
    "modelo de presupuesto electricista",
    "modelo de presupuesto plomeria y fontaneria",
    "modelo de presupuesto albanileria y reforma",
    "modelo de presupuesto taller mecanico",
    "modelo de presupuesto instalacion de gas",
    "modelo de presupuesto energia solar",
    "modelo de presupuesto camaras de seguridad",
    "modelo de presupuesto carpinteria y muebles",
    "modelo de presupuesto herreria y vidrieria",
    "manual de uso y mantenimiento para clientes",
    "como hacer un presupuesto profesional para clientes",
    "certificado de garantia de instalacion pdf",
]

CURATED_PT_QUERIES = [
    "modelo de orcamento com garantia",
    "orcamento garantia e manual de uso",
    "modelo de orcamento de servicos pdf",
    "termo de garantia de prestacao de servico",
    "termo de entrega de servico prestado",
    "modelo de orcamento ar condicionado",
    "modelo de orcamento eletricista",
    "modelo de orcamento encanador",
    "modelo de orcamento pedreiro e reforma",
    "modelo de orcamento oficina mecanica",
    "modelo de orcamento instalacao de gas",
    "modelo de orcamento energia solar",
    "modelo de orcamento cameras e alarmes",
    "modelo de orcamento marcenaria e moveis",
    "termo de garantia assistencia tecnica celular",
    "manual de uso e manutencao para cliente",
    "como fazer orcamento profissional para cliente",
    "certificado de garantia de servico pdf",
]

LIVE_SEEDS = [
    ("es", "es-419", "ar", "modelo de presupuesto "),
    ("es", "es-419", "co", "presupuesto de trabajo "),
    ("es", "es-419", "cl", "modelo de presupuesto servicio "),
    ("es", "es-419", "pe", "certificado de garantia servicio "),
    ("es", "es-419", "ar", "acta de entrega de trabajo "),
    ("es", "es-419", "co", "manual de uso y mantenimiento "),
    ("pt", "pt-BR", "br", "modelo de orcamento "),
    ("pt", "pt-BR", "br", "termo de garantia de servico "),
    ("pt", "pt-BR", "br", "orcamento de servicos "),
    ("pt", "pt-BR", "br", "termo de entrega de servico "),
    ("pt", "pt-BR", "br", "manual de uso e manutencao "),
]

RELEVANT_TERMS = (
    "presupuesto", "garantia", "manual", "acta", "entrega", "servicio",
    "trabajo", "obra", "instalacion", "tecnico", "reforma", "mantenimiento",
    "orcamento", "termo", "servico", "manutencao", "instalacao", "cliente",
    "eletric", "electric", "plomer", "encanador", "aire", "ar condicionado",
    "mecanico", "oficina", "pintura", "pedreiro", "albanil", "celular",
    "assistencia", "asistencia",
)

EXCLUDED_TERMS = (
    "oro 18k", "joyeria", "joalheria", "juvenil", "mobiliaria", "imovel",
    "aluguel", "banco", "credito", "prestamo", "emprestimo", "gobierno",
    "familiar", "personal mensual", "viamar", "senai", "enem", "concurso",
)

SEARCH_CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#F6F8FC;color:#0F2A44;line-height:1.55}
a{color:#2563EB}
.wrap{max-width:980px;margin:0 auto;padding:0 16px}
header{background:#0F2A44;color:#fff;padding:24px 0}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:14px;letter-spacing:.08em}
.badge{background:#2563EB;color:#fff;padding:4px 10px;border-radius:8px;font-size:12px}
.pill{background:rgba(255,255,255,.15);color:#fff;padding:4px 10px;border-radius:999px;font-size:12px}
h1{font-size:clamp(1.6rem,4.4vw,2.4rem);line-height:1.12;margin:14px 0 8px}
.sub{color:#DBEAFE;max-width:700px;margin:0 0 18px;font-size:15px}
.cta-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.btn{display:inline-block;padding:13px 20px;border-radius:12px;font-weight:800;text-decoration:none;font-size:14px}
.btn-primary{background:#2563EB;color:#fff}
.btn-light{background:#fff;color:#0F2A44}
main{padding:24px 0 48px}
.card{background:#fff;border:1px solid #CBD8EE;border-radius:20px;padding:20px;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.tile{display:block;text-decoration:none;background:#fff;border:1px solid #CBD8EE;border-radius:14px;padding:14px;color:#0F2A44}
.tile:hover{border-color:#2563EB}
.tile strong{display:block;font-size:14.5px;margin-bottom:4px}
.tile span{font-size:12px;color:#52657F}
.highlight{background:#DBEAFE;border-radius:14px;padding:14px;margin:14px 0}
.faq-item{border-top:1px solid #E2E8F0;padding:12px 0}
.faq-item:first-child{border-top:0}
.faq-item h3{margin:0 0 6px;font-size:16px}
.faq-item p{margin:0;color:#334155;font-size:14px}
.price-box{background:#0F2A44;color:#fff;border-radius:16px;padding:18px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}
nav.crumbs{font-size:12px;margin-bottom:12px;color:#52657F}
nav.crumbs a{color:#2563EB;text-decoration:none}
footer{border-top:1px solid #CBD8EE;padding:22px 0;text-align:center;font-size:12px;color:#52657F}
"""


def _esc(val: str) -> str:
    return html.escape(str(val or ""), quote=True)


def normalize_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_only).strip()


def slugify_query(query: str) -> str:
    norm = normalize_text(query)
    slug = re.sub(r"[^a-z0-9]+", "-", norm).strip("-")
    return slug[:80].rstrip("-")


def is_relevant_query(query: str) -> bool:
    norm = normalize_text(query)
    if len(norm) < 12 or len(norm) > 85:
        return False
    if any(bad in norm for bad in EXCLUDED_TERMS):
        return False
    return any(good in norm for good in RELEVANT_TERMS)


def fetch_google_suggestions(hl: str, gl: str, seed: str, timeout: float = 4.0) -> list[str]:
    params = urllib.parse.urlencode({"client": "firefox", "hl": hl, "gl": gl, "q": seed})
    url = f"{AUTOCOMPLETE_URL}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ServiceAppDocsSEO/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(payload, list) and len(payload) >= 2 and isinstance(payload[1], list):
            return [str(item).strip() for item in payload[1] if isinstance(item, str) and item.strip()]
    except Exception:
        return []
    return []


def collect_search_queries(live_search: bool = False, max_per_lang: int = 36) -> dict[str, list[dict]]:
    buckets: dict[str, dict[str, dict]] = {"es": {}, "pt": {}}

    for q in CURATED_ES_QUERIES:
        slug = slugify_query(q)
        if slug:
            buckets["es"][slug] = {"query": q, "slug": slug, "source": "curated", "region": "Sudamérica"}

    for q in CURATED_PT_QUERIES:
        slug = slugify_query(q)
        if slug:
            buckets["pt"][slug] = {"query": q, "slug": slug, "source": "curated", "region": "Brasil"}

    if live_search:
        for lang_key, hl, gl, seed in LIVE_SEEDS:
            if len(buckets[lang_key]) >= max_per_lang:
                continue
            suggestions = fetch_google_suggestions(hl=hl, gl=gl, seed=seed)
            for s in suggestions:
                if len(buckets[lang_key]) >= max_per_lang:
                    break
                if not is_relevant_query(s):
                    continue
                slug = slugify_query(s)
                if slug and slug not in buckets[lang_key]:
                    buckets[lang_key][slug] = {
                        "query": s,
                        "slug": slug,
                        "source": f"google-{gl}",
                        "region": "Brasil" if lang_key == "pt" else "Sudamérica",
                    }

    return {
        "es": list(buckets["es"].values())[:max_per_lang],
        "pt": list(buckets["pt"].values())[:max_per_lang],
    }


def _cta_url(lang_key: str, slug: str) -> str:
    params = urllib.parse.urlencode(
        {
            "utm_source": "google-search-landing",
            "utm_medium": "organic",
            "utm_campaign": f"docs-search-{lang_key}",
            "utm_content": slug,
        }
    )
    return f"{DOCS_APP_URL}?{params}"


def _render_html(
    *,
    lang_attr: str,
    title: str,
    description: str,
    canonical: str,
    json_ld: list[dict],
    body_html: str,
) -> str:
    schemas = "\n".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in json_ld
    )
    return f"""<!doctype html>
<html lang="{_esc(lang_attr)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{_esc(title)}</title>
  <meta name="description" content="{_esc(description)}">
  <link rel="canonical" href="{_esc(canonical)}">
  <link rel="icon" type="image/png" href="https://docs.serviceapp.mobi/favicon.png">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{_esc(title)}">
  <meta property="og:description" content="{_esc(description)}">
  <meta property="og:url" content="{_esc(canonical)}">
  <meta property="og:image" content="https://docs.serviceapp.mobi/serviceapp-logo.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{_esc(title)}">
  <meta name="twitter:description" content="{_esc(description)}">
  {schemas}
  <style>{SEARCH_CSS}</style>
  <script defer src="/docs/nr-browser.js"></script>
</head>
<body>
{body_html}
<footer>
  <div class="wrap">
    ServiceApp Docs · <a href="{DOCS_APP_URL}">docs.serviceapp.mobi</a> · <a href="https://serviceapp.mobi/">serviceapp.mobi</a> · Sudamérica &amp; Brasil
  </div>
</footer>
</body>
</html>
"""


def _capitalize_query(q: str) -> str:
    q = q.strip()
    return q[0].upper() + q[1:] if q else q


def generate_docs_search_seo(
    base_url: str | None = None,
    live_search: bool | None = None,
) -> dict:
    base = (base_url or os.getenv("SERVICEAPP_LANDING_PUBLIC_BASE_URL") or DEFAULT_BASE).rstrip("/")
    if live_search is None:
        live_search = os.getenv("DOCS_SEO_LIVE_SEARCH", "0").strip().lower() in ("1", "true", "yes")

    queries_by_lang = collect_search_queries(live_search=live_search)
    indexable_urls: list[str] = []
    es_cards: list[str] = []
    pt_cards: list[str] = []

    for item in queries_by_lang["es"]:
        q_title = _capitalize_query(item["query"])
        slug = item["slug"]
        out_dir = DOCS_SITE / "buscar" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        canonical = f"{base}/docs/buscar/{slug}/"
        cta = _cta_url("es", slug)

        title = f"{q_title} — Presupuesto + Garantía + Manual de Uso | ServiceApp Docs"
        desc = (
            f"Generá online tu {item['query']} profesional con Presupuesto + Garantía legal + Manual de Uso "
            f"para 18 oficios en Sudamérica. Pago seguro con Stripe y envío automático por e-mail en docs.serviceapp.mobi."
        )
        faqs = [
            {
                "q": f"¿Cómo generar un {item['query']} listo para entregar al cliente?",
                "a": "Ingresá a docs.serviceapp.mobi, elegí tu país de Sudamérica y tu oficio, completá los datos del trabajo y descargá o enviá automáticamente el PDF profesional con Presupuesto + Garantía + Manual de Uso.",
            },
            {
                "q": "¿El documento incluye garantía legal y acta de entrega?",
                "a": "Sí. Incluye referencia a la ley de defensa del consumidor de cada país de Sudamérica (Argentina, Chile, Colombia, Perú, Uruguay, Ecuador, Paraguay, Bolivia y más), exclusiones claras y acta de conformidad.",
            },
            {
                "q": "¿Cuánto cuesta y cómo lo recibe el cliente?",
                "a": "Podés llenar todo el formulario gratis y pagar recién al final con Stripe (desde 2,99 USD / moneda local). El sistema envía el documento por e-mail a tu empresa y al cliente al instante.",
            },
        ]
        faq_html = "".join(
            f'<div class="faq-item"><h3>{_esc(f["q"])}</h3><p>{_esc(f["a"])}</p></div>' for f in faqs
        )
        schemas = [
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": title,
                "description": desc,
                "url": canonical,
                "inLanguage": "es-419",
                "isPartOf": {"@type": "WebSite", "name": "ServiceApp Docs", "url": DOCS_APP_URL},
            },
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                    }
                    for f in faqs
                ],
            },
        ]
        body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">SUDAMÉRICA · ES</span></div>
    <h1>{_esc(q_title)}: Presupuesto + Garantía + Manual de Uso</h1>
    <p class="sub">Creá en minutos tu paquete profesional listo para firmar y enviar al cliente en Argentina, Chile, Colombia, Perú, Uruguay y toda Sudamérica.</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{_esc(cta)}">Crear documento en docs.serviceapp.mobi →</a>
      <a class="btn btn-light" href="{_esc(base)}/docs/">Ver los 12 países y 18 oficios</a>
    </div>
  </div>
</header>
<main class="wrap">
  <nav class="crumbs"><a href="{_esc(base)}/docs/">ServiceApp Docs</a> › <a href="{_esc(base)}/docs/buscar/">Búsquedas</a> › {_esc(q_title)}</nav>
  <section class="card">
    <h2>Qué incluye tu documento profesional</h2>
    <ul>
      <li><strong>1. Presupuesto detallado:</strong> mano de obra, materiales, descuentos y total calculado automáticamente.</li>
      <li><strong>2. Garantía legal + Acta de Entrega:</strong> respaldo jurídico adaptado a la ley de defensa del consumidor de tu país en Sudamérica.</li>
      <li><strong>3. Manual de Uso y Mantenimiento:</strong> guía práctica para tu cliente que evita reclamos por mal uso.</li>
    </ul>
    <div class="highlight"><strong>18 oficios listos para usar:</strong> Aire Acondicionado, Electricista, Plomero, Refrigeración, Gasista, Energía Solar, Cámaras y Alarmas, Albañil, Carpintero, Herrería, Mecánico, Servicio Técnico, Fumigación, Belleza, Limpieza, Jardinería, Eventos y Entrenador.</div>
    <div class="price-box">
      <div><strong>Listo en 2 minutos · Envío automático por e-mail y WhatsApp</strong><br><small>Completá gratis y pagá seguro con Stripe al finalizar en docs.serviceapp.mobi.</small></div>
      <a class="btn btn-primary" href="{_esc(cta)}">Ir a docs.serviceapp.mobi →</a>
    </div>
  </section>
  <section class="card">
    <h2>Preguntas Frecuentes</h2>
    {faq_html}
  </section>
</main>"""
        (out_dir / "index.html").write_text(
            _render_html(
                lang_attr="es-419",
                title=title,
                description=desc,
                canonical=canonical,
                json_ld=schemas,
                body_html=body,
            ),
            encoding="utf-8",
        )
        indexable_urls.append(canonical)
        es_cards.append(
            f'<a class="tile" href="{_esc(canonical)}"><strong>{_esc(q_title)}</strong><span>Presupuesto + Garantía + Manual · Sudamérica</span></a>'
        )

    for item in queries_by_lang["pt"]:
        q_title = _capitalize_query(item["query"])
        slug = item["slug"]
        out_dir = DOCS_SITE / "br" / "buscar" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        canonical = f"{base}/docs/br/buscar/{slug}/"
        cta = _cta_url("pt", slug)

        title = f"{q_title} — Orçamento + Garantia + Manual de Uso (Brasil) | ServiceApp Docs"
        desc = (
            f"Gere online seu {item['query']} profissional com Orçamento + Garantia (CDC Lei 8.078/1990) + Manual de Uso "
            f"para 18 ofícios no Brasil. Pagamento via Pix ou cartão e envio automático em docs.serviceapp.mobi."
        )
        faqs = [
            {
                "q": f"Como gerar um {item['query']} pronto para enviar ao cliente no Brasil?",
                "a": "Acesse docs.serviceapp.mobi, selecione Brasil e o seu ofício, preencha os dados do serviço e libere o pacote completo com Orçamento + Garantia + Manual de Uso enviado automaticamente por e-mail e WhatsApp.",
            },
            {
                "q": "O documento segue o Código de Defesa do Consumidor (CDC)?",
                "a": "Sim. O modelo inclui referência ao Código de Defesa do Consumidor (Lei nº 8.078/1990), prazo de garantia legal de 90 dias, exclusões claras e termo de entrega para assinatura do cliente.",
            },
            {
                "q": "Aceita pagamento via Pix no Brasil?",
                "a": "Sim! Você preenche tudo gratuitamente e paga apenas no final via Pix ou cartão no Stripe Checkout (plano START R$ 14,90 ou Pacote Completo R$ 49,90).",
            },
        ]
        faq_html = "".join(
            f'<div class="faq-item"><h3>{_esc(f["q"])}</h3><p>{_esc(f["a"])}</p></div>' for f in faqs
        )
        schemas = [
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": title,
                "description": desc,
                "url": canonical,
                "inLanguage": "pt-BR",
                "isPartOf": {"@type": "WebSite", "name": "ServiceApp Docs", "url": DOCS_APP_URL},
            },
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                    }
                    for f in faqs
                ],
            },
        ]
        body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">BRASIL · PT-BR · PIX</span></div>
    <h1>{_esc(q_title)}: Orçamento + Garantia + Manual de Uso</h1>
    <p class="sub">Gere em minutos seu documento profissional pronto para assinar e enviar ao cliente em todo o Brasil (São Paulo, Rio de Janeiro, Belo Horizonte, Curitiba, Porto Alegre e mais).</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{_esc(cta)}">Criar documento em docs.serviceapp.mobi →</a>
      <a class="btn btn-light" href="{_esc(base)}/docs/br/">Ver os 18 ofícios no Brasil</a>
    </div>
  </div>
</header>
<main class="wrap">
  <nav class="crumbs"><a href="{_esc(base)}/docs/">ServiceApp Docs</a> › <a href="{_esc(base)}/docs/br/">Brasil</a> › <a href="{_esc(base)}/docs/buscar/">Buscas</a> › {_esc(q_title)}</nav>
  <section class="card">
    <h2>O que está incluído no pacote profissional</h2>
    <ul>
      <li><strong>1. Orçamento detalhado:</strong> mão de obra, materiais, descontos e valor total calculado automaticamente.</li>
      <li><strong>2. Garantia + Termo de Entrega:</strong> respaldo baseado no Código de Defesa do Consumidor (Lei nº 8.078/1990).</li>
      <li><strong>3. Manual de Uso e Manutenção:</strong> orientações claras para o cliente evitar mau uso e retrabalho.</li>
    </ul>
    <div class="highlight"><strong>18 ofícios prontos no Brasil:</strong> Ar-Condicionado, Eletricista, Encanador, Refrigeração, Gás, Energia Solar, Câmeras e Alarmes, Pedreiro e Reforma, Marcenaria, Serralheria, Mecânico, Assistência Técnica, Dedetização, Beleza, Limpeza, Jardinagem, Eventos e Personal Trainer.</div>
    <div class="price-box">
      <div><strong>START: R$ 14,90 · COMPLETO (3 docs): R$ 49,90</strong><br><small>Pagamento via Pix ou cartão no Stripe Checkout com envio automático em docs.serviceapp.mobi.</small></div>
      <a class="btn btn-primary" href="{_esc(cta)}">Ir para docs.serviceapp.mobi →</a>
    </div>
  </section>
  <section class="card">
    <h2>Perguntas Frequentes (FAQ)</h2>
    {faq_html}
  </section>
</main>"""
        (out_dir / "index.html").write_text(
            _render_html(
                lang_attr="pt-BR",
                title=title,
                description=desc,
                canonical=canonical,
                json_ld=schemas,
                body_html=body,
            ),
            encoding="utf-8",
        )
        indexable_urls.append(canonical)
        pt_cards.append(
            f'<a class="tile" href="{_esc(canonical)}"><strong>{_esc(q_title)}</strong><span>Orçamento + Garantia + Manual · Brasil (Pix)</span></a>'
        )

    hub_dir = DOCS_SITE / "buscar"
    hub_dir.mkdir(parents=True, exist_ok=True)
    hub_canonical = f"{base}/docs/buscar/"
    hub_title = "Buscador de Plantillas — Presupuesto + Garantía + Manual de Uso (Sudamérica & Brasil) | ServiceApp Docs"
    hub_desc = (
        "Landing pages generadas según búsquedas reales de Google en español (Sudamérica) y portugués (Brasil) "
        "para Presupuesto + Garantía + Manual de Uso con acceso directo a docs.serviceapp.mobi."
    )
    hub_body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">GOOGLE SEARCH LANDINGS · ES &amp; PT-BR</span></div>
    <h1>Presupuesto + Garantía + Manual de Uso — Guías por Búsqueda</h1>
    <p class="sub">Páginas especializadas en español (Sudamérica) y portugués (Brasil) creadas según las búsquedas más frecuentes en Google, con acceso directo a docs.serviceapp.mobi.</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{_esc(_cta_url('es', 'search-hub'))}">Abrir docs.serviceapp.mobi →</a>
      <a class="btn btn-light" href="{_esc(base)}/docs/">Ver los 12 países</a>
    </div>
  </div>
</header>
<main class="wrap">
  <section class="card">
    <h2>Español — Sudamérica ({len(es_cards)} guías)</h2>
    <div class="grid">{"".join(es_cards)}</div>
  </section>
  <section class="card">
    <h2>Português — Brasil ({len(pt_cards)} guias)</h2>
    <div class="grid">{"".join(pt_cards)}</div>
  </section>
</main>"""
    hub_schemas = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": hub_title,
            "description": hub_desc,
            "url": hub_canonical,
            "inLanguage": "es-419",
        }
    ]
    (hub_dir / "index.html").write_text(
        _render_html(
            lang_attr="es-419",
            title=hub_title,
            description=hub_desc,
            canonical=hub_canonical,
            json_ld=hub_schemas,
            body_html=hub_body,
        ),
        encoding="utf-8",
    )
    indexable_urls.append(hub_canonical)

    return {
        "indexable_urls": indexable_urls,
        "es_count": len(queries_by_lang["es"]),
        "pt_count": len(queries_by_lang["pt"]),
        "live_search": live_search,
    }


if __name__ == "__main__":
    result = generate_docs_search_seo()
    print(
        f"Generated Docs Search SEO: {result['es_count']} ES + {result['pt_count']} PT-BR "
        f"+ 1 hub = {len(result['indexable_urls'])} pages (live_search={result['live_search']})."
    )
