#!/usr/bin/env python3
"""Generate South America SEO landing pages, FAQ hub, and Smart Links for ServiceApp Docs.

Promotes `Presupuesto + Garantía + Manual de Uso` (and PT-BR `Orçamento + Garantia + Manual de Uso`)
across all 12 South American countries, directing traffic to https://docs.serviceapp.mobi/.
Zero external dependencies (Python 3.9+ stdlib only).
"""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
from urllib.parse import quote_plus

from generate_docs_search_seo import generate_docs_search_seo

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
DOCS_SITE = SITE / "docs"
DOCS_APP_URL = "https://docs.serviceapp.mobi/"
DEFAULT_BASE = "https://serviceappmobi.github.io/Social-Groups-Bot"

COUNTRIES = [
    {
        "slug": "ar",
        "code": "AR",
        "name": "Argentina",
        "lang": "es-AR",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Ley 24.240 — Defensa del Consumidor",
        "warranty": "Garantía legal de referencia: 6 meses para servicios y bienes nuevos.",
        "cities": "Buenos Aires, Córdoba, Rosario, Mendoza",
        "pay_note": "Pago seguro con tarjeta en Stripe Checkout.",
    },
    {
        "slug": "br",
        "code": "BR",
        "name": "Brasil",
        "lang": "pt-BR",
        "pt": True,
        "start_price": "R$ 14,90",
        "complete_price": "R$ 49,90",
        "currency": "BRL",
        "amount": "14.90",
        "law": "Código de Defesa do Consumidor — Lei nº 8.078/1990",
        "warranty": "Garantia legal de referência: 90 dias para serviços e bens duráveis.",
        "cities": "São Paulo, Rio de Janeiro, Belo Horizonte, Curitiba, Porto Alegre",
        "pay_note": "Pagamento seguro via Pix ou cartão no Stripe Checkout.",
    },
    {
        "slug": "bo",
        "code": "BO",
        "name": "Bolivia",
        "lang": "es-BO",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Ley N.º 453 — Derechos de las Usuarias y los Usuarios",
        "warranty": "Garantía por escrito según el servicio acordado y respaldo del proveedor.",
        "cities": "La Paz, Santa Cruz de la Sierra, Cochabamba",
        "pay_note": "Pago seguro con tarjeta en Stripe Checkout.",
    },
    {
        "slug": "cl",
        "code": "CL",
        "name": "Chile",
        "lang": "es-CL",
        "pt": False,
        "start_price": "1.990 CLP",
        "complete_price": "7.990 CLP",
        "currency": "CLP",
        "amount": "1990",
        "law": "Ley 19.496 — Protección de los Derechos de los Consumidores",
        "warranty": "Garantía legal de referencia: 6 meses por defecto.",
        "cities": "Santiago, Valparaíso, Concepción, Viña del Mar",
        "pay_note": "Pago en pesos chilenos (CLP) con Stripe Checkout.",
    },
    {
        "slug": "co",
        "code": "CO",
        "name": "Colombia",
        "lang": "es-CO",
        "pt": False,
        "start_price": "7.900 COP",
        "complete_price": "29.900 COP",
        "currency": "COP",
        "amount": "7900",
        "law": "Ley 1480 de 2011 — Estatuto del Consumidor",
        "warranty": "Garantía legal de referencia: 1 año por defecto.",
        "cities": "Bogotá, Medellín, Cali, Barranquilla",
        "pay_note": "Pago en pesos colombianos (COP) con Stripe Checkout.",
    },
    {
        "slug": "ec",
        "code": "EC",
        "name": "Ecuador",
        "lang": "es-EC",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Ley Orgánica de Defensa del Consumidor",
        "warranty": "Garantía documentada por escrito con acta de entrega.",
        "cities": "Quito, Guayaquil, Cuenca",
        "pay_note": "Pago en USD con Stripe Checkout.",
    },
    {
        "slug": "gy",
        "code": "GY",
        "name": "Guyana",
        "lang": "es-419",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Acuerdo escrito de garantía entre prestador y cliente",
        "warranty": "Garantía clara por escrito y acta de conformidad firmada.",
        "cities": "Georgetown, Linden, New Amsterdam",
        "pay_note": "Pago internacional seguro en USD con Stripe.",
    },
    {
        "slug": "py",
        "code": "PY",
        "name": "Paraguay",
        "lang": "es-PY",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Ley N.º 1334/1998 — De Defensa del Consumidor y del Usuario",
        "warranty": "Garantía por escrito respaldada con acta de entrega.",
        "cities": "Asunción, Ciudad del Este, Encarnación",
        "pay_note": "Pago seguro con Stripe Checkout.",
    },
    {
        "slug": "pe",
        "code": "PE",
        "name": "Perú",
        "lang": "es-PE",
        "pt": False,
        "start_price": "7,90 PEN",
        "complete_price": "29,90 PEN",
        "currency": "PEN",
        "amount": "7.90",
        "law": "Ley N.º 29571 — Código de Protección y Defensa del Consumidor",
        "warranty": "Garantía escrita con alcance, exclusiones y acta de entrega.",
        "cities": "Lima, Arequipa, Trujillo, Cusco",
        "pay_note": "Pago en soles peruanos (PEN) con Stripe Checkout.",
    },
    {
        "slug": "sr",
        "code": "SR",
        "name": "Suriname",
        "lang": "es-419",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Acuerdo escrito de garantía entre las partes",
        "warranty": "Garantía profesional documentada y manual de uso para el cliente.",
        "cities": "Paramaribo, Lelydorp",
        "pay_note": "Pago internacional en USD con Stripe Checkout.",
    },
    {
        "slug": "uy",
        "code": "UY",
        "name": "Uruguay",
        "lang": "es-UY",
        "pt": False,
        "start_price": "99 UYU",
        "complete_price": "399 UYU",
        "currency": "UYU",
        "amount": "99",
        "law": "Ley N.º 17.250 — Defensa del Consumidor",
        "warranty": "Garantía escrita y comprobante de entrega del trabajo.",
        "cities": "Montevideo, Punta del Este, Salto",
        "pay_note": "Pago en pesos uruguayos (UYU) con Stripe Checkout.",
    },
    {
        "slug": "ve",
        "code": "VE",
        "name": "Venezuela",
        "lang": "es-VE",
        "pt": False,
        "start_price": "2,99 USD",
        "complete_price": "9,99 USD",
        "currency": "USD",
        "amount": "2.99",
        "law": "Ley para la Defensa de las Personas en el Acceso a los Bienes y Servicios",
        "warranty": "Garantía documentada por escrito con condiciones claras.",
        "cities": "Caracas, Maracaibo, Valencia, Barquisimeto",
        "pay_note": "Pago en USD con Stripe Checkout.",
    },
]

PROFESSIONS = [
    {"slug": "aire-acondicionado", "es": "Aire Acondicionado", "pt": "Ar-Condicionado", "short_es": "Instalación, carga de gas y service", "short_pt": "Instalação, limpeza e manutenção"},
    {"slug": "electricista", "es": "Electricista", "pt": "Eletricista", "short_es": "Tableros, cableado e instalaciones", "short_pt": "Quadros elétricos, fiação e instalações"},
    {"slug": "plomero", "es": "Plomero / Fontanero", "pt": "Encanador", "short_es": "Agua, pérdidas, desagües y grifería", "short_pt": "Vazamentos, tubulações e hidráulica"},
    {"slug": "refrigeracion", "es": "Técnico en Refrigeración", "pt": "Técnico em Refrigeração", "short_es": "Heladeras, freezers y cámaras", "short_pt": "Geladeiras, freezers e câmaras frias"},
    {"slug": "gasista", "es": "Instalador de Gas", "pt": "Instalador de Gás", "short_es": "Calefones, cocinas y hermeticidad", "short_pt": "Aquecedores, fogões e teste de estanqueidade"},
    {"slug": "energia-solar", "es": "Instalador de Energía Solar", "pt": "Instalador de Energia Solar", "short_es": "Paneles solares y termotanques", "short_pt": "Painéis solares e aquecedores"},
    {"slug": "camaras-alarmas", "es": "Cámaras y Alarmas", "pt": "Câmeras e Alarmes", "short_es": "CCTV, portones y control de acceso", "short_pt": "CFTV, portões eletrônicos e automação"},
    {"slug": "albanil-reforma", "es": "Albañil y Reforma", "pt": "Pedreiro e Reforma", "short_es": "Obra, revoque, cerámica y baños", "short_pt": "Obras, pisos, reboco e reformas"},
    {"slug": "carpintero", "es": "Carpintero / Muebles", "pt": "Marceneiro / Móveis", "short_es": "Muebles a medida y montaje", "short_pt": "Móveis planejados e montagem"},
    {"slug": "herreria-vidrieria", "es": "Herrería / Vidriería", "pt": "Serralheria / Vidraçaria", "short_es": "Rejas, puertas, portones y vidrios", "short_pt": "Grades, portões, portas e vidros"},
    {"slug": "mecanico", "es": "Mecánico / Taller", "pt": "Mecânico / Oficina", "short_es": "Service, frenos, correa y chapa", "short_pt": "Revisão, freios, motor e funilaria"},
    {"slug": "servicio-tecnico", "es": "Servicio Técnico", "pt": "Assistência Técnica", "short_es": "Celulares, PC y electrodomésticos", "short_pt": "Celulares, notebooks e eletrodomésticos"},
    {"slug": "fumigacion-higienizacion", "es": "Fumigación / Higienización", "pt": "Dedetização / Higienização", "short_es": "Control de plagas y limpieza profunda", "short_pt": "Controle de pragas e higienização profunda"},
    {"slug": "belleza-estetica", "es": "Salón de Belleza / Barbería / Estética", "pt": "Salão de Beleza / Barbearia / Estética", "short_es": "Corte, color, uñas y tratamientos", "short_pt": "Corte, coloração e procedimentos estéticos"},
    {"slug": "limpieza-domestica", "es": "Limpieza / Empleada Doméstica", "pt": "Limpeza / Diarista", "short_es": "Limpieza de hogar, oficinas y final de obra", "short_pt": "Limpeza residencial, comercial e pós-obra"},
    {"slug": "jardineria-piscina", "es": "Jardinería / Piscina", "pt": "Jardinagem / Piscina", "short_es": "Césped, poda, riego y mantenimiento de piscina", "short_pt": "Gramado, poda, irrigação e limpeza de piscina"},
    {"slug": "eventos-catering", "es": "Fotógrafo / Videógrafo / DJ / Catering", "pt": "Fotógrafo / Videomaker / DJ / Buffet", "short_es": "Eventos sociales, corporativos y producción", "short_pt": "Eventos sociais, corporativos e produção"},
    {"slug": "entrenador-coach", "es": "Entrenador Personal / Nutricionista / Coach", "pt": "Personal Trainer / Nutricionista / Coach", "short_es": "Planes de entrenamiento, nutrición y hábitos", "short_pt": "Treinos personalizados, nutrição e hábitos"},
]

CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#F6F8FC;color:#0F2A44;line-height:1.55}
a{color:#2563EB}
.wrap{max-width:980px;margin:0 auto;padding:0 16px}
header{background:#0F2A44;color:#fff;padding:24px 0}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:14px;letter-spacing:.08em}
.badge{background:#2563EB;color:#fff;padding:4px 10px;border-radius:8px;font-size:12px}
.pill{background:rgba(255,255,255,.15);color:#fff;padding:4px 10px;border-radius:999px;font-size:12px}
h1{font-size:clamp(1.65rem,4.5vw,2.5rem);line-height:1.1;margin:14px 0 8px}
.sub{color:#DBEAFE;max-width:680px;margin:0 0 18px;font-size:15px}
.cta-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.btn{display:inline-block;padding:13px 20px;border-radius:12px;font-weight:800;text-decoration:none;font-size:14px}
.btn-primary{background:#2563EB;color:#fff}
.btn-light{background:#fff;color:#0F2A44}
main{padding:24px 0 48px}
.card{background:#fff;border:1px solid #CBD8EE;border-radius:20px;padding:20px;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.tile{display:block;text-decoration:none;background:#fff;border:1px solid #CBD8EE;border-radius:14px;padding:14px;color:#0F2A44}
.tile:hover{border-color:#2563EB}
.tile strong{display:block;font-size:15px;margin-bottom:4px}
.tile span{font-size:12px;color:#52657F}
.law{background:#DBEAFE;border-radius:14px;padding:14px;margin:14px 0}
.faq-item{border-top:1px solid #E2E8F0;padding:12px 0}
.faq-item:first-child{border-top:0}
.faq-item h3{margin:0 0 6px;font-size:16px}
.faq-item p{margin:0;color:#334155;font-size:14px}
.price-box{background:#0F2A44;color:#fff;border-radius:16px;padding:18px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}
.code{background:#F1F5F9;border:1px solid #CBD8EE;border-radius:10px;padding:10px;font-family:monospace;font-size:12px;word-break:break-all}
footer{border-top:1px solid #CBD8EE;padding:22px 0;text-align:center;font-size:12px;color:#52657F}
nav.crumbs{font-size:12px;margin-bottom:12px;color:#52657F}
nav.crumbs a{color:#2563EB;text-decoration:none}
"""


def e(val: str) -> str:
    return html.escape(str(val or ""), quote=True)


def docs_cta_url(country_code: str, prof_slug: str = "", source: str = "seo-landing") -> str:
    params = f"utm_source={quote_plus(source)}&utm_medium=organic&utm_campaign=docs-{country_code.lower()}"
    if prof_slug:
        params += f"&utm_content={quote_plus(prof_slug)}"
    return f"{DOCS_APP_URL}?{params}"


def render_page(
    *,
    lang: str,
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
<html lang="{e(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="canonical" href="{e(canonical)}">
  <link rel="icon" type="image/png" href="https://docs.serviceapp.mobi/favicon.png">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(canonical)}">
  <meta property="og:image" content="https://docs.serviceapp.mobi/serviceapp-logo.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(title)}">
  <meta name="twitter:description" content="{e(description)}">
  {schemas}
  <style>{CSS}</style>
  <script defer src="/docs/nr-browser.js"></script>
</head>
<body>
{body_html}
<footer>
  <div class="wrap">
    ServiceApp Docs · <a href="{DOCS_APP_URL}">docs.serviceapp.mobi</a> · <a href="https://serviceapp.mobi/">serviceapp.mobi</a> · Sudamérica (12 países)
  </div>
</footer>
</body>
</html>
"""


def build_faqs_for_country(c: dict, prof: dict | None = None) -> list[dict]:
    if c["pt"]:
        pname = prof["pt"] if prof else "prestadores de serviço"
        return [
            {
                "q": f"Como gerar um orçamento com garantia e manual de uso para {pname} no {c['name']}?",
                "a": f"Acesse docs.serviceapp.mobi, escolha {c['name']} e o ofício {pname}, preencha os dados da empresa, cliente e os dois e-mails obrigatórios. Após o pagamento via Pix ou cartão no Stripe ({c['start_price']}), o sistema libera e envia o documento automaticamente por e-mail.",
            },
            {
                "q": f"O documento segue a lei de garantia do {c['name']}?",
                "a": f"Sim. O modelo inclui referência ao {c['law']} ({c['warranty']}) e um termo de entrega assinado pelo cliente.",
            },
            {
                "q": "Posso pagar com Pix ou cartão?",
                "a": f"Sim! No {c['name']}, o ServiceApp Docs aceita Pix e cartão via Stripe Checkout: plano START por {c['start_price']} (1 documento) ou Pacote Completo por {c['complete_price']} (3 documentos).",
            },
            {
                "q": "Como o cliente recebe o orçamento e a garantia?",
                "a": "Assim que o pagamento é confirmado pelo Stripe, o sistema envia automaticamente o documento completo para o e-mail do prestador e do cliente, além de liberar envio por WhatsApp, SMS e impressão em PDF.",
            },
        ]
    pname = prof["es"] if prof else "prestadores de servicios"
    return [
        {
            "q": f"¿Cómo crear un presupuesto con garantía y manual de uso para {pname} en {c['name']}?",
            "a": f"Ingresá a docs.serviceapp.mobi, elegí {c['name']} y el oficio {pname}, completá los datos del trabajo y ambos e-mails obligatorios. Al finalizar el pago en Stripe ({c['start_price']}), el sistema libera el documento y lo envía automáticamente por e-mail a tu correo y al del cliente.",
        },
        {
            "q": f"¿Incluye la referencia legal de garantía para {c['name']}?",
            "a": f"Sí. El documento incluye referencia a {c['law']} ({c['warranty']}), exclusiones claras y acta de entrega para firma del cliente.",
        },
        {
            "q": f"¿Cuánto cuesta generar el paquete completo en {c['name']}?",
            "a": f"El plan START (1 documento completo: presupuesto + garantía + manual de uso) cuesta {c['start_price']} y el Paquete Completo (3 documentos) cuesta {c['complete_price']}. {c['pay_note']}",
        },
        {
            "q": "¿Puedo llenar el formulario antes de pagar?",
            "a": "Sí. Podés completar todos los datos, revisar el cálculo en vivo y recién pagar al final con Stripe antes de generar y enviar automáticamente el documento por e-mail.",
        },
    ]


def faq_schema(faqs: list[dict]) -> dict:
    return {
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
    }


def generate_docs_seo(base_url: str | None = None) -> dict:
    base = (base_url or os.getenv("SERVICEAPP_LANDING_PUBLIC_BASE_URL") or DEFAULT_BASE).rstrip("/")
    DOCS_SITE.mkdir(parents=True, exist_ok=True)
    indexable_urls: list[str] = []
    redirect_urls: list[str] = []

    # 1. Country x Profession landing pages (12 x 18 = 216 pages)
    for c in COUNTRIES:
        country_dir = DOCS_SITE / c["slug"]
        country_dir.mkdir(parents=True, exist_ok=True)

        for p in PROFESSIONS:
            pdir = country_dir / p["slug"]
            pdir.mkdir(parents=True, exist_ok=True)
            canonical = f"{base}/docs/{c['slug']}/{p['slug']}/"
            cta = docs_cta_url(c["code"], p["slug"], "seo-landing")
            pname = p["pt"] if c["pt"] else p["es"]
            pshort = p["short_pt"] if c["pt"] else p["short_es"]
            if c["pt"]:
                title = f"Orçamento + Garantia + Manual de Uso para {pname} no {c['name']} | ServiceApp Docs"
                desc = f"Gere orçamento profissional, garantia ({c['law']}) e manual de uso para {pname} no {c['name']} por {c['start_price']} (Pix ou cartão). Envio automático por e-mail."
                h1 = f"Orçamento + Garantia + Manual de Uso para {pname} ({c['name']})"
                sub = f"{pshort}. Preencha os dados gratuitamente e pague só no final ({c['start_price']} via Pix ou cartão) com envio automático por e-mail para você e seu cliente."
                cta_label = f"Criar documento agora ({c['start_price']})"
                back_label = f"Todos os ofícios no {c['name']}"
            else:
                title = f"Presupuesto + Garantía + Manual de Uso para {pname} en {c['name']} | ServiceApp Docs"
                desc = f"Creá presupuesto profesional, garantía legal ({c['law']}) y manual de uso para {pname} en {c['name']} desde {c['start_price']}. Envío automático por e-mail tras el pago con Stripe."
                h1 = f"Presupuesto + Garantía + Manual de Uso para {pname} en {c['name']}"
                sub = f"{pshort}. Completá tus datos libremente y pagá recién al final con Stripe ({c['start_price']}) para enviar automáticamente por e-mail a tu empresa y al cliente."
                cta_label = f"Generar documento ahora ({c['start_price']})"
                back_label = f"Todos los oficios en {c['name']}"

            faqs = build_faqs_for_country(c, p)
            faq_html = "".join(
                f'<div class="faq-item"><h3>{e(f["q"])}</h3><p>{e(f["a"])}</p></div>'
                for f in faqs
            )
            schemas = [
                {
                    "@context": "https://schema.org",
                    "@type": "WebPage",
                    "name": title,
                    "description": desc,
                    "url": canonical,
                    "inLanguage": c["lang"],
                    "isPartOf": {"@type": "WebSite", "name": "ServiceApp Docs", "url": DOCS_APP_URL},
                },
                {
                    "@context": "https://schema.org",
                    "@type": "SoftwareApplication",
                    "name": f"ServiceApp Docs — {pname} ({c['name']})",
                    "applicationCategory": "BusinessApplication",
                    "operatingSystem": "Web, iOS, Android",
                    "url": DOCS_APP_URL,
                    "offers": {
                        "@type": "Offer",
                        "price": c["amount"],
                        "priceCurrency": c["currency"],
                        "availability": "https://schema.org/InStock",
                    },
                },
                faq_schema(faqs),
            ]
            body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">{e(c['name'].upper())} · {e(c['start_price'])}</span></div>
    <h1>{e(h1)}</h1>
    <p class="sub">{e(sub)}</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{e(cta)}">{e(cta_label)}</a>
      <a class="btn btn-light" href="{e(base)}/docs/{c['slug']}/">{e(back_label)}</a>
    </div>
  </div>
</header>
<main class="wrap">
  <nav class="crumbs"><a href="{e(base)}/docs/">Sudamérica</a> › <a href="{e(base)}/docs/{c['slug']}/">{e(c['name'])}</a> › {e(pname)}</nav>
  <section class="card">
    <h2>{"O que está incluído no pacote" if c["pt"] else "Qué incluye el paquete profesional"}</h2>
    <ul>
      <li><strong>{"1. Orçamento detalhado:" if c["pt"] else "1. Presupuesto profesional:"}</strong> {"mão de obra, materiais, desconto e total calculado ao vivo." if c["pt"] else "mano de obra, materiales, descuento y total en vivo."}</li>
      <li><strong>{"2. Garantia + Termo de Entrega:" if c["pt"] else "2. Garantía + Acta de Entrega:"}</strong> {e(c["law"])}.</li>
      <li><strong>{"3. Manual de Uso e Manutenção:" if c["pt"] else "3. Manual de Uso y Mantenimiento:"}</strong> {"7 regras práticas, segurança e problemas comuns para" if c["pt"] else "7 reglas de cuidado, seguridad y solución de fallas para"} {e(pname)}.</li>
    </ul>
    <div class="law"><strong>{e(c['law'])}</strong><br>{e(c['warranty'])}<br><small>{"Cidades atendidas:" if c["pt"] else "Ciudades principales:"} {e(c['cities'])}</small></div>
    <div class="price-box">
      <div><strong>START (1 doc): {e(c['start_price'])}</strong> · <strong>COMPLETO (3 docs): {e(c['complete_price'])}</strong><br><small>{e(c['pay_note'])}</small></div>
      <a class="btn btn-primary" href="{e(cta)}">{e(cta_label)}</a>
    </div>
  </section>
  <section class="card">
    <h2>{"Perguntas Frequentes (FAQ)" if c["pt"] else "Preguntas Frecuentes (FAQ)"}</h2>
    {faq_html}
  </section>
</main>"""
            (pdir / "index.html").write_text(
                render_page(lang=c["lang"], title=title, description=desc, canonical=canonical, json_ld=schemas, body_html=body),
                encoding="utf-8",
            )
            indexable_urls.append(canonical)

        # 2. Country Hub page (12 pages)
        country_canonical = f"{base}/docs/{c['slug']}/"
        country_cta = docs_cta_url(c["code"], "", "seo-country-hub")
        c_title = (
            f"Orçamento + Garantia + Manual de Uso no {c['name']} | ServiceApp Docs"
            if c["pt"]
            else f"Presupuesto + Garantía + Manual de Uso en {c['name']} | ServiceApp Docs"
        )
        c_desc = (
            f"Modelos profissionais de orçamento, garantia legal ({c['law']}) e manual de uso no {c['name']} a partir de {c['start_price']}."
            if c["pt"]
            else f"Generador profesional de presupuesto, garantía legal ({c['law']}) y manual de uso en {c['name']} desde {c['start_price']}."
        )
        prof_cards = "".join(
            f'<a class="tile" href="{e(base)}/docs/{c["slug"]}/{p["slug"]}/"><strong>{e(p["pt"] if c["pt"] else p["es"])}</strong><span>{e(p["short_pt"] if c["pt"] else p["short_es"])}</span></a>'
            for p in PROFESSIONS
        )
        c_faqs = build_faqs_for_country(c)
        c_faq_html = "".join(
            f'<div class="faq-item"><h3>{e(f["q"])}</h3><p>{e(f["a"])}</p></div>'
            for f in c_faqs
        )
        c_schemas = [
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": c_title,
                "description": c_desc,
                "url": country_canonical,
                "inLanguage": c["lang"],
            },
            faq_schema(c_faqs),
        ]
        c_body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">{e(c['name'].upper())}</span></div>
    <h1>{e(c_title.split(" | ")[0])}</h1>
    <p class="sub">{e(c_desc)}</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{e(country_cta)}">{"Abrir ServiceApp Docs" if c["pt"] else "Abrir ServiceApp Docs"} ({e(c['start_price'])})</a>
      <a class="btn btn-light" href="{e(base)}/docs/smart-links/">Smart Links & QR</a>
    </div>
  </div>
</header>
<main class="wrap">
  <nav class="crumbs"><a href="{e(base)}/docs/">Sudamérica</a> › {e(c['name'])}</nav>
  <section class="card">
    <div class="law"><strong>{e(c['law'])}</strong><br>{e(c['warranty'])}</div>
    <h2>{"Escolha o seu ofício" if c["pt"] else "Elegí tu oficio"}</h2>
    <div class="grid">{prof_cards}</div>
  </section>
  <section class="card">
    <h2>FAQ — {e(c['name'])}</h2>
    {c_faq_html}
  </section>
</main>"""
        (country_dir / "index.html").write_text(
            render_page(lang=c["lang"], title=c_title, description=c_desc, canonical=country_canonical, json_ld=c_schemas, body_html=c_body),
            encoding="utf-8",
        )
        indexable_urls.append(country_canonical)

        # 3. Country Smart Link Redirect page (_site/docs/go/<slug>/index.html)
        go_dir = DOCS_SITE / "go" / c["slug"]
        go_dir.mkdir(parents=True, exist_ok=True)
        go_target = docs_cta_url(c["code"], "", "smartlink")
        go_html = f"""<!doctype html>
<html lang="{e(c['lang'])}">
<head>
  <meta charset="utf-8">
  <meta name="robots" content="noindex,follow">
  <meta http-equiv="refresh" content="0;url={e(go_target)}">
  <title>ServiceApp Docs · {e(c['name'])}</title>
  <script>window.location.replace({json.dumps(go_target)});</script>
</head>
<body style="font-family:system-ui,sans-serif;text-align:center;padding:40px;background:#0F2A44;color:#fff">
  <p>Redirigiendo a ServiceApp Docs ({e(c['name'])})…</p>
  <p><a style="color:#93C5FD" href="{e(go_target)}">Continuar a docs.serviceapp.mobi</a></p>
</body>
</html>
"""
        (go_dir / "index.html").write_text(go_html, encoding="utf-8")
        redirect_urls.append(f"{base}/docs/go/{c['slug']}/")

    # 4. Master South America Hub (_site/docs/index.html)
    hub_canonical = f"{base}/docs/"
    hub_title = "ServiceApp Docs Sudamérica — Presupuesto + Garantía + Manual de Uso (12 Países)"
    hub_desc = "Generá documentos profesionales de presupuesto, garantía legal y manual de uso para 18 oficios en toda Sudamérica (Argentina, Brasil con Pix, Chile, Colombia, Perú, Uruguay y más)."
    country_tiles = "".join(
        f'<a class="tile" href="{e(base)}/docs/{c["slug"]}/"><strong>{e(c["name"])} · {e(c["start_price"])}</strong><span>{e(c["law"])}</span></a>'
        for c in COUNTRIES
    )
    hub_body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">SUDAMÉRICA · 12 PAÍSES</span></div>
    <h1>Presupuesto + Garantía + Manual de Uso para toda Sudamérica</h1>
    <p class="sub">Elegí tu país para ver precios locales, ley de garantía vigente y plantillas SEO para 18 oficios. Pago seguro con Stripe (tarjeta y Pix en Brasil) y envío automático por e-mail.</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{e(docs_cta_url('AR', '', 'seo-hub'))}">Ir a docs.serviceapp.mobi</a>
      <a class="btn btn-light" href="{e(base)}/docs/buscar/">Guías por Búsqueda (ES &amp; PT-BR)</a>
      <a class="btn btn-light" href="{e(base)}/docs/faq/">FAQ Sudamérica</a>
      <a class="btn btn-light" href="{e(base)}/docs/smart-links/">Smart Links & QR</a>
    </div>
  </div>
</header>
<main class="wrap">
  <section class="card">
    <h2>12 Países de Sudamérica</h2>
    <div class="grid">{country_tiles}</div>
  </section>
</main>"""
    hub_schema = [{
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": hub_title,
        "description": hub_desc,
        "url": hub_canonical,
        "inLanguage": "es-419",
    }]
    (DOCS_SITE / "index.html").write_text(
        render_page(lang="es", title=hub_title, description=hub_desc, canonical=hub_canonical, json_ld=hub_schema, body_html=hub_body),
        encoding="utf-8",
    )
    indexable_urls.append(hub_canonical)

    # 5. Dedicated FAQ Hub (_site/docs/faq/index.html)
    faq_dir = DOCS_SITE / "faq"
    faq_dir.mkdir(parents=True, exist_ok=True)
    faq_canonical = f"{base}/docs/faq/"
    all_faqs = []
    for c in COUNTRIES:
        all_faqs.extend(build_faqs_for_country(c)[:2])
    faq_blocks = "".join(
        f'<div class="faq-item"><h3>{e(f["q"])}</h3><p>{e(f["a"])}</p></div>'
        for f in all_faqs
    )
    faq_title = "FAQ — ServiceApp Docs Sudamérica (Presupuesto + Garantía + Manual de Uso)"
    faq_desc = "Preguntas frecuentes sobre presupuestos, leyes de garantía, precios locales, Pix en Brasil y envío automático por e-mail en los 12 países de Sudamérica."
    faq_body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">FAQ SUDAMÉRICA</span></div>
    <h1>Preguntas Frecuentes — Presupuesto + Garantía + Manual</h1>
    <p class="sub">Respuestas oficiales listas para clientes y profesionales de los 12 países de Sudamérica.</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{e(docs_cta_url('AR', '', 'seo-faq'))}">Crear documento ahora</a>
      <a class="btn btn-light" href="{e(base)}/docs/">Ver los 12 países</a>
    </div>
  </div>
</header>
<main class="wrap">
  <section class="card">{faq_blocks}</section>
</main>"""
    (faq_dir / "index.html").write_text(
        render_page(
            lang="es",
            title=faq_title,
            description=faq_desc,
            canonical=faq_canonical,
            json_ld=[
                {"@context": "https://schema.org", "@type": "WebPage", "name": faq_title, "description": faq_desc, "url": faq_canonical},
                faq_schema(all_faqs),
            ],
            body_html=faq_body,
        ),
        encoding="utf-8",
    )
    indexable_urls.append(faq_canonical)

    # 6. Smart Links & QR Hub (_site/docs/smart-links/index.html)
    sl_dir = DOCS_SITE / "smart-links"
    sl_dir.mkdir(parents=True, exist_ok=True)
    sl_canonical = f"{base}/docs/smart-links/"
    sl_cards = []
    for c in COUNTRIES:
        short_url = f"{base}/docs/go/{c['slug']}/"
        qr = f"https://api.qrserver.com/v1/create-qr-code/?size=220x220&data={quote_plus(short_url)}"
        sl_cards.append(
            f'<div class="tile">'
            f'<strong>{e(c["name"])} · {e(c["start_price"])} / {e(c["complete_price"])}</strong>'
            f'<span>{e(c["pay_note"])}</span>'
            f'<div style="text-align:center;margin:12px 0"><img src="{e(qr)}" alt="QR {e(c["name"])}" width="160" height="160" loading="lazy" style="border-radius:10px;border:1px solid #E2E8F0"></div>'
            f'<div class="code">{e(short_url)}</div>'
            f'<p style="margin:8px 0 0;font-size:12px"><a href="{e(short_url)}">Probar Smart Link →</a></p>'
            f'</div>'
        )
    sl_title = "Smart Links y Códigos QR — ServiceApp Docs Sudamérica"
    sl_desc = "Smart Links con seguimiento UTM y códigos QR listos para Instagram, WhatsApp, Facebook y TikTok para promocionar ServiceApp Docs en toda Sudamérica."
    sl_body = f"""
<header>
  <div class="wrap">
    <div class="brand"><span class="badge">SERVICEAPP DOCS</span><span class="pill">SMART LINKS + QR</span></div>
    <h1>Smart Links y QR para promocionar ServiceApp Docs</h1>
    <p class="sub">Copiá el enlace o descargá el QR de cada país para bio de Instagram, grupos de WhatsApp, Facebook, TikTok y folletos impresos.</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="{e(docs_cta_url('AR', '', 'smart-links-hub'))}">Abrir docs.serviceapp.mobi</a>
      <a class="btn btn-light" href="{e(base)}/docs/">Ver páginas SEO</a>
    </div>
  </div>
</header>
<main class="wrap">
  <section class="card">
    <h2>Smart Links por país (12 países de Sudamérica)</h2>
    <div class="grid">{"".join(sl_cards)}</div>
  </section>
</main>"""
    (sl_dir / "index.html").write_text(
        render_page(
            lang="es",
            title=sl_title,
            description=sl_desc,
            canonical=sl_canonical,
            json_ld=[{"@context": "https://schema.org", "@type": "WebPage", "name": sl_title, "description": sl_desc, "url": sl_canonical}],
            body_html=sl_body,
        ),
        encoding="utf-8",
    )
    indexable_urls.append(sl_canonical)

    # 7. Google Search-driven landing pages (ES South America + PT-BR Brazil)
    search_result = generate_docs_search_seo(base)
    indexable_urls.extend(search_result["indexable_urls"])

    return {
        "indexable_urls": indexable_urls,
        "redirect_urls": redirect_urls,
        "country_count": len(COUNTRIES),
        "profession_count": len(PROFESSIONS),
        "search_landing_count": len(search_result["indexable_urls"]),
        "search_es_count": search_result["es_count"],
        "search_pt_count": search_result["pt_count"],
    }


if __name__ == "__main__":
    res = generate_docs_seo()
    print(
        f"Generated ServiceApp Docs South America SEO: "
        f"{len(res['indexable_urls'])} indexable pages + {len(res['redirect_urls'])} Smart Link redirects."
    )
