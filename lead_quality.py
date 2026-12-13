"""Jakość leadów: bezpośredni link, kraj z treści, odrzucenia.

Google News RSS nie zwraca permalinku posta — link news.google.com/rss/...
nie jest linkiem do posta i lead z takim linkiem nie jest gotowy do akcji
(nie da się otworzyć posta ani sprawdzić istniejących komentarzy).
"""
import re
from urllib.parse import urlsplit

DIRECT_POST_PATTERNS = [
    re.compile(r"facebook\.com/groups/[^/]+/(permalink|posts)/[^/?#]+", re.I),
    re.compile(r"facebook\.com/[^/]+/posts/[^/?#]+", re.I),
    re.compile(r"facebook\.com/permalink\.php\?.*story_fbid=", re.I),
    re.compile(r"instagram\.com/(p|reel)/[^/?#]+", re.I),
    re.compile(r"tiktok\.com/@[^/]+/video/\d+", re.I),
]

# Miejsca rozpoznawane z treści posta. Kod spoza COUNTRIES (np. ES) jest
# celowy: nagłówek ma pokazać prawdziwy kraj, a nie kraj zapytania RSS.
PLACE_HINTS = [
    ("ES", "Hiszpania", r"\b(españa|espana|madrid|sevilla|dos hermanas|marbella|estepona|barcelona|valencia)\b"),
    ("AD", "Andora", r"\b(andorra|encamp)\b"),
    ("IS", "Islandia", r"\b(islandia|iceland|reykjavik|kennitala)\b"),
    ("CR", "Kostaryka", r"\b(costa rica|heredia|san josé, costa rica)\b"),
    ("AR", "Argentyna", r"\b(argentina|córdoba capital|comodoro rivadavia|buenos aires)\b"),
    ("CL", "Chile", r"\b(chile|santiago de chile|concepción, chile|coronel, chile|región metropolitana)\b"),
    ("BR", "Brazylia", r"\b(são paulo|sao paulo|brasil|rio de janeiro|zona sul de sp)\b"),
    ("MX", "Meksyk", r"\b(méxico|mexico|cdmx|monterrey|guadalajara)\b"),
    ("PE", "Peru", r"\b(perú|peru|lima|arequipa|trujillo|ventanilla)\b"),
    ("PY", "Paragwaj", r"\b(paraguay|asunción|asuncion|encarnación|san lorenzo, paraguay)\b"),
    ("UY", "Urugwaj", r"\b(uruguay|montevideo|maldonado|canelones)\b"),
    ("BO", "Boliwia", r"\b(bolivia|la paz, bolivia|santa cruz, bolivia)\b"),
    ("EC", "Ekwador", r"\b(ecuador|quito|guayaquil)\b"),
    ("CO", "Kolumbia", r"\b(colombia|bogotá|bogota|medellín|medellin)\b"),
    ("VE", "Wenezuela", r"\b(venezuela|caracas)\b"),
    ("US", "USA", r"\b(united states|usa|dallas|houston|miami)\b"),
]

MINOR_RE = re.compile(
    r"\b(tengo|tenho|i am|i'm|soy de|idade de|edad de)\s*(1[0-7])\s*(años|anos|years old)\b"
    r"|\b(1[0-7])\s*(años|anos)\s*(de edad)?\b.*\b(busco trabajo|procuro trabalho)\b",
    re.I,
)
COMPANY_JOB_AD_RE = re.compile(
    r"(seguimos creciendo|únete a nuestro equipo|unete a nuestro equipo|"
    r"oportunidad laboral en|estamos contratando|contratamos personal|"
    r"se busca personal|vacante(s)? disponible|envía tu cv|envia tu cv|"
    r"we are hiring|join our team|now hiring)",
    re.I,
)
# Silne sygnały oferty usług — muszą wygrać z wzorcem seekera
# (np. "Need a plumber!? Call anytime" to oferta hydraulika, nie seeker).
PROVIDER_OFFER_RE = re.compile(
    r"(ofrezco (mis )?servicios|hago trabajos de|faço serviços de|"
    r"call (or text|anytime|now)|text anytime|licensed #|check us out|"
    r"offering (handyman|plumbing|electrical|cleaning|painting) services|"
    r"need a (plumber|electrician|handyman)\s*[!?].{0,40}(call|text))",
    re.I,
)


def is_direct_post_url(url: str) -> bool:
    url = (url or "").strip()
    if not url:
        return False
    host = urlsplit(url).netloc.lower()
    if "news.google." in host or "resend" in host:
        return False
    return any(p.search(url) for p in DIRECT_POST_PATTERNS)


def detect_country_from_text(title: str, content: str):
    """(kod, nazwa) z treści posta albo (None, 'nieznana'). Nigdy z zapytania."""
    text = f"{title or ''} {content or ''}".lower()
    for code, name, pattern in PLACE_HINTS:
        if re.search(pattern, text, re.I):
            return code, name
    return None, "nieznana"


def rejection_reason(title: str, content: str):
    text = f"{title or ''} {content or ''}"
    if MINOR_RE.search(text):
        return "osoba niepełnoletnia"
    if COMPANY_JOB_AD_RE.search(text):
        return "oferta pracy firmy"
    return None


def enrich_lead(lead: dict) -> dict:
    """Dokłada pola jakości; nie zmienia istniejących pól leada."""
    url = lead.get("url", "")
    lead["direct_url"] = url if is_direct_post_url(url) else ""
    lead["actionable"] = bool(lead["direct_url"])
    code, name = detect_country_from_text(lead.get("title", ""), lead.get("content_snippet") or lead.get("content", ""))
    lead["country_detected"] = code
    lead["country_label"] = name
    return lead
