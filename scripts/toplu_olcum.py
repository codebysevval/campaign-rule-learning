"""Kayitli (ogrenilmis) kurallari WebRuleBench sayfa paketine uygular ve olcer. LLM cagrisi yok.

  python scripts/toplu_olcum.py --paket <zip'in acildigi klasor>

Iki sayi verilir: "kuralli" (yalniz kurali olan sablonlar) ve "uctan_uca" (kural
uretilemeyen sablonlarin degerleri de kacirilmis sayilir). Her sablonun ilk k sayfasi
ogrenmede kullanildigi icin olcum disidir; ayni icerikli (SHA) tekrar sayfalar ayiklanir.
"""
import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
import css_motor as C  # noqa: E402

FIYAT = C.FIYAT_ALANLARI
SONUCLAR = ['dev_madamecoco.json', 'dev_diger_3_site.json', 'test_14_site.json']
GELISTIRME = {'madamecoco.com', 'boyner.com.tr', 'dr.com.tr', 'kinetix.com.tr'}


def coz(v):
    return ast.literal_eval(v) if isinstance(v, str) else (v or {})


def gt(satir):
    ham, out = coz(satir.get('ground_truth')), {}
    for wrb, ad in C.ALAN_ESLE.items():
        v = ham.get(wrb)
        if not v:
            continue
        if ad in FIYAT:
            out[ad] = C.tr_sayi(v[0])
        else:
            out[ad] = C.metin_norm(' | '.join(map(str, v)) if ad == 'kampanya_metni' else v[0])
    return out


def esit(a, b):
    if a is None or b is None:
        return a is b
    if isinstance(b, float):
        return abs(a - b) < 0.005
    return a.strip().lower() == b.strip().lower()


def ozet(s):
    tp, fp, fn = s
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {'precision': round(p, 3), 'recall': round(r, 3),
            'f1': round(2 * p * r / (p + r), 3) if p + r else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--paket', required=True)
    ap.add_argument('--k', type=int, default=3)
    ap.add_argument('--cikti', default=str(KOK / 'results' / 'toplu_olcum.json'))
    a = ap.parse_args()
    paket = Path(a.paket)

    kurallar = {}
    for ad in SONUCLAR:
        for l in json.loads((KOK / 'results' / ad).read_text(encoding='utf-8'))['layoutlar']:
            if l.get('kural'):
                kurallar[(l['site'], l['layout'])] = l['kural']

    gruplar = {}
    for x in (paket / 'gt_values.jsonl').read_text(encoding='utf-8').splitlines():
        if x.strip():
            r = json.loads(x)
            gruplar.setdefault((r['domain'], r['layout_id']), []).append(r)

    toplam, sayfa, gorulen = {}, {}, set()
    for (site, layout), rows in sorted(gruplar.items()):
        rows.sort(key=lambda r: r['filename'])
        kume = 'gelistirme' if site in GELISTIRME else 'test'
        kural = kurallar.get((site, layout))
        for i, r in enumerate(rows):
            html = (paket / 'pages' / site / r['filename']).read_bytes()
            h = hashlib.sha256(html).hexdigest()
            tekrar = h in gorulen
            gorulen.add(h)
            if i < a.k or tekrar:
                continue
            gercek = gt(r)
            tahmin = C.uygula({'alanlar': kural}, html.decode('utf-8', 'replace')) if kural else {}
            sayfa.setdefault(kume, [0, 0])
            sayfa[kume][0] += 1
            sayfa[kume][1] += bool(kural)
            for alan in C.ALAN_ESLE.values():
                t, g = tahmin.get(alan), gercek.get(alan)
                ok = esit(t, g)
                sayac = (int(ok and g is not None), int(t is not None and not ok),
                         int(g is not None and not ok))
                for mod in (['uctan_uca', 'kuralli'] if kural else ['uctan_uca']):
                    for anahtar in (alan, 'TUMU'):
                        s = toplam.setdefault((kume, mod, anahtar), [0, 0, 0])
                        for j in range(3):
                            s[j] += sayac[j]

    rapor = {}
    for (kume, mod, alan), s in toplam.items():
        rapor.setdefault(kume, {}).setdefault(mod, {})[alan] = ozet(s)
    for kume, (n, m) in sayfa.items():
        rapor[kume]['sayfa'] = {'olculen': n, 'kurali_olan': m}
    Path(a.cikti).write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding='utf-8')
    for kume, v in rapor.items():
        print(kume, v['sayfa'])
        for mod in ('kuralli', 'uctan_uca'):
            print('  ', mod, {k: x['f1'] for k, x in v.get(mod, {}).items()})


if __name__ == '__main__':
    main()
