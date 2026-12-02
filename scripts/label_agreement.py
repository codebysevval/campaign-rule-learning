"""Referans etiket (data/labels) ile ikinci etiketleri (data/labels_ikinci) karsilastirir.
Kullanim: py scripts\\label_agreement.py   (cikti: ekrana ozet + docs/etiket_uyumu_fark.csv)
Durum: tam (esit; metinde kucuk harf ve noktalama/bosluk sadelestirilir), benzer (oran >= esik), fark."""
import argparse, csv, difflib, glob, json, os, re

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ATLA = {"urun_id", "url", "kaynak", "cikarim_durumu"}


def yukle(yol):
    with open(yol, encoding="utf-8-sig") as f:
        return json.load(f)


def duzles(e):
    s = {}
    for alan, deger in e.items():
        if alan in ATLA:
            continue
        if isinstance(deger, dict):
            for alt, d in deger.items():
                s[alan + "." + alt] = d
        else:
            s[alan] = deger
    return s


def alanlar(a, b):
    t = set(a) | set(b)
    return sorted(k for k in t if not any(d.startswith(k + ".") for d in t))


def sade(s):
    return re.sub(r"[\W_]+", "", s.replace("\u0130", "i").replace("I", "\u0131").lower())


def kars(x, y, esik):
    if x is None and y is None:
        return "tam"
    if x is None or y is None:
        return "fark"
    if isinstance(x, bool) or isinstance(y, bool):
        return "tam" if x == y else "fark"
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return "tam" if abs(float(x) - float(y)) < 1e-9 else "fark"
    if isinstance(x, str) and isinstance(y, str):
        sx, sy = sade(x), sade(y)
        if sx == sy:
            return "tam"
        return "benzer" if difflib.SequenceMatcher(None, sx, sy).ratio() >= esik else "fark"
    return "fark"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--referans", default=os.path.join(KOK, "data", "labels"))
    ap.add_argument("--ikinci", default=os.path.join(KOK, "data", "labels_ikinci"))
    ap.add_argument("--cikti", default=os.path.join(KOK, "docs", "etiket_uyumu_fark.csv"))
    ap.add_argument("--esik", type=float, default=0.85)
    a = ap.parse_args()
    dosyalar = sorted(glob.glob(os.path.join(a.ikinci, "p*.json")))
    if not dosyalar:
        raise SystemExit("HATA: ikinci etiket klasoru bos: " + a.ikinci)
    satirlar, toplam_say, alan_say, sayfa_say = [], {"tam": 0, "benzer": 0, "fark": 0}, {}, {}
    for yol in dosyalar:
        uid = os.path.splitext(os.path.basename(yol))[0]
        ref_yol = os.path.join(a.referans, uid + ".json")
        if not os.path.exists(ref_yol):
            print("UYARI: referans etiket yok, atlandi:", uid)
            continue
        ref, ikn = duzles(yukle(ref_yol)), duzles(yukle(yol))
        for alan in alanlar(ref, ikn):
            d = kars(ref.get(alan), ikn.get(alan), a.esik)
            toplam_say[d] += 1
            alan_say.setdefault(alan, {"tam": 0, "benzer": 0, "fark": 0})[d] += 1
            sayfa_say.setdefault(uid, {"tam": 0, "benzer": 0, "fark": 0})[d] += 1
            if d != "tam":
                satirlar.append([uid, alan, json.dumps(ref.get(alan), ensure_ascii=False),
                                 json.dumps(ikn.get(alan), ensure_ascii=False), d, ""])
    t = sum(toplam_say.values())
    print("Sayfa:", len(sayfa_say), " Alan karsilastirmasi:", t)
    print("Tam uyum: %d / %d (%%%.1f)" % (toplam_say["tam"], t, 100 * toplam_say["tam"] / t))
    print("Benzer:  ", toplam_say["benzer"])
    print("Fark:    ", toplam_say["fark"])
    print("\nSayfa bazinda (tam / benzer / fark):")
    for uid in sorted(sayfa_say):
        s = sayfa_say[uid]
        print("  %s: %d / %d / %d" % (uid, s["tam"], s["benzer"], s["fark"]))
    print("\nAlan bazinda (tam / benzer / fark):")
    for alan in sorted(alan_say):
        s = alan_say[alan]
        print("  %s: %d / %d / %d" % (alan, s["tam"], s["benzer"], s["fark"]))
    os.makedirs(os.path.dirname(a.cikti), exist_ok=True)
    with open(a.cikti, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["urun_id", "alan", "referans", "ikinci", "durum", "cozum"])
        w.writerows(satirlar)
    print("\nFark tablosu: %s (%d satir)" % (a.cikti, len(satirlar)))


if __name__ == "__main__":
    main()