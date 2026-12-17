import json, os, shutil
D = {'p016': (26999.0, 26459.02), 'p017': (11151.3, None), 'p018': (182999.0, 177509.03), 'p020': (1470.46, 1463.11), 'p026': (5890.0, 4505.85), 'p028': (67799.0, None), 'p030': (1639.0, None), 'p032': (3300.0, 2970.0), 'p033': (1489.06, 1340.15), 'p048': (749.0, 659.12), 'p050': (1499.0, 1319.12)}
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
