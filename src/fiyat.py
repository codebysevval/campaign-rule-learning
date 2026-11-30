"""Türkçe e-ticaret sayfalarındaki fiyat ve yüzde metinlerini sayıya çevirir.

Kurallar:
- Hem '.' hem ',' varsa: '.' binlik, ',' ondalık ayırıcıdır  ("1.199,00" -> 1199.0)
- Yalnızca ',' varsa: ondalık ayırıcıdır                     ("899,90"   -> 899.9)
- Yalnızca '.' varsa: tam üç haneli gruplar binliktir        ("1.199"    -> 1199.0),
  aksi halde ondalıktır                                      ("12.5"     -> 12.5)
- Sayı bulunamazsa None döner; tahmin yürütülmez.
"""
import re

_SAYI = re.compile(r"\d[\d.,]*\d|\d")


def _sayiya_cevir(ham):
    if "." in ham and "," in ham:
        # Son ayırıcı ondalıktır
        if ham.rfind(",") > ham.rfind("."):
            ham = ham.replace(".", "").replace(",", ".")
        else:
            ham = ham.replace(",", "")
    elif "," in ham:
        if ham.count(",") > 1:
            ham = ham.replace(",", "")
        else:
            ham = ham.replace(",", ".")
    elif "." in ham:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", ham):
            ham = ham.replace(".", "")
    try:
        return float(ham)
    except ValueError:
        return None


def parse_fiyat(metin):
    """'1.199,00 TL' -> 1199.0 ; sayı yoksa None."""
    if not metin:
        return None
    m = _SAYI.search(metin)
    return _sayiya_cevir(m.group()) if m else None


def parse_yuzde(metin):
    """'%25', '-%25', '25,5' -> 25.0 / 25.5 ; sayı yoksa None."""
    if not metin:
        return None
    m = _SAYI.search(metin)
    return _sayiya_cevir(m.group()) if m else None
