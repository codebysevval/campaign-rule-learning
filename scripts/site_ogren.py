"""WebRuleBench siteleri icin hibrit kural ogrenme (CSS secici) ve olcum.

Girdi: ground truth JSONL (webrulebench_hf.jsonl) + sayfa HTML'leri.
  HTML konumu: <html-kok>/<site>/<dosya>.html  (ornek: data/webrulebench_html/hotic.com.tr/article_001.html)
Her (site, layout) icin: ilk k sayfa ornek, kalan sayfalar test. LLM ornek sayfalardaki degerleri ve
adaylari gorur, CSS secici yazar; hata olursa geri bildirimle yeniden ogrenir (en fazla --deneme).
Olculen alanlar: urun_adi, guncel_fiyat, eski_fiyat, sepette_indirim.nihai_fiyat, kampanya_metni.

  python scripts/site_ogren.py --kontrol                  # HTML'ler ground truth ile uyumlu mu (LLM yok)
  python scripts/site_ogren.py --k 3 --deneme 3           # ogren + olc (LLM anahtari gerekir)
"""
import argparse
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'src'))
import css_motor as C  # noqa: E402
import llm_istemci as L  # noqa: E402

ALANLAR = list(C.ALAN_ESLE.values())


def gt_degeri(satir, wrb_alan):
    v = (satir.get('ground_truth') or {}).get(wrb_alan)
    if not v:
        return None
    ad = C.ALAN_ESLE[wrb_alan]
    if ad in C.FIYAT_ALANLARI:
        return C.tr_sayi(v[0])
    if ad == 'kampanya_metni':
        return C.metin_norm(' | '.join(str(x) for x in v if x))
    return C.metin_norm(v[0])


