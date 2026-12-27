"""Olcum yardimcilari: etiket okuma, alan karsilastirma, P/R/F1.

scripts/ogren.py ve scripts/sayfa_basina_llm.py bunu ortak kullanir.
"""
import json
from pathlib import Path

from dogrulama import ALANLAR


def etiket_degerleri(j):
    s = j.get('sepette_indirim') or {}
    k = j.get('kupon') or {}
    g = j.get('ucretsiz_kargo') or {}
    return {
        'guncel_fiyat': j.get('guncel_fiyat'),
        'urun_adi': j.get('urun_adi'),
        'eski_fiyat': j.get('eski_fiyat'),
        'sepette_indirim.var': bool(s.get('var')),
        'sepette_indirim.deger': s.get('deger'),
        'sepette_indirim.nihai_fiyat': s.get('nihai_fiyat'),
        'kupon.var': bool(k.get('var')),
        'kupon.kosul': k.get('kosul'),
        'ucretsiz_kargo.var': bool(g.get('var')),
        'ucretsiz_kargo.kosul': g.get('kosul'),
        'kampanya_metni': j.get('kampanya_metni'),
    }


def norm(v):
    return None if v == '' else v


def esit(a, b):
    a, b = norm(a), norm(b)
    sayi = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if sayi(a) and sayi(b):
        return abs(a - b) < 0.005
    return a == b


def dolu(v):
    return norm(v) not in (None, False)


def oran(a, b):
    return a / b if b else 0.0


def sayfa_yukle(sayfa, html_dir, etiket_dir):
    h = Path(html_dir, sayfa + '.html').read_text(encoding='utf-8')
    j = json.loads(Path(etiket_dir, sayfa + '.json').read_text(encoding='utf-8'))
    return h, etiket_degerleri(j)


def tahmin_et(kural_seti, h, uygula):
    """Kurali sayfaya uygular; hata olursa bos sonuc ve hata metni dondurur."""
    try:
        s = uygula(kural_seti, h)
        return {a: s.get(a) for a in ALANLAR}, None
    except Exception as e:  # LLM'in yazdigi kural bozuk olabilir
        return {a: None for a in ALANLAR}, '%s: %s' % (type(e).__name__, e)


def karsilastir(tahmin, gercek, sayfa, sayac, farklar):
    for alan in ALANLAR:
        t, g = tahmin.get(alan), gercek[alan]
        if alan.endswith('.var'):
            t = bool(t)
        ok = esit(t, g)
        s = sayac.setdefault(alan, {'dogru': 0, 'n': 0, 'tp': 0, 'fp': 0, 'fn': 0, 'destek': 0})
        s['n'] += 1
        s['dogru'] += int(ok)
        s['tp'] += int(ok and dolu(g))
        s['fp'] += int(dolu(t) and not ok)
        s['fn'] += int(dolu(g) and not ok)
        s['destek'] += int(dolu(g))
        if not ok:
            farklar.append({'sayfa': sayfa, 'alan': alan, 'kural': t, 'etiket': g})


def ozet(sayac):
    """Alan basina ve toplam (micro) P/R/F1."""
    alanlar, top = {}, {'tp': 0, 'fp': 0, 'fn': 0}
    for alan, s in sayac.items():
        p, r = oran(s['tp'], s['tp'] + s['fp']), oran(s['tp'], s['tp'] + s['fn'])
        alanlar[alan] = dict(s, P=p, R=r, F1=oran(2 * p * r, p + r))
        for k in top:
            top[k] += s[k]
    p, r = oran(top['tp'], top['tp'] + top['fp']), oran(top['tp'], top['tp'] + top['fn'])
    return alanlar, {'P': p, 'R': r, 'F1': oran(2 * p * r, p + r)}


def degerlendir(kural_seti, sayfalar, html_dir, etiket_dir, uygula):
    sayac, farklar, sonuclar, hatalar = {}, [], [], []
    for p in sayfalar:
        h, gercek = sayfa_yukle(p, html_dir, etiket_dir)
        tahmin, hata = tahmin_et(kural_seti, h, uygula)
        if hata:
            hatalar.append({'sayfa': p, 'hata': hata})
        sonuclar.append(tahmin)
        karsilastir(tahmin, gercek, p, sayac, farklar)
    alanlar, micro = ozet(sayac)
    return {'alanlar': alanlar, 'micro': micro, 'farklar': farklar,
            'hatalar': hatalar, 'sonuclar': sonuclar}


def fark_metni(farklar, en_fazla=40):
    """Farklari LLM'e geri bildirim olarak verilecek satirlara cevirir."""
    satirlar = []
    for f in farklar[:en_fazla]:
        satirlar.append('page %s, field %s: your rule returned %s, correct value is %s' % (
            f['sayfa'], f['alan'], json.dumps(f['kural'], ensure_ascii=False)[:150],
            json.dumps(f['etiket'], ensure_ascii=False)[:150]))
    return satirlar
