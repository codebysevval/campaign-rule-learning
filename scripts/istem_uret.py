"""LLM icin kural-ogrenme istemi uretir: biçim tarifi + k ornek sayfa (temiz pencere) + beklenen degerler."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
from html_temizle import temizle, urun_penceresi  # noqa: E402

OGRENME = {'p001', 'p002', 'p003', 'p004', 'p005', 'p006'}

TARIF = r"""You are a rule-learning component. Your job: read the example product pages below (cleaned HTML) together with their correct extracted values, and write ONE reusable JSON rule set that extracts the same fields from ANY other page of the same site. You do NOT extract values yourself; you only write the rules. A local engine will run your rules on unseen pages.

RULE SET FORMAT (output exactly one JSON object):
{"kural_seti": "idefix_llm", "on_isleme": "pencere", "site": "idefix", "kaynak": "llm",
 "adimlar": [ step, step, ... ],
 "cikti": [ list of final field names ]}

Steps run in order. Each step has "ad" (its name) and "tip". A step may use values of earlier steps by name. Names starting with "_" are helper values. Every name in "cikti" must be the "ad" of some step.
Step types:
1. regex_ilk   {"ad","tip","ifade","flags"?,"donusum"?}  first match of regex, returns capture group 1 (or null).
2. regex_hepsi {"ad","tip","ifade","flags"?,"donusum"?}  list of all matches (group 1).
3. regex_cift  {"ad","tip","ifade","flags"?,"bicim","ayrac"?}  regex with 2 groups; each pair is formatted with "bicim" (e.g. "{0} Alt Limit: {1}") and pairs are joined with "ayrac" (default " | "); null if no pair.
4. birlestir   {"ad","tip","kaynak","ayrac"?}  joins a list step named "kaynak" into one string (default " | "); null if empty.
5. kopya       {"ad","tip","kaynak","eger"?}  copies a step value; if "eger" is given and that step is empty/false, returns null.
6. var_mi      {"ad","tip","kaynak"}  true if the step "kaynak" is non-empty, else false.
7. kucuktur    {"ad","tip","a","b"}  true if value a < value b (both numbers), else false.
8. farkli_ise  {"ad","tip","a","b"}  returns a if a is not null and a != b, else null.
9. ilk_eslesen {"ad","tip","liste","icerir","varsayilan"?,"eger"?}  first item of list step "liste" that contains the text "icerir"; otherwise "varsayilan"; if "eger" is given and that step is empty/false, returns null.
"donusum" (optional) values: "tr_sayi" (Turkish price text like "1.299,90 TL" -> 1299.9), "metin" (remove HTML comments, unescape entities, strip), "etiketsiz_metin" (also remove tags).
"flags" (optional): letters from S (dot matches newline), I, M.

RULES FOR WRITING RULES
- Regexes run on the cleaned page text shown in the examples (python re). Only attributes class, id, property, content are kept; scripts, styles, images are removed. The page starts with a few <meta property="og:..."> tags.
- Inside JSON strings escape every backslash and double quote.
- Prefer stable anchors (class names, og: meta properties, visible labels) over positions.
- A field must be null (or false for the .var fields) when the page does not have it; the rules must not return wrong values on pages without the feature (for example pages with no old price, no coupon or no free shipping).
- The rules must work on all example pages, not just one.

FINAL FIELDS (the "cikti" list must contain exactly these, in this order) and their types:
guncel_fiyat (number), urun_adi (string), eski_fiyat (number or null), sepette_indirim.var (true/false), sepette_indirim.deger (string or null), sepette_indirim.nihai_fiyat (number or null), kupon.var (true/false), kupon.kosul (string or null), ucretsiz_kargo.var (true/false), ucretsiz_kargo.kosul (string or null), kampanya_metni (string or null).
The correct values for each example page are given with the page.

OUTPUT: only the JSON object, nothing else (no explanation, no code fences).
"""


def etiket_degerleri(j):
    s = j.get('sepette_indirim') or {}
    k = j.get('kupon') or {}
    g = j.get('ucretsiz_kargo') or {}
    return {
        'guncel_fiyat': j.get('guncel_fiyat'),
        'urun_adi': j.get('urun_adi'),
        'eski_fiyat': j.get('eski_fiyat'),
        'sepette_indirim.var': bool(s.get('var')),
        'sepette_indirim.deger': s.get('deger'),
        'sepette_indirim.nihai_fiyat': s.get('nihai_fiyat'),
        'kupon.var': bool(k.get('var')),
        'kupon.kosul': k.get('kosul'),
        'ucretsiz_kargo.var': bool(g.get('var')),
        'ucretsiz_kargo.kosul': g.get('kosul'),
        'kampanya_metni': j.get('kampanya_metni'),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sayfalar', default='p001,p002,p003')
    ap.add_argument('--html', default='data/html/2026-12-01-tarayici')
    ap.add_argument('--etiket', default='data/labels')
    ap.add_argument('--cikti', default=None)
    a = ap.parse_args()
    sayfalar = [s.strip() for s in a.sayfalar.split(',') if s.strip()]
    kotu = [s for s in sayfalar if s not in OGRENME]
    if kotu:
        print('Durdu: sadece p001-p006 ogrenme sayfasidir; test sayfasi verilemez:', kotu)
        sys.exit(1)
    parcalar = [TARIF]
    for i, p in enumerate(sayfalar, 1):
        h = Path(a.html, p + '.html').read_text(encoding='utf-8')
        j = json.loads(Path(a.etiket, p + '.json').read_text(encoding='utf-8'))
        pencere = urun_penceresi(temizle(h))
        parcalar.append('=== EXAMPLE ' + str(i) + ' (' + p + ') ===\nCLEANED HTML:\n' + pencere + '\n\nCORRECT VALUES:\n'
                        + json.dumps(etiket_degerleri(j), ensure_ascii=False, indent=1) + '\n')
    parcalar.append('Now write the JSON rule set.')
    yol = Path(a.cikti or 'prompts/istem_k' + str(len(sayfalar)) + '.txt')
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text('\n'.join(parcalar), encoding='utf-8')
    print('Yazildi:', yol, '|', yol.stat().st_size, 'bayt |', len(sayfalar), 'ornek sayfa')


main()