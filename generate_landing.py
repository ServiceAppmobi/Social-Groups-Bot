#!/usr/bin/env python3
"""ServiceApp Americas landing-page generator (deterministic, no AI, no paid APIs).

Preserves every existing BR/MX slug (175 pages) and expands to the Americas,
prioritised pt / es / en / fr (plus nl for Suriname, whose official language
is Dutch). Output: _site/landing/**, _site/landing-manifest.json, logo copy.

Rules baked in:
- No invented testimonials, ratings, prices, fees or response-time promises.
- Store links: Google Play id=pl.serviceapp, Apple id1253478797 (generic
  storefront URL, verified live 2026-12-24; the old /ie/.../pl-serviceapp
  slug also resolves, the 404 reported on www is not in this generator).
- WhatsApp: verified number only. Default is Pawel's WhatsApp Business
  +34 627 193 784 (Comment-to-DM-Bot data/rules.json + whatsapp.html).
  A Brazilian +55 number is used ONLY if SERVICEAPP_WHATSAPP_PHONE_BR is set
  to a verified number; it is never derived by swapping the country code.
- Google Analytics: injected ONLY if SERVICEAPP_GA_MEASUREMENT_ID matches
  G-XXXXXXXXXX. No ID was found in this repo or other ServiceAppmobi repos,
  so none is invented.
- hreflang only between true equivalents (same city+service, other language:
  CA en/fr, US en/es), plus x-default to the landing hub. Different cities
  or countries are not translations of each other and are not hreflang-linked.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "_site"
BASE = (os.getenv("SERVICEAPP_LANDING_PUBLIC_BASE_URL") or "https://www.serviceapp.mobi").rstrip("/")
MAIN_URL = "https://serviceapp.mobi"
MOBILE_URL = "https://mobile.serviceapp.mobi"
PLAY_ID = "pl.serviceapp"
APPLE_ID = "1253478797"
APPLE_LINK = f"https://apps.apple.com/app/id{APPLE_ID}"
WHATSAPP_DEFAULT = "34627193784"  # +34 627 193 784, verified (see docstring)
GA_ID = (os.getenv("SERVICEAPP_GA_MEASUREMENT_ID") or "").strip()
GA_OK = bool(re.fullmatch(r"G-[A-Z0-9]{6,}", GA_ID))


def whatsapp_phone(country_code: str) -> str:
    if country_code == "BR":
        br = re.sub(r"\D", "", os.getenv("SERVICEAPP_WHATSAPP_PHONE_BR") or "")
        if br.startswith("55") and len(br) in (12, 13):
            return br
    return WHATSAPP_DEFAULT


def play_link(lang: str, country_code: str) -> str:
    return (f"https://play.google.com/store/apps/details?id={PLAY_ID}"
            f"&hl={lang.replace('-', '_')}&gl={country_code}")


# ---------------------------------------------------------------- services
# key -> per-language (slug, display name, example tasks)
SERVICES = {
    "plumber": {
        "pt": ("encanador", "Encanador", "vazamentos, desentupimento, troca de torneira, caixa d'água e reparos hidráulicos"),
        "es": ("plomero", "Plomero", "fugas de agua, destapes, grifería, tinacos y reparaciones hidráulicas"),
        "en": ("plumber", "Plumber", "leaks, drain unblocking, faucet replacement, water heaters and pipe repairs"),
        "fr": ("plombier", "Plombier", "fuites d'eau, débouchage, robinetterie, chauffe-eau et réparations de tuyauterie"),
        "nl": ("loodgieter", "Loodgieter", "lekkages, ontstoppen, kranen, boilers en leidingreparaties"),
    },
    "electrician": {
        "pt": ("eletricista", "Eletricista", "instalações, troca de disjuntor, chuveiro, iluminação e quadro elétrico"),
        "es": ("electricista", "Electricista", "instalaciones, tableros eléctricos, iluminación, contactos y fallas de energía"),
        "en": ("electrician", "Electrician", "installations, breaker panels, lighting, outlets and power faults"),
        "fr": ("electricien", "Électricien", "installations, tableaux électriques, éclairage, prises et pannes de courant"),
        "nl": ("elektricien", "Elektricien", "installaties, groepenkasten, verlichting, stopcontacten en stroomstoringen"),
    },
    "cleaning": {
        "pt": ("diarista", "Diarista", "limpeza residencial, faxina, limpeza pós-obra e organização da casa"),
        "es": ("limpieza", "Limpieza del hogar", "limpieza residencial, limpieza profunda, post-obra y organización del hogar"),
        "en": ("house-cleaning", "House Cleaning", "home cleaning, deep cleaning, post-renovation cleaning and home organisation"),
        "fr": ("menage", "Ménage à domicile", "ménage résidentiel, grand nettoyage, nettoyage après travaux et rangement"),
        "nl": ("schoonmaak", "Schoonmaak aan huis", "huishoudelijke schoonmaak, grote schoonmaak en schoonmaak na verbouwing"),
    },
    "painter": {
        "pt": ("pintor", "Pintor", "pintura de apartamento, textura, grafiato, pintura externa e retoques"),
        "es": ("pintor", "Pintor", "pintura de departamentos y casas, textura, impermeabilización y retoques"),
        "en": ("painter", "Painter", "apartment and house painting, texture finishes, exterior painting and touch-ups"),
        "fr": ("peintre", "Peintre", "peinture d'appartement et de maison, enduits, peinture extérieure et retouches"),
        "nl": ("schilder", "Schilder", "schilderwerk in appartementen en huizen, buitenwerk en bijwerken"),
    },
    "carpenter": {
        "pt": ("marceneiro", "Marceneiro", "móveis sob medida, portas, armários, prateleiras e reparos em madeira"),
        "es": ("carpintero", "Carpintero", "muebles a medida, puertas, clósets, repisas y reparaciones en madera"),
        "en": ("carpenter", "Carpenter", "custom furniture, doors, closets, shelving and wood repairs"),
        "fr": ("menuisier", "Menuisier", "meubles sur mesure, portes, placards, étagères et réparations en bois"),
        "nl": ("timmerman", "Timmerman", "maatwerkmeubels, deuren, kasten, planken en houtreparaties"),
    },
}
SERVICE_KEYS = list(SERVICES)

# ------------------------------------------------------------------- texts
TEXTS = {
    "pt": {
        "title": "{service} em {city} | ServiceApp — app grátis",
        "desc": "Precisa de {service_low} em {city}, {region}? Baixe o ServiceApp grátis, descreva o serviço ({tasks}) e fale com profissionais da sua região.",
        "h1": "{service} em {city}",
        "intros": [
            "Precisa de {service_low} em {city} para {tasks}? No ServiceApp você descreve o pedido uma vez e profissionais da região de {city} ({region}) podem responder, sem você precisar ligar um por um.",
            "Procurando {service_low} em {city}, {region}? Baixe o aplicativo grátis, conte o que precisa — {tasks} — e receba contato de profissionais próximos de você.",
            "Em {city} e região ({region}), o ServiceApp ajuda você a encontrar {service_low} para {tasks}. O cadastro é grátis e você combina preço e prazo direto com o profissional.",
        ],
        "how": "Como funciona", "steps": [
            ("Baixe grátis", "Instale o ServiceApp no Android ou iPhone, sem custo para baixar e se cadastrar."),
            ("Descreva o serviço", "Conte o que precisa em {city}, onde e quando. Quanto mais detalhes, melhor a resposta."),
            ("Fale com o profissional", "Combine preço, prazo e pagamento direto com quem vai fazer o serviço, sem intermediário no acordo."),
        ],
        "pro_title": "Você é {service_low} em {city}?",
        "pro_body": "Cadastre-se grátis no ServiceApp para receber pedidos de clientes em {city} e região ({region}) e oferecer seus serviços sem mensalidade para começar. Condições de uso e eventuais taxas aparecem no aplicativo antes de você aceitar um pedido.",
        "avail": "A disponibilidade de profissionais varia por bairro e horário em {city}; o aplicativo mostra quem está ativo na sua região.",
        "faq_title": "Perguntas frequentes",
        "faqs": [
            ("O ServiceApp é grátis?", "Sim. Baixar o aplicativo e se cadastrar é grátis. Você combina o valor do serviço direto com o profissional."),
            ("Como peço um {service_low} em {city}?", "Baixe o app, cadastre-se, descreva o serviço ({tasks}) e aguarde o contato de profissionais da região de {city}."),
            ("Sou {service_low}. Como recebo pedidos?", "Cadastre-se grátis como prestador, informe sua área de atendimento em {region} e receba pedidos próximos de você."),
        ],
        "free": "Baixar grátis", "android": "Baixar no Google Play", "iphone": "Baixar na App Store",
        "whatsapp": "Falar no WhatsApp", "wa_text": "Olá! Quero saber mais sobre o ServiceApp em {city}.",
        "other_services": "Outros serviços em {city}", "other_cities": "{service} em outras cidades de {country}",
        "hub": "Todos os serviços em {country}", "all": "ServiceApp nas Américas",
        "official": "Aplicativo gratuito para encontrar profissionais e oferecer serviços",
    },
    "es": {
        "title": "{service} en {city} | ServiceApp — app gratis",
        "desc": "¿Necesitas {service_low} en {city}, {region}? Descarga ServiceApp gratis, describe el servicio ({tasks}) y habla con profesionales de tu zona.",
        "h1": "{service} en {city}",
        "intros": [
            "¿Necesitas {service_low} en {city} para {tasks}? En ServiceApp describes el pedido una vez y profesionales de la zona de {city} ({region}) pueden responder, sin llamar uno por uno.",
            "¿Buscas {service_low} en {city}, {region}? Descarga la app gratis, cuenta qué necesitas — {tasks} — y recibe contacto de profesionales cerca de ti.",
            "En {city} y alrededores ({region}), ServiceApp te ayuda a encontrar {service_low} para {tasks}. El registro es gratis y acuerdas precio y plazo directo con el profesional.",
        ],
        "how": "Cómo funciona", "steps": [
            ("Descarga gratis", "Instala ServiceApp en Android o iPhone, sin costo por descargar y registrarte."),
            ("Describe el servicio", "Cuenta qué necesitas en {city}, dónde y cuándo. Cuantos más detalles, mejor la respuesta."),
            ("Habla con el profesional", "Acuerda precio, plazo y pago directo con quien hará el trabajo, sin intermediario en el acuerdo."),
        ],
        "pro_title": "¿Eres {service_low} en {city}?",
        "pro_body": "Regístrate gratis en ServiceApp para recibir pedidos de clientes en {city} y alrededores ({region}) y ofrecer tus servicios sin mensualidad para empezar. Las condiciones y cualquier tarifa se muestran en la app antes de aceptar un pedido.",
        "avail": "La disponibilidad de profesionales varía por barrio y horario en {city}; la app muestra quién está activo en tu zona.",
        "faq_title": "Preguntas frecuentes",
        "faqs": [
            ("¿ServiceApp es gratis?", "Sí. Descargar la app y registrarte es gratis. Acuerdas el precio del servicio directo con el profesional."),
            ("¿Cómo pido un {service_low} en {city}?", "Descarga la app, regístrate, describe el servicio ({tasks}) y espera el contacto de profesionales de la zona de {city}."),
            ("Soy {service_low}. ¿Cómo recibo pedidos?", "Regístrate gratis como prestador, indica tu zona de trabajo en {region} y recibe pedidos cerca de ti."),
        ],
        "free": "Descargar gratis", "android": "Descargar en Google Play", "iphone": "Descargar en App Store",
        "whatsapp": "Hablar por WhatsApp", "wa_text": "¡Hola! Quiero saber más sobre ServiceApp en {city}.",
        "other_services": "Otros servicios en {city}", "other_cities": "{service} en otras ciudades de {country}",
        "hub": "Todos los servicios en {country}", "all": "ServiceApp en las Américas",
        "official": "App gratuita para encontrar profesionales y ofrecer servicios",
    },
    "en": {
        "title": "{service} in {city} | ServiceApp — free app",
        "desc": "Need a {service_low} in {city}, {region}? Download ServiceApp free, describe the job ({tasks}) and talk to local professionals.",
        "h1": "{service} in {city}",
        "intros": [
            "Need a {service_low} in {city} for {tasks}? With ServiceApp you describe the job once and professionals around {city} ({region}) can respond, without calling around one by one.",
            "Looking for a {service_low} in {city}, {region}? Download the free app, say what you need — {tasks} — and hear from professionals near you.",
            "In {city} and the surrounding area ({region}), ServiceApp helps you find a {service_low} for {tasks}. Registration is free and you agree price and timing directly with the professional.",
        ],
        "how": "How it works", "steps": [
            ("Download free", "Install ServiceApp on Android or iPhone, free to download and register."),
            ("Describe the job", "Say what you need in {city}, where and when. More detail means better replies."),
            ("Talk to the professional", "Agree price, timing and payment directly with the person doing the work."),
        ],
        "pro_title": "Are you a {service_low} in {city}?",
        "pro_body": "Register free on ServiceApp to receive job requests from customers in {city} and the surrounding area ({region}) and offer your services with no monthly fee to start. Terms and any fees are shown in the app before you accept a job.",
        "avail": "Professional availability varies by neighbourhood and time of day in {city}; the app shows who is active near you.",
        "faq_title": "Frequently asked questions",
        "faqs": [
            ("Is ServiceApp free?", "Yes. Downloading the app and registering is free. You agree the price of the work directly with the professional."),
            ("How do I request a {service_low} in {city}?", "Download the app, register, describe the job ({tasks}) and wait for local professionals around {city} to contact you."),
            ("I am a {service_low}. How do I get jobs?", "Register free as a provider, set your service area in {region} and receive requests near you."),
        ],
        "free": "Download free", "android": "Get it on Google Play", "iphone": "Download on the App Store",
        "whatsapp": "Chat on WhatsApp", "wa_text": "Hi! I would like to know more about ServiceApp in {city}.",
        "other_services": "Other services in {city}", "other_cities": "{service} in other cities in {country}",
        "hub": "All services in {country}", "all": "ServiceApp across the Americas",
        "official": "Free app to find professionals and offer your services",
    },
    "fr": {
        "title": "{service} à {city} | ServiceApp — app gratuite",
        "desc": "Besoin d'un {service_low} à {city}, {region} ? Téléchargez ServiceApp gratuitement, décrivez le travail ({tasks}) et parlez à des professionnels près de chez vous.",
        "h1": "{service} à {city}",
        "intros": [
            "Besoin d'un {service_low} à {city} pour {tasks} ? Avec ServiceApp, vous décrivez la demande une seule fois et les professionnels autour de {city} ({region}) peuvent répondre, sans appeler un par un.",
            "Vous cherchez un {service_low} à {city}, {region} ? Téléchargez l'app gratuite, dites ce qu'il vous faut — {tasks} — et recevez des réponses de professionnels près de chez vous.",
            "À {city} et dans les environs ({region}), ServiceApp vous aide à trouver un {service_low} pour {tasks}. L'inscription est gratuite et vous convenez du prix et du délai directement avec le professionnel.",
        ],
        "how": "Comment ça marche", "steps": [
            ("Téléchargez gratuitement", "Installez ServiceApp sur Android ou iPhone, gratuit au téléchargement et à l'inscription."),
            ("Décrivez le travail", "Dites ce qu'il vous faut à {city}, où et quand. Plus de détails, de meilleures réponses."),
            ("Parlez au professionnel", "Convenez du prix, du délai et du paiement directement avec la personne qui fera le travail."),
        ],
        "pro_title": "Vous êtes {service_low} à {city} ?",
        "pro_body": "Inscrivez-vous gratuitement sur ServiceApp pour recevoir des demandes de clients à {city} et dans les environs ({region}) et proposer vos services sans abonnement mensuel pour commencer. Les conditions et les frais éventuels s'affichent dans l'app avant d'accepter une demande.",
        "avail": "La disponibilité des professionnels varie selon le quartier et l'heure à {city} ; l'app montre qui est actif près de chez vous.",
        "faq_title": "Questions fréquentes",
        "faqs": [
            ("ServiceApp est-elle gratuite ?", "Oui. Le téléchargement et l'inscription sont gratuits. Vous convenez du prix directement avec le professionnel."),
            ("Comment demander un {service_low} à {city} ?", "Téléchargez l'app, inscrivez-vous, décrivez le travail ({tasks}) et attendez le contact de professionnels autour de {city}."),
            ("Je suis {service_low}. Comment recevoir des demandes ?", "Inscrivez-vous gratuitement comme prestataire, indiquez votre zone d'activité en {region} et recevez des demandes près de chez vous."),
        ],
        "free": "Télécharger gratuitement", "android": "Télécharger sur Google Play", "iphone": "Télécharger sur l'App Store",
        "whatsapp": "Discuter sur WhatsApp", "wa_text": "Bonjour ! Je veux en savoir plus sur ServiceApp à {city}.",
        "other_services": "Autres services à {city}", "other_cities": "{service} dans d'autres villes — {country}",
        "hub": "Tous les services — {country}", "all": "ServiceApp dans les Amériques",
        "official": "App gratuite pour trouver des professionnels et proposer vos services",
    },
    "nl": {
        "title": "{service} in {city} | ServiceApp — gratis app",
        "desc": "Een {service_low} nodig in {city}, {region}? Download ServiceApp gratis, beschrijf de klus ({tasks}) en praat met vakmensen in uw buurt.",
        "h1": "{service} in {city}",
        "intros": [
            "Een {service_low} nodig in {city} voor {tasks}? Met ServiceApp beschrijft u de klus één keer en kunnen vakmensen rond {city} ({region}) reageren.",
            "Op zoek naar een {service_low} in {city}, {region}? Download de gratis app, vertel wat u nodig heeft — {tasks} — en ontvang reacties van vakmensen in de buurt.",
            "In {city} en omgeving ({region}) helpt ServiceApp u een {service_low} te vinden voor {tasks}. Registratie is gratis en u spreekt prijs en planning direct af met de vakman.",
        ],
        "how": "Zo werkt het", "steps": [
            ("Gratis downloaden", "Installeer ServiceApp op Android of iPhone, gratis te downloaden en te registreren."),
            ("Beschrijf de klus", "Vertel wat u nodig heeft in {city}, waar en wanneer."),
            ("Praat met de vakman", "Spreek prijs, planning en betaling direct af met degene die het werk doet."),
        ],
        "pro_title": "Bent u {service_low} in {city}?",
        "pro_body": "Registreer gratis op ServiceApp om klusaanvragen te ontvangen van klanten in {city} en omgeving ({region}), zonder maandkosten om te starten. Voorwaarden en eventuele kosten staan in de app voordat u een aanvraag accepteert.",
        "avail": "De beschikbaarheid van vakmensen verschilt per wijk en tijdstip in {city}; de app toont wie er actief is in uw buurt.",
        "faq_title": "Veelgestelde vragen",
        "faqs": [
            ("Is ServiceApp gratis?", "Ja. Downloaden en registreren is gratis. U spreekt de prijs direct af met de vakman."),
            ("Hoe vraag ik een {service_low} aan in {city}?", "Download de app, registreer, beschrijf de klus ({tasks}) en wacht op contact van vakmensen rond {city}."),
            ("Ik ben {service_low}. Hoe ontvang ik aanvragen?", "Registreer gratis als aanbieder, stel uw werkgebied in {region} in en ontvang aanvragen in de buurt."),
        ],
        "free": "Gratis downloaden", "android": "Download op Google Play", "iphone": "Download in de App Store",
        "whatsapp": "Chat via WhatsApp", "wa_text": "Hallo! Ik wil meer weten over ServiceApp in {city}.",
        "other_services": "Andere diensten in {city}", "other_cities": "{service} in andere steden in {country}",
        "hub": "Alle diensten in {country}", "all": "ServiceApp in Noord- en Zuid-Amerika",
        "official": "Gratis app om vakmensen te vinden en uw diensten aan te bieden",
    },
}

# ---------------------------------------------------------------- variants
# (prefix, country, lang, country name in page language, local context,
#  [(city slug, city name, region), ...])
# Existing BR (20) and MX (15) city slugs are preserved exactly.
VARIANTS = [
    ("br", "BR", "pt-BR", "Brasil", "capitais e regiões metropolitanas do Sudeste, Sul, Nordeste, Centro-Oeste e Norte", [
        ("sao-paulo", "São Paulo", "SP"), ("rio-de-janeiro", "Rio de Janeiro", "RJ"),
        ("belo-horizonte", "Belo Horizonte", "MG"), ("brasilia", "Brasília", "DF"),
        ("salvador", "Salvador", "BA"), ("fortaleza", "Fortaleza", "CE"),
        ("curitiba", "Curitiba", "PR"), ("recife", "Recife", "PE"),
        ("porto-alegre", "Porto Alegre", "RS"), ("manaus", "Manaus", "AM"),
        ("belem", "Belém", "PA"), ("goiania", "Goiânia", "GO"),
        ("campinas", "Campinas", "SP"), ("guarulhos", "Guarulhos", "SP"),
        ("sao-luis", "São Luís", "MA"), ("maceio", "Maceió", "AL"),
        ("natal", "Natal", "RN"), ("joao-pessoa", "João Pessoa", "PB"),
        ("teresina", "Teresina", "PI"), ("florianopolis", "Florianópolis", "SC")]),
    ("mx", "MX", "es-MX", "México", "la capital, el Bajío, el norte y el sureste del país", [
        ("ciudad-de-mexico", "Ciudad de México", "CDMX"), ("guadalajara", "Guadalajara", "Jalisco"),
        ("monterrey", "Monterrey", "Nuevo León"), ("puebla", "Puebla", "Puebla"),
        ("tijuana", "Tijuana", "Baja California"), ("merida", "Mérida", "Yucatán"),
        ("cancun", "Cancún", "Quintana Roo"), ("leon", "León", "Guanajuato"),
        ("queretaro", "Querétaro", "Querétaro"), ("aguascalientes", "Aguascalientes", "Aguascalientes"),
        ("chihuahua", "Chihuahua", "Chihuahua"), ("hermosillo", "Hermosillo", "Sonora"),
        ("culiacan", "Culiacán", "Sinaloa"), ("morelia", "Morelia", "Michoacán"),
        ("veracruz", "Veracruz", "Veracruz")]),
    ("ar", "AR", "es-AR", "Argentina", "el AMBA, la región pampeana, Cuyo y el noroeste", [
        ("buenos-aires", "Buenos Aires", "CABA"), ("cordoba", "Córdoba", "Córdoba"),
        ("rosario", "Rosario", "Santa Fe"), ("mendoza", "Mendoza", "Mendoza"),
        ("la-plata", "La Plata", "Buenos Aires"), ("san-miguel-de-tucuman", "San Miguel de Tucumán", "Tucumán"),
        ("mar-del-plata", "Mar del Plata", "Buenos Aires"), ("salta", "Salta", "Salta")]),
    ("co", "CO", "es-CO", "Colombia", "la región andina, la costa caribe y el eje cafetero", [
        ("bogota", "Bogotá", "Cundinamarca"), ("medellin", "Medellín", "Antioquia"),
        ("cali", "Cali", "Valle del Cauca"), ("barranquilla", "Barranquilla", "Atlántico"),
        ("cartagena", "Cartagena", "Bolívar"), ("cucuta", "Cúcuta", "Norte de Santander"),
        ("bucaramanga", "Bucaramanga", "Santander"), ("pereira", "Pereira", "Risaralda")]),
    ("cl", "CL", "es-CL", "Chile", "la Región Metropolitana, la costa central y el sur del país", [
        ("santiago", "Santiago", "Región Metropolitana"), ("valparaiso", "Valparaíso", "Valparaíso"),
        ("vina-del-mar", "Viña del Mar", "Valparaíso"), ("concepcion", "Concepción", "Biobío"),
        ("antofagasta", "Antofagasta", "Antofagasta"), ("temuco", "Temuco", "La Araucanía")]),
    ("pe", "PE", "es-PE", "Perú", "Lima Metropolitana, la costa norte y el sur andino", [
        ("lima", "Lima", "Lima"), ("arequipa", "Arequipa", "Arequipa"),
        ("trujillo", "Trujillo", "La Libertad"), ("chiclayo", "Chiclayo", "Lambayeque"),
        ("piura", "Piura", "Piura"), ("cusco", "Cusco", "Cusco")]),
    ("ve", "VE", "es-VE", "Venezuela", "la Gran Caracas, el centro y el occidente del país", [
        ("caracas", "Caracas", "Distrito Capital"), ("maracaibo", "Maracaibo", "Zulia"),
        ("valencia", "Valencia", "Carabobo"), ("barquisimeto", "Barquisimeto", "Lara"),
        ("maracay", "Maracay", "Aragua")]),
    ("ec", "EC", "es-EC", "Ecuador", "la sierra, la costa y las principales ciudades del país", [
        ("quito", "Quito", "Pichincha"), ("guayaquil", "Guayaquil", "Guayas"),
        ("cuenca", "Cuenca", "Azuay"), ("ambato", "Ambato", "Tungurahua"),
        ("manta", "Manta", "Manabí")]),
    ("gt", "GT", "es-GT", "Guatemala", "el área metropolitana y el occidente del país", [
        ("ciudad-de-guatemala", "Ciudad de Guatemala", "Guatemala"), ("mixco", "Mixco", "Guatemala"),
        ("villa-nueva", "Villa Nueva", "Guatemala"), ("quetzaltenango", "Quetzaltenango", "Quetzaltenango"),
        ("escuintla", "Escuintla", "Escuintla")]),
    ("bo", "BO", "es-BO", "Bolivia", "el eje central La Paz, Cochabamba y Santa Cruz", [
        ("la-paz", "La Paz", "La Paz"), ("santa-cruz-de-la-sierra", "Santa Cruz de la Sierra", "Santa Cruz"),
        ("cochabamba", "Cochabamba", "Cochabamba"), ("el-alto", "El Alto", "La Paz")]),
    ("do", "DO", "es-DO", "República Dominicana", "el Gran Santo Domingo, el Cibao y el este del país", [
        ("santo-domingo", "Santo Domingo", "Distrito Nacional"),
        ("santiago-de-los-caballeros", "Santiago de los Caballeros", "Santiago"),
        ("san-pedro-de-macoris", "San Pedro de Macorís", "San Pedro de Macorís"),
        ("la-romana", "La Romana", "La Romana"), ("san-cristobal", "San Cristóbal", "San Cristóbal")]),
    ("hn", "HN", "es-HN", "Honduras", "la capital, el valle de Sula y la costa norte", [
        ("tegucigalpa", "Tegucigalpa", "Francisco Morazán"), ("san-pedro-sula", "San Pedro Sula", "Cortés"),
        ("choloma", "Choloma", "Cortés"), ("la-ceiba", "La Ceiba", "Atlántida")]),
    ("py", "PY", "es-PY", "Paraguay", "Asunción, el área metropolitana y la triple frontera", [
        ("asuncion", "Asunción", "Capital"), ("ciudad-del-este", "Ciudad del Este", "Alto Paraná"),
        ("san-lorenzo", "San Lorenzo", "Central"), ("luque", "Luque", "Central")]),
    ("sv", "SV", "es-SV", "El Salvador", "el área metropolitana de San Salvador y el occidente", [
        ("san-salvador", "San Salvador", "San Salvador"), ("santa-ana", "Santa Ana", "Santa Ana"),
        ("san-miguel", "San Miguel", "San Miguel")]),
    ("ni", "NI", "es-NI", "Nicaragua", "Managua y las principales ciudades del Pacífico", [
        ("managua", "Managua", "Managua"), ("leon", "León", "León"), ("masaya", "Masaya", "Masaya")]),
    ("cr", "CR", "es-CR", "Costa Rica", "la Gran Área Metropolitana del Valle Central", [
        ("san-jose", "San José", "San José"), ("alajuela", "Alajuela", "Alajuela"),
        ("cartago", "Cartago", "Cartago"), ("heredia", "Heredia", "Heredia")]),
    ("pa", "PA", "es-PA", "Panamá", "la capital, el área metropolitana y la costa caribeña", [
        ("ciudad-de-panama", "Ciudad de Panamá", "Panamá"), ("san-miguelito", "San Miguelito", "Panamá"),
        ("colon", "Colón", "Colón")]),
    ("uy", "UY", "es-UY", "Uruguay", "Montevideo, el área metropolitana y el litoral", [
        ("montevideo", "Montevideo", "Montevideo"), ("salto", "Salto", "Salto"),
        ("ciudad-de-la-costa", "Ciudad de la Costa", "Canelones")]),
    ("cu", "CU", "es-CU", "Cuba", "La Habana y las principales ciudades de la isla", [
        ("la-habana", "La Habana", "La Habana"), ("santiago-de-cuba", "Santiago de Cuba", "Santiago de Cuba"),
        ("camaguey", "Camagüey", "Camagüey"), ("holguin", "Holguín", "Holguín")]),
    ("pr", "PR", "es-PR", "Puerto Rico", "el área metropolitana de San Juan y la costa norte", [
        ("san-juan", "San Juan", "San Juan"), ("bayamon", "Bayamón", "Bayamón"),
        ("carolina", "Carolina", "Carolina")]),
    ("us", "US", "en-US", "United States", "major metro areas across the Northeast, South, Midwest and West", [
        ("new-york", "New York", "NY"), ("los-angeles", "Los Angeles", "CA"),
        ("chicago", "Chicago", "IL"), ("houston", "Houston", "TX"),
        ("phoenix", "Phoenix", "AZ"), ("philadelphia", "Philadelphia", "PA"),
        ("san-antonio", "San Antonio", "TX"), ("san-diego", "San Diego", "CA"),
        ("dallas", "Dallas", "TX"), ("austin", "Austin", "TX"),
        ("jacksonville", "Jacksonville", "FL"), ("fort-worth", "Fort Worth", "TX")]),
    ("us-es", "US", "es-US", "Estados Unidos", "ciudades con grandes comunidades hispanohablantes", [
        ("los-angeles", "Los Ángeles", "CA"), ("houston", "Houston", "TX"),
        ("san-antonio", "San Antonio", "TX"), ("dallas", "Dallas", "TX"),
        ("phoenix", "Phoenix", "AZ"), ("miami", "Miami", "FL"),
        ("chicago", "Chicago", "IL"), ("new-york", "Nueva York", "NY")]),
    ("ca", "CA", "en-CA", "Canada", "major cities from the Atlantic to the Pacific", [
        ("toronto", "Toronto", "ON"), ("montreal", "Montreal", "QC"),
        ("vancouver", "Vancouver", "BC"), ("calgary", "Calgary", "AB"),
        ("edmonton", "Edmonton", "AB"), ("ottawa", "Ottawa", "ON"),
        ("winnipeg", "Winnipeg", "MB"), ("quebec-city", "Quebec City", "QC")]),
    ("ca-fr", "CA", "fr-CA", "Canada", "les grandes villes du Québec", [
        ("montreal", "Montréal", "QC"), ("quebec", "Québec", "QC"),
        ("laval", "Laval", "QC"), ("gatineau", "Gatineau", "QC"),
        ("longueuil", "Longueuil", "QC")]),
    ("ht", "HT", "fr-HT", "Haïti", "Port-au-Prince et les grandes villes du pays", [
        ("port-au-prince", "Port-au-Prince", "Ouest"), ("cap-haitien", "Cap-Haïtien", "Nord"),
        ("carrefour", "Carrefour", "Ouest"), ("delmas", "Delmas", "Ouest")]),
    ("gy", "GY", "en-GY", "Guyana", "Georgetown and the coastal towns", [
        ("georgetown", "Georgetown", "Demerara-Mahaica"), ("linden", "Linden", "Upper Demerara-Berbice"),
        ("new-amsterdam", "New Amsterdam", "East Berbice-Corentyne")]),
    ("jm", "JM", "en-JM", "Jamaica", "Kingston, St. Catherine and the south coast", [
        ("kingston", "Kingston", "Kingston"), ("spanish-town", "Spanish Town", "St. Catherine"),
        ("portmore", "Portmore", "St. Catherine")]),
    ("tt", "TT", "en-TT", "Trinidad and Tobago", "Port of Spain and the main towns of Trinidad", [
        ("port-of-spain", "Port of Spain", "Port of Spain"), ("san-fernando", "San Fernando", "San Fernando"),
        ("chaguanas", "Chaguanas", "Chaguanas")]),
    ("bz", "BZ", "en-BZ", "Belize", "Belize City and the Cayo district", [
        ("belize-city", "Belize City", "Belize"), ("san-ignacio", "San Ignacio", "Cayo")]),
    ("sr", "SR", "nl-SR", "Suriname", "Paramaribo en omgeving", [
        ("paramaribo", "Paramaribo", "Paramaribo"), ("lelydorp", "Lelydorp", "Wanica")]),
    ("bs", "BS", "en-BS", "Bahamas", "Nassau and Freeport", [
        ("nassau", "Nassau", "New Providence"), ("freeport", "Freeport", "Grand Bahama")]),
    ("bb", "BB", "en-BB", "Barbados", "Bridgetown and St. Michael", [
        ("bridgetown", "Bridgetown", "St. Michael")]),
]

CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,Arial,sans-serif;background:#f8fafc;color:#0f172a;line-height:1.55}
.top{display:flex;align-items:center;justify-content:space-between;padding:14px 16px;background:#fff;border-bottom:1px solid #dbeafe;position:sticky;top:0}
.logo{font-size:22px;font-weight:900;color:#0f172a;text-decoration:none}.logo b{color:#2563eb}.logo img{width:40px;height:40px;border-radius:10px;vertical-align:middle;margin-right:8px}
.badge{background:#eff6ff;color:#1e40af;font-size:12px;font-weight:700;padding:8px 12px;border-radius:999px}
.wrap{max-width:760px;margin:0 auto;padding:20px 14px 64px}.card{background:#fff;border:1px solid #dbeafe;border-radius:24px;padding:24px 20px;margin-bottom:20px}
h1{font-size:40px;line-height:1.05;margin:10px 0}h2{font-size:26px;margin:8px 0 12px}.lead{color:#475569;font-size:18px}
.btn{display:inline-block;background:linear-gradient(90deg,#38bdf8,#2563eb 55%,#1e40af);color:#fff;text-decoration:none;font-weight:800;padding:14px 22px;border-radius:16px;margin:6px 8px 6px 0}
.btn.alt{background:#0f172a}.btn.wa{background:#128c4a}
.links{display:flex;flex-wrap:wrap;gap:10px}.links a{background:#eff6ff;color:#1e40af;padding:10px 14px;border-radius:12px;text-decoration:none;font-weight:700}
details{background:#f0f7ff;border:1px solid #dbeafe;border-radius:16px;padding:14px 16px;margin-top:10px}summary{font-weight:800;cursor:pointer}
table{border-collapse:collapse;width:100%}th,td{border:1px solid #dbeafe;padding:10px;text-align:left}th{background:#eff6ff}
.crumb{color:#64748b;font-size:14px}.crumb a{color:#2563eb}footer{text-align:center;color:#64748b;padding:24px}"""


