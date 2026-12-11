import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
from html_temizle import temizle

ANCHORS = ['<h1', 'text-title-md text-neutral-500', 'line-clamp-2 text-label-xs', 'Alt Limit', 'Kargo Bedava']
for yol in sys.argv[1:]:
    h = temizle(Path(yol).read_text(encoding='utf-8'))
    h1 = h.find('<h1')
    print(Path(yol).name, 'toplam', len(h), 'h1 konumu', h1)
    for a in ANCHORS[1:]:
        ilk, son = h.find(a), h.rfind(a)
        print('   ', a, '| ilk (h1e gore):', ilk - h1 if ilk >= 0 else None, '| son (h1e gore):', son - h1 if son >= 0 else None)