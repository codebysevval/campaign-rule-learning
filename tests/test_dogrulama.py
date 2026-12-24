import json
import unittest
from src.dogrulama import dogrula_sayfa, supheli_kural
from src.yeniden_ogren import yeniden_ogren


def iyi(**k):
    s = {"guncel_fiyat": 100.0, "urun_adi": "Ürün", "eski_fiyat": None,
         "sepette_indirim.var": False, "sepette_indirim.nihai_fiyat": None,
         "kupon.var": False, "kupon.kosul": None,
         "ucretsiz_kargo.var": False, "ucretsiz_kargo.kosul": None}
    s.update(k)
    return s


class DogrulamaTest(unittest.TestCase):
    def test_temiz_sayfa(self):
        self.assertEqual(dogrula_sayfa(iyi()), [])

    def test_fiyat_bos(self):
        self.assertIn("guncel_fiyat_bos_veya_gecersiz", dogrula_sayfa(iyi(guncel_fiyat=None)))

    def test_fiyat_metin(self):
        self.assertEqual(dogrula_sayfa(iyi(guncel_fiyat="1.299,90 TL")), [])

    def test_sepette_tutarsiz(self):
        h = dogrula_sayfa(iyi(**{"sepette_indirim.var": True, "sepette_indirim.nihai_fiyat": 120.0}))
        self.assertIn("sepette_nihai_guncelden_buyuk_veya_esit", h)

    def test_sepette_nihai_yok(self):
        h = dogrula_sayfa(iyi(**{"sepette_indirim.var": True}))
        self.assertIn("sepette_var_ama_nihai_fiyat_yok", h)

    def test_eski_fiyat(self):
        self.assertIn("eski_fiyat_guncelden_kucuk_veya_esit", dogrula_sayfa(iyi(eski_fiyat=90.0)))

    def test_kupon(self):
        self.assertIn("kupon_var_ama_kosul_yok", dogrula_sayfa(iyi(**{"kupon.var": True})))

    def test_supheli_zorunlu_dusuk(self):
        sonuclar = [iyi(guncel_fiyat=None) for _ in range(5)] + [iyi()]
        self.assertTrue(supheli_kural(sonuclar)["supheli"])

    def test_supheli_degil(self):
        self.assertFalse(supheli_kural([iyi() for _ in range(6)])["supheli"])

    def test_seyrek_alan_dususu(self):
        ref = {"kampanya_metni": 0.9}
        sonuclar = [iyi() for _ in range(6)]  # kampanya_metni hiç yok -> 0.0
        r = supheli_kural(sonuclar, referans=ref)
        self.assertTrue(r["supheli"])


class YenidenOgrenTest(unittest.TestCase):
    def setUp(self):
        self.sayfalar = ["a", "b", "c"]
        self.uygula = lambda kural, sayfa: iyi() if kural.get("saglam") else iyi(guncel_fiyat=None)

    def test_llm_ile_basari(self):
        k, kayit = yeniden_ogren({"saglam": False}, self.sayfalar, self.uygula,
                                 lambda i: json.dumps({"saglam": True}), lambda *a: "istem")
        self.assertEqual(k, {"saglam": True})
        self.assertTrue(kayit["basarili"])
        self.assertEqual(kayit["llm_cagri_sayisi"], 1)

    def test_yerel_onarim(self):
        k, kayit = yeniden_ogren({"saglam": False}, self.sayfalar, self.uygula,
                                 lambda i: "{}", lambda *a: "istem",
                                 yerel_onar=lambda e, s: {"saglam": True})
        self.assertTrue(kayit["yerel_onarim_basarili"])
        self.assertEqual(kayit["llm_cagri_sayisi"], 0)

    def test_basarisiz(self):
        k, kayit = yeniden_ogren({"saglam": False}, self.sayfalar, self.uygula,
                                 lambda i: "bozuk json", lambda *a: "istem")
        self.assertIsNone(k)
        self.assertFalse(kayit["basarili"])
        self.assertEqual(kayit["llm_cagri_sayisi"], 2)


if __name__ == "__main__":
    unittest.main()