def e(s: str) -> str:
    return html.escape(s, quote=True)


def ga_snippet() -> str:
    if not GA_OK:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}"
            f"gtag('js',new Date());gtag('config','{GA_ID}');</script>")


def head(lang: str, title: str, desc: str, canonical: str, alternates: list, schema: list) -> str:
    alt = "".join(f'<link rel="alternate" hreflang="{e(h)}" href="{e(u)}">' for h, u in alternates)
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schema)
    return (f'<!DOCTYPE html><html lang="{e(lang)}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{e(title)}</title>"
            f'<meta name="description" content="{e(desc)}">'
            f'<link rel="canonical" href="{e(canonical)}">{alt}'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}">'
            f'<meta name="twitter:card" content="summary">{ld}{ga_snippet()}<style>{CSS}</style></head>')


def header(logo_href: str, badge: str) -> str:
    img = f'<img src="{e(logo_href)}" alt="ServiceApp">' if logo_href else ""
    return (f'<div class="top"><a class="logo" href="{MAIN_URL}">{img}Service<b>App</b></a>'
            f'<div class="badge">{e(badge)}</div></div>')


def cta_block(t: dict, lang: str, cc: str, city: str, utm_campaign: str) -> str:
    play = play_link(lang, cc) + f"&referrer={quote('utm_source=landing&utm_medium=organic&utm_campaign=' + utm_campaign, safe='')}"
    wa = f"https://wa.me/{whatsapp_phone(cc)}?text={quote(t['wa_text'].format(city=city))}"
    return (f'<p><a class="btn" href="{e(play)}" rel="noopener">{e(t["android"])}</a>'
            f'<a class="btn alt" href="{APPLE_LINK}" rel="noopener">{e(t["iphone"])}</a>'
            f'<a class="btn wa" href="{e(wa)}" rel="noopener">{e(t["whatsapp"])}</a></p>')


