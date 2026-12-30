"""Otomatik kural secimi: sayfa hangi site/sablona ait, hangi kural kullanilmali?

Sayfa bir kez ayristirilir, aday kurallar ayni agac uzerinde denenir ve puanlanir.
Puan: dolu alanlar + sayfanin yapisal verisiyle (JSON-LD / meta) uyum - dogrulama hatalari.
"""
import json
from urllib.parse import urlparse

import css_motor as C
import dogrulama as D

ZORUNLU = ("urun_adi", "guncel_fiyat")


def site_bul(soup):
    for secici, oz in (('link[rel="canonical"]', "href"), ('meta[property="og:url"]', "content")):
        e = soup.select_one(secici)
        host = urlparse(e.get(oz, "")).hostname if e else None
        if host:
            return host.removeprefix("www.")
    return None


def _urunler(veri):
    if isinstance(veri, list):
        for v in veri:
            yield from _urunler(v)
    elif isinstance(veri, dict):
        if "Product" in str(veri.get("@type")):
            yield veri
        yield from _urunler(veri.get("@graph", []))


def _sayi(v):
    return float(v) if isinstance(v, (int, float)) else C.tr_sayi(v)


def yapisal_veri(soup):
    """LLM ve kural gerektirmeden JSON-LD / meta etiketlerinden ad ve fiyat."""
    ad = fiyat = None
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            urun = next(_urunler(json.loads(s.string or "")), None)
        except (ValueError, TypeError):
            continue
        if urun:
            teklif = urun.get("offers") or {}
            teklif = teklif[0] if isinstance(teklif, list) else teklif
            ad, fiyat = urun.get("name"), _sayi(teklif.get("price", teklif.get("lowPrice")))
            break
    if fiyat is None:
        e = soup.select_one('meta[property="product:price:amount"], [itemprop="price"][content]')
        fiyat = _sayi(e.get("content")) if e else None
    if not ad:
        e = soup.select_one('meta[property="og:title"]')
        ad = e.get("content") if e else None
    return {"urun_adi": C.metin_norm(ad), "guncel_fiyat": fiyat}


def uygula(soup, kural):
    out = {}
    for alan, spec in kural.items():
        try:
            v = C.alan_cikar(soup, spec) if spec.get("secici") else None
        except Exception:
            v = None
        out[alan] = C.tr_sayi(v) if alan in C.FIYAT_ALANLARI else v
    return out


def sec(soup, kurallar):
    """Doner: (anahtar | None, sonuc, durum, uyarilar). durum: tamam / kontrol / yok."""
    site = site_bul(soup)
    ref = yapisal_veri(soup)
    ayni = {k: i for k, i in kurallar.items() if site and i["site"].removeprefix("www.") == site}
    en_iyi = None
    for anahtar, info in (ayni or kurallar).items():
        sonuc = uygula(soup, info["kural"])
        if any(sonuc.get(a) in (None, "") for a in ZORUNLU):
            continue
        hatalar = [h for h in D.dogrula_sayfa(sonuc)
                   if not (h.startswith("sepette_yok_ama") and "sepette_indirim.var" not in info["kural"])]
        fiyat_uyumu = ref["guncel_fiyat"] is not None and abs(sonuc["guncel_fiyat"] - ref["guncel_fiyat"]) < 0.01
        puan = (sum(v not in (None, "") for v in sonuc.values()) - 2 * len(hatalar)
                + 3 * fiyat_uyumu + (info.get("test_f1") or 0))
        if en_iyi is None or puan > en_iyi[0]:
            en_iyi = (puan, anahtar, sonuc, hatalar, fiyat_uyumu)
    if en_iyi:
        _, anahtar, sonuc, hatalar, fiyat_uyumu = en_iyi
        uyarilar = list(hatalar)
        if not ayni and not fiyat_uyumu and sum(v not in (None, "") for v in sonuc.values()) < 3:
            uyarilar.append("site_dogrulanamadi")
        if ref["guncel_fiyat"] is not None and not fiyat_uyumu:
            uyarilar.append("fiyat_yapisal_veriden_farkli")
        return anahtar, sonuc, "kontrol" if uyarilar else "tamam", uyarilar
    if all(ref.values()):
        return None, ref, "kontrol", ["yalniz_yapisal_veri"]
    return None, {}, "yok", ["uygun_kural_yok"]
