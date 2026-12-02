"""Alan doluluk istatistigi. data/split.json'daki ogrenme ve test kumeleri icin hangi alanin kac sayfada
'var' oldugunu sayar ve docs/alan_istatistigi.md dosyasina yazar. Hic gorulmeyen alanlar 'eksik alan' sayilir.
Kullanim: py scripts\\field_stats.py"""
import argparse, csv, json, os

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ALANLAR = [
    ("guncel_fiyat", lambda e: e.get("guncel_fiyat") is not None),
    ("eski_fiyat", lambda e: e.get("eski_fiyat") is not None),
    ("indirim_yuzdesi", lambda e: e.get("indirim_yuzdesi") is not None),
    ("sepette_indirim", lambda e: bool((e.get("sepette_indirim") or {}).get("var"))),
    ("kupon", lambda e: bool((e.get("kupon") or {}).get("var"))),
    ("ucretsiz_kargo", lambda e: bool((e.get("ucretsiz_kargo") or {}).get("var"))),
    ("kampanya_metni", lambda e: e.get("kampanya_metni") is not None),
    ("kampanya_kosullari", lambda e: e.get("kampanya_kosullari") is not None),
]


def yukle(yol):
    with open(yol, encoding="utf-8-sig") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default=os.path.join(KOK, "data", "split.json"))
    ap.add_argument("--etiketler", default=os.path.join(KOK, "data", "labels"))
    ap.add_argument("--liste", default=os.path.join(KOK, "data", "urun_listesi.csv"))
    ap.add_argument("--cikti", default=os.path.join(KOK, "docs", "alan_istatistigi.md"))
    a = ap.parse_args()
    split = yukle(a.split)
    with open(a.liste, encoding="utf-8-sig", newline="") as f:
        liste = {r["urun_id"]: r for r in csv.DictReader(f)}
    kumeler = [("ogrenme", split["ogrenme"]), ("test", split["test"])]
    satirlar = ["# Alan doluluk istatistigi", "",
                "Olusturan: scripts/field_stats.py. Kaynak: data/labels, kume ayrimi: data/split.json (%s)." % split.get("tarih", "?"), ""]
    for ad, ids in kumeler:
        etiketler = [yukle(os.path.join(a.etiketler, u + ".json")) for u in ids]
        satirlar += ["## %s kumesi (%d sayfa)" % (ad, len(ids)), "", "| Alan | Sayfa | Oran |", "|---|---|---|"]
        eksik = []
        for alan, fn in ALANLAR:
            n = sum(1 for e in etiketler if fn(e))
            if n == 0:
                eksik.append(alan)
            satirlar.append("| %s | %d / %d | %%%.1f |" % (alan, n, len(ids), 100.0 * n / max(len(ids), 1)))
        satirlar += ["", "Eksik alan (kumede hic yok): " + (", ".join(eksik) if eksik else "yok"), ""]
        print("%s: %d sayfa, eksik alan: %s" % (ad, len(ids), ", ".join(eksik) if eksik else "yok"))
        for alan, fn in ALANLAR:
            print("  %s: %d / %d" % (alan, sum(1 for e in etiketler if fn(e)), len(ids)))
    grup = {}
    for ids in (split["ogrenme"], split["test"]):
        for u in ids:
            g = liste.get(u, {}).get("urun_grubu", "?")
            grup[g] = grup.get(g, 0) + 1
    satirlar += ["## Urun grubu dagilimi (tum etiketli sayfalar)", "", "| Grup | Sayfa |", "|---|---|"]
    satirlar += ["| %s | %d |" % kv for kv in sorted(grup.items())]
    satirlar.append("")
    os.makedirs(os.path.dirname(a.cikti), exist_ok=True)
    with open(a.cikti, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(satirlar))
    print("Yazildi:", a.cikti)


if __name__ == "__main__":
    main()