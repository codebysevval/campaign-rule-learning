"""Hazırlanmış alan değerlerini var olan etiket iskeletine yazar ve kontrol eder.

Kullanım (depo kökünden):
    py scripts\\etiket_yaz.py p002 yama.json

urun_id, url ve kaynak alanlarına dokunmaz. Yama dosyası UTF-8 olmalıdır.
"""
import json, os, subprocess, sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IZINLI = {"urun_adi", "guncel_fiyat", "para_birimi", "eski_fiyat", "indirim_yuzdesi",
          "sepette_indirim", "kupon", "ucretsiz_kargo", "kampanya_metni", "kampanya_kosullari"}


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit("Kullanım: py scripts\\etiket_yaz.py pNNN yama.json")
    urun, yama_yol = sys.argv[1], sys.argv[2]
    hedef = os.path.join(sys.argv[3] if len(sys.argv) == 4 else os.path.join(KOK, "data", "labels"), urun + ".json")
    if not os.path.exists(hedef):
        sys.exit(f"HATA: {hedef} yok. Önce: py scripts\\etiket_iskeleti.py --aralik {urun}-{urun}")
    with open(hedef, encoding="utf-8") as f:
        etiket = json.load(f)
    with open(yama_yol, encoding="utf-8-sig") as f:
        yama = json.load(f)
    yasak = set(yama) - IZINLI
    if yasak:
        sys.exit(f"HATA: yama şu alanları içeremez: {sorted(yasak)}")
    etiket.update(yama)
    with open(hedef, "w", encoding="utf-8", newline="\n") as f:
        json.dump(etiket, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{urun}: {len(yama)} alan yazıldı.")
    sys.exit(subprocess.call([sys.executable, os.path.join(KOK, "scripts", "check_format.py"), hedef]))


if __name__ == "__main__":
    main()
