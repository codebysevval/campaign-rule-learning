import json, os, shutil
i = 'p019'
f = 'data/labels/' + i + '.json'
b = 'data/labels_html_oncesi/' + i + '.json'
os.makedirs('data/labels_html_oncesi', exist_ok=True)
if not os.path.exists(b):
    shutil.copy(f, b)
j = json.load(open(f, encoding='utf-8'))
j['guncel_fiyat'] = 30999.0
j['eski_fiyat'] = 31769.0
j['indirim_yuzdesi'] = 2
j['sepette_indirim'] = {'var': False, 'deger': None, 'nihai_fiyat': None}
with open(f, 'w', encoding='utf-8') as fh:
    json.dump(j, fh, ensure_ascii=False, indent=2)
print('p019 duzeltildi')