def variant_of(prefix: str):
    return next(v for v in VARIANTS if v[0] == prefix)

# ------------------------------------------------- South America products
# AI Receptionist plans: ONLY amounts present in
# ~/workspace/stripe-subscription/receptionist-prices.json (monthly,
# 100/300/800 minutes). Countries absent from that file get NO amounts:
# the LATAM_USD / WORLD_MID buckets in the file do not state which South
# American countries they cover, so mapping them would be inventing prices.
RECEPTIONIST_PLANS = {  # cc -> (currency label, [starter, pro, scale] display)
    "BR": ("BRL", ["R$ 97,00", "R$ 197,00", "R$ 397,00"]),
    "CL": ("CLP", ["$24.900", "$49.900", "$99.900"]),
    "CO": ("COP", ["$79.900", "$159.900", "$319.900"]),
    "PE": ("PEN", ["S/ 69,00", "S/ 139,00", "S/ 279,00"]),
    "UY": ("UYU", ["$990,00", "$1.990,00", "$3.990,00"]),
}
# Presupuesto packs (INICIO = 1 document, COMPLETO = 3 documents:
# quote + warranty + user manual). Prices as authorised 2026-12-24.
PRESUPUESTO_PRICES = {  # cc -> (inicio, completo)
    "BR": ("R$ 14,90", "R$ 49,90"), "CL": ("$1.990 CLP", "$7.990 CLP"),
    "CO": ("$7.900 COP", "$29.900 COP"), "PE": ("S/ 7,90 PEN", "S/ 29,90 PEN"),
    "UY": ("$99 UYU", "$399 UYU"),
}
PRESUPUESTO_DEFAULT = ("US$ 2.99", "US$ 9.99")

