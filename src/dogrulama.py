"""Çıkarım sonuçlarının doğrulaması ve şüpheli kural tespiti.

Giriş: bir sayfanın sonucu, 11 alanlı düz sözlük (anahtarlar: 'guncel_fiyat',
'sepette_indirim.var' vb.). Motordan bağımsızdır; kural motorunun çıktısı bu biçime getirilir.
Eşikler öğrenme ve doğrulama sayfalarında ayarlanır, test sayfalarında değil.
"""
from __future__ import annotations

ALANLAR = [
    "guncel_fiyat", "urun_adi", "eski_fiyat",
    "sepette_indirim.var", "sepette_indirim.deger", "sepette_indirim.nihai_fiyat",
    "kupon.var", "kupon.kosul", "ucretsiz_kargo.var", "ucretsiz_kargo.kosul",
    "kampanya_metni",
]
# Her üründe bulunması beklenen alanlar. Diğerleri seyrektir (bazı ürünlerde yoktur).
ZORUNLU = ["guncel_fiyat", "urun_adi"]
SEYREK = [a for a in ALANLAR if a not in ZORUNLU and not a.endswith(".var")]


def _sayi(x):
    """Sayıya çevirir; olmazsa None."""
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        from src.fiyat import parse_fiyat  # depodaki ayrıştırıcı
        return parse_fiyat(str(x))
    except Exception:
        import re
        s = re.sub(r"[^\d.,]", "", str(x))
        if not s:
            return None
        if "," in s:
            s = s.replace(".", "").replace(",", ".")
        elif s.count(".") > 1 or (s.count(".") == 1 and len(s.split(".")[1]) == 3):
            s = s.replace(".", "")
        try:
            return float(s)
        except ValueError:
            return None


def _dolu(x):
    return x is not None and not (isinstance(x, str) and not x.strip())


def dogrula_sayfa(sonuc: dict) -> list[str]:
    """Bir sayfanın sonucundaki tutarsızlıkları hata kodu listesi olarak döndürür."""
    h = []
    g = _sayi(sonuc.get("guncel_fiyat"))
    if g is None:
        h.append("guncel_fiyat_bos_veya_gecersiz")
    elif g <= 0:
        h.append("guncel_fiyat_sifir_veya_negatif")
    if not _dolu(sonuc.get("urun_adi")):
        h.append("urun_adi_bos")
    e = _sayi(sonuc.get("eski_fiyat"))
    if _dolu(sonuc.get("eski_fiyat")):
        if e is None:
            h.append("eski_fiyat_gecersiz")
        elif g is not None and e <= g:
            h.append("eski_fiyat_guncelden_kucuk_veya_esit")
    if sonuc.get("sepette_indirim.var"):
        n = _sayi(sonuc.get("sepette_indirim.nihai_fiyat"))
        if n is None:
            h.append("sepette_var_ama_nihai_fiyat_yok")
        elif g is not None and n >= g:
            h.append("sepette_nihai_guncelden_buyuk_veya_esit")
    elif _dolu(sonuc.get("sepette_indirim.nihai_fiyat")):
        h.append("sepette_yok_ama_nihai_fiyat_var")
    for on in ("kupon", "ucretsiz_kargo"):
        var = bool(sonuc.get(f"{on}.var"))
        kosul = _dolu(sonuc.get(f"{on}.kosul"))
        if var and not kosul:
            h.append(f"{on}_var_ama_kosul_yok")
        if kosul and not var:
            h.append(f"{on}_kosul_var_ama_var_false")
    return h


def doluluk(sonuclar: list[dict]) -> dict[str, float]:
    """Alan başına dolu sonuç oranı (0 ile 1)."""
    if not sonuclar:
        return {a: 0.0 for a in ALANLAR}
    return {a: sum(_dolu(s.get(a)) for s in sonuclar) / len(sonuclar) for a in ALANLAR}


def supheli_kural(sonuclar: list[dict], referans: dict[str, float] | None = None,
                  zorunlu_esik: float = 0.8, seyrek_dusus: float = 0.3,
                  hata_esik: float = 0.2) -> dict:
    """Bir sayfa penceresindeki sonuçlara bakıp kuralın şüpheli olup olmadığını döndürür.

    - Zorunlu alanlarda dolu oranı zorunlu_esik'in altındaysa şüpheli.
    - referans (önceki pencerenin doluluk oranları) verilirse, seyrek alanlarda
      oran seyrek_dusus'ten fazla düştüyse şüpheli.
    - Sayfaların hata_esik'ten fazlasında doğrulama hatası varsa şüpheli.
    Eşikler öğrenme ve doğrulama sayfalarında ayarlanır.
    """
    d = doluluk(sonuclar)
    neden = []
    for a in ZORUNLU:
        if d[a] < zorunlu_esik:
            neden.append(f"{a}_doluluk_dusuk:{d[a]:.2f}")
    if referans:
        for a in SEYREK:
            if referans.get(a, 0) - d[a] > seyrek_dusus:
                neden.append(f"{a}_doluluk_dustu:{referans[a]:.2f}->{d[a]:.2f}")
    hatali = sum(1 for s in sonuclar if dogrula_sayfa(s))
    oran = hatali / len(sonuclar) if sonuclar else 1.0
    if oran > hata_esik:
        neden.append(f"dogrulama_hata_orani:{oran:.2f}")
    return {"supheli": bool(neden), "neden": neden, "doluluk": d, "hata_orani": oran}
