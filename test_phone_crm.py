import os
import io
import urllib.error
import unittest
import tempfile
from unittest.mock import patch

from phone_utils import extract_phone, is_brazilian_mobile
from sources.webhook_server import _detect_country, normalize_webhook_payload
from config import matches_city_filter
import database
from sources.public_rss_monitor import PublicSocialRSSMonitor


class PhoneAndRioTests(unittest.TestCase):
    def test_brazil_mobile_and_landline_normalization(self):
        mobile = extract_phone("Contato: +55 (11) 91234-5678", "BR")
        landline = extract_phone("Telefone: (11) 3234-5678", "BR")
        self.assertEqual(mobile, "+5511912345678")
        self.assertEqual(landline, "+551132345678")
        self.assertTrue(is_brazilian_mobile(mobile, "BR"))
        self.assertFalse(is_brazilian_mobile(landline, "BR"))

    def test_unknown_country_is_not_assumed_brazil(self):
        self.assertIsNone(_detect_country("", "General group", "Need a plumber"))
        self.assertEqual(_detect_country("", "Grupo Copacabana", "Preciso de eletricista"), "BR")
        item = normalize_webhook_payload("facebook", {"groupName": "General group", "text": "Need a plumber"})
        self.assertEqual(item["country"], "UNKNOWN")
        self.assertIsNone(extract_phone("Call 11 91234-5678", "UNKNOWN"))

    def test_international_phone_requires_explicit_country_prefix(self):
        self.assertEqual(extract_phone("WhatsApp +52 55 1234 5678", "UNKNOWN"), "+525512345678")

    def test_rio_city_filter(self):
        self.assertTrue(matches_city_filter("Preciso de eletricista em Copacabana", "", "", "Rio de Janeiro"))
        self.assertTrue(matches_city_filter("Procuro diarista", "Atendo Barra da Tijuca", "", "Rio de Janeiro"))
        self.assertFalse(matches_city_filter("Busco plomero em Monterrey", "", "", "Rio de Janeiro"))

    def test_sqlite_phone_column_migration_and_save(self):
        with tempfile.TemporaryDirectory() as directory:
            database.DB_PATH = os.path.join(directory, "test.db")
            import sqlite3
            conn = sqlite3.connect(database.DB_PATH)
            conn.execute("""CREATE TABLE leads (
                post_id TEXT PRIMARY KEY, platform TEXT NOT NULL, country TEXT DEFAULT 'BR',
                source_channel TEXT NOT NULL, title TEXT, url TEXT, author TEXT,
                content_snippet TEXT, lead_type TEXT, ai_draft TEXT,
                notified INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            conn.commit()
            conn.close()
            database.init_db()
            saved = database.save_lead({
                "post_id": "test-mobile", "platform": "facebook", "country": "BR",
                "source_channel": "Rio", "title": "Electrician", "url": "https://example.com/post",
                "author": "Test", "content_snippet": "Call +5511912345678",
                "lead_type": "SERVICE_SEEKER", "ai_draft": "reply",
                "phone": "+5511912345678",
            })
            self.assertTrue(saved)
            conn = sqlite3.connect(database.DB_PATH)
            row = conn.execute("SELECT phone FROM leads WHERE post_id='test-mobile'").fetchone()
            conn.close()
            self.assertEqual(row[0], "+5511912345678")

    def test_dataverse_sync_is_off_without_explicit_opt_in(self):
        from dataverse_sync import sync_lead
        with patch.dict(os.environ, {"DATAVERSE_SYNC_ENABLED": "false"}, clear=False):
            self.assertEqual(sync_lead({"url": "https://example.com/post"}), "disabled")


if __name__ == "__main__":
    unittest.main()


class PublicRssRetryTests(unittest.TestCase):
    def test_http_429_is_retried_with_bounded_backoff(self):
        cfg = {
            "query": "ServiceApp plumber",
            "hl": "pt-BR",
            "gl": "BR",
            "ceid": "BR:pt-419",
            "platform": "facebook",
            "country": "BR",
            "channel": "Facebook public mentions",
        }
        xml = (
            b"<rss><channel><item><title>Need a plumber</title>"
            b"<link>https://example.com/post</link>"
            b"<description>Need a plumber today</description>"
            b"</item></channel></rss>"
        )
        class RssResponse(io.BytesIO):
            status = 200
        rate_limited = urllib.error.HTTPError(
            "https://news.google.com/rss/search", 429, "Too Many Requests", {}, None
        )
        with patch("sources.public_rss_monitor.urllib.request.urlopen",
                   side_effect=[rate_limited, RssResponse(xml)]) as open_url, \
             patch("sources.public_rss_monitor.time.sleep") as sleep:
            results = PublicSocialRSSMonitor().fetch_query(cfg)
        self.assertEqual(len(results), 1)
        self.assertEqual(open_url.call_count, 2)
        sleep.assert_called_once()