# cc, lang, country (local), capital/main cities, receptionist language note
SA_COUNTRIES = [
    ("AR", "es-AR", "Argentina", "Buenos Aires, Córdoba y Rosario"),
    ("BO", "es-BO", "Bolivia", "La Paz, Santa Cruz de la Sierra y Cochabamba"),
    ("BR", "pt-BR", "Brasil", "São Paulo, Rio de Janeiro, Belo Horizonte e Brasília"),
    ("CL", "es-CL", "Chile", "Santiago, Valparaíso y Concepción"),
    ("CO", "es-CO", "Colombia", "Bogotá, Medellín, Cali y Barranquilla"),
    ("EC", "es-EC", "Ecuador", "Quito, Guayaquil y Cuenca"),
    ("GY", "en-GY", "Guyana", "Georgetown, Linden and New Amsterdam"),
    ("PY", "es-PY", "Paraguay", "Asunción, Ciudad del Este y San Lorenzo"),
    ("PE", "es-PE", "Perú", "Lima, Arequipa, Trujillo y Cusco"),
    ("SR", "nl-SR", "Suriname", "Paramaribo en Lelydorp"),
    ("UY", "es-UY", "Uruguay", "Montevideo, Salto y Ciudad de la Costa"),
    ("VE", "es-VE", "Venezuela", "Caracas, Maracaibo, Valencia y Barquisimeto"),
]

