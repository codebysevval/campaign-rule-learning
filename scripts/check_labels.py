"""Etiket dosyalarının eksiksizliğini ve tutarlılığını denetler (şema denetimi check_format.py'dedir).

Kullanım (depo kökünden):
    py scripts\\check_labels.py                       # data/labels içindeki tüm etiketler
    py scripts\\check_labels.py --aralik p001-p010    # yalnızca bu aralık beklenir (10 etiketlik bir parça gibi)
    py scripts\\check_labels.py --aralik p021-p030

Denetlenenler:
  - Dosya adı pNNN.json biçiminde mi (ornek_p000.json yok sayılır)
  - Etiket iskeletinden kalan "DOLDUR" alanı var mı
  - Dosyadaki urun_id dosya adıyla aynı mı
  - urun_id data/urun_listesi.csv içinde var mı ve etiketteki url listedeki url ile aynı mı (# parçası yok sayılır)
  - İstenen aralıkta eksik etiket var mı
Çıkış kodu: hata varsa 1, yoksa 0.
"""
import argparse, csv, glob, json, os, re, sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def doldur_yollari(deger, yol=""):
    """Değeri 'DOLDUR' kalan alanların yollarını döndürür (iskeletten kalan boşluklar)."""
    if deger == "DOLDUR":
        return [yol or "(kök)"]
    if isinstance(deger, dict):
        return [y for k, v in deger.items() for y in doldur_yollari(v, f"{yol}.{k}" if yol else k)]
    if isinstance(deger, list):
        return [y for i, v in enumerate(deger) for y in doldur_yollari(v, f"{yol}[{i}]")]
    return []


def aralik_ids(metin):
    m = re.fullmatch(r"p(\d{3})-p(\d{3})", metin)
    if not m:
        sys.exit("HATA: --aralik biçimi p001-p010 olmalı")
    a, b = int(m.group(1)), int(m.group(2))
    return [f"p{i:03d}" for i in range(a, b + 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", default=os.path.join(KOK, "data", "labels"))
    ap.add_argument("--liste", default=os.path.join(KOK, "data", "urun_listesi.csv"))
    ap.add_argument("--aralik", default=None)
    a = ap.parse_args()

    liste = {r["urun_id"]: r["url"].split("#", 1)[0]
             for r in csv.DictReader(open(a.liste, encoding="utf-8")) if r["urun_id"]}
    hatalar, bulunan, disarida = [], {}, []
    aralik_listesi = aralik_ids(a.aralik) if a.aralik else None
    for yol in sorted(glob.glob(os.path.join(a.klasor, "*.json"))):
        ad = os.path.basename(yol)
        if ad == "ornek_p000.json":
            continue
        m = re.fullmatch(r"(p\d{3})\.json", ad)
        if not m:
            hatalar.append(f"{ad}: dosya adı pNNN.json biçiminde değil")
            continue
        uid = m.group(1)
        if aralik_listesi is not None and uid not in aralik_listesi:
            disarida.append(uid)
            continue
        try:
            veri = json.load(open(yol, encoding="utf-8"))
        except json.JSONDecodeError as e:
            hatalar.append(f"{ad}: geçerli JSON değil ({e})")
            continue
        bulunan[uid] = veri
        kalan = doldur_yollari(veri)
        if kalan:
            hatalar.append(f"{ad}: doldurulmamış alan var: {', '.join(kalan)}")
        if veri.get("urun_id") != uid:
            hatalar.append(f"{ad}: urun_id '{veri.get('urun_id')}' dosya adıyla aynı değil")
        if uid not in liste:
            hatalar.append(f"{ad}: {uid} data/urun_listesi.csv içinde yok")
        elif str(veri.get("url", "")).split("#", 1)[0] != liste[uid]:
            hatalar.append(f"{ad}: url listedeki ile aynı değil")

    beklenen = aralik_listesi if aralik_listesi is not None else sorted(bulunan)
    eksik = [u for u in beklenen if u not in bulunan]
    for u in eksik:
        hatalar.append(f"{u}.json: beklenen etiket yok")

    print(f"{len(bulunan)} etiket bulundu, {len(beklenen)} bekleniyor"
          + (f" ({a.aralik})" if a.aralik else "") + f", {len(hatalar)} hata.")
    if disarida:
        print(f"Bilgi: aralık dışında {len(disarida)} etiket dosyası var, denetlenmedi.")
    for h in hatalar:
        print("  -", h)
    sys.exit(1 if hatalar else 0)


if __name__ == "__main__":
    main()
