"""CSS seciciyle alan cikaran kural motoru (WebRuleBench siteleri icin).

Kural (JSON): {"kural_seti": "...", "site": "...", "alanlar": {"guncel_fiyat": {"secici": "span.price", "oznitelik": null, "hepsi": false}, ...}}
  secici    : CSS secici (BeautifulSoup/soupsieve)
  oznitelik : metin yerine bu oznitelik okunur (ornek "content"); bos ise metin
  hepsi     : true ise eslesen tum ogeler " | " ile birlestirilir, false ise ilk oge
Fiyat alanlari sayiya cevrilir (Turk bicimi: 4.724,25 TL -> 4724.25).
"""
import re
from bs4 import BeautifulSoup

# WebRuleBench alan adi -> bizim alan adi (yalniz ortak olanlar)
ALAN_ESLE = {'title': 'urun_adi', 'price': 'guncel_fiyat', 'original_price': 'eski_fiyat',
             'cart_price': 'sepette_indirim.nihai_fiyat', 'campaigns': 'kampanya_metni'}
FIYAT_ALANLARI = {'guncel_fiyat', 'eski_fiyat', 'sepette_indirim.nihai_fiyat'}


def tr_sayi(s):
    """'4.724,25 TL' -> 4724.25; bulunamazsa None."""
    if s is None:
        return None
    m = re.search(r'\d[\d.,]*', str(s))
    if not m:
        return None
    t = m.group(0).rstrip('.,')
    if ',' in t:
        t = t.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', t):
        t = t.replace('.', '')
    try:
        return float(t)
    except ValueError:
        return None


def metin_norm(s):
    return re.sub(r'\s+', ' ', str(s)).strip() if s is not None else None


def corba(html):
    try:
        return BeautifulSoup(html, 'lxml')
    except Exception:
        return BeautifulSoup(html, 'html.parser')


def secici_gecerli(secici):
    """Secici soz dizimi gecerli mi? (soupsieve derler)"""
    try:
        BeautifulSoup('<a></a>', 'html.parser').select(secici)
        return True, ''
    except Exception as e:
        return False, '%s: %s' % (type(e).__name__, str(e)[:120])


def alan_cikar(soup, spec):
    elemanlar = soup.select(spec['secici'])
    if not elemanlar:
        return None
    if not spec.get('hepsi'):
        elemanlar = elemanlar[:1]
    deg = []
    for e in elemanlar:
        v = e.get(spec['oznitelik']) if spec.get('oznitelik') else e.get_text(' ', strip=True)
        v = metin_norm(v)
        if v:
            deg.append(v)
    return ' | '.join(deg) if deg else None


def uygula(kural, html):
    """Kurali sayfaya uygular; bizim alan adlariyla sozluk dondurur (bulunamayan None)."""
    soup = corba(html)
    out = {}
    for alan, spec in kural['alanlar'].items():
        if not spec or not spec.get('secici'):
            out[alan] = None
            continue
        try:
            v = alan_cikar(soup, spec)
        except Exception:
            v = None
        out[alan] = tr_sayi(v) if alan in FIYAT_ALANLARI else v
    return out