PRODUCT_TEXTS = {
    "pt": {
        "rec_name": "Recepcionista Virtual com IA", "rec_slug": "recepcionista-ia",
        "rec_title": "Recepcionista Virtual com IA no {country} | ServiceApp",
        "rec_desc": "Recepcionista virtual com IA para empresas no {country}: atende ligações em português, registra pedidos e ajuda na agenda. Planos mensais em {currency}.",
        "rec_h1": "Recepcionista Virtual com IA no {country}",
        "rec_intro": "Para empresas e prestadores em {cities} e todo o {country}: a Recepcionista Virtual do ServiceApp atende ligações em português quando você não pode atender, registra o pedido do cliente e ajuda a organizar agenda e contatos no aplicativo.",
        "rec_points": ["Atendimento em português, com saudação configurável da sua empresa",
                       "Registro de pedidos e chamadas para você retornar depois",
                       "Agenda e contatos no mesmo aplicativo ServiceApp"],
        "plans": "Planos mensais ({currency})", "tier": "Plano", "minutes": "Minutos/mês", "price": "Preço/mês",
        "no_price": "Os planos para o {country} são apresentados na página da Recepcionista Virtual, com o preço vigente para o seu país antes da contratação.",
        "rec_cta": "Ver a Recepcionista Virtual", "per_month_note": "Assinatura mensal. Confira minutos, condições e preço final na página de contratação antes de assinar.",
        "pre_name": "Orçamento + Garantia + Manual", "pre_slug": "orcamento",
        "pre_title": "Orçamento profissional no {country} | ServiceApp",
        "pre_desc": "Crie orçamento, garantia e manual de uso para seus clientes no {country}. INICIO {inicio} (1 documento), COMPLETO {completo} (3 documentos), no aplicativo ServiceApp.",
        "pre_h1": "Orçamento, garantia e manual no {country}",
        "pre_intro": "Para prestadores em {cities} e todo o {country}: monte um orçamento profissional para o cliente e, no pacote COMPLETO, entregue também a garantia do serviço e o manual de uso, direto pelo aplicativo ServiceApp.",
        "pre_points": ["INICIO: 1 documento de orçamento para o cliente",
                       "COMPLETO: 3 documentos — orçamento, garantia e manual de uso",
                       "Pagamento dentro do aplicativo; documento liberado após a confirmação"],
        "pre_cta": "Baixar o aplicativo", "pack": "Pacote", "docs": "Documentos",
        "other_product": "Veja também", "other_countries": "Em outros países da América do Sul",
        "services_hub": "Profissionais e serviços no {country}",
    },
    "es": {
        "rec_name": "Recepcionista Virtual con IA", "rec_slug": "recepcionista-ia",
        "rec_title": "Recepcionista Virtual con IA en {country} | ServiceApp",
        "rec_desc": "Recepcionista virtual con IA para empresas en {country}: atiende llamadas en español, registra pedidos y ayuda con la agenda. Planes mensuales en {currency}.",
        "rec_h1": "Recepcionista Virtual con IA en {country}",
        "rec_intro": "Para empresas y prestadores en {cities} y todo {country}: la Recepcionista Virtual de ServiceApp atiende llamadas en español cuando no puedes contestar, registra el pedido del cliente y ayuda a organizar agenda y contactos en la app.",
        "rec_points": ["Atención en español, con saludo configurable de tu empresa",
                       "Registro de pedidos y llamadas para devolverlas después",
                       "Agenda y contactos en la misma app ServiceApp"],
        "plans": "Planes mensuales ({currency})", "tier": "Plan", "minutes": "Minutos/mes", "price": "Precio/mes",
        "no_price": "Los planes para {country} se muestran en la página de la Recepcionista Virtual, con el precio vigente para tu país antes de contratar.",
        "rec_cta": "Ver la Recepcionista Virtual", "per_month_note": "Suscripción mensual. Revisa minutos, condiciones y precio final en la página de contratación antes de suscribirte.",
        "pre_name": "Presupuesto + Garantía + Manual", "pre_slug": "presupuesto",
        "pre_title": "Presupuesto profesional en {country} | ServiceApp",
        "pre_desc": "Crea presupuesto, garantía y manual de uso para tus clientes en {country}. INICIO {inicio} (1 documento), COMPLETO {completo} (3 documentos), en la app ServiceApp.",
        "pre_h1": "Presupuesto, garantía y manual en {country}",
        "pre_intro": "Para prestadores en {cities} y todo {country}: arma un presupuesto profesional para el cliente y, con el paquete COMPLETO, entrega también la garantía del servicio y el manual de uso, directo desde la app ServiceApp.",
        "pre_points": ["INICIO: 1 documento de presupuesto para el cliente",
                       "COMPLETO: 3 documentos — presupuesto, garantía y manual de uso",
                       "Pago dentro de la app; documento liberado tras la confirmación"],
        "pre_cta": "Descargar la app", "pack": "Paquete", "docs": "Documentos",
        "other_product": "Ver también", "other_countries": "En otros países de Sudamérica",
        "services_hub": "Profesionales y servicios en {country}",
    },
    "en": {
        "rec_name": "AI Receptionist", "rec_slug": "ai-receptionist",
        "rec_title": "AI Receptionist in {country} | ServiceApp",
        "rec_desc": "AI receptionist for businesses in {country}: answers calls in English, records requests and helps with your calendar. Monthly plans.",
        "rec_h1": "AI Receptionist in {country}",
        "rec_intro": "For businesses and service providers in {cities} and across {country}: the ServiceApp AI Receptionist answers calls in English when you cannot pick up, records the customer's request and helps organise calendar and contacts in the app.",
        "rec_points": ["English-language answering with your own company greeting",
                       "Requests and calls recorded so you can follow up",
                       "Calendar and contacts in the same ServiceApp app"],
        "plans": "Monthly plans ({currency})", "tier": "Plan", "minutes": "Minutes/month", "price": "Price/month",
        "no_price": "Plans for {country} are shown on the AI Receptionist page, with the current price for your country before you subscribe.",
        "rec_cta": "See the AI Receptionist", "per_month_note": "Monthly subscription. Check minutes, terms and final price on the sign-up page before subscribing.",
        "pre_name": "Quote + Warranty + Manual", "pre_slug": "quote",
        "pre_title": "Professional quotes in {country} | ServiceApp",
        "pre_desc": "Create a quote, warranty and user manual for your customers in {country}. INICIO {inicio} (1 document), COMPLETO {completo} (3 documents), in the ServiceApp app.",
        "pre_h1": "Quote, warranty and manual in {country}",
        "pre_intro": "For service providers in {cities} and across {country}: build a professional quote for your customer and, with the COMPLETO pack, also deliver the service warranty and user manual, right from the ServiceApp app.",
        "pre_points": ["INICIO: 1 quote document for the customer",
                       "COMPLETO: 3 documents — quote, warranty and user manual",
                       "Payment inside the app; document released after confirmation"],
        "pre_cta": "Download the app", "pack": "Pack", "docs": "Documents",
        "other_product": "See also", "other_countries": "In other South American countries",
        "services_hub": "Professionals and services in {country}",
    },
    "nl": {
        "rec_name": "AI-Receptionist", "rec_slug": "ai-receptionist",
        "rec_title": "AI-Receptionist in {country} | ServiceApp",
        "rec_desc": "AI-receptionist voor bedrijven in {country}: beantwoordt gesprekken, registreert aanvragen en helpt met uw agenda. Maandabonnementen.",
        "rec_h1": "AI-Receptionist in {country}",
        "rec_intro": "Voor bedrijven en dienstverleners in {cities} en heel {country}: de AI-Receptionist van ServiceApp beantwoordt gesprekken wanneer u niet kunt opnemen, registreert de aanvraag van de klant en helpt agenda en contacten te organiseren in de app.",
        "rec_points": ["Begroeting instelbaar met uw eigen bedrijfsnaam",
                       "Aanvragen en gesprekken geregistreerd om later terug te bellen",
                       "Agenda en contacten in dezelfde ServiceApp-app"],
        "plans": "Maandabonnementen ({currency})", "tier": "Pakket", "minutes": "Minuten/maand", "price": "Prijs/maand",
        "no_price": "De pakketten voor {country} staan op de AI-Receptionist-pagina, met de actuele prijs voor uw land vóór u zich abonneert.",
        "rec_cta": "Bekijk de AI-Receptionist", "per_month_note": "Maandabonnement. Controleer minuten, voorwaarden en eindprijs op de aanmeldpagina voordat u zich abonneert.",
        "pre_name": "Offerte + Garantie + Handleiding", "pre_slug": "offerte",
        "pre_title": "Professionele offertes in {country} | ServiceApp",
        "pre_desc": "Maak een offerte, garantie en gebruikershandleiding voor uw klanten in {country}. INICIO {inicio} (1 document), COMPLETO {completo} (3 documenten), in de ServiceApp-app.",
        "pre_h1": "Offerte, garantie en handleiding in {country}",
        "pre_intro": "Voor dienstverleners in {cities} en heel {country}: maak een professionele offerte voor uw klant en lever met het COMPLETO-pakket ook de servicegarantie en gebruikershandleiding, direct vanuit de ServiceApp-app.",
        "pre_points": ["INICIO: 1 offertedocument voor de klant",
                       "COMPLETO: 3 documenten — offerte, garantie en gebruikershandleiding",
                       "Betaling in de app; document vrijgegeven na bevestiging"],
        "pre_cta": "Download de app", "pack": "Pakket", "docs": "Documenten",
        "other_product": "Zie ook", "other_countries": "In andere Zuid-Amerikaanse landen",
        "services_hub": "Vakmensen en diensten in {country}",
    },
}


