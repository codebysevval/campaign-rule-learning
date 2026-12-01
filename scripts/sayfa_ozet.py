"""Kaydedilmiş bir ürün sayfasında etiketleme için ilgili satırları listeler.

Kullanım (depo kökünden):
    py scripts\\sayfa_ozet.py p001
    py scripts\\sayfa_ozet.py p001 --urun       # yalnızca ürünün kendi bölümünü yazdır (önerilen)
    py scripts\\sayfa_ozet.py p001 --tum        # tüm metni numaralı yazdır
    py scripts\\sayfa_ozet.py p001 --ara "kupon" # belirli bir kelimeyi ara

Bu araç YORUM YAPMAZ ve etiket üretmez. Yalnızca sayfadaki metni gösterir.
Sayfanın tamamını tarar: "benzer ürünler" bölümündeki satırlar da çıkabilir.
Hangisinin ürüne ait olduğuna sen karar verirsin; emin olamazsan HTML'i tarayıcıda aç.
"""
import argparse, glob, os, re, sys
from html.parser import HTMLParser

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ANAHTAR = ["₺", " tl", "%", "indirim", "sepet", "kupon", "kod", "kargo", "kampanya",
           "fırsat", "taksit", "hediye", "teslimat", "kazan"]


class Metin(HTMLParser):
    ATLA = {"script", "style", "noscript", "svg", "head"}
    BLOK = {"p", "div", "li", "br", "tr", "h1", "h2", "h3", "h4", "section", "span", "a", "button", "del", "s", "strike"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.derin, self.parcalar, self.baslik = 0, [], ""
        self._h1 = False

    def handle_starttag(self, tag, attrs):
        if tag in self.ATLA:
            self.derin += 1
        if tag == "h1":
            self._h1 = True
        if tag in self.BLOK:
            self.parcalar.append("\n")

    def handle_endtag(self, tag):
        if tag in self.ATLA and self.derin:
            self.derin -= 1
        if tag == "h1":
            self._h1 = False
        if tag in self.BLOK:
            self.parcalar.append("\n")

    def handle_data(self, d):
        if self.derin:
            return
        if self._h1 and not self.baslik:
            self.baslik = d.strip()
        self.parcalar.append(d)


def satirlar(yol):
    p = Metin()
    p.feed(open(yol, encoding="utf-8", errors="replace").read())
    ham = "".join(p.parcalar).split("\n")
    out, onceki = [], None
    for s in ham:
        s = re.sub(r"\s+", " ", s).strip()
        if s and s != onceki:
            out.append(s)
        onceki = s or onceki
    return p.baslik, out


def bul(urun_id, klasor):
    kokler = [klasor] if klasor else sorted(glob.glob(os.path.join(KOK, "data", "html", "*")), reverse=True)
    for k in kokler:
        y = os.path.join(k, urun_id + ".html")
        if os.path.exists(y):
            return y
    sys.exit(f"HATA: {urun_id}.html bulunamadı (data/html/<tarih>/ altında).")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("urun_id")
    ap.add_argument("--klasor", default=None)
    ap.add_argument("--tum", action="store_true")
    ap.add_argument("--urun", action="store_true", help="ürünün kendi bölümünü göster")
    ap.add_argument("--ara", default=None)
    a = ap.parse_args()
    yol = bul(a.urun_id, a.klasor)
    baslik, sat = satirlar(yol)
    print(f"Dosya: {os.path.relpath(yol, KOK)}\nBaşlık (h1): {baslik or '(bulunamadı)'}\n")
    if a.urun:
        bas = next((i for i, s in enumerate(sat) if s.lower().startswith("sepete ekle")), None)
        if bas is None:
            sys.exit("HATA: 'Sepete Ekle' satırı bulunamadı; --tum ile bakın.")
        bas = max(0, bas - 12)
        son = next((i for i in range(bas, len(sat)) if "takip et" in sat[i].lower()), bas + 150)
        son = min(len(sat), son + 1)
        for i in range(bas, son):
            print(f"{i + 1:4}: {sat[i][:160]}")
        print("\n(Bu liste ürünün kendi bölümüdür; öneri kartları ve yorumlar dahil değildir.)")
        return
    anahtar = [a.ara.lower()] if a.ara else ANAHTAR
    for i, s in enumerate(sat, 1):
        if a.tum or any(k in s.lower() for k in anahtar):
            print(f"{i:4}: {s[:160]}")


if __name__ == "__main__":
    main()
