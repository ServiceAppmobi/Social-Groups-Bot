"""Tests for the Americas landing generator (offline, deterministic)."""
import os
import re
import unittest
from collections import Counter

os.environ.pop("SERVICEAPP_GA_MEASUREMENT_ID", None)
os.environ.pop("SERVICEAPP_WHATSAPP_PHONE_BR", None)
import generate_landing as g

PAGES = g.build_pages()
BY_PATH = {p["path"]: p for p in PAGES}


class LandingAmericasTest(unittest.TestCase):
    def test_existing_br_mx_slugs_preserved(self):
        br = [p for p in PAGES if p["kind"] == "service" and p["country"] == "BR"]
        mx = [p for p in PAGES if p["kind"] == "service" and p["country"] == "MX"]
        self.assertEqual(len(br), 100)
        self.assertEqual(len(mx), 75)
        for slug in ("landing/br-encanador-sao-paulo/", "landing/br-diarista-florianopolis/",
                     "landing/mx-plomero-ciudad-de-mexico/", "landing/mx-limpieza-cancun/"):
            self.assertIn(slug, BY_PATH)

    def test_counts_per_country(self):
        counts = Counter(p["country"] for p in PAGES if p["kind"] == "service")
        self.assertEqual(counts["AR"], 40)
        self.assertEqual(counts["US"], 100)   # 60 en + 40 es
        self.assertEqual(counts["CA"], 65)    # 40 en + 25 fr
        self.assertEqual(counts["HT"], 20)
        self.assertEqual(counts["SR"], 10)
        self.assertEqual(sum(counts.values()), 855)
        self.assertEqual(len(PAGES), len(BY_PATH), "duplicate paths")

    def test_store_links_and_no_invented_contacts(self):
        for p in PAGES:
            if p["kind"] == "service":
                self.assertIn("id=pl.serviceapp", p["html"], p["path"])
                self.assertIn("id1253478797", p["html"], p["path"])
            self.assertNotIn("wa.me/55", p["html"], p["path"])  # no invented +55
            self.assertNotIn("googletagmanager", p["html"], p["path"])  # no invented GA ID
            self.assertNotIn("nr-browser", p["html"], p["path"])
        self.assertIn("wa.me/34627193784", BY_PATH["landing/br-encanador-sao-paulo/"]["html"])

    def test_no_fake_testimonials_or_fees(self):
        for p in PAGES:
            for bad in ("★★★★★", "29 BRL", "29 MXN", "Joao</b>", "Projeto para aprovacao"):
                self.assertNotIn(bad, p["html"], (p["path"], bad))

    def test_accents_and_language(self):
        br = BY_PATH["landing/br-encanador-sao-paulo/"]["html"]
        self.assertIn("São Paulo", br)
        self.assertIn('lang="pt-BR"', br)
        mx = BY_PATH["landing/mx-plomero-ciudad-de-mexico/"]["html"]
        self.assertIn("Ciudad de México", mx)
        self.assertIn("Plomero en Ciudad de México", mx)  # not Portuguese "em"

    def test_hreflang_only_true_equivalents(self):
        ca_en = BY_PATH["landing/ca-plumber-montreal/"]["html"]
        self.assertIn('hreflang="fr-CA"', ca_en)
        self.assertIn("landing/ca-fr-plombier-montreal/", ca_en)
        ca_fr = BY_PATH["landing/ca-fr-plombier-montreal/"]["html"]
        self.assertIn('hreflang="en-CA"', ca_fr)
        us_es = BY_PATH["landing/us-es-plomero-houston/"]["html"]
        self.assertIn('hreflang="en-US"', us_es)
        br = BY_PATH["landing/br-encanador-sao-paulo/"]["html"]
        self.assertNotIn('hreflang="es', br)  # other countries are not translations

    def test_canonical_and_schema_everywhere(self):
        for p in PAGES:
            self.assertIn(f'rel="canonical" href="https://www.serviceapp.mobi/{p["path"]}"',
                          p["html"], p["path"])
            self.assertIn("application/ld+json", p["html"], p["path"])
            self.assertIn("hreflang=", p["html"], p["path"])

    def test_products_south_america(self):
        rec = [p for p in PAGES if p["kind"] == "receptionist"]
        pre = [p for p in PAGES if p["kind"] == "presupuesto"]
        self.assertEqual(len(rec), 12)
        self.assertEqual(len(pre), 12)
        self.assertEqual({p["country"] for p in rec},
                         {"AR", "BO", "BR", "CL", "CO", "EC", "GY", "PY", "PE", "SR", "UY", "VE"})
        br = BY_PATH["landing/recepcionista-ia-br/"]["html"]
        for amount in ("R$ 97,00", "R$ 197,00", "R$ 397,00"):
            self.assertIn(amount, br)
        self.assertIn("receptionist.serviceapp.mobi/?utm_source=landing", br)
        self.assertIn("utm_campaign=receptionist-br", br)
        ar = BY_PATH["landing/recepcionista-ia-ar/"]["html"]
        self.assertNotRegex(ar, r"(US\$|USD|\$ ?\d)")  # no invented/mapped price for AR
        pre_br = BY_PATH["landing/orcamento-br/"]["html"]
        self.assertIn("R$ 14,90", pre_br)
        self.assertIn("R$ 49,90", pre_br)
        pre_ar = BY_PATH["landing/presupuesto-ar/"]["html"]
        self.assertIn("US$ 2.99", pre_ar)
        self.assertIn("US$ 9.99", pre_ar)
        pre_cl = BY_PATH["landing/presupuesto-cl/"]["html"]
        self.assertIn("$1.990 CLP", pre_cl)
        self.assertIn("$7.990 CLP", pre_cl)

    def test_internal_linking(self):
        br = BY_PATH["landing/br-encanador-sao-paulo/"]["html"]
        self.assertIn('href="../br/"', br)
        self.assertIn('href="../recepcionista-ia-br/"', br)
        self.assertIn('href="../orcamento-br/"', br)
        self.assertIn("landing/", BY_PATH)
        self.assertIn("landing/ai-receptionist/", BY_PATH)
        self.assertIn("landing/presupuesto/", BY_PATH)


if __name__ == "__main__":
    unittest.main()
