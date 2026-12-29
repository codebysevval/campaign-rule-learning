import json, os, sys, unittest
from pathlib import Path
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))
import css_motor as C


class TestCssMotor(unittest.TestCase):
    def test_tr_sayi(self):
        self.assertEqual(C.tr_sayi("4.724,25 TL"), 4724.25)
        self.assertEqual(C.tr_sayi("1.299 TL"), 1299.0)
        self.assertIsNone(C.tr_sayi("fiyat yok"))

    def test_ornek_sayfa(self):
        klasor = KOK / "data" / "ornek"
        kural = json.loads((klasor / "kural.json").read_text(encoding="utf-8"))
        s = C.uygula(kural, (klasor / "ornek_urun.html").read_text(encoding="utf-8"))
        self.assertEqual(s["guncel_fiyat"], 449.9)
        self.assertEqual(s["sepette_indirim.nihai_fiyat"], 404.91)
        self.assertEqual(s["urun_adi"], "Kurgusal Termos 500 ml")

    def test_eslesmeyen_secici(self):
        s = C.uygula({"alanlar": {"urun_adi": {"secici": "h2.yok"}}}, "<h1>a</h1>")
        self.assertIsNone(s["urun_adi"])


if __name__ == "__main__":
    unittest.main()
