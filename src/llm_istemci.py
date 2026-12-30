"""LLM istemcisi: Gemini (API anahtari ile) veya Ollama (yerel). Sadece standart kutuphane.

Anahtar yalnizca ortam degiskeninden okunur (GEMINI_API_KEY), hicbir yere yazilmaz.
Saglayici secimi: LLM_SAGLAYICI=gemini (varsayilan) veya ollama.
Model secimi: GEMINI_MODEL / OLLAMA_MODEL (verilmezse otomatik secilir).

Her cagri sayilir; sure ve token toplami rapor icin tutulur (istatistik()).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

GEMINI_TABAN = 'https://generativelanguage.googleapis.com/v1beta'
OLLAMA_TABAN = os.environ.get('OLLAMA_URL', 'http://localhost:11434')

_SAYAC = {'cagri': 0, 'sure_sn': 0.0, 'giris_token': 0, 'cikis_token': 0, 'hata': 0}
_MODEL_ONBELLEK = {}


def sifirla():
    for k in _SAYAC:
        _SAYAC[k] = 0.0 if k == 'sure_sn' else 0


def istatistik():
    return dict(_SAYAC)


def _istek(url, govde=None, baslik=None, deneme=2):
    veri = json.dumps(govde).encode('utf-8') if govde is not None else None
    h = {'Content-Type': 'application/json'}
    h.update(baslik or {})
    son_hata = None
    for i in range(deneme):
        req = urllib.request.Request(url, data=veri, headers=h,
                                     method='POST' if veri is not None else 'GET')
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            govde_metni = e.read().decode('utf-8', 'replace')[:300]
            son_hata = 'HTTP %s: %s' % (e.code, govde_metni)
            if e.code in (429, 500, 502, 503, 504) and i < deneme - 1:
                time.sleep(2 ** (i + 1))
                continue
            break
        except (urllib.error.URLError, TimeoutError) as e:
            son_hata = 'Baglanti: %s' % e
            if i < deneme - 1:
                time.sleep(2 ** (i + 1))
                continue
            break
    _SAYAC['hata'] += 1
    raise RuntimeError(son_hata)


def _anahtar():
    a = os.environ.get('GEMINI_API_KEY')
    if not a:
        raise RuntimeError('GEMINI_API_KEY ortam degiskeni yok. '
                           'PowerShell: $env:GEMINI_API_KEY="..."')
    return a


def gemini_modelleri():
    """generateContent destekleyen modellerin adlari."""
    d = _istek(GEMINI_TABAN + '/models?pageSize=200', baslik={'x-goog-api-key': _anahtar()})
    return [m['name'].split('/', 1)[1] for m in d.get('models', [])
            if 'generateContent' in m.get('supportedGenerationMethods', [])]


def _gemini_model_sec():
    if os.environ.get('GEMINI_MODEL'):
        return os.environ['GEMINI_MODEL']
    if 'gemini' in _MODEL_ONBELLEK:
        return _MODEL_ONBELLEK['gemini']
    adlar = gemini_modelleri()
    tercih = ['gemini-3.5-flash-lite', 'gemini-2.0-flash', 'gemini-flash-latest']
    secim = next((t for t in tercih if t in adlar), None)
    if not secim:
        flash = [a for a in adlar if 'flash' in a and 'lite' not in a and 'image' not in a]
        secim = sorted(flash)[0] if flash else (adlar[0] if adlar else None)
    if not secim:
        raise RuntimeError('Kullanilabilir Gemini modeli bulunamadi')
    _MODEL_ONBELLEK['gemini'] = secim
    return secim


def _cagri_gemini(istem, model, sicaklik, json_modu):
    model = model or _gemini_model_sec()
    cfg = {'temperature': sicaklik}
    if json_modu:
        cfg['responseMimeType'] = 'application/json'
    d = _istek('%s/models/%s:generateContent' % (GEMINI_TABAN, model),
               {'contents': [{'parts': [{'text': istem}]}], 'generationConfig': cfg},
               {'x-goog-api-key': _anahtar()})
    try:
        metin = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
    except (KeyError, IndexError):
        raise RuntimeError('Beklenmeyen yanit: %s' % json.dumps(d)[:300])
    u = d.get('usageMetadata', {})
    return metin, u.get('promptTokenCount', 0), u.get('candidatesTokenCount', 0), model


def _cagri_ollama(istem, model, sicaklik, json_modu):
    model = model or os.environ.get('OLLAMA_MODEL')
    if not model:
        raise RuntimeError('OLLAMA_MODEL ortam degiskeni yok (ornek: qwen2.5-coder:7b)')
    govde = {'model': model, 'prompt': istem, 'stream': False,
             'options': {'temperature': sicaklik}}
    if json_modu:
        govde['format'] = 'json'
    d = _istek(OLLAMA_TABAN + '/api/generate', govde)
    return d.get('response', ''), d.get('prompt_eval_count', 0), d.get('eval_count', 0), model


def cagir(istem, model=None, sicaklik=0.0, json_modu=True, saglayici=None):
    """LLM'e tek istem gonderir. Doner: {'metin', 'json', 'sure_sn', 'model', ...}.
    json_modu=True ise yanit JSON'a cevrilir (basarisizsa 'json' None olur)."""
    saglayici = saglayici or os.environ.get('LLM_SAGLAYICI', 'gemini')
    f = {'gemini': _cagri_gemini, 'ollama': _cagri_ollama}[saglayici]
    t0 = time.time()
    metin, g, c, model = f(istem, model, sicaklik, json_modu)
    sure = time.time() - t0
    _SAYAC['cagri'] += 1
    _SAYAC['sure_sn'] += sure
    _SAYAC['giris_token'] += g
    _SAYAC['cikis_token'] += c
    return {'metin': metin, 'json': json_cevir(metin) if json_modu else None,
            'sure_sn': round(sure, 2), 'giris_token': g, 'cikis_token': c,
            'model': model, 'saglayici': saglayici}


def json_cevir(metin):
    """Yanittan JSON ayiklar (``` citlari veya on/son yazi olsa da)."""
    s = metin.strip()
    if s.startswith('```'):
        s = s.strip('`')
        if s.lower().startswith('json'):
            s = s[4:]
    try:
        return json.loads(s)
    except ValueError:
        i, j = s.find('{'), s.rfind('}')
        if i != -1 and j > i:
            try:
                return json.loads(s[i:j + 1])
            except ValueError:
                return None
    return None


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if '--dene' in sys.argv:
        if os.environ.get('LLM_SAGLAYICI', 'gemini') == 'gemini':
            print('Anahtar var:', bool(os.environ.get('GEMINI_API_KEY')))
            print('Secilen model:', _gemini_model_sec())
        r = cagir('Sadece su JSON yaniti ver: {"tamam": true}')
        print('Yanit:', r['metin'].strip())
        print('JSON:', r['json'])
        print('Model:', r['model'], '| sure:', r['sure_sn'], 'sn')
        print('Istatistik:', istatistik())
    else:
        print('Kullanim: python src\\llm_istemci.py --dene')
