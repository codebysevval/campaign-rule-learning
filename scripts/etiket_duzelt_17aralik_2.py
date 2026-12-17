import json, os, shutil
D = {'p038': (699.99, 594.99), 'p039': (11999.99, None), 'p040': (9999.0, 3039.7), 'p041': (2880.0, 2563.2), 'p042': (450.0, 396.0), 'p043': (398.0, None), 'p044': (459.0, 403.92), 'p045': (1865.47, None), 'p049': (499.0, 439.12)}
os.makedirs('data/labels_html_oncesi', exist_ok=True)
for i, (g, n) in D.items():
    f = 'data/labels/' + i + '.json'
    b = 'data/labels_html_oncesi/' + i + '.json'
    if not os.path.exists(b):
        shutil.copy(f, b)
    j = json.load(open(f, encoding='utf-8'))
    s = j.setdefault('sepette_indirim', {})
    old = (j.get('guncel_fiyat'), s.get('nihai_fiyat'), s.get('var'))
    j['guncel_fiyat'] = g
    s['nihai_fiyat'] = n
    s['var'] = n is not None
    if n is None:
        s['deger'] = None
    with open(f, 'w', encoding='utf-8') as fh:
        json.dump(j, fh, ensure_ascii=False, indent=2)
    print(i, old, '->', (g, n, s['var'], s.get('deger')))
