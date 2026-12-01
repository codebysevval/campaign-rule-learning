"""Ürün sayfalarının ham HTML'ini indirir (Hafta-0 ve haftalık tekrarlar).

Kullanım (depo kökünden):
    py scripts\\download_pages.py --kuru            # indirmeden yalnızca robots.txt denetimi
    py scripts\\download_pages.py --limit 3         # önce 3 sayfayla dene
    py scripts\\download_pages.py --aralik p021-p030   # yalnızca bu aralıktaki sayfalar
    py scripts\\download_pages.py                   # 50 sayfanın tamamı
    py scripts\\download_pages.py --yedekler        # durum=yedek olanları da indir

Kurallar: her URL indirilmeden önce robots.txt ile denetlenir; istekler arası bekleme
vardır; 403/429 gelirse DURULUR (erişim engeline girilmez); sonuçlar data/meta.csv'ye yazılır.
USER_AGENT: ortam değişkeni CAMPAIGN_UA veya config/user_agent.txt (dosya Git'e girmez).
"""
import argparse, csv, datetime, gzip, hashlib, os, random, re, sys, time
import urllib.error, urllib.parse, urllib.request

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "src"))
from robots_kontrol import RobotsKurallari  # noqa: E402

META_SUTUNLAR = ["urun_id", "url", "klasor", "indirme_zamani", "http_durum", "dosya",
                 "sha256", "boyut", "fiyat_ipucu", "not"]


def user_agent_oku():
    ua = os.environ.get("CAMPAIGN_UA", "").strip()
    yol = os.path.join(KOK, "config", "user_agent.txt")
    if not ua and os.path.exists(yol):
        ua = open(yol, encoding="utf-8").read().strip()
    if not ua or "[" in ua:
        sys.exit("HATA: USER_AGENT ayarlı değil. config/user_agent.txt dosyasına projenin e-posta adresiyle "
                 "tek satır yaz (örnek: config/user_agent.ornek.txt) veya CAMPAIGN_UA ortam değişkenini ayarla.")
    return ua


def getir(url, ua, zaman_asimi=30):
    istek = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "tr-TR,tr;q=0.9",
                                                 "Accept": "text/html,application/xhtml+xml"})
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as y:
            veri, durum, son = y.read(), y.status, y.geturl()
            if y.headers.get("Content-Encoding", "").lower() == "gzip":
                veri = gzip.decompress(veri)
            return durum, veri, son
    except urllib.error.HTTPError as e:
        return e.code, b"", url


def robots_al(origin, ua, onbellek, robots_dosya=None):
    if origin in onbellek:
        return onbellek[origin]
    if robots_dosya:
        metin = open(robots_dosya, encoding="utf-8").read()
    else:
        durum, veri, _ = getir(origin + "/robots.txt", ua)
        if durum != 200:
            sys.exit(f"HATA: {origin}/robots.txt alınamadı (HTTP {durum}). Güvenli tarafta kalıp duruyorum.")
        metin = veri.decode("utf-8", "replace")
    onbellek[origin] = RobotsKurallari(metin, ua)
    return onbellek[origin]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", default=os.path.join(KOK, "data", "urun_listesi.csv"))
    ap.add_argument("--cikti", default=os.path.join(KOK, "data", "html"))
    ap.add_argument("--meta", default=os.path.join(KOK, "data", "meta.csv"))
    ap.add_argument("--tarih", default=datetime.date.today().isoformat())
    ap.add_argument("--bekle", type=float, default=3.0, help="istekler arası saniye (en az 2 önerilir)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--aralik", default="", help="yalnızca bu aralık, örn. p021-p030")
    ap.add_argument("--yedekler", action="store_true")
    ap.add_argument("--kuru", action="store_true", help="indirme yapma, yalnızca robots.txt denetimi")
    ap.add_argument("--robots-dosya", default=None, help="canlı yerine yerel robots.txt kullan")
    a = ap.parse_args()

    ua = user_agent_oku()
    satirlar = [r for r in csv.DictReader(open(a.liste, encoding="utf-8"))
                if r["urun_id"] and (a.yedekler or r.get("durum", "") != "yedek")]
    if a.aralik:
        m = re.fullmatch(r"p(\d{3})-p(\d{3})", a.aralik)
        if not m:
            sys.exit("HATA: --aralik biçimi pNNN-pNNN olmalı (örn. p021-p030)")
        ilk, son_no = int(m.group(1)), int(m.group(2))
        satirlar = [r for r in satirlar if re.fullmatch(r"p\d{3}", r["urun_id"])
                    and ilk <= int(r["urun_id"][1:]) <= son_no]
    if a.limit:
        satirlar = satirlar[: a.limit]
    klasor = os.path.join(a.cikti, a.tarih)
    if not a.kuru:
        os.makedirs(klasor, exist_ok=True)
    yeni_meta = not os.path.exists(a.meta)
    onbellek, ozet = {}, {"indi": 0, "robots_engelli": 0, "hata": 0, "fiyat_ipucu_yok": 0}
    meta_f = None if a.kuru else open(a.meta, "a", encoding="utf-8", newline="")
    meta_w = csv.DictWriter(meta_f, META_SUTUNLAR) if meta_f else None
    if meta_w and yeni_meta:
        meta_w.writeheader()
    print(f"{len(satirlar)} URL, klasör: {a.tarih}, bekleme: {a.bekle} sn")
    try:
        for i, r in enumerate(satirlar, 1):
            url = r["url"].split("#", 1)[0]
            p = urllib.parse.urlsplit(url)
            origin = f"{p.scheme}://{p.netloc}"
            yol = p.path + (("?" + p.query) if p.query else "")
            kural = robots_al(origin, ua, onbellek, a.robots_dosya)
            kayit = {"urun_id": r["urun_id"], "url": url, "klasor": a.tarih, "not": ""}
            if not kural.izinli_mi(yol):
                print(f"[{i}] {r['urun_id']} ATLANDI (robots.txt izin vermiyor)")
                ozet["robots_engelli"] += 1
                kayit.update(indirme_zamani="", http_durum="robots_engelli", dosya="", sha256="", boyut="", fiyat_ipucu="")
                if meta_w: meta_w.writerow(kayit)
                continue
            if a.kuru:
                print(f"[{i}] {r['urun_id']} izinli")
                continue
            durum, veri, son = getir(url, ua)
            if durum in (403, 429):
                print(f"[{i}] {r['urun_id']} HTTP {durum}: DURUYORUM. Erişim engeli, devam etme. Not al ve bildir.")
                kayit.update(indirme_zamani=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                             http_durum=durum, dosya="", sha256="", boyut="", fiyat_ipucu="", **{"not": "durduruldu"})
                meta_w.writerow(kayit); meta_f.flush()
                ozet["hata"] += 1
                break
            dosya, sha, ipucu = "", "", ""
            if durum == 200 and veri:
                dosya = os.path.join(a.tarih, r["urun_id"] + ".html")
                open(os.path.join(a.cikti, dosya), "wb").write(veri)
                sha = hashlib.sha256(veri).hexdigest()
                metin = veri.decode("utf-8", "replace")
                ipucu = bool(re.search(r"₺|\bTL\b|\"price\"", metin))
                ozet["indi"] += 1
                if not ipucu:
                    ozet["fiyat_ipucu_yok"] += 1
            else:
                ozet["hata"] += 1
            if son != url:
                kayit["not"] = "yonlendirildi: " + son
            kayit.update(indirme_zamani=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                         http_durum=durum, dosya=dosya.replace("\\", "/"), sha256=sha, boyut=len(veri), fiyat_ipucu=ipucu)
            meta_w.writerow(kayit); meta_f.flush()
            print(f"[{i}] {r['urun_id']} HTTP {durum} {len(veri)} bayt fiyat_ipucu={ipucu}")
            if i < len(satirlar):
                time.sleep(a.bekle + random.uniform(0, 1))
    finally:
        if meta_f: meta_f.close()
    print("ÖZET:", ozet)
    if ozet["fiyat_ipucu_yok"]:
        print("UYARI: Bazı sayfalarda fiyat metni yok; fiyat JavaScript ile sonradan yükleniyor olabilir. Bana göster.")


if __name__ == "__main__":
    main()
