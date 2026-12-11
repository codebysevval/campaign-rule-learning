"""Bir kural setini etiketli sayfalarda calistirir; alan basina dogruluk ve P/R/F1 yazar.

Ornek: python scripts/degerlendir.py --kural rules/idefix_sabit_v1.json
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
from kural_motoru import kural_yukle, uygula  # noqa: E402

OGRENME = {'p001', 'p002', 'p003', 'p004', 'p005', 'p006'}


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kural', default='rules/idefix_sabit_v1.json')
    ap.add_argument('--sayfalar', default='p001,p002,p003,p004,p005,p006')
    ap.add_argument('--html', default='data/html/2026-12-01-tarayici')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--cikti', default=None, help='sonuc JSON yolu (varsayilan: results/degerlendirme_<kural_seti>.json)')
    ap.add_argument('--test-onay', action='store_true')
    a = ap.parse_args()
    sayfalar = [s.strip() for s in a.sayfalar.split(',') if s.strip()]
    if any(s not in OGRENME for s in sayfalar) and not a.test_onay:
        print('Durdu: p001-p006 disindaki sayfalar test setidir. Olcum plani (18 Aralik) disinda calistirmayin; gerekirse --test-onay verin.')
        sys.exit(1)
    ks = kural_yukle(a.kural)
    sayac = {}
    for p in sayfalar:
        h = Path(a.html, p + '.html').read_text(encoding='utf-8')
        j = json.loads(Path(a.etiket, p + '.json').read_text(encoding='utf-8'))
        tahmin = uygula(ks, h)
        gercek = etiket_degerleri(j)
        for alan, t in tahmin.items():
            g = gercek[alan]
            ok = esit(t, g)
            s = sayac.setdefault(alan, {'dogru': 0, 'n': 0, 'tp': 0, 'fp': 0, 'fn': 0})
            s['n'] += 1
            s['dogru'] += ok
            s['tp'] += ok and dolu(g)
            s['fp'] += dolu(t) and not ok
            s['fn'] += dolu(g) and not ok
            if not ok:
                print(p, alan, 'FARK: kural=', repr(t), 'etiket=', repr(g))
    print()
    print('alan | dogru/sayfa | P | R | F1')
    top = {'tp': 0, 'fp': 0, 'fn': 0}
    sonuc = {}
    for alan, s in sayac.items():
        pr, rc = oran(s['tp'], s['tp'] + s['fp']), oran(s['tp'], s['tp'] + s['fn'])
        f1 = oran(2 * pr * rc, pr + rc)
        print(alan, '|', str(s['dogru']) + '/' + str(s['n']), '|', round(pr, 2), '|', round(rc, 2), '|', round(f1, 2))
        for k in top:
            top[k] += s[k]
        sonuc[alan] = dict(s, P=pr, R=rc, F1=f1)
    pr, rc = oran(top['tp'], top['tp'] + top['fp']), oran(top['tp'], top['tp'] + top['fn'])
    f1 = oran(2 * pr * rc, pr + rc)
    print('TOPLAM (micro) | P', round(pr, 3), '| R', round(rc, 3), '| F1', round(f1, 3))
    yol = Path(a.cikti or 'results/degerlendirme_' + ks['kural_seti'] + '.json')
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({'kural_seti': ks['kural_seti'], 'sayfalar': sayfalar, 'alanlar': sonuc,
                               'micro': {'P': pr, 'R': rc, 'F1': f1}}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Yazildi:', yol)


main()