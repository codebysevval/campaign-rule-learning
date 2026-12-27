"""LLM ile kural ogrenme.

  python scripts/ogren.py --k 3 --deneme 1   # Yontem 3: tek atis (ornekten ogrenilen kural)
  python scripts/ogren.py --k 3 --deneme 3   # Yontem 4: hibrit (dogrulama + yeniden ogrenme)

Yalnizca p001-p006 ogrenme sayfalari kullanilir; test sayfalarina dokunmaz.
Ilk k sayfa LLM'e ornek olarak verilir. Kalan ogrenme sayfalari (ayrilan) etiketsiz
dogrulama icindir (src/dogrulama.supheli_kural). Geri bildirim yalnizca ornek sayfalardaki
farklardan ve dogrulama nedenlerinden olusur.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
import llm_istemci as L  # noqa: E402
from dogrulama import ALANLAR, supheli_kural  # noqa: E402
from kural_motoru import DONUSUMLER, _bayrak, uygula  # noqa: E402
from olcum import degerlendir, fark_metni  # noqa: E402

OGRENME = ['p001', 'p002', 'p003', 'p004', 'p005', 'p006']
GEREKLI = {'regex_ilk': ['ifade'], 'regex_hepsi': ['ifade'], 'regex_cift': ['ifade', 'bicim'],
           'birlestir': ['kaynak'], 'kopya': ['kaynak'], 'var_mi': ['kaynak'],
           'kucuktur': ['a', 'b'], 'farkli_ise': ['a', 'b'], 'ilk_eslesen': ['liste', 'icerir']}


def kural_hatalari(ks):
    """Kural setinin bicim hatalari (LLM'e geri bildirim olarak verilir)."""
    if not isinstance(ks, dict):
        return ['the rule set is not a JSON object']
    adimlar, cikti = ks.get('adimlar'), ks.get('cikti')
    if not isinstance(adimlar, list) or not adimlar:
        return ['"adimlar" must be a non-empty list']
    if not isinstance(cikti, list):
        return ['"cikti" must be a list']
    h, gorulen = [], set()
    for i, a in enumerate(adimlar, 1):
        if not isinstance(a, dict) or 'ad' not in a or 'tip' not in a:
            h.append('step %d must be an object with "ad" and "tip"' % i)
            continue
        ad, tip = a['ad'], a['tip']
        if tip not in GEREKLI:
            h.append('step "%s": unknown "tip" value "%s"' % (ad, tip))
            gorulen.add(ad)
            continue
        for anahtar in GEREKLI[tip]:
            if anahtar not in a:
                h.append('step "%s" (%s): missing "%s"' % (ad, tip, anahtar))
        for anahtar in ('kaynak', 'a', 'b', 'liste', 'eger'):
            if anahtar in a and a[anahtar] not in gorulen:
                h.append('step "%s": "%s" refers to "%s", which is not an earlier step' % (ad, anahtar, a[anahtar]))
        if 'ifade' in a:
            try:
                g = re.compile(a['ifade'], _bayrak(a)).groups
                gerek = 2 if tip == 'regex_cift' else 1
                if g < gerek:
                    h.append('step "%s": regex needs at least %d capture group(s) but has %d' % (ad, gerek, g))
            except (re.error, KeyError, TypeError) as e:
                h.append('step "%s": invalid regex or flags (%s)' % (ad, e))
        if a.get('donusum') and a['donusum'] not in DONUSUMLER:
            h.append('step "%s": unknown "donusum" "%s"' % (ad, a['donusum']))
        gorulen.add(ad)
    if sorted(cikti) != sorted(ALANLAR):
        h.append('"cikti" must contain exactly these fields: ' + ', '.join(ALANLAR))
    for c in cikti:
        if c not in gorulen:
            h.append('"cikti" field "%s" is not the "ad" of any step' % c)
    return h


def hazirla(ks, ad):
    ks['kural_seti'] = ad
    ks['on_isleme'] = 'pencere'
    ks.setdefault('site', 'idefix')
    ks['kaynak'] = 'llm'


def istem_olustur(ornekler, html, etiket):
    yol = 'prompts/istem_k%d.txt' % len(ornekler)
    r = subprocess.run([sys.executable, str(KOK / 'scripts' / 'istem_uret.py'),
                        '--sayfalar', ','.join(ornekler), '--html', html, '--etiket', etiket,
                        '--cikti', yol], capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        sys.exit('istem_uret.py hata verdi:\n' + r.stdout + r.stderr)
    return Path(yol).read_text(encoding='utf-8')


def duzeltme_istemi(istem0, onceki, sorunlar):
    if isinstance(onceki, dict):
        onceki_metin = json.dumps(onceki, ensure_ascii=False)
    else:
        onceki_metin = str(onceki)[:3000]
    return (istem0 + '\n\nYOUR PREVIOUS ATTEMPT:\n' + onceki_metin
            + '\n\nPROBLEMS FOUND WHEN IT WAS TESTED:\n' + '\n'.join('- ' + s for s in sorunlar[:40])
            + '\n\nFix these problems. Write the complete corrected JSON rule set (all fields). '
              'Output only the JSON object.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--k', type=int, default=3, choices=[1, 2, 3, 4, 5])
    ap.add_argument('--deneme', type=int, default=1, help='1 = tek atis (yontem 3), >1 = hibrit (yontem 4)')
    ap.add_argument('--html', default='data/html/2026-12-01-tarayici')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--site', default='idefix')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    mod = 'tek' if a.deneme == 1 else 'hibrit'
    ad = '%s_llm_k%d_%s' % (a.site, a.k, mod)
    ornek, ayrilan = OGRENME[:a.k], OGRENME[a.k:]
    istem0 = istem_olustur(ornek, a.html, a.etiket)
    print('Ornek sayfalar:', ornek, '| ayrilan ogrenme sayfalari:', ayrilan, '| istem:', len(istem0), 'karakter')

    L.sifirla()
    istem, en_iyi, en_iyi_puan, denemeler, model_bilgi = istem0, None, None, [], {}
    for i in range(1, a.deneme + 1):
        kayit = {'deneme': i}
        try:
            r = L.cagir(istem)
        except RuntimeError as e:
            kayit['durum'] = 'llm_hata: ' + str(e)[:200]
            denemeler.append(kayit)
            print('Deneme', i, 'LLM hatasi:', kayit['durum'])
            break
        model_bilgi = {'model': r['model'], 'saglayici': r['saglayici']}
        kayit.update(sure_sn=r['sure_sn'], giris_token=r['giris_token'], cikis_token=r['cikis_token'])
        kural = r['json']
        sorunlar = []
        if not isinstance(kural, dict):
            kayit['durum'] = 'gecersiz_json'
            sorunlar.append('your output was not one valid JSON object')
            onceki = r['metin']
        else:
            hazirla(kural, ad)
            onceki = kural
            hatalar = kural_hatalari(kural)
            if hatalar:
                kayit['durum'] = 'bicim_hatasi'
                sorunlar += ['RULE SET ERROR: ' + x for x in hatalar]
            else:
                ds = degerlendir(kural, ornek, a.html, a.etiket, uygula)
                sorunlar += ['RUNTIME ERROR on %s: %s' % (x['sayfa'], x['hata']) for x in ds['hatalar']]
                sorunlar += fark_metni(ds['farklar'])
                kayit['ornek_fark_sayisi'] = len(ds['farklar'])
                supheli = False
                if ayrilan:
                    dv = degerlendir(kural, ayrilan, a.html, a.etiket, uygula)
                    sk = supheli_kural(dv['sonuclar'])
                    supheli = sk['supheli']
                    kayit['supheli'], kayit['supheli_neden'] = supheli, sk['neden']
                    sorunlar += ['VALIDATION on other pages of the same site: ' + n for n in sk['neden']]
                    sorunlar += ['RUNTIME ERROR on %s: %s' % (x['sayfa'], x['hata']) for x in dv['hatalar']]
                kayit['durum'] = 'gecerli' if not sorunlar else 'sorunlu'
                puan = len(ds['farklar']) + (10 if supheli else 0) + len(ds['hatalar'])
                if en_iyi_puan is None or puan < en_iyi_puan:
                    en_iyi, en_iyi_puan = kural, puan
        kayit['sorun_sayisi'] = len(sorunlar)
        kayit['sorunlar'] = sorunlar[:15]
        denemeler.append(kayit)
        print('Deneme %d: %s | sorun: %d | %.1f sn' % (i, kayit['durum'], len(sorunlar), r['sure_sn']))
        for x in sorunlar[:6]:
            print('   -', x[:220])
        if not sorunlar:
            break
        istem = duzeltme_istemi(istem0, onceki, sorunlar)

    sonuc = {'yontem': 'tek_atis' if a.deneme == 1 else 'hibrit', 'k': a.k, 'kural_seti': ad,
             'ornek_sayfalar': ornek, 'ayrilan_ogrenme_sayfalari': ayrilan, **model_bilgi,
             'denemeler': denemeler, 'llm': L.istatistik(),
             'uyari': 'Bu sayilar ogrenme sayfalaridir (p001-p006); gercek basari test sayfalarinda (p007+) olculur.'}
    if en_iyi is not None:
        kural_yol = Path('rules', ad + '.json')
        kural_yol.parent.mkdir(parents=True, exist_ok=True)
        kural_yol.write_text(json.dumps(en_iyi, ensure_ascii=False, indent=2), encoding='utf-8')
        sonuc['kural_dosyasi'] = str(kural_yol)
        e = degerlendir(en_iyi, ornek, a.html, a.etiket, uygula)
        sonuc['ornek_sayfalarda_micro'] = e['micro']
        if ayrilan:
            sonuc['ayrilan_sayfalarda_micro'] = degerlendir(en_iyi, ayrilan, a.html, a.etiket, uygula)['micro']
        print('Kural yazildi:', kural_yol)
        print('Ornek sayfalarda F1:', round(e['micro']['F1'], 3),
              '| ayrilan ogrenme sayfalarinda F1:', round(sonuc.get('ayrilan_sayfalarda_micro', {}).get('F1', 0), 3))
    else:
        print('Gecerli kural uretilemedi.')
    cikti = Path('results', 'ogren_%s.json' % ad)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding='utf-8')
    print('LLM istatistik:', L.istatistik())
    print('Yazildi:', cikti)


main()
