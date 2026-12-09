import argparse, html, json, re, sys
from pathlib import Path

OGRENME = {'p001', 'p002', 'p003', 'p004', 'p005', 'p006'}
KAMPANYA_SPAN = re.compile(r'<span class="text-left line-clamp-2 text-label-xs text-neutral-800">([^<]*)</span>')


def tr_sayi(s):
    s = re.sub(r'<!--.*?-->', '', s).replace('TL', '').strip()
    s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def meta(h, ad):
    m = re.search(r'property="' + re.escape(ad) + r'" content="([^"]*)"', h)
    return tr_sayi(m.group(1)) if m else None


def metin(s):
    return html.unescape(re.sub(r'<!--.*?-->', '', s)).strip()


def kural_uygula(h):
    amount = meta(h, 'og:price:amount')
    sale = meta(h, 'og:price:sale_price')
    sonuc = {}
    sonuc['guncel_fiyat'] = amount
    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    sonuc['urun_adi'] = metin(re.sub(r'<[^>]+>', '', m.group(1))) if m else None
    var = amount is not None and sale is not None and sale < amount
    gri = re.findall(r'<span class="text-title-md text-neutral-500">(.*?)</span>', h)
    eski = None
    if gri:
        d = tr_sayi(gri[0])
        if d is not None and d != amount:
            eski = d
    sonuc['eski_fiyat'] = eski
    spans = [metin(x) for x in KAMPANYA_SPAN.findall(h)]
    deger = None
    if var:
        deger = next((x for x in spans if 'Sepette' in x), 'Sepette İndirim')
    sonuc['sepette_indirim.var'] = var
    sonuc['sepette_indirim.deger'] = deger
    sonuc['sepette_indirim.nihai_fiyat'] = sale if var else None
    ciftler = re.findall(r'(?s)text-title-sm font-semibold !text-purple-500">([^<]*)</div>.*?Alt Limit: <span class="text-label-xxs">([^<]*)</span>', h)
    kosul = ' | '.join(a + ' Alt Limit: ' + b for a, b in ciftler)
    sonuc['kupon.var'] = bool(ciftler)
    sonuc['kupon.kosul'] = kosul or None
    k = re.search(r'>([^<>]*Kargo Bedava[^<>]*)<', h)
    sonuc['ucretsiz_kargo.var'] = bool(k)
    sonuc['ucretsiz_kargo.kosul'] = metin(k.group(1)) if k else None
    sonuc['kampanya_metni'] = ' | '.join(spans) or None
    return sonuc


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sayfalar', default='p001,p002,p003,p004,p005,p006')
    ap.add_argument('--html', default='data/html/2026-12-01-tarayici')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--test-onay', action='store_true')
    a = ap.parse_args()
    sayfalar = [s.strip() for s in a.sayfalar.split(',') if s.strip()]
    if any(s not in OGRENME for s in sayfalar) and not a.test_onay:
        print('Durdu: p001-p006 disindaki sayfalar test setidir. Olcum plani (18 Aralik) disinda calistirmayin; gerekirse --test-onay verin.')
        sys.exit(1)
    sayac = {}
    for p in sayfalar:
        h = Path(a.html, p + '.html').read_text(encoding='utf-8')
        j = json.loads(Path(a.etiket, p + '.json').read_text(encoding='utf-8'))
        tahmin = kural_uygula(h)
        gercek = etiket_degerleri(j)
        for alan, t in tahmin.items():
            g = gercek[alan]
            dogru = esit(t, g)
            dolu = norm(g) not in (None, False)
            s = sayac.setdefault(alan, [0, 0, 0, 0])
            s[0] += dogru
            s[1] += 1
            s[2] += dolu
            s[3] += (dogru and dolu)
            if not dogru:
                print(p, alan, 'FARK: kural=', repr(t), 'etiket=', repr(g))
    print()
    print('alan | dogru/sayfa | etiket dolu | dolu olanlarda dogru')
    for alan, (d, n, f, fd) in sayac.items():
        print(alan, '|', str(d) + '/' + str(n), '|', f, '|', str(fd) + '/' + str(f))


main()