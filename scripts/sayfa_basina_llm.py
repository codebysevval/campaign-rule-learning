"""Yontem 2: sayfa basina LLM (her sayfa icin ayri model cagrisi, kural yok).

  python scripts/sayfa_basina_llm.py                                  # p001-p006
  python scripts/sayfa_basina_llm.py --sayfalar p007,p008 --test-onay # test sayfalari
Etiketleme kurallari (docs/etiket_kurallari.md) isteme aynen eklenir, boylece alan
tanimlari etiketleyenlerle aynidir. Sure, token ve cagri sayisi kaydedilir.
"""
import argparse
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
import llm_istemci as L  # noqa: E402
from dogrulama import ALANLAR  # noqa: E402
from html_temizle import temizle, urun_penceresi  # noqa: E402
from olcum import karsilastir, ozet, sayfa_yukle  # noqa: E402

OGRENME = {'p001', 'p002', 'p003', 'p004', 'p005', 'p006'}

TARIF = """You extract price and campaign information from ONE e-commerce product page (cleaned HTML, shown below).
Return exactly one JSON object with exactly these 11 keys (use the key strings exactly as written, flat, no nesting) and nothing else:
"guncel_fiyat" (number), "urun_adi" (string), "eski_fiyat" (number or null),
"sepette_indirim.var" (true/false), "sepette_indirim.deger" (string or null), "sepette_indirim.nihai_fiyat" (number or null),
"kupon.var" (true/false), "kupon.kosul" (string or null),
"ucretsiz_kargo.var" (true/false), "ucretsiz_kargo.kosul" (string or null),
"kampanya_metni" (string or null).
Prices are numbers (Turkish text like "1.299,90 TL" becomes 1299.9). Use null (or false for the .var keys) when the page does not contain the information. Do not invent values.

The labeling rules below define exactly what each field means:
<rules>
%s
</rules>

PAGE (cleaned HTML):
%s

Now return the JSON object."""


def duzlestir(c):
    d = {}
    for k, v in (c or {}).items():
        if isinstance(v, dict):
            for k2, v2 in v.items():
                d[k + '.' + k2] = v2
        else:
            d[k] = v
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sayfalar', default=','.join(sorted(OGRENME)))
    ap.add_argument('--html', default='data/html/2026-12-01-tarayici')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--bekle', type=float, default=4.0, help='cagrilar arasi saniye (hiz siniri icin)')
    ap.add_argument('--test-onay', action='store_true')
    ap.add_argument('--ad', default='idefix_sayfa_basina_llm')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sayfalar = [s.strip() for s in a.sayfalar.split(',') if s.strip()]
    if any(s not in OGRENME for s in sayfalar) and not a.test_onay:
        print('Durdu: p001-p006 disindaki sayfalar test setidir. Olcum plani disinda calistirmayin; gerekirse --test-onay verin.')
        sys.exit(1)
    kural_yol = KOK / 'docs' / 'etiket_kurallari.md'
    kurallar = kural_yol.read_text(encoding='utf-8') if kural_yol.exists() else '(etiket kurallari dosyasi bulunamadi)'

    L.sifirla()
    sayac, farklar, satirlar, model_bilgi = {}, [], [], {}
    for i, p in enumerate(sayfalar):
        h, gercek = sayfa_yukle(p, a.html, a.etiket)
        istem = TARIF % (kurallar, urun_penceresi(temizle(h)))
        satir = {'sayfa': p}
        try:
            r = L.cagir(istem)
            model_bilgi = {'model': r['model'], 'saglayici': r['saglayici']}
            satir.update(sure_sn=r['sure_sn'], giris_token=r['giris_token'], cikis_token=r['cikis_token'])
            cevap = r['json'] if isinstance(r['json'], dict) else None
            if cevap is None:
                satir['hata'] = 'gecersiz_json'
        except RuntimeError as e:
            cevap, satir['hata'] = None, 'llm_hata: ' + str(e)[:150]
        d = duzlestir(cevap)
        tahmin = {alan: d.get(alan) for alan in ALANLAR}
        karsilastir(tahmin, gercek, p, sayac, farklar)
        satirlar.append(satir)
        print('%s %s %s' % (p, 'tamam' if 'hata' not in satir else satir['hata'],
                            '%.1f sn' % satir['sure_sn'] if 'sure_sn' in satir else ''))
        if i < len(sayfalar) - 1:
            time.sleep(a.bekle)

    alanlar, micro = ozet(sayac)
    print()
    print('alan | dogru/sayfa | P | R | F1')
    for alan, s in alanlar.items():
        print(alan, '|', '%d/%d' % (s['dogru'], s['n']), '|', round(s['P'], 2), '|', round(s['R'], 2), '|', round(s['F1'], 2))
    print('TOPLAM (micro) | P', round(micro['P'], 3), '| R', round(micro['R'], 3), '| F1', round(micro['F1'], 3))
    for f in farklar[:30]:
        print(f['sayfa'], f['alan'], 'FARK: llm=', repr(f['kural']), 'etiket=', repr(f['etiket']))
    st = L.istatistik()
    n = len(sayfalar)
    print('LLM istatistik:', st, '| sayfa basina sure: %.1f sn' % (st['sure_sn'] / n if n else 0))
    cikti = Path('results', 'degerlendirme_%s.json' % a.ad)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(json.dumps({'yontem': 'sayfa_basina_llm', 'sayfalar': sayfalar, **model_bilgi,
                                 'alanlar': alanlar, 'micro': micro, 'llm': st,
                                 'sayfa_satirlari': satirlar, 'farklar': farklar[:200]},
                                ensure_ascii=False, indent=2), encoding='utf-8')
    print('Yazildi:', cikti)


main()
