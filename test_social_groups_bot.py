import unittest

from analyzer import LeadAnalyzer
from config import GOOGLE_PLAY_URL
from database import init_db, is_lead_duplicate, save_lead
import os
import tempfile
from sources.public_rss_monitor import PublicSocialRSSMonitor
from sources.webhook_server import normalize_webhook_payload
from sources.whatsapp_importer import parse_whatsapp_export_text


class TestSocialGroupsBot(unittest.TestCase):
    def test_google_play_url_present_in_all_mock_drafts(self):
        analyzer = LeadAnalyzer(api_key="")
        posts = PublicSocialRSSMonitor.get_mock_posts()
        self.assertEqual(len(posts), 6)
        for post in posts:
            lead_type, draft = analyzer.analyze(
                post["title"], post["content"], country=post["country"], platform=post["platform"]
            )
            self.assertIn(lead_type, ("SERVICE_SEEKER", "WORK_SEEKER"))
            self.assertIn(GOOGLE_PLAY_URL, draft)

    def test_whatsapp_export_parser_extracts_br_and_mx_leads(self):
        sample = (
            "22/11/2026 14:10 - Maria: Boa tarde grupo! Preciso de encanador urgente na Zona Sul.\n"
            "22/11/2026 14:12 - Pedro: Bom dia pessoal, tudo bem?\n"
            "[22/11/2026, 15:05:11] Carlos: Busco plomero en CDMX para fuga en cocina\n"
        )
        msgs = parse_whatsapp_export_text(sample, group_name="Servicos SP", country="BR")
        self.assertEqual(len(msgs), 3)
        self.assertEqual(msgs[0]["author"], "Maria")
        analyzer = LeadAnalyzer(api_key="")
        lt, draft = analyzer.analyze(msgs[0]["title"], msgs[0]["content"], country="BR", platform="whatsapp")
        self.assertEqual(lt, "SERVICE_SEEKER")
        self.assertIn("pl.serviceapp", draft)

    def test_webhook_normalization_for_whatsapp_facebook_tiktok(self):
        wpp = normalize_webhook_payload(
            "whatsapp",
            {"sender": "525512345678", "groupName": "Oficios CDMX", "pushName": "Juan", "text": "Busco electricista"},
        )
        self.assertEqual(wpp["platform"], "whatsapp")
        self.assertEqual(wpp["country"], "MX")

        fb = normalize_webhook_payload(
            "facebook",
            {"groupName": "Serviços SP", "author": "Ana", "text": "Indicação de diarista?", "url": "https://facebook.com/groups/1/posts/2"},
        )
        self.assertEqual(fb["platform"], "facebook")
        self.assertEqual(fb["country"], "BR")

        tt = normalize_webhook_payload(
            "tiktok",
            {"author": "@plomero_mty", "comment": "Ofrezco mis servicios de plomería en Monterrey", "url": "https://tiktok.com/@plomero_mty/video/1"},
        )
        self.assertEqual(tt["platform"], "tiktok")
        self.assertEqual(tt["country"], "MX")

    def test_global_countries_singapore_japan_us_canada_south_america(self):
        from config import COUNTRIES, PUBLIC_RSS_QUERIES

        expected = {"BR", "MX", "AR", "CO", "CL", "PE", "EC", "VE", "UY", "PY", "BO", "GY", "SR", "US", "CA", "SG", "JP"}
        self.assertTrue(expected.issubset(set(COUNTRIES.keys())))
        rss_countries = {q["country"] for q in PUBLIC_RSS_QUERIES}
        self.assertTrue(expected.issubset(rss_countries))

        analyzer = LeadAnalyzer(api_key="")
        for code, text in [
            ("SG", "Looking for a reliable handyman or aircon servicing in Singapore"),
            ("JP", "東京でおすすめの水道修理業者を探しています"),
            ("US", "Need a plumber in Dallas for kitchen leak"),
            ("CA", "Looking for a good electrician in Toronto"),
            ("CO", "Busco plomero urgente en Bogotá"),
            ("PE", "Busco gasfitero en Lima"),
        ]:
            lt, draft = analyzer.analyze(text, text, country=code, platform="facebook")
            self.assertEqual(lt, "SERVICE_SEEKER", f"Failed for {code}")
            self.assertIn(GOOGLE_PLAY_URL, draft)

    def test_sao_paulo_only_default_mode(self):
        from config import CITY_FILTER, get_active_rss_queries, matches_city_filter

        self.assertEqual(CITY_FILTER, "São Paulo")
        active = get_active_rss_queries()
        self.assertEqual(len(active), 3)
        self.assertTrue(all("São Paulo" in q["channel"] for q in active))
        self.assertTrue(matches_city_filter("Preciso de eletricista em São Paulo", "Zona Sul"))
        self.assertFalse(matches_city_filter("Busco plomero en Monterrey", "Nuevo León"))

    def test_cross_platform_duplicate_detection(self):
        import database
        original_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmp:
            database.DB_PATH = os.path.join(tmp, "leads.db")
            try:
                init_db()
                first = {
                    "post_id": "fb-1", "platform": "facebook", "country": "BR",
                    "source_channel": "Facebook", "title": "Preciso de eletricista na Zona Sul",
                    "url": "https://facebook.com/groups/1/posts/123?fbclid=tracking",
                    "author": "Maria", "content_snippet": "Preciso de eletricista urgente na Zona Sul de São Paulo, alguém indica?",
                    "lead_type": "SERVICE_SEEKER", "ai_draft": "draft",
                }
                self.assertTrue(save_lead(first))
                second = dict(first)
                second.update({"post_id": "tt-99", "platform": "tiktok", "source_channel": "TikTok",
                               "url": "https://www.facebook.com/groups/1/posts/123/"})
                self.assertTrue(is_lead_duplicate(second))
                self.assertFalse(save_lead(second))
                contact = dict(first)
                contact.update({"post_id": "wa-2", "platform": "whatsapp", "url": "https://chat.whatsapp.com/other",
                                "title": "Kontakt", "content_snippet": "Pode ligar para +55 11 99876-5432"})
                self.assertTrue(is_lead_duplicate(contact))
            finally:
                database.DB_PATH = original_path


if __name__ == "__main__":
    unittest.main()


class TestLeadQuality(unittest.TestCase):
    def test_google_news_link_is_not_actionable(self):
        from lead_quality import enrich_lead, is_direct_post_url
        self.assertFalse(is_direct_post_url("https://news.google.com/rss/articles/CBMi123?oc=5"))
        self.assertTrue(is_direct_post_url("https://www.facebook.com/groups/123/permalink/456/"))
        self.assertTrue(is_direct_post_url("https://www.tiktok.com/@plomero/video/7000002"))
        lead = enrich_lead({"url": "https://news.google.com/rss/articles/x", "title": "Busco trabajo en Madrid", "content_snippet": ""})
        self.assertFalse(lead["actionable"])
        self.assertEqual(lead["country_detected"], "ES")

    def test_country_unknown_not_guessed(self):
        from lead_quality import detect_country_from_text
        self.assertEqual(detect_country_from_text("Preciso de eletricista com urgência", ""), (None, "nieznana"))

    def test_minor_and_company_ad_rejected_provider_offer_wins(self):
        analyzer = LeadAnalyzer(api_key="")
        self.assertEqual(analyzer.analyze("Busco trabajo tengo 17 años y soy de asunción", "", country="PY")[0], "IRRELEVANT")
        self.assertEqual(analyzer.analyze("BUSCO TRABAJO TRUJILLO | En Sanjo seguimos creciendo y queremos que seas parte de nuestro equipo", "", country="PE")[0], "IRRELEVANT")
        lt, draft = analyzer.analyze("Need a plumber!? Call or text anytime! Local and state licensed #4558", "", country="US")
        self.assertEqual(lt, "WORK_SEEKER")
