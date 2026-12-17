import json, re, glob, os
def num(s):
    s = s.strip()
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None
def og(t):
    d = {}
    for m in re.finditer(r'<meta[^>]*>', t):
        tag = m.group(0)
        p = re.search(r'(?:property|name)=["\'](og:price[^"\']*)["\']', tag)
        c = re.search(r'content=["\']([^"\']*)["\']', tag)
        if p and c:
            d[p.group(1).replace('og:price:', '')] = num(c.group(1))
    return d
html = {}
for f in glob.glob('data/html/**/p???.html', recursive=True):
    html[os.path.basename(f)[:4]] = f
tamam = sorun = 0
for lf in sorted(glob.glob('data/labels/p???.json')):
    j = json.load(open(lf, encoding='utf-8'))
    i = j['urun_id']
    if i not in html:
        continue
    t = open(html[i], encoding='utf-8', errors='ignore').read()
    d = og(t)
    vals = [v for v in d.values() if v is not None]
    gf = j.get('guncel_fiyat')
    nf = (j.get('sepette_indirim') or {}).get('nihai_fiyat')
    def var(x):
        return x is None or any(abs(x - v) < 0.01 for v in vals)
    if vals and var(gf) and var(nf):
        tamam += 1
    else:
        sorun += 1
        print(i, 'KONTROL', 'etiket_guncel=', gf, 'etiket_nihai=', nf, 'og=', d)
print('uyumlu:', tamam, ' kontrol edilecek:', sorun)
