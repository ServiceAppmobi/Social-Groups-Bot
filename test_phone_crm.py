import os
import unittest
from unittest.mock import patch

from phone_utils import extract_phone, is_brazilian_mobile
from sources.webhook_server import _detect_country, normalize_webhook_payload
from config import matches_city_filter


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
        item = normalize_webhook_payload("facebook", {"groupName": "General group", "text": "Need a plumber"})
        self.assertEqual(item["country"], "UNKNOWN")
        self.assertIsNone(extract_phone("Call 11 91234-5678", "UNKNOWN"))

    def test_international_phone_requires_explicit_country_prefix(self):
        self.assertEqual(extract_phone("WhatsApp +52 55 1234 5678", "UNKNOWN"), "+525512345678")

    def test_rio_city_filter(self):
        self.assertTrue(matches_city_filter("Preciso de eletricista em Copacabana", "", "", "Rio de Janeiro"))
        self.assertTrue(matches_city_filter("Procuro diarista", "Atendo Barra da Tijuca", "", "Rio de Janeiro"))
        self.assertFalse(matches_city_filter("Busco plomero em Monterrey", "", "", "Rio de Janeiro"))

    def test_dataverse_sync_is_off_without_explicit_opt_in(self):
        from dataverse_sync import sync_lead
        with patch.dict(os.environ, {"DATAVERSE_SYNC_ENABLED": "false"}, clear=False):
            self.assertEqual(sync_lead({"url": "https://example.com/post"}), "disabled")


if __name__ == "__main__":
    unittest.main()
