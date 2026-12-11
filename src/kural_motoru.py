"""Kural motoru (M-motor): JSON kural setini bir HTML sayfasina uygular.

LLM kural uretecekse ayni JSON bicimini uretir; motor LLM'den bagimsizdir.
Kural seti: {"kural_seti": ad, "adimlar": [adim, ...], "cikti": [alan, ...]}
Adimlar sirayla calisir; her adim "ad" ile adlandirilmis bir deger uretir.
"""
import html
import json
import re
from pathlib import Path


def tr_sayi(s):
    s = re.sub(r'<!--.*?-->', '', s).replace('TL', '').strip()
    s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def metin(s):
    return html.unescape(re.sub(r'<!--.*?-->', '', s)).strip()


def etiketsiz_metin(s):
    return metin(re.sub(r'<[^>]+>', '', s))


DONUSUMLER = {'tr_sayi': tr_sayi, 'metin': metin, 'etiketsiz_metin': etiketsiz_metin}


def _bayrak(adim):
    f = 0
    for c in adim.get('flags', ''):
        f |= {'S': re.S, 'I': re.I, 'M': re.M}[c]
    return f


def _donustur(adim, deger):
    ad = adim.get('donusum')
    return DONUSUMLER[ad](deger) if ad else deger


def _dolu(v):
    return v not in (None, False, '', [])


def adim_uygula(adim, h, d):
    tip = adim['tip']
    if tip == 'regex_ilk':
        m = re.search(adim['ifade'], h, _bayrak(adim))
        return _donustur(adim, m.group(1)) if m else None
    if tip == 'regex_hepsi':
        return [_donustur(adim, x) for x in re.findall(adim['ifade'], h, _bayrak(adim))]
    if tip == 'regex_cift':
        ciftler = re.findall(adim['ifade'], h, _bayrak(adim))
        s = adim.get('ayrac', ' | ').join(adim['bicim'].format(*c) for c in ciftler)
        return s or None
    if tip == 'birlestir':
        liste = d.get(adim['kaynak']) or []
        return adim.get('ayrac', ' | ').join(liste) or None
    if tip == 'kopya':
        if 'eger' in adim and not d.get(adim['eger']):
            return None
        return d.get(adim['kaynak'])
    if tip == 'var_mi':
        return _dolu(d.get(adim['kaynak']))
    if tip == 'kucuktur':
        a, b = d.get(adim['a']), d.get(adim['b'])
        return a is not None and b is not None and a < b
    if tip == 'farkli_ise':
        a, b = d.get(adim['a']), d.get(adim['b'])
        return a if (a is not None and a != b) else None
    if tip == 'ilk_eslesen':
        if 'eger' in adim and not d.get(adim['eger']):
            return None
        liste = d.get(adim['liste']) or []
        return next((x for x in liste if adim['icerir'] in x), adim.get('varsayilan'))
    raise ValueError('Bilinmeyen adim tipi: ' + tip)


def kural_yukle(yol):
    return json.loads(Path(yol).read_text(encoding='utf-8'))


def uygula(kural_seti, h):
    if kural_seti.get('on_isleme') == 'temizle':
        from html_temizle import temizle
        h = temizle(h)
    elif kural_seti.get('on_isleme') == 'pencere':
        from html_temizle import temizle, urun_penceresi
        h = urun_penceresi(temizle(h))
    d = {}
    for adim in kural_seti['adimlar']:
        d[adim['ad']] = adim_uygula(adim, h, d)
    return {alan: d.get(alan) for alan in kural_seti['cikti']}