"""Etiket dosyalarını şemaya ve tutarlılık kurallarına göre kontrol eder.

Kullanım:
    python scripts/check_format.py                      # data/labels/*.json
    python scripts/check_format.py schemas/ornek_etiket.json
Gerekli: pip install jsonschema
"""
import glob
import json
import os
import sys

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("jsonschema kurulu değil. Şunu çalıştırın: pip install jsonschema")

SEMA = os.path.join(os.path.dirname(__file__), "..", "schemas", "urun_kampanya.schema.json")
YUZDE_TOLERANS = 2.0  # puan; doğrulama kümesinde ayarlanacak


def _sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def mantik_hatalari(k):
    h = []
    eski, guncel, yuzde = k.get("eski_fiyat"), k.get("guncel_fiyat"), k.get("indirim_yuzdesi")
    # Türü yanlış olan alanlar şema hatası olarak zaten raporlanır; mantık denetiminde atlanır.
    eski = eski if _sayi(eski) else None
    guncel = guncel if _sayi(guncel) else None
    yuzde = yuzde if _sayi(yuzde) else None
    if eski is not None and guncel is not None and eski <= guncel:
        h.append("eski_fiyat guncel_fiyat'tan büyük olmalı")
    if eski is not None and guncel is not None and yuzde is not None and eski > guncel:
        beklenen = (eski - guncel) / eski * 100
        if abs(beklenen - yuzde) > YUZDE_TOLERANS:
            h.append(f"indirim_yuzdesi ({yuzde}) fiyatlardan hesaplanan değerle ({beklenen:.1f}) uyuşmuyor")
    for alan in ("sepette_indirim", "kupon", "ucretsiz_kargo"):
        n = k.get(alan)
        if isinstance(n, dict) and n.get("var") is False:
            for ad, deger in n.items():
                if ad != "var" and deger is not None:
                    h.append(f"{alan}: var=false iken {ad} null olmalı")
        if isinstance(n, dict) and n.get("var") is True:
            ana = {"sepette_indirim": "deger", "kupon": "kod", "ucretsiz_kargo": "kosul"}[alan]
            if alan == "kupon":
                if n.get("kod") is None and n.get("kosul") is None:
                    h.append("kupon: var=true iken kod veya kosul dolu olmalı")
            elif n.get(ana) is None:
                h.append(f"{alan}: var=true iken {ana} dolu olmalı")
    sd = k.get("sepette_indirim")
    if isinstance(sd, dict) and _sayi(sd.get("nihai_fiyat")) and guncel is not None:
        if sd["nihai_fiyat"] > guncel:
            h.append("sepette_indirim.nihai_fiyat guncel_fiyat'tan büyük olamaz")
    return h


def main():
    with open(SEMA, encoding="utf-8") as f:
        dogrulayici = Draft202012Validator(json.load(f))
    dosyalar = sys.argv[1:] or sorted(glob.glob(os.path.join("data", "labels", "*.json")))
    if not dosyalar:
        sys.exit("Kontrol edilecek dosya yok.")
    toplam_hata = 0
    for yol in dosyalar:
        with open(yol, encoding="utf-8") as f:
            try:
                veri = json.load(f)
            except json.JSONDecodeError as e:
                print(f"[HATA] {yol}: geçersiz JSON ({e})")
                toplam_hata += 1
                continue
        hatalar = [f"şema: {'/'.join(map(str, e.path)) or '-'}: {e.message}"
                   for e in dogrulayici.iter_errors(veri)]
        hatalar += [f"mantık: {m}" for m in mantik_hatalari(veri)]
        ad = os.path.splitext(os.path.basename(yol))[0]
        if yol.replace("\\", "/").startswith("data/labels") and veri.get("urun_id") != ad:
            hatalar.append(f"dosya adı ({ad}) urun_id ({veri.get('urun_id')}) ile aynı olmalı")
        if hatalar:
            toplam_hata += len(hatalar)
            print(f"[HATA] {yol}")
            for m in hatalar:
                print("   -", m)
    print(f"\n{len(dosyalar)} dosya kontrol edildi, {toplam_hata} hata.")
    sys.exit(1 if toplam_hata else 0)


if __name__ == "__main__":
    main()
