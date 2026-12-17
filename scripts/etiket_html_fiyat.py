import re, sys, json, glob, os
sys.stdout.reconfigure(errors='replace')
html = {os.path.basename(f)[:4]: f for f in glob.glob('data/html/**/p???.html', recursive=True)}
PR = re.compile(r'\d{1,3}(?:\.\d{3})*,\d{2}\s*TL')
for i in sys.argv[1:]:
    t = open(html[i], encoding='utf-8', errors='ignore').read()
    t = re.sub(r'(?is)<(script|style|noscript)[^>]*>.*?</\1>', ' ', t)
    k = t.find('<h1')
    seg = t[k:k+60000] if k >= 0 else t[:60000]
    s = re.sub(r'<[^>]+>', ' ', seg)
    s = re.sub(r'\s+', ' ', s)
    j = json.load(open('data/labels/' + i + '.json', encoding='utf-8'))
    print('==', i, 'etiket:', j.get('guncel_fiyat'), (j.get('sepette_indirim') or {}).get('nihai_fiyat'))
    print('  urun:', s[:90])
    seen = []
    for m in PR.finditer(s[:5000]):
        if m.group(0) not in seen:
            seen.append(m.group(0))
    print('  fiyatlar:', seen[:8])
    for m in list(re.finditer('Sepette', s))[:2]:
        print('  sepette:', s[max(0, m.start()-60):m.start()+90])