def product_slug(kind: str, cc: str, lang: str) -> str:
    t = PRODUCT_TEXTS[lang.split("-")[0]]
    base = t["rec_slug"] if kind == "receptionist" else t["pre_slug"]
    return f"{base}-{cc.lower()}"


def build_pages() -> list:
    """Return list of page dicts: path, lang, title, desc, html, meta."""
    pages = []
    logo_exists = (ROOT / "logo.png").exists()

    # index equivalents for hreflang: (country, service key, city slug) -> pages
    equiv = {}
    for prefix, cc, lang, country, context, cities in VARIANTS:
        for key in SERVICE_KEYS:
            slug_svc = SERVICES[key][lang.split("-")[0]][0]
            for city_slug, city_name, region in cities:
                equiv.setdefault((cc, key, city_slug), []).append(
                    (lang, f"{prefix}-{slug_svc}-{city_slug}"))

    for prefix, cc, lang, country, context, cities in VARIANTS:
        base_lang = lang.split("-")[0]
        t = TEXTS[base_lang]
        for key in SERVICE_KEYS:
            svc_slug, svc_name, tasks = SERVICES[key][base_lang]
            for idx, (city_slug, city_name, region) in enumerate(cities):
                slug = f"{prefix}-{svc_slug}-{city_slug}"
                canonical = f"{BASE}/landing/{slug}/"
                fmt = dict(service=svc_name, service_low=svc_name[0].lower() + svc_name[1:],
                           city=city_name, region=region, country=country, tasks=tasks)
                title, desc = t["title"].format(**fmt), t["desc"].format(**fmt)
                variant_no = int(hashlib.sha256(slug.encode()).hexdigest(), 16) % len(t["intros"])
                intro = t["intros"][variant_no].format(**fmt)
                alternates = [(h, f"{BASE}/landing/{s}/") for h, s in equiv[(cc, key, city_slug)]]
                if len(alternates) > 1:
                    alternates.append(("x-default", f"{BASE}/landing/"))
                else:
                    alternates = [(lang, canonical), ("x-default", f"{BASE}/landing/")]
                faqs = [(q.format(**fmt), a.format(**fmt)) for q, a in t["faqs"]]
                schema = [
                    {"@context": "https://schema.org", "@type": "WebPage", "name": title,
                     "description": desc, "url": canonical, "inLanguage": lang,
                     "isPartOf": {"@type": "WebSite", "name": "ServiceApp", "url": f"{BASE}/"}},
                    {"@context": "https://schema.org", "@type": "FAQPage",
                     "mainEntity": [{"@type": "Question", "name": q,
                                     "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
                    {"@context": "https://schema.org", "@type": "MobileApplication", "name": "ServiceApp",
                     "operatingSystem": "Android, iOS", "applicationCategory": "BusinessApplication",
                     "downloadUrl": play_link(lang, cc)},
                ]
                other_svc = "".join(
                    f'<a href="../{prefix}-{SERVICES[k][base_lang][0]}-{city_slug}/">'
                    f'{e(SERVICES[k][base_lang][1])} — {e(city_name)}</a>'
                    for k in SERVICE_KEYS if k != key)
                others = [c for c in cities if c[0] != city_slug]
                rotated = others[idx % len(others):] + others[:idx % len(others)] if others else []
                other_cities = "".join(
                    f'<a href="../{prefix}-{svc_slug}-{c[0]}/">{e(svc_name)} — {e(c[1])}</a>'
                    for c in rotated[:8])
                product_links = ""
                if cc in [c[0] for c in SA_COUNTRIES]:
                    pt_ = PRODUCT_TEXTS[base_lang]
                    product_links = (
                        f'<div class="card"><h2>{e(pt_["other_product"])}</h2><div class="links">'
                        f'<a href="../{product_slug("receptionist", cc, lang)}/">{e(pt_["rec_name"])} — {e(country)}</a>'
                        f'<a href="../{product_slug("presupuesto", cc, lang)}/">{e(pt_["pre_name"])} — {e(country)}</a>'
                        f"</div></div>")
                steps = "".join(f"<li><b>{e(s[0])}.</b> {e(s[1].format(**fmt))}</li>" for s in t["steps"])
                faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faqs)
                body = (
                    f'<body>{header("../../logo.png" if logo_exists else "", t["official"])}'
                    f'<div class="wrap"><p class="crumb"><a href="../">{e(t["all"])}</a> › '
                    f'<a href="../{prefix}/">{e(country)}</a> › {e(svc_name)} — {e(city_name)}</p>'
                    f'<div class="card"><h1>{e(t["h1"].format(**fmt))}</h1><p class="lead">{e(intro)}</p>'
                    f'<p>{e(context[0].upper() + context[1:])}. {e(t["avail"].format(**fmt))}</p>'
                    f'{cta_block(t, lang, cc, city_name, slug)}</div>'
                    f'<div class="card"><h2>{e(t["how"])}</h2><ol>{steps}</ol></div>'
                    f'<div class="card"><h2>{e(t["pro_title"].format(**fmt))}</h2>'
                    f'<p>{e(t["pro_body"].format(**fmt))}</p>{cta_block(t, lang, cc, city_name, slug)}</div>'
                    f'<div class="card"><h2>{e(t["faq_title"])}</h2>{faq_html}</div>'
                    f"{product_links}"
                    f'<div class="card"><h2>{e(t["other_services"].format(**fmt))}</h2>'
                    f'<div class="links">{other_svc}</div>'
                    f'<h2>{e(t["other_cities"].format(**fmt))}</h2><div class="links">{other_cities}</div>'
                    f'<p><a href="../{prefix}/">{e(t["hub"].format(**fmt))}</a> · '
                    f'<a href="{MOBILE_URL}">{e(t["free"])}: mobile.serviceapp.mobi</a></p></div></div>'
                    f"<footer>ServiceApp · {e(t['official'])}</footer></body></html>")
                pages.append({"path": f"landing/{slug}/", "lang": lang, "country": cc,
                              "kind": "service", "service": key, "city": city_slug,
                              "title": title, "html": head(lang, title, desc, canonical, alternates, schema) + body})

    # country-language hubs + root hub
    hub_links_root = []
    for prefix, cc, lang, country, context, cities in VARIANTS:
        base_lang = lang.split("-")[0]
        t = TEXTS[base_lang]
        canonical = f"{BASE}/landing/{prefix}/"
        title = f"ServiceApp — {country} | {t['official']}"
        desc = f"{t['hub'].format(country=country)}: {context}."
        groups = ""
        for key in SERVICE_KEYS:
            svc_slug, svc_name, _ = SERVICES[key][base_lang]
            links = "".join(f'<a href="../{prefix}-{svc_slug}-{c[0]}/">{e(svc_name)} — {e(c[1])}</a>' for c in cities)
            groups += f"<h2>{e(svc_name)}</h2><div class=\"links\">{links}</div>"
        schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": title,
                   "description": desc, "url": canonical, "inLanguage": lang}]
        body = (f'<body>{header("../../logo.png" if logo_exists else "", t["official"])}'
                f'<div class="wrap"><p class="crumb"><a href="../">{e(t["all"])}</a> › {e(country)}</p>'
                f'<div class="card"><h1>ServiceApp — {e(country)}</h1><p class="lead">{e(desc)}</p>'
                f'{cta_block(t, lang, cc, country, "hub-" + prefix)}{groups}</div></div>'
                f"<footer>ServiceApp · {e(t['official'])}</footer></body></html>")
        pages.append({"path": f"landing/{prefix}/", "lang": lang, "country": cc, "kind": "hub",
                      "title": title,
                      "html": head(lang, title, desc, canonical,
                                   [(lang, canonical), ("x-default", f"{BASE}/landing/")], schema) + body})
        hub_links_root.append((lang, country, prefix))

    # product pages (South America) + product hubs
    for kind in ("receptionist", "presupuesto"):
        hub_slug = "ai-receptionist" if kind == "receptionist" else "presupuesto"
        hub_canonical = f"{BASE}/landing/{hub_slug}/"
        hub_title = ("AI Receptionist — South America | ServiceApp" if kind == "receptionist"
                     else "Presupuesto + Garantía + Manual — Sudamérica | ServiceApp")
        hub_links = ""
        for cc, lang, country, cities_note in SA_COUNTRIES:
            slug = product_slug(kind, cc, lang)
            name = PRODUCT_TEXTS[lang.split("-")[0]]["rec_name" if kind == "receptionist" else "pre_name"]
            hub_links += f'<a href="../{slug}/">{e(name)} — {e(country)}</a>'
        schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": hub_title,
                   "url": hub_canonical, "inLanguage": "en"}]
        body = (f'<body>{header("../../logo.png" if logo_exists else "", "ServiceApp")}'
                f'<div class="wrap"><p class="crumb"><a href="../">ServiceApp — Americas</a></p>'
                f'<div class="card"><h1>{e(hub_title.split(" | ")[0])}</h1>'
                f'<div class="links">{hub_links}</div></div></div>'
                f"<footer>ServiceApp</footer></body></html>")
        pages.append({"path": f"landing/{hub_slug}/", "lang": "en", "country": "SA",
                      "kind": f"{kind}-hub", "title": hub_title,
                      "html": head("en", hub_title, hub_title, hub_canonical,
                                   [("en", hub_canonical), ("x-default", hub_canonical)], schema) + body})

        for cc, lang, country, cities_note in SA_COUNTRIES:
            base_lang = lang.split("-")[0]
            pt_ = PRODUCT_TEXTS[base_lang]
            t = TEXTS[base_lang]
            slug = product_slug(kind, cc, lang)
            canonical = f"{BASE}/landing/{slug}/"
            inicio, completo = PRESUPUESTO_PRICES.get(cc, PRESUPUESTO_DEFAULT)
            currency = RECEPTIONIST_PLANS.get(cc, ("", []))[0]
            fmt = dict(country=country, cities=cities_note, currency=currency or "USD",
                       inicio=inicio, completo=completo)
            if kind == "receptionist":
                desc_tpl = pt_["rec_desc"]
                if cc not in RECEPTIONIST_PLANS:  # no verified currency/price for this country
                    desc_tpl = re.sub(r" (?:en|em) \{currency\}", "", desc_tpl)
                title, desc = pt_["rec_title"].format(**fmt), desc_tpl.format(**fmt)
                if cc in RECEPTIONIST_PLANS:
                    cur, amounts = RECEPTIONIST_PLANS[cc]
                    rows = "".join(
                        f"<tr><td>{tier}</td><td>{mins}</td><td>{e(amount)} {cur}</td></tr>"
                        for tier, mins, amount in zip(["Starter", "Pro", "Scale"],
                                                      ["100", "300", "800"], amounts))
                    price_block = (f"<h2>{e(pt_['plans'].format(currency=cur))}</h2><table>"
                                   f"<tr><th>{e(pt_['tier'])}</th><th>{e(pt_['minutes'])}</th>"
                                   f"<th>{e(pt_['price'])}</th></tr>{rows}</table>"
                                   f"<p>{e(pt_['per_month_note'])}</p>")
                    offers = [{"@type": "Offer", "name": tier, "priceCurrency": cur,
                               "price": amount.replace("R$ ", "").replace("S/ ", "").replace("$", "")
                               .replace(".", "").replace(",", ".")}
                              for tier, amount in zip(["Starter", "Pro", "Scale"], amounts)]
                else:
                    price_block = f"<p>{e(pt_['no_price'].format(**fmt))}</p>"
                    offers = []
                utm = f"https://receptionist.serviceapp.mobi/?utm_source=landing&utm_medium=organic&utm_campaign=receptionist-{cc.lower()}"
                main_cta = f'<p><a class="btn" href="{e(utm)}" rel="noopener">{e(pt_["rec_cta"])}</a></p>'
                intro, points = pt_["rec_intro"].format(**fmt), pt_["rec_points"]
                h1 = pt_["rec_h1"].format(**fmt)
                schema_extra = {"@context": "https://schema.org", "@type": "Product",
                                "name": f"{pt_['rec_name']} — {country}", "description": desc,
                                "url": canonical, **({"offers": offers} if offers else {})}
            else:
                title, desc = pt_["pre_title"].format(**fmt), pt_["pre_desc"].format(**fmt)
                price_block = (f"<table><tr><th>{e(pt_['pack'])}</th><th>{e(pt_['docs'])}</th>"
                               f"<th>{e(pt_['price'])}</th></tr>"
                               f"<tr><td>INICIO</td><td>1</td><td>{e(inicio)}</td></tr>"
                               f"<tr><td>COMPLETO</td><td>3</td><td>{e(completo)}</td></tr></table>")
                main_cta = cta_block(t, lang, cc, country, slug)
                intro, points = pt_["pre_intro"].format(**fmt), pt_["pre_points"]
                h1 = pt_["pre_h1"].format(**fmt)
                schema_extra = {"@context": "https://schema.org", "@type": "Product",
                                "name": f"{pt_['pre_name']} — {country}", "description": desc,
                                "url": canonical}
            other_kind = "presupuesto" if kind == "receptionist" else "receptionist"
            other_name = pt_["pre_name" if kind == "receptionist" else "rec_name"]
            other_countries = "".join(
                f'<a href="../{product_slug(kind, c2, l2)}/">{e(n2)}</a>'
                for c2, l2, n2, _ in SA_COUNTRIES if c2 != cc)
            variant_prefix = next(v[0] for v in VARIANTS if v[1] == cc)
            points_html = "".join(f"<li>{e(p)}</li>" for p in points)
            schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": title,
                       "description": desc, "url": canonical, "inLanguage": lang}, schema_extra]
            body = (
                f'<body>{header("../../logo.png" if logo_exists else "", t["official"])}'
                f'<div class="wrap"><p class="crumb"><a href="../">{e(t["all"])}</a> › '
                f'<a href="../{hub_slug}/">{e(pt_["rec_name" if kind == "receptionist" else "pre_name"])}</a> › {e(country)}</p>'
                f'<div class="card"><h1>{e(h1)}</h1><p class="lead">{e(intro)}</p>'
                f"<ul>{points_html}</ul>{price_block}{main_cta}</div>"
                f'<div class="card"><h2>{e(pt_["other_product"])}</h2><div class="links">'
                f'<a href="../{product_slug(other_kind, cc, lang)}/">{e(other_name)} — {e(country)}</a>'
                f'<a href="../{variant_prefix}/">{e(pt_["services_hub"].format(**fmt))}</a></div>'
                f'<h2>{e(pt_["other_countries"])}</h2><div class="links">{other_countries}</div></div></div>'
                f"<footer>ServiceApp · {e(t['official'])}</footer></body></html>")
            pages.append({"path": f"landing/{slug}/", "lang": lang, "country": cc,
                          "kind": kind, "title": title,
                          "html": head(lang, title, desc, canonical,
                                       [(lang, canonical), ("x-default", hub_canonical)], schema) + body})

    # root landing hub
    canonical = f"{BASE}/landing/"
    title = "ServiceApp — Americas | Find professionals, AI Receptionist, Presupuesto"
    desc = ("ServiceApp across the Americas: find local professionals or offer your services, "
            "AI Receptionist and Presupuesto + Garantía + Manual in South America.")
    links = "".join(f'<a href="{prefix}/">{e(country)} ({e(lang)})</a>' for lang, country, prefix in hub_links_root)
    schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": title,
               "description": desc, "url": canonical, "inLanguage": "en"}]
    body = (f'<body>{header("../logo.png" if logo_exists else "", "ServiceApp")}'
            f'<div class="wrap"><div class="card"><h1>ServiceApp — Americas</h1>'
            f'<p class="lead">{e(desc)}</p><div class="links">{links}'
            f'<a href="ai-receptionist/">AI Receptionist — South America</a>'
            f'<a href="presupuesto/">Presupuesto + Garantía + Manual — Sudamérica</a>'
            f"</div></div></div><footer>ServiceApp</footer></body></html>")
    pages.append({"path": "landing/", "lang": "en", "country": "AMERICAS", "kind": "root-hub",
                  "title": title,
                  "html": head("en", title, desc, canonical,
                               [("en", canonical), ("x-default", canonical)], schema) + body})
    return pages


def main() -> int:
    pages = build_pages()
    landing = SITE / "landing"
    if landing.exists():
        shutil.rmtree(landing)
    for page in pages:
        dest = SITE / page["path"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page["html"], encoding="utf-8")
    if (ROOT / "logo.png").exists():
        SITE.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "logo.png", SITE / "logo.png")
    manifest = [{k: p[k] for k in ("path", "lang", "country", "kind", "title") if k in p}
                | ({"service": p["service"], "city": p["city"]} if p["kind"] == "service" else {})
                for p in pages]
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "landing-manifest.json").write_text(
        json.dumps({"base": BASE, "pages": manifest}, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    counts = Counter((p["kind"], p["country"]) for p in pages)
    for (kind, cc), n in sorted(counts.items()):
        print(f"{kind} {cc}: {n}")
    print(f"Created {len(pages)} landing pages "
          f"({sum(1 for p in pages if p['kind'] == 'service')} service, "
          f"{sum(1 for p in pages if p['kind'] in ('receptionist', 'presupuesto'))} product, "
          f"{sum(1 for p in pages if 'hub' in p['kind'])} hubs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
