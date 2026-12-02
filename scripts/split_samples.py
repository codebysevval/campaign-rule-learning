"""Etiketli sayfalari ogrenme ve test olarak ayirir ve data/split.json dosyasina yazar (kilitlenir).
Kullanim: py scripts\\split_samples.py --ogrenme p001-p006
Test: etiketi olan diger tum sayfalar. split.json varsa --zorla olmadan ustune yazilmaz."""
import argparse, csv, datetime, glob, json, os

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def aralik(s):
    a, b = s.split("-")
    n1, n2 = int(a[1:]), int(b[1:])
    return ["p%03d" % i for i in range(n1, n2 + 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ogrenme", default="p001-p006")
    ap.add_argument("--liste", default=os.path.join(KOK, "data", "urun_listesi.csv"))
    ap.add_argument("--etiketler", default=os.path.join(KOK, "data", "labels"))
    ap.add_argument("--cikti", default=os.path.join(KOK, "data", "split.json"))
    ap.add_argument("--zorla", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.cikti) and not a.zorla:
        raise SystemExit("HATA: split.json zaten var (kilitli). Degistirmek icin --zorla kullan: " + a.cikti)
    with open(a.liste, encoding="utf-8-sig", newline="") as f:
        liste = {r["urun_id"]: r for r in csv.DictReader(f)}
    etiketli = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(a.etiketler, "p*.json")))
    ogrenme = [u for u in aralik(a.ogrenme) if u in etiketli]
    eksik = [u for u in aralik(a.ogrenme) if u not in etiketli]
    if eksik:
        raise SystemExit("HATA: ogrenme sayfalarinin etiketi yok: " + ", ".join(eksik))
    test = [u for u in etiketli if u not in ogrenme]
    bilinmeyen = [u for u in etiketli if u not in liste]
    if bilinmeyen:
        print("UYARI: urun_listesi.csv icinde olmayan etiketler:", ", ".join(bilinmeyen))
    veri = {"surum": 1, "tarih": datetime.date.today().isoformat(), "ogrenme": ogrenme, "test": test}
    with open(a.cikti, "w", encoding="utf-8", newline="\n") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Ogrenme: %d sayfa (%s)" % (len(ogrenme), ", ".join(ogrenme)))
    print("Test:    %d sayfa (%s ... %s)" % (len(test), test[0] if test else "-", test[-1] if test else "-"))
    for ad, ids in (("ogrenme", ogrenme), ("test", test)):
        sayac = {}
        for u in ids:
            g = liste.get(u, {}).get("urun_grubu", "?")
            sayac[g] = sayac.get(g, 0) + 1
        print("  %s urun_grubu: %s" % (ad, ", ".join("%s=%d" % kv for kv in sorted(sayac.items()))))
    print("Yazildi:", a.cikti)


if __name__ == "__main__":
    main()