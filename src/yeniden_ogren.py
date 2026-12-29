"""Şüpheli kuralı yeniden öğrenme akışı (iskelet).

Akış: (1) yerel onarım denemesi, (2) olmadıysa LLM ile yeniden öğrenme,
(3) yeni kural doğrulanır, (4) geçerliyse kabul edilir.
Kural motoru ve LLM dışarıdan verilir; bu dosya yalnızca akışı ve kaydı tutar.
Kayıt (LLM çağrı sayısı, deneme sayısı) rapordaki ölçütler için kullanılır.
"""
from __future__ import annotations
import json
try:
    from dogrulama import supheli_kural
except ImportError:  # proje kokunden paket olarak
    from src.dogrulama import supheli_kural


def yeniden_ogren(eski_kural, ornek_sayfalar, uygula, llm_cagri, istem_uret,
                  yerel_onar=None, en_fazla_deneme: int = 2, referans=None):
    """
    eski_kural      : mevcut kural (sözlük)
    ornek_sayfalar  : yeni biçimdeki birkaç örnek sayfa (metin)
    uygula(kural, sayfa) -> 11 alanlı sonuç sözlüğü
    llm_cagri(istem) -> LLM'in döndürdüğü metin (JSON kural)
    istem_uret(eski_kural, ornek_sayfalar) -> istem metni
    yerel_onar(eski_kural, ornek_sayfalar) -> onarılmış kural ya da None (isteğe bağlı)
    Döner: (kural, kayıt). kural None ise başarısız.
    """
    kayit = {"yerel_onarim_denendi": False, "yerel_onarim_basarili": False,
             "llm_cagri_sayisi": 0, "denemeler": [], "basarili": False}

    def kontrol(kural):
        sonuclar = [uygula(kural, s) for s in ornek_sayfalar]
        return supheli_kural(sonuclar, referans=referans)

    if yerel_onar is not None:
        kayit["yerel_onarim_denendi"] = True
        aday = yerel_onar(eski_kural, ornek_sayfalar)
        if aday is not None and not kontrol(aday)["supheli"]:
            kayit.update(yerel_onarim_basarili=True, basarili=True)
            return aday, kayit

    for i in range(en_fazla_deneme):
        yanit = llm_cagri(istem_uret(eski_kural, ornek_sayfalar))
        kayit["llm_cagri_sayisi"] += 1
        try:
            aday = json.loads(yanit)
        except (ValueError, TypeError):
            kayit["denemeler"].append({"deneme": i + 1, "durum": "gecersiz_json"})
            continue
        k = kontrol(aday)
        kayit["denemeler"].append({"deneme": i + 1, "durum": "supheli" if k["supheli"] else "gecerli",
                                   "neden": k["neden"]})
        if not k["supheli"]:
            kayit["basarili"] = True
            return aday, kayit
    return None, kayit
