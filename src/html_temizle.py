"""HTML temizleyici (M-temizle): sayfayi LLM'e verilebilecek boyuta indirir.

Gurultuyu (script, style, svg, yorum, resim, ust bilgi) atar, ozellikleri yalnizca
class/id/property/content olarak birakir. Metin ve yapi korunur.
Kullanim: python src/html_temizle.py sayfa1.html sayfa2.html  (boyut raporu)
"""
import re
import sys
from pathlib import Path

ATILAN_BLOKLAR = ['script', 'style', 'svg', 'noscript', 'iframe', 'template']
TUTULAN_OZELLIKLER = {'class', 'id', 'property', 'content'}
BOS_ELEMANLAR = ['div', 'span', 'a', 'li', 'ul', 'p', 'section', 'button', 'picture', 'label']


def _ozellik_temizle(m):
    ad, govde = m.group(1), m.group(2)
    kalan = []
    for o in re.finditer(r'([A-Za-z_:][\w:.-]*)\s*=\s*("[^"]*"|\'[^\']*\')', govde):
        if o.group(1).lower() in TUTULAN_OZELLIKLER:
            kalan.append(o.group(1) + '=' + o.group(2))
    return '<' + ad + (' ' + ' '.join(kalan) if kalan else '') + '>'


def temizle(h):
    metalar = [m for m in re.findall(r'<meta\b[^>]*>', h, re.I)
               if re.search(r'property="og:(price|title)', m)]
    h = re.sub(r'<head\b.*?</head>', '', h, flags=re.S | re.I)
    for blok in ATILAN_BLOKLAR:
        h = re.sub(r'<' + blok + r'\b.*?</' + blok + r'>', '', h, flags=re.S | re.I)
    h = re.sub(r'<!--.*?-->', '', h, flags=re.S)
    h = re.sub(r'<(img|link|source|input|br|hr)\b[^>]*>', '', h, flags=re.I)
    h = re.sub(r'<([A-Za-z][\w:-]*)\b([^>]*)>', _ozellik_temizle, h)
    for _ in range(6):
        onceki = h
        for e in BOS_ELEMANLAR:
            h = re.sub(r'<' + e + r'(?:\s[^>]*)?>\s*</' + e + r'>', '', h)
        if h == onceki:
            break
    h = re.sub(r'>\s+<', '><', h)
    h = re.sub(r'\s{2,}', ' ', h).strip()
    return ''.join(metalar) + h


if __name__ == '__main__':
    for yol in sys.argv[1:]:
        ham = Path(yol).read_text(encoding='utf-8')
        temiz = temizle(ham)
        print(Path(yol).name, len(ham), '->', len(temiz), 'karakter')

def urun_penceresi(temiz, once=300, sonra=20000):
    """Temizlenmis sayfadan urun bolgesini keser: bas meta etiketleri + h1 cevresi."""
    i = 0
    while temiz.startswith('<meta', i):
        i = temiz.index('>', i) + 1
    metalar, govde = temiz[:i], temiz[i:]
    k = govde.find('<h1')
    if k < 0:
        return metalar + govde[:sonra]
    return metalar + govde[max(0, k - once):k + sonra]