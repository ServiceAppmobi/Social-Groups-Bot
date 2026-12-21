import hashlib
import re
import sqlite3
import unicodedata
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from config import DB_PATH


def _normalise_text(value):
    value = unicodedata.normalize("NFKD", str(value or "").lower())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _canonical_url(value):
    value = str(value or "").strip()
    if not value:
        return ""
    try:
        parts = urlsplit(value)
        if not parts.netloc:
            return value.rstrip("/").lower()
        host = parts.netloc.lower().removeprefix("www.")
        path = re.sub(r"/+", "/", parts.path or "").rstrip("/")
        ignored = {"fbclid", "gclid", "igshid", "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref"}
        query = urlencode(sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in ignored))
        return urlunsplit((parts.scheme.lower() or "https", host, path, query, ""))
    except Exception:
        return value.rstrip("/").lower()


def lead_fingerprints(lead):
    """Stable cross-platform identities for one underlying lead/post."""
    country = str(lead.get("country") or "BR").upper()
    lead_type = str(lead.get("lead_type") or "")
    keys = set()
    canonical_url = _canonical_url(lead.get("url"))
    if canonical_url:
        keys.add("url:" + canonical_url)

    raw = str(lead.get("title") or "") + " " + str(lead.get("content_snippet") or lead.get("content") or "")
    for email in re.findall(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", raw, re.I):
        keys.add("email:" + email.lower())
    for phone in re.findall(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)", raw):
        digits = re.sub(r"\D", "", phone)
        if len(digits) >= 9:
            keys.add("phone:" + digits)

    normalised = _normalise_text(raw)
    if len(normalised) >= 35:
        digest = hashlib.sha256((country + "|" + lead_type + "|" + normalised).encode("utf-8")).hexdigest()
        keys.add("text:" + digest)

    author = _normalise_text(lead.get("author"))
    if author and author not in {"usuario", "unknown", "anonimo"} and len(normalised) >= 20:
        digest = hashlib.sha256((country + "|" + lead_type + "|" + author + "|" + normalised).encode("utf-8")).hexdigest()
        keys.add("author-text:" + digest)
    return sorted(keys)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            post_id TEXT PRIMARY KEY, platform TEXT NOT NULL, country TEXT DEFAULT 'BR',
            source_channel TEXT NOT NULL, title TEXT, url TEXT, author TEXT,
            content_snippet TEXT, lead_type TEXT, ai_draft TEXT, phone TEXT,
            notified INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    columns = {row[1] for row in cur.execute("PRAGMA table_info(leads)").fetchall()}
    if "phone" not in columns:
        cur.execute("ALTER TABLE leads ADD COLUMN phone TEXT")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lead_fingerprints (
            fingerprint TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Index every lead already in the database, so old notifications count too.
    cur.execute("SELECT post_id, platform, country, title, url, author, content_snippet, lead_type FROM leads")
    for row in cur.fetchall():
        lead = {"post_id": row[0], "platform": row[1], "country": row[2], "title": row[3],
                "url": row[4], "author": row[5], "content_snippet": row[6], "lead_type": row[7]}
        for fingerprint in lead_fingerprints(lead):
            cur.execute("INSERT OR IGNORE INTO lead_fingerprints (fingerprint, post_id) VALUES (?, ?)", (fingerprint, row[0]))
    conn.commit()
    conn.close()


def is_post_seen(post_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM leads WHERE post_id = ?", (post_id,))
    exists = cur.fetchone() is not None
    conn.close()
    return exists


def is_lead_duplicate(lead: dict) -> bool:
    keys = lead_fingerprints(lead)
    if not keys:
        return False
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in keys)
    cur.execute(f"SELECT 1 FROM lead_fingerprints WHERE fingerprint IN ({placeholders}) LIMIT 1", keys)
    exists = cur.fetchone() is not None
    conn.close()
    return exists


def save_lead(lead: dict, notified: int = 0) -> bool:
    """Save once; False means the post or equivalent cross-platform lead already exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    keys = lead_fingerprints(lead)
    try:
        if keys:
            placeholders = ",".join("?" for _ in keys)
            cur.execute(f"SELECT 1 FROM lead_fingerprints WHERE fingerprint IN ({placeholders}) LIMIT 1", keys)
            if cur.fetchone():
                return False
        cur.execute("""
            INSERT OR IGNORE INTO leads
            (post_id, platform, country, source_channel, title, url, author, content_snippet, lead_type, ai_draft, phone, notified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (lead["post_id"], lead.get("platform", "social"), lead.get("country", "BR"),
              lead.get("source_channel", ""), lead.get("title", ""), lead.get("url", ""),
              lead.get("author", ""), lead.get("content_snippet", ""), lead.get("lead_type", ""),
              lead.get("ai_draft", ""), lead.get("phone"), notified))
        if cur.rowcount == 0:
            return False
        for fingerprint in keys:
            cur.execute("INSERT OR IGNORE INTO lead_fingerprints (fingerprint, post_id) VALUES (?, ?)", (fingerprint, lead["post_id"]))
        conn.commit()
        return True
    finally:
        conn.close()


def mark_notified(post_id: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE leads SET notified = 1 WHERE post_id = ?", (post_id,))
    conn.commit()
    conn.close()


def get_stats() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    stats = {}
    queries = {
        "total": "SELECT COUNT(*) FROM leads",
        "whatsapp": "SELECT COUNT(*) FROM leads WHERE platform = 'whatsapp'",
        "facebook": "SELECT COUNT(*) FROM leads WHERE platform = 'facebook'",
        "tiktok": "SELECT COUNT(*) FROM leads WHERE platform = 'tiktok'",
        "brazil": "SELECT COUNT(*) FROM leads WHERE country = 'BR'",
        "mexico": "SELECT COUNT(*) FROM leads WHERE country = 'MX'",
        "notified": "SELECT COUNT(*) FROM leads WHERE notified = 1",
    }
    for key, sql in queries.items():
        cur.execute(sql)
        stats[key] = cur.fetchone()[0]
    cur.execute("SELECT country, COUNT(*) FROM leads GROUP BY country ORDER BY COUNT(*) DESC")
    stats["by_country"] = {row[0] or "BR": row[1] for row in cur.fetchall()}
    conn.close()
    return stats
