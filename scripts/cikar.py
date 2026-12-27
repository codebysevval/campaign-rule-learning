"""Calisan cikti: bir klasordeki urun sayfalarindan 11 alani cikarir.

  python scripts/cikar.py --html data/html/birlesik --sayfalar p007,p008 \
      --kural rules/idefix_llm_k3_hibrit.json --cikti results/cikti.csv

Adimlar: (1) kural LLM'siz uygulanir, (2) her sayfa dogrulanir, (3) kural supheliyse uyari verilir
ve --yeniden-ogren ile LLM'den yeni kural istenir (etiketli ornek sayfalar gerekir: scripts/ogren.py).
Cikti: CSV (Excel'de acilir) + ozet. Test sayfalari icin --test-onay gerekir (olcum plani).
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
from dogrulama import ALANLAR, dogrula_sayfa, doluluk, supheli_kural  # noqa: E402
from kural_motoru import uygula  # noqa: E402

OGRENME = {'p%03d' % i for i in range(1, 7)}


def sayfa_listesi(klasor, sayfalar):
    if sayfalar:
        return [s.strip() for s in sayfalar.split(',') if s.strip()]
    return sorted(p.stem for p in Path(klasor).glob('*.html') if re.fullmatch(r'p\d{3}', p.stem))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', default='data/html/birlesik')
    ap.add_argument('--sayfalar', default='', help='virgullu liste; bos ise klasordeki tum pNNN.html')
    ap.add_argument('--kural', default='rules/idefix_llm_k3_hibrit.json')
    ap.add_argument('--cikti', default='results/cikti.csv')
    ap.add_argument('--yeniden-ogren', action='store_true', help='kural supheliyse scripts/ogren.py calistirilir (LLM anahtari gerekir)')
    ap.add_argument('--test-onay', action='store_true')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sayfalar = sayfa_listesi(a.html, a.sayfalar)
    if not sayfalar:
        sys.exit('Sayfa bulunamadi: %s' % a.html)
    if any(s not in OGRENME for s in sayfalar) and not a.test_onay:
        sys.exit('Durdu: p001-p006 disindaki idefix sayfalari test setidir. Olcum plani icin --test-onay verin.')
    kural = json.loads(Path(a.kural).read_text(encoding='utf-8'))

    satirlar, sonuclar, hatalar = [], [], 0
    for s in sayfalar:
        h = Path(a.html, s + '.html').read_text(encoding='utf-8')
        try:
            r = uygula(kural, h)
            hata = ''
        except Exception as e:  # bozuk kural sayfada hata verebilir
            r, hata, hatalar = {k: None for k in ALANLAR}, '%s: %s' % (type(e).__name__, e), hatalar + 1
        uyari = dogrula_sayfa(r)
        sonuclar.append(r)
        satirlar.append({'sayfa': s, **{k: r.get(k) for k in ALANLAR},
                         'uyarilar': ' | '.join(uyari) if uyari else '', 'hata': hata})

    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    with open(a.cikti, 'w', newline='', encoding='utf-8-sig') as f:  # utf-8-sig: Excel Turkce karakterleri dogru acar
        w = csv.DictWriter(f, fieldnames=['sayfa'] + ALANLAR + ['uyarilar', 'hata'], delimiter=';')  # Turkce Excel ; bekler
        w.writeheader()
        w.writerows(satirlar)

    sk = supheli_kural(sonuclar)
    dol = doluluk(sonuclar)
    uyarili = sum(1 for r in satirlar if r['uyarilar'] or r['hata'])
    print('Kural: %s | sayfa: %d | uyarili sayfa: %d | kural hatasi: %d' % (Path(a.kural).stem, len(sayfalar), uyarili, hatalar))
    print('Alan doluluk orani:')
    for k in ALANLAR:
        print('  %-30s %.2f' % (k, dol[k]))
    if sk['supheli']:
        print('KURAL SUPHELI:', '; '.join(sk['neden']))
        if a.yeniden_ogren:
            print('Yeniden ogrenme basliyor (LLM cagrisi yapilir)...')
            subprocess.run([sys.executable, str(KOK / 'scripts' / 'ogren.py'), '--k', '3', '--deneme', '3', '--html', a.html], check=False)
        else:
            print('Yeniden ogrenmek icin --yeniden-ogren ekleyin.')
    else:
        print('Kural saglam gorunuyor (dogrulayici esiklerini gecti).')
    print('Yazildi:', a.cikti)


main()
