"""Etiketleme için boş etiket iskeletleri üretir (urun_id ve url hazır, gerisi "DOLDUR").

Kullanım (depo kökünden):
    py scripts\\etiket_iskeleti.py --aralik p021-p030
    py scripts\\etiket_iskeleti.py --aralik p011-p015 --klasor data\\labels_ikinci   # çapraz etiketleme

- Var olan dosyanın üzerine YAZMAZ (etiketini kaybetme riskine karşı); atlar ve bildirir.
- "DOLDUR" kalan her alan scripts/check_labels.py tarafından hata olarak yakalanır.
- Doldururken kurallar: yalnızca sayfada görünen bilgi; sayfada olmayan öğe için "var": false (diğer alanlar null),
  bulunamayan / belirsiz öğe için nesnenin kendisi null; nihai_fiyat sayfada yazmıyorsa null (hesaplanmaz).
- para_birimi "TRY" önceden yazılıdır; farklıysa düzelt.
"""
import argparse, csv, json, os, re, sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def aralik_ids(metin):
    m = re.fullmatch(r"p(\d{3})-p(\d{3})", metin)
    if not m:
        sys.exit("HATA: --aralik biçimi p021-p030 olmalı")
    return [f"p{i:03d}" for i in range(int(m.group(1)), int(m.group(2)) + 1)]


def iskelet(uid, url):
    d = "DOLDUR"
    return {
        "urun_id": uid, "url": url, "urun_adi": d, "guncel_fiyat": d, "para_birimi": "TRY",
        "eski_fiyat": d, "indirim_yuzdesi": d,
        "sepette_indirim": d, "kupon": d, "ucretsiz_kargo": d,
        "kampanya_metni": d, "kampanya_kosullari": d,
        "kaynak": {"yontem": "etiket", "kural_surumu": None, "toplama_zamani": None},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aralik", required=True)
    ap.add_argument("--klasor", default=os.path.join(KOK, "data", "labels"))
    ap.add_argument("--liste", default=os.path.join(KOK, "data", "urun_listesi.csv"))
    a = ap.parse_args()

    liste = {r["urun_id"]: r["url"].split("#", 1)[0]
             for r in csv.DictReader(open(a.liste, encoding="utf-8")) if r["urun_id"]}
    os.makedirs(a.klasor, exist_ok=True)
    yeni, atlanan = [], []
    for uid in aralik_ids(a.aralik):
        if uid not in liste:
            sys.exit(f"HATA: {uid} data/urun_listesi.csv içinde yok")
        yol = os.path.join(a.klasor, uid + ".json")
        if os.path.exists(yol):
            atlanan.append(uid)
            continue
        with open(yol, "w", encoding="utf-8", newline="\n") as f:
            json.dump(iskelet(uid, liste[uid]), f, ensure_ascii=False, indent=2)
            f.write("\n")
        yeni.append(uid)
    print(f"{len(yeni)} iskelet oluşturuldu: {', '.join(yeni) or '-'}")
    if atlanan:
        print(f"{len(atlanan)} dosya zaten vardı, dokunulmadı: {', '.join(atlanan)}")


if __name__ == "__main__":
    main()