def esit(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(float(a) - float(b)) < 0.005
        except (TypeError, ValueError):
            return False
    return str(a).strip().lower() == str(b).strip().lower()


def html_oku(kok, site, dosya):
    for yol in (Path(kok, site, dosya), Path(kok, dosya)):
        if yol.exists():
            return yol.read_text(encoding='utf-8', errors='replace')
    return None


def etiketler(satir):
    return {C.ALAN_ESLE[w]: gt_degeri(satir, w) for w in C.ALAN_ESLE if w in (satir.get('selectors') or {})
            or (satir.get('ground_truth') or {}).get(w)}


def yol_ipucu(el, derinlik=3):
    parcalar, e = [], el
    for _ in range(derinlik + 1):
        if e is None or e.name in (None, '[document]', 'html', 'body'):
            break
        sinif = ''.join('.' + c for c in (e.get('class') or [])[:3])
        parcalar.append(e.name + sinif + ('#' + e['id'] if e.get('id') else ''))
        e = e.parent
    return ' > '.join(reversed(parcalar))


def esit_metin(el, alan, deger):
    t = C.metin_norm(el.get_text(' ', strip=True)) or ''
    if len(t) > max(60, len(str(deger)) * 2 + 20):
        return False
    if alan in C.FIYAT_ALANLARI:
        return C.tr_sayi(t) is not None and esit(C.tr_sayi(t), deger) and len(t) < 40
    return str(deger).lower() in t.lower()


def adaylar(soup, alan, deger, en_cok=4):
    """Degeri iceren en ic ogeleri bulur: once metin dugumleri, sonra en fazla 3 ust seviye."""
    out, gorulen = [], set()
    ipucu = str(deger).lower()[:12] if alan not in C.FIYAT_ALANLARI else None
    for dugum in soup.find_all(string=True):
        if dugum.parent is None or dugum.parent.name in ('script', 'style', 'noscript', 'head', 'title'):
            continue
        t = str(dugum)
        if ipucu is not None and ipucu not in t.lower():
            continue
        if ipucu is None and not any(ch.isdigit() for ch in t):
            continue
        el = dugum.parent
        for _ in range(4):
            if el is None or el.name in (None, '[document]', 'html', 'body'):
                break
            if esit_metin(el, alan, deger):
                if id(el) not in gorulen:
                    gorulen.add(id(el))
                    out.append(yol_ipucu(el))
                break
            el = el.parent
        if len(out) >= en_cok:
            break
    return out


ISTEM = """You write CSS selectors that extract product fields from e-commerce product pages of ONE site layout.
For each field below you get the correct values on %d example pages and candidate elements (ancestor > ... > element, tag.class) whose text matches the value.
Return ONE JSON object and nothing else: {"alanlar": {"<field>": {"secici": "<css selector>", "oznitelik": null, "hepsi": false}, ...}}
Rules:
- One selector per field; it must return the right element on ALL example pages. Keep it short and stable (prefer class names, avoid :nth-child and long chains, avoid random hashed class names if a stable one exists).
- "hepsi": true only when the value is several elements joined (campaign texts). "oznitelik": an attribute name (e.g. "content") only if the value is in an attribute, else null.
- If a field is empty on every example page, use {"secici": null}. If a value is not found in the HTML, still give your best selector or null.
- Prices are read as numbers from the element text, so the element may contain "TL".
Fields: %s

%s
"""


def ornek_metni(ornekler, alanlar):
    bloklar = []
    for i, (dosya, soup, gt) in enumerate(ornekler, 1):
        satirlar = ['--- Example page %d (%s)' % (i, dosya)]
        for a in alanlar:
            d = gt.get(a)
            if d is None:
                satirlar.append('%s: (empty on this page)' % a)
                continue
            ad = adaylar(soup, a, d)
            satirlar.append('%s = %r | candidates: %s' % (a, d, ' ;; '.join(ad) if ad else 'NOT FOUND in HTML'))
        bloklar.append('\n'.join(satirlar))
    return '\n'.join(bloklar)


def kural_temizle(cevap, alanlar):
    """LLM cevabini kural sozlugune cevirir; gecersizse (None, [sorunlar])."""
    sorunlar = []
    j = cevap.get('alanlar', cevap) if isinstance(cevap, dict) else None
    if not isinstance(j, dict):
        return None, ['output is not a JSON object with "alanlar"']
    kural = {'alanlar': {}}
    for a in alanlar:
        spec = j.get(a)
        if spec is None or (isinstance(spec, dict) and not spec.get('secici')):
            kural['alanlar'][a] = None
            continue
        if not isinstance(spec, dict) or not isinstance(spec.get('secici'), str):
            sorunlar.append('field %s: spec must be {"secici": "<css>"}' % a)
            continue
        ok, neden = C.secici_gecerli(spec['secici'])
        if not ok:
            sorunlar.append('field %s: invalid selector (%s)' % (a, neden))
            continue
        kural['alanlar'][a] = {'secici': spec['secici'], 'oznitelik': spec.get('oznitelik') or None,
                               'hepsi': bool(spec.get('hepsi'))}
    return (kural if not sorunlar else None), sorunlar


def olc(kural, sayfalar, alanlar):
    """sayfalar: [(dosya, soup_html, gt)] -> (sayac, farklar). Sayac P/R/F1 icin tp/fp/fn."""
    sayac = {a: {'n': 0, 'dogru': 0, 'destek': 0, 'tp': 0, 'fp': 0, 'fn': 0} for a in alanlar}
    farklar = []
    for dosya, html, gt in sayfalar:
        try:
            tahmin = C.uygula(kural, html)
        except Exception as e:
            tahmin = {}
            farklar.append((dosya, '*', 'runtime error %s' % type(e).__name__, None))
        for a in alanlar:
            t, g = tahmin.get(a), gt.get(a)
            ok = esit(t, g)
            s = sayac[a]
            s['n'] += 1
            s['dogru'] += int(ok)
            s['destek'] += int(g is not None)
            s['tp'] += int(ok and g is not None)
            s['fp'] += int(t is not None and not ok)
            s['fn'] += int(g is not None and not ok)
            if not ok:
                farklar.append((dosya, a, t, g))
    return sayac, farklar


def f1(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return (2 * p * r / (p + r)) if p + r else 0.0


def toplam_f1(sayac):
    tp, fp, fn = (sum(s[k] for s in sayac.values()) for k in ('tp', 'fp', 'fn'))
    return f1(tp, fp, fn)


def ogren(grup_adi, ornekler, alanlar, k, deneme):
    istek_alanlar = [a for a in alanlar if any(g.get(a) is not None for _, _, g in ornekler)]
    kayit, en_iyi, en_iyi_skor, onceki, sorun_metni = [], None, -1, None, ''
    taban = ISTEM % (len(ornekler), ', '.join(alanlar), ornek_metni(ornekler, alanlar))
    for d in range(1, deneme + 1):
        istem = taban
        if onceki:
            istem += '\nYour previous attempt:\n%s\nIt had these problems on the example pages:\n%s\nFix them and return the full JSON again.\n' % (
                json.dumps(onceki, ensure_ascii=False), sorun_metni)
        try:
            r = L.cagir(istem)
        except RuntimeError as e:
            kayit.append({'deneme': d, 'durum': 'llm_hata', 'ayrinti': str(e)[:150]})
            break
        kural, sorunlar = kural_temizle(r.get('json'), alanlar)
        if kural is None:
            kayit.append({'deneme': d, 'durum': 'bicim_hatasi', 'sorun': sorunlar[:5]})
            onceki, sorun_metni = r.get('json'), '\n'.join('- ' + s for s in sorunlar[:15])
            continue
        sayac, farklar = olc(kural, [(f, h, g) for f, h, g in ornekler_html(ornekler)], alanlar)
        skor = toplam_f1(sayac)
        kayit.append({'deneme': d, 'durum': 'ok' if not farklar else 'sorunlu', 'ornek_f1': round(skor, 3), 'sorun': len(farklar)})
        if skor > en_iyi_skor:
            en_iyi, en_iyi_skor = kural, skor
        if not farklar:
            break
        onceki = kural['alanlar']
        sorun_metni = '\n'.join('- page %s, field %s: your selector returned %r, correct value is %r' % x for x in farklar[:20])
    return en_iyi, kayit


def ornekler_html(ornekler):
    return [(f, str(soup), g) for f, soup, g in ornekler]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gt', default='data/webrulebench_hf.jsonl')
    ap.add_argument('--html-kok', default='data/webrulebench_html')
    ap.add_argument('--k', type=int, default=3)
    ap.add_argument('--deneme', type=int, default=3)
    ap.add_argument('--siteler', default='', help='virgullu alan adi listesi; bos ise hepsi')
    ap.add_argument('--kontrol', action='store_true', help='LLM yok: HTML ve ground truth uyumunu insan seciciyle kontrol eder')
    ap.add_argument('--bekle', type=float, default=3.0)
    ap.add_argument('--cikti', default='results/site_sonuc.json')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    satirlar = [json.loads(x) for x in Path(a.gt).read_text(encoding='utf-8').splitlines() if x.strip()]
    gruplar = {}
    for s in satirlar:
        if a.siteler and s['domain'] not in a.siteler.split(','):
            continue
        gruplar.setdefault((s['domain'], s['layout_id']), []).append(s)

    tum, rapor = {x: {'n': 0, 'dogru': 0, 'destek': 0, 'tp': 0, 'fp': 0, 'fn': 0} for x in ALANLAR}, []
    for (site, layout), rows in sorted(gruplar.items()):
        rows.sort(key=lambda r: r['filename'])
        alanlar = [x for x in ALANLAR if any(etiketler(r).get(x) is not None for r in rows)]
        sayfalar, eksik = [], 0
        for r in rows:
            h = html_oku(a.html_kok, site, r['filename'])
            if h is None:
                eksik += 1
                continue
            sayfalar.append((r['filename'], h, etiketler(r), r))
        if len(sayfalar) < 2:
            print('%s %s: HTML yok/yetersiz (%d sayfa eksik), atlandi' % (site, layout, eksik))
            rapor.append({'site': site, 'layout': layout, 'durum': 'html_yok', 'eksik': eksik})
            continue

        if a.kontrol:
            sayac, farklar = {x: {'n': 0, 'dogru': 0, 'destek': 0, 'tp': 0, 'fp': 0, 'fn': 0} for x in alanlar}, []
            for dosya, h, gt, r in sayfalar:
                insan = {'alanlar': {C.ALAN_ESLE[w]: {'secici': sel, 'hepsi': w == 'campaigns'}
                                      for w, sel in (r.get('selectors') or {}).items() if w in C.ALAN_ESLE}}
                sc, fk = olc(insan, [(dosya, h, gt)], alanlar)
                for x in alanlar:
                    for kk in sayac[x]:
                        sayac[x][kk] += sc[x][kk]
            print('%s %s: %d sayfa | insan seciciyle uyum F1 %.3f | eksik HTML %d' % (site, layout, len(sayfalar), toplam_f1(sayac), eksik))
            continue

        ornek = [(f, C.corba(h), g) for f, h, g, _ in sayfalar[:a.k]]
        test = [(f, h, g) for f, h, g, _ in sayfalar[a.k:]]
        kural, kayit = ogren('%s/%s' % (site, layout), ornek, alanlar, a.k, a.deneme)
        satir = {'site': site, 'layout': layout, 'ornek_sayfa': len(ornek), 'test_sayfa': len(test), 'denemeler': kayit}
        if kural is None or not test:
            print('%s %s: gecerli kural yok ya da test sayfasi yok' % (site, layout))
            satir['durum'] = 'kural_yok'
        else:
            sayac, farklar = olc(kural, test, alanlar)
            satir.update(durum='ok', kural=kural['alanlar'], test_f1=round(toplam_f1(sayac), 3),
                         alanlar={x: dict(v) for x, v in sayac.items()}, farklar=[list(map(str, f)) for f in farklar[:30]])
            for x in alanlar:
                for kk in tum[x]:
                    tum[x][kk] += sayac[x][kk]
            print('%s %s: test F1 %.3f | test sayfa %d | LLM deneme %d' % (site, layout, satir['test_f1'], len(test), len(kayit)))
        rapor.append(satir)
        time.sleep(a.bekle)

    if a.kontrol:
        return
    print('\nAlan | destek | dogru/sayfa | F1 (tum layout ve test sayfalari)')
    for x in ALANLAR:
        s = tum[x]
        if s['n']:
            print('%s | %d | %d/%d | %.2f' % (x, s['destek'], s['dogru'], s['n'], f1(s['tp'], s['fp'], s['fn'])))
    print('LLM istatistik:', L.istatistik())
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(a.cikti).write_text(json.dumps({'k': a.k, 'deneme': a.deneme, 'layoutlar': rapor, 'llm': L.istatistik(),
                                         'uyari': 'Ornek sayfalar ogrenmede kullanildi; test_f1 yalniz kalan sayfalari olcer. Tek kosu.'},
                                        ensure_ascii=False, indent=2), encoding='utf-8')
    print('Yazildi:', a.cikti)


main()
