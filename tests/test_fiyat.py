import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from fiyat import parse_fiyat, parse_yuzde


class TestFiyat(unittest.TestCase):
    def test_binlik_ve_ondalik(self):
        self.assertEqual(parse_fiyat("1.199,00 TL"), 1199.0)
        self.assertEqual(parse_fiyat("12.345,67 TL"), 12345.67)

    def test_sadece_ondalik(self):
        self.assertEqual(parse_fiyat("899,90 TL"), 899.9)
        self.assertEqual(parse_fiyat("₺899,90"), 899.9)

    def test_tam_sayi(self):
        self.assertEqual(parse_fiyat("899 TL"), 899.0)
        self.assertEqual(parse_fiyat("TL 899"), 899.0)

    def test_sadece_binlik_nokta(self):
        self.assertEqual(parse_fiyat("1.199 TL"), 1199.0)
        self.assertEqual(parse_fiyat("1.234.567 TL"), 1234567.0)

    def test_nokta_ondalik(self):
        self.assertEqual(parse_fiyat("12.5"), 12.5)

    def test_bosluk_ve_metin(self):
        self.assertEqual(parse_fiyat("  Sepette 809,10 TL  "), 809.1)

    def test_sayi_yok(self):
        self.assertIsNone(parse_fiyat("Fiyat yok"))
        self.assertIsNone(parse_fiyat(""))
        self.assertIsNone(parse_fiyat(None))


class TestYuzde(unittest.TestCase):
    def test_yuzde(self):
        self.assertEqual(parse_yuzde("%25"), 25.0)
        self.assertEqual(parse_yuzde("-%25"), 25.0)
        self.assertEqual(parse_yuzde("%12,5"), 12.5)
        self.assertEqual(parse_yuzde("25 İndirim"), 25.0)

    def test_yuzde_yok(self):
        self.assertIsNone(parse_yuzde("indirim"))
        self.assertIsNone(parse_yuzde(None))


if __name__ == "__main__":
    unittest.main()
