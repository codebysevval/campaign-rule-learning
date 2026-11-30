import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from robots_kontrol import RobotsKurallari

IDEFIX = """User-agent: *
Disallow: /*-sc-
Allow: /*-sc-*-p-
Disallow: *?q
Disallow: /sepetim
Disallow: */detay
Disallow: /*-l-0
"""
UA = "CampaignRuleLearningBot/0.1"


class TestRobots(unittest.TestCase):
    def setUp(self):
        self.r = RobotsKurallari(IDEFIX, UA)

    def test_urun_sayfasi_izinli(self):
        self.assertTrue(self.r.izinli_mi("/lufian-cooper-erkek-sweatshirt-bej-p-31522109"))
        self.assertTrue(self.r.izinli_mi("/kalyon-tirnak-p-1146335?vendorId=667"))

    def test_yasakli_yollar(self):
        self.assertFalse(self.r.izinli_mi("/sepetim"))
        self.assertFalse(self.r.izinli_mi("/urun-p-1/detay"))
        self.assertFalse(self.r.izinli_mi("/arama?q=kitap"))

    def test_allow_daha_uzun_desen_kazanir(self):
        self.assertTrue(self.r.izinli_mi("/abc-sc-xyz-p-123"))
        self.assertFalse(self.r.izinli_mi("/abc-sc-xyz"))

    def test_ozel_ajan_grubu(self):
        m = "User-agent: *\nAllow: /\nUser-agent: CampaignRuleLearningBot\nDisallow: /\n"
        self.assertFalse(RobotsKurallari(m, UA).izinli_mi("/a-p-1"))
        self.assertTrue(RobotsKurallari(m, "BaskaBot/1.0").izinli_mi("/a-p-1"))

    def test_bos_disallow(self):
        self.assertTrue(RobotsKurallari("User-agent: *\nDisallow:\n", UA).izinli_mi("/x"))


if __name__ == "__main__":
    unittest.main()
