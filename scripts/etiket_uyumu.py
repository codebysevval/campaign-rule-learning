import glob, json, os, re, sys

sys.stdout.reconfigure(errors='replace')

A = 'data/labels_birinci_yedek'
B = 'data/labels_ikinci'
ALANLAR = ['guncel_fiyat', 'urun_adi', 'eski_fiyat', 'sepette_indirim.var', 'sepette_indirim.deger',
           'sepette_indirim.nihai_fiyat', 'kupon.var', 'kupon.kosul', 'ucretsiz_kargo.var',
           'ucretsiz_kargo.kosul', 'kampanya_metni']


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
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    s = str(v).replace('\u0130', 'i').replace('I', '\u0131').lower()
    s = re.sub(r'\s+', ' ', s.strip())
    s = re.sub(r'(\d) (tl)', r'\1\2', s)
    return s.strip(' .,;:')


def dolu(v):
    return v is not None and v != '' and v is not False


def yukle(yol):
    with open(yol, encoding='utf-8-sig') as f:
        return etiket_degerleri(json.load(f))


dosyalar = sorted(glob.glob(os.path.join(B, '*.json')))
print('Ikinci etiket dosyasi:', len(dosyalar))
sayac = {a: [0, 0, 0, 0] for a in ALANLAR}  # n, tam, norm, support
farklar = []
bulunamayan = []
for yol in dosyalar:
    ad = os.path.basename(yol)
    ilk = os.path.join(A, ad)
    if not os.path.exists(ilk):
        bulunamayan.append(ad)
        continue
    v1, v2 = yukle(ilk), yukle(yol)
    for a in ALANLAR:
        c = sayac[a]
        c[0] += 1
        c[3] += 1 if dolu(v1[a]) else 0
        if v1[a] == v2[a]:
            c[1] += 1
        else:
            farklar.append((ad, a, v1[a], v2[a]))
        if norm(v1[a]) == norm(v2[a]):
            c[2] += 1

print()
print('%-30s %3s %5s %5s %8s' % ('alan', 'n', 'tam', 'norm', 'support'))
for a in ALANLAR:
    n, t, nr, sp = sayac[a]
    print('%-30s %3d %5d %5d %8d' % (a, n, t, nr, sp))
print()
for ad, a, x, y in farklar:
    print('FARK', ad, a, '| 1.etiket:', repr(x), '| 2.etiket:', repr(y))
if bulunamayan:
    print('1. etiketi bulunamayan:', bulunamayan)
