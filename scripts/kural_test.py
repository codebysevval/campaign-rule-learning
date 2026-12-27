"""Kural yontemlerini test sayfalarinda (p007-p050) olcer. LLM cagrisi yapmaz.

  python scripts/kural_test.py --html data/html/birlesik --test-onay
Varsayilan kural dosyalari: sabit kural, tek atis k=3, hibrit k=3 (ogrenme sayfalarinda secildi).
Test sayfalari tek sefer olcum icindir; --test-onay gerekir.
"""
import argparse
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
from dogrulama import ALANLAR  # noqa: E402
from kural_motoru import uygula  # noqa: E402
from olcum import degerlendir  # noqa: E402

VARSAYILAN = ['rules/idefix_sabit_v1_pencere.json',
              'rules/idefix_llm_k3_tek.json',
              'rules/idefix_llm_k3_hibrit.json']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kurallar', default=','.join(VARSAYILAN))
    ap.add_argument('--html', default='data/html/birlesik')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--bas', type=int, default=7)
    ap.add_argument('--son', type=int, default=50)
    ap.add_argument('--test-onay', action='store_true')
    ap.add_argument('--cikti', default='results/test_kurallar.json')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if not a.test_onay:
        print('Durdu: bu test setidir (p007-p050). Olcum plani icin --test-onay verin.')
        sys.exit(1)
    sayfalar = ['p%03d' % i for i in range(a.bas, a.son + 1)]
    tablo, kayit = {}, {}
    for yol in [y.strip() for y in a.kurallar.split(',') if y.strip()]:
        ad = Path(yol).stem
        if not Path(yol).exists():
            print('Atlandi (dosya yok):', yol)
            continue
        kural = json.loads(Path(yol).read_text(encoding='utf-8'))
        d = degerlendir(kural, sayfalar, a.html, a.etiket, uygula)
        tablo[ad] = d
        kayit[ad] = {'micro': d['micro'], 'alanlar': d['alanlar'], 'hatalar': d['hatalar'],
                     'farklar': d['farklar'][:300], 'sayfa_sayisi': len(sayfalar)}
        print('%s: micro F1 %.3f (P %.3f, R %.3f) | kural hatasi olan sayfa: %d'
              % (ad, d['micro']['F1'], d['micro']['P'], d['micro']['R'], len(d['hatalar'])))
    adlar = list(tablo)
    print()
    print('alan (destek) | ' + ' | '.join(adlar))
    for alan in ALANLAR:
        ilk = tablo[adlar[0]]['alanlar'].get(alan, {}) if adlar else {}
        satir = ['%s (%s)' % (alan, ilk.get('destek', '?'))]
        for ad in adlar:
            s = tablo[ad]['alanlar'].get(alan, {})
            satir.append('%.2f' % s['F1'] if s else '-')
        print(' | '.join(satir))
    print('TOPLAM F1 | ' + ' | '.join('%.3f' % tablo[ad]['micro']['F1'] for ad in adlar))
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(a.cikti).write_text(json.dumps({'sayfalar': '%s-%s' % (sayfalar[0], sayfalar[-1]),
                                         'kurallar': kayit}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Yazildi:', a.cikti)


main()
