import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, render_template_string, request

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "scripts"))
import css_motor as C  # noqa: E402
import dogrulama as D  # noqa: E402
import html_temizle as HT  # noqa: E402
import llm_istemci as LLM  # noqa: E402
import secim as S  # noqa: E402
import toplu_olcum as TO  # noqa: E402

app = Flask(__name__)

import os
from db_auth import (
    init_auth_db, create_user, verify_user,
    upsert_user_rule, list_user_rules, login_required_api
)
if not getattr(app, "secret_key", None):
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-degistirin")
try:
    init_auth_db()
except Exception as _db_err:
    print("DB init uyarisi:", _db_err)

app.json.sort_keys = False  # alanlar ALAN_ETIKETLERI sirasiyla gorunsun
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # toplu yukleme siniri
SAYFA_SINIRI, DOSYA_SINIRI = 200, 5 * 1024 * 1024
OGRENILEN = KOK / "data" / "ogrenilen_kurallar.json"

ORNEK_KLASOR = KOK / "data" / "ornek"
OGRENME_SINIRI = int(os.environ.get("OGRENME_SINIRI", "20"))  # saatlik LLM cagrisi
_ogrenme_zamanlari: list[float] = []

HTML_KOK = KOK / "data" / "webrulebench_html" / "pages"
SONUC_DOSYALARI = [
    ("Geliştirme (1 site)", "dev", KOK / "results" / "dev_madamecoco.json"),
    ("Geliştirme (3 site)", "dev", KOK / "results" / "dev_diger_3_site.json"),
    ("Test (14 site)", "test", KOK / "results" / "test_14_site.json"),
    ("Vestel (1 site)", "test", KOK / "results" / "vestel.json"),
]

ALAN_ETIKETLERI = {
    "urun_adi": "Ürün Adı",
    "guncel_fiyat": "Güncel Fiyat",
    "eski_fiyat": "Eski Fiyat",
    "nihai_fiyat": "Nihai Fiyat",
    "indirim_orani": "İndirim Oranı",
    "kampanya_metni": "Kampanya Metni",
    "sepette_indirim.var": "Sepette İndirim (Var mı?)",
    "sepette_indirim.deger": "Sepette İndirim (Değer)",
    "sepette_indirim.nihai_fiyat": "Sepette İndirim → Nihai Fiyat",
    "kupon.var": "Kupon (Var mı?)",
    "kupon.kosul": "Kupon Koşulu",
    "ucretsiz_kargo.var": "Ücretsiz Kargo (Var mı?)",
    "ucretsiz_kargo.kosul": "Ücretsiz Kargo Koşulu",
}


def kurallari_yukle():
    kurallar = {}
    for etiket, grup, yol in SONUC_DOSYALARI:
        if not yol.exists():
            continue
        veri = json.loads(yol.read_text(encoding="utf-8"))
        for l in veri.get("layoutlar", []):
            if l.get("durum") == "ok" and l.get("kural"):
                anahtar = f"{l['site']} | {l['layout']}"
                tp, fp, fn = (sum(a[x] for a in l.get("alanlar", {}).values()) for x in ("tp", "fp", "fn"))
                kurallar[anahtar] = {
                    "site": l["site"],
                    "layout": l["layout"],
                    "kume": etiket,
                    "grup": grup,
                    "test_f1": float(l["test_f1"]) if l.get("test_f1") is not None else None,
                    "test_precision": tp / (tp + fp) if tp + fp else None,
                    "test_recall": tp / (tp + fn) if tp + fn else None,
                    "test_sayfa": int(l.get("test_sayfa") or 0),
                    "kural": l["kural"],
                }
    return kurallar


def html_llm_icin_hazirla(html: str, max_karakter: int = 32000) -> str:
    try:
        temiz = HT.temizle(html)
        pencere = HT.urun_penceresi(temiz, once=300, sonra=20000)
        return (pencere or temiz)[:max_karakter]
    except Exception:
        return html[:max_karakter]


def sema_uyumlu_dogrula(sonuc: dict, kural_alanlari: set[str]) -> list[str]:
    """Yalnizca ilgili sablonda tanimli alanlarla iliskili gercek hatalari dondurur."""
    try:
        tum = D.dogrula_sayfa(sonuc)
    except Exception:
        return []
    filtreli = []
    for h in tum:
        if h.startswith("guncel_fiyat") and "guncel_fiyat" not in kural_alanlari:
            continue
        if h.startswith("sepette_yok_ama") and "sepette_indirim.var" not in kural_alanlari:
            continue
        if h.startswith("eski_fiyat") and "eski_fiyat" not in kural_alanlari:
            continue
        filtreli.append(h)
    return filtreli


def sirala(sozluk):
    sira = list(ALAN_ETIKETLERI)
    return dict(sorted(sozluk.items(), key=lambda kv: sira.index(kv[0]) if kv[0] in sira else len(sira)))


def onizleme(html):
    """Onizleme urune odaklansin ve kayitli sayfadaki hesap bilgileri gorunmesin."""
    html = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "•••@•••", html)
    return html + "<style>header,nav,footer,aside,[id*=header i],[class*=header-container i]{display:none!important}body{font-family:system-ui,sans-serif}img{max-width:100%;max-height:260px}</style>"


def ornek_ekle(kurallar):
    """Depodaki kurgusal ornek sayfa: canli demo, site HTML'leri olmadan da calisir."""
    yol = ORNEK_KLASOR / "kural.json"
    if not yol.exists():
        return kurallar
    ornek = {"site": "ornek", "layout": "demo", "kume": "Kurgusal örnek", "grup": "ornek",
             "test_f1": None, "test_precision": None, "test_recall": None, "test_sayfa": 3,
             "kural": json.loads(yol.read_text(encoding="utf-8"))["alanlar"]}
    return {"ornek | demo": ornek, **kurallar}


def sayfa_klasoru(site):
    return ORNEK_KLASOR if site == "ornek" else HTML_KOK / site


def etiketleri_yukle():
    """Sayfa paketi yereldeyse: (site, dosya) -> sablon ve elle onayli degerler."""
    yol = HTML_KOK.parent / "gt_values.jsonl"
    if not yol.is_file():
        return {}
    satirlar = (json.loads(x) for x in yol.read_text(encoding="utf-8").splitlines() if x.strip())
    return {(r["domain"], r["filename"]): r for r in satirlar}


ETIKETLER = etiketleri_yukle()
KURALLAR = ornek_ekle(kurallari_yukle())
if OGRENILEN.is_file():
    KURALLAR.update(json.loads(OGRENILEN.read_text(encoding="utf-8")))


def kural_kaydet(anahtar, site, kural):
    """Ogrenilen kural yeniden baslatmada kaybolmasin."""
    kayit = json.loads(OGRENILEN.read_text(encoding="utf-8")) if OGRENILEN.is_file() else {}
    kayit[anahtar] = KURALLAR[anahtar] = {
        "site": site, "layout": "canli", "kume": "Canlı Öğrenildi", "grup": "canli",
        "test_f1": None, "test_precision": None, "test_recall": None, "test_sayfa": 1, "kural": kural}
    OGRENILEN.write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")


def sablon_sayfalari(info):
    klasor = sayfa_klasoru(info["site"])
    hepsi = sorted(p.name for p in klasor.glob("*.html")) if klasor.exists() else []
    if info["site"] == "ornek" or not ETIKETLER:
        return hepsi
    ayni = [f for f in hepsi
            if ETIKETLER.get((info["site"], f), {}).get("layout_id") == info["layout"]]
    return ayni[3:]  # ilk 3 sayfa kural ogrenmede kullanildi


def karsilastir(site, dosya, sonuc, alanlar):
    satir = ETIKETLER.get((site, dosya))
    if not satir:
        return None
    gercek = TO.gt(satir)
    return {a: bool(TO.esit(sonuc.get(a), gercek.get(a))) for a in alanlar}

SAYFA_HTML = """<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <title>E-Ticaret Kampanya Çıkarım Prototipi</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root {
      --bg:#f1f5f9; --card:#ffffff; --text:#0f172a; --muted:#64748b;
      --border:#e2e8f0; --blue:#1d4ed8; --blue-soft:#eff6ff;
      --green:#16a34a; --green-soft:#dcfce7;
      --purple:#7c3aed; --purple-soft:#f3e8ff;
      --amber:#d97706; --amber-soft:#fef3c7;
      --red:#dc2626; --red-soft:#fee2e2;
      --code-bg:#0f172a;
    }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; background:var(--bg); color:var(--text); }
    .wrap { max-width: 1320px; margin: 0 auto; padding: 18px 18px 40px; }

    .header { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px; }
    .brand { display:flex; align-items:center; gap:12px; }
    .logo {
      width:44px; height:44px; border-radius:12px; background:var(--blue-soft);
      color:var(--blue); display:grid; place-items:center; font-size:22px; font-weight:800;
      border:1px solid #bfdbfe;
    }
    .header h1 { font-size:20px; margin:0; letter-spacing:-0.02em; }
    .header .sub { font-size:12.5px; color:var(--muted); margin-top:2px; }
    .status-pill {
      display:inline-flex; align-items:center; gap:6px; padding:7px 14px; border-radius:999px;
      background:var(--green-soft); color:var(--green); font-size:12.5px; font-weight:700;
      border:1px solid #bbf7d0;
    }
    .status-pill.warn { background:var(--amber-soft); color:var(--amber); border-color:#fde68a; }
    .status-pill.err { background:var(--red-soft); color:var(--red); border-color:#fecaca; }

    .stepper {
      background:var(--card); border:1px solid var(--border); border-radius:14px;
      padding:12px 18px; display:flex; align-items:center; justify-content:space-between;
      gap:10px; flex-wrap:wrap; margin-bottom:14px; box-shadow: 0 1px 2px rgba(15,23,42,.04);
    }
    .step { display:flex; align-items:center; gap:10px; min-width:170px; }
    .step-num {
      width:28px; height:28px; border-radius:999px; display:grid; place-items:center;
      font-size:13px; font-weight:700; background:#e2e8f0; color:#475569;
    }
    .step.done .step-num { background:var(--blue); color:#fff; }
    .step.active .step-num { background:var(--green); color:#fff; }
    .step-title { font-size:13px; font-weight:700; }
    .step-sub { font-size:11.5px; color:var(--muted); }
    .arrow { color:#94a3b8; font-size:18px; }

    .controls {
      background:var(--card); border:1px solid var(--border); border-radius:14px;
      padding:12px 16px; display:flex; gap:10px; flex-wrap:wrap; align-items:flex-end;
      margin-bottom:14px; box-shadow: 0 1px 2px rgba(15,23,42,.04);
    }
    .ctrl { flex:1; min-width:190px; }
    .sekmeler { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; }
    .sekme { padding:10px 16px; border-radius:10px; border:1px solid var(--border); background:var(--card); color:var(--muted); font-weight:700; font-size:13.5px; cursor:pointer; }
    .sekme.secili { background:var(--blue); border-color:var(--blue); color:#fff; }
    body[data-mod="cikar"] .yalniz-ogren, body[data-mod="ogren"] .yalniz-cikar { display:none; }
    .ctrl label { display:block; font-size:11.5px; color:var(--muted); font-weight:700; margin-bottom:5px; }
    select, input[type=file] {
      width:100%; padding:8px 10px; border-radius:8px; border:1px solid #cbd5e1;
      background:#f8fafc; color:var(--text); font-size:13px;
    }
    .btn {
      padding:9px 15px; border:0; border-radius:9px; background:var(--blue); color:#fff;
      font-weight:700; font-size:13px; cursor:pointer; white-space:nowrap;
    }
    .btn:hover { background:#1e40af; }
    .btn.purple { background:var(--purple); }
    .btn.purple:hover { background:#6d28d9; }
    .btn:disabled { opacity:0.6; cursor:not-allowed; }
    .btn-ghost {
      padding:5px 10px; border:1px solid #cbd5e1; border-radius:8px; background:#fff;
      color:#334155; font-size:11.5px; font-weight:600; cursor:pointer;
    }
    .btn-ghost:hover { background:#f8fafc; }

    .row-mid { display:grid; grid-template-columns: minmax(0,1.05fr) minmax(0,1.1fr) minmax(0,1fr); gap:14px; margin-bottom:14px; }
    .row-bot { display:grid; grid-template-columns: 1.05fr 1.15fr 0.9fr; gap:14px; }
    @media (max-width: 1024px) { .row-mid, .row-bot { grid-template-columns: 1fr; } }

    .card {
      background:var(--card); border:1px solid var(--border); border-radius:14px;
      padding:14px 16px; box-shadow: 0 1px 2px rgba(15,23,42,.04);
      display:flex; flex-direction:column;
    }
    .card-head {
      display:flex; justify-content:space-between; align-items:center; gap:8px;
      padding-bottom:10px; margin-bottom:10px; border-bottom:1px solid var(--border);
    }
    .card-title { font-size:14px; font-weight:700; display:flex; align-items:center; gap:7px; }
    .pill-ok { font-size:11.5px; font-weight:700; padding:3px 9px; border-radius:999px; background:var(--green-soft); color:var(--green); }
    .pill-warn { font-size:11.5px; font-weight:700; padding:3px 9px; border-radius:999px; background:var(--amber-soft); color:var(--amber); }
    .pill-err { font-size:11.5px; font-weight:700; padding:3px 9px; border-radius:999px; background:var(--red-soft); color:var(--red); }

    .preview-box { border:1px solid var(--border); border-radius:10px; overflow:hidden; background:#f8fafc; height:290px; }
    .preview-box iframe { width:142%; height:142%; transform:scale(0.70); transform-origin:0 0; border:0; background:#fff; }
    .preview-meta { font-size:11.5px; color:var(--muted); margin-top:8px; }

    .kv-list { display:flex; flex-direction:column; gap:7px; max-height:310px; overflow:auto; }
    .kv-row {
      display:grid; grid-template-columns: minmax(0,38%) minmax(0,1fr); gap:10px; align-items:center;
      padding:8px 10px; border-radius:8px; background:#f8fafc; border:1px solid #f1f5f9; font-size:12.5px;
    }
    .kv-key { color:#475569; font-weight:600; }
    .kv-val { color:#0f172a; font-weight:700; word-break:break-word; }
    .kv-val.empty { color:var(--red); font-weight:600; font-style:italic; }

    pre.code {
      background:var(--code-bg); color:#e2e8f0; border-radius:10px; padding:12px;
      font-size:12px; line-height:1.45; overflow:auto; white-space:pre-wrap; word-break:break-word; margin:0; height:290px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }

    .rule-grid { display:grid; grid-template-columns: 0.9fr 1.1fr; gap:12px; }
    @media (max-width: 640px) { .rule-grid { grid-template-columns: 1fr; } }
    .timeline { display:flex; flex-direction:column; gap:8px; font-size:12px; }
    .tl-item { display:flex; gap:8px; align-items:flex-start; }
    .tl-dot {
      width:18px; height:18px; border-radius:999px; background:var(--green-soft); color:var(--green);
      display:grid; place-items:center; font-size:11px; font-weight:800; flex-shrink:0; margin-top:1px;
    }
    .tl-dot.warn { background:var(--amber-soft); color:var(--amber); }
    .tl-title { font-weight:700; }
    .tl-sub { color:var(--muted); font-size:11px; }
    .selector-box {
      background:#f8fafc; border:1px solid var(--border); border-radius:10px;
      padding:9px 10px; font-size:11.5px; max-height:145px; overflow:auto;
    }
    .sel-item { display:flex; gap:6px; align-items:flex-start; padding:3px 0; font-family: ui-monospace, monospace; word-break:break-all; }

    .metrics { display:grid; grid-template-columns: repeat(4, 1fr); gap:8px; margin-bottom:10px; }
    .m-card { border-radius:10px; padding:10px 6px; text-align:center; border:1px solid var(--border); }
    .m-card.blue { background:#eff6ff; border-color:#bfdbfe; }
    .m-card.green { background:#f0fdf4; border-color:#bbf7d0; }
    .m-card.purple { background:#faf5ff; border-color:#e9d5ff; }
    .m-card.amber { background:#fffbeb; border-color:#fde68a; }
    .m-lbl { font-size:11px; color:#475569; font-weight:600; }
    .m-val { font-size:17px; font-weight:800; margin-top:4px; }
    .banner {
      border-radius:10px; padding:9px 12px; font-size:12.5px; font-weight:700;
      border:1px solid #bbf7d0; background:var(--green-soft); color:#15803d;
    }
    .banner.warn { background:var(--amber-soft); color:#92400e; border-color:#fde68a; }
    .banner.err { background:var(--red-soft); color:#991b1b; border-color:#fecaca; }
    .err-alert {
      border-radius:10px; padding:9px 11px; font-size:12px; margin-bottom:9px;
      background:var(--amber-soft); border:1px solid #fde68a; color:#92400e;
    }
    .err-alert.ok { background:var(--green-soft); border-color:#bbf7d0; color:#166534; }
    .err-alert.err { background:var(--red-soft); border-color:#fecaca; color:#991b1b; }
  </style>
</head>
<body data-mod="cikar">
<div class="wrap">
  <div class="header">
    <div class="brand">
      <div class="logo">🛒</div>
      <div>
        <h1>E-Ticaret Kampanya Çıkarım Prototipi</h1>
        <div class="sub">Kurallar bir kez öğrenilir, sonraki sayfalarda yapay zekâ çağrısı olmadan çalışır</div>
      </div>
    </div>
    <div class="status-pill" id="sys-status">Beklemede</div>
  </div>

  <div class="stepper">
    <div class="step done">
      <div class="step-num">✓</div>
      <div><div class="step-title">Site Analizi</div><div class="step-sub" id="st-site">—</div></div>
    </div>
    <div class="arrow">→</div>
    <div class="step done">
      <div class="step-num">✓</div>
      <div><div class="step-title">Örnek Sayfalar</div><div class="step-sub" id="st-pages">Hazır</div></div>
    </div>
    <div class="arrow">→</div>
    <div class="step done">
      <div class="step-num">3</div>
      <div><div class="step-title">Kural Öğrenme</div><div class="step-sub" id="st-rule">CSS kuralları yüklendi</div></div>
    </div>
    <div class="arrow">→</div>
    <div class="step active">
      <div class="step-num">4</div>
      <div><div class="step-title">Veri Çıkarma</div><div class="step-sub" id="st-run">Çıkarım bekleniyor</div></div>
    </div>
  </div>

  <div class="sekmeler">
    <button class="sekme secili" data-mod="cikar">Kayıtlı kuralla veri çıkar</button>
    <button class="sekme" data-mod="ogren">Yeni siteden kural öğren</button>
  </div>

  <div class="controls">
    <div class="ctrl yalniz-cikar" style="flex:1.4;">
      <label for="layout">Öğrenilmiş Site / Şablon (<span id="layout-count">{{ kurallar|length }}</span> şablon)</label>
      <select id="layout" autocomplete="off">
        <optgroup label="Hemen denenebilir">
        {% for anahtar, info in kurallar.items() if anahtar in hazir %}
          <option value="{{ anahtar }}">{{ info.site }} — {{ info.layout }} ({{ info.kume }}{% if info.test_f1 is not none %} · F1: {{ "%.3f"|format(info.test_f1) }}{% endif %})</option>
        {% endfor %}
        </optgroup>
        <optgroup label="HTML dosyası yükleyerek denenir">
        {% for anahtar, info in kurallar.items() if anahtar not in hazir %}
          <option value="{{ anahtar }}">{{ info.site }} — {{ info.layout }} ({{ info.kume }}{% if info.test_f1 is not none %} · F1: {{ "%.3f"|format(info.test_f1) }}{% endif %})</option>
        {% endfor %}
        </optgroup>
      </select>
    </div>
    <div class="ctrl yalniz-cikar">
      <label for="dosya">Kayıtlı HTML Test Sayfası</label>
      <select id="dosya" autocomplete="off"></select>
    </div>
    <div class="ctrl">
      <label for="yukle"><span class="yalniz-cikar">İsterseniz kendi sayfanızı yükleyin</span><span class="yalniz-ogren">Öğrenilecek ürün sayfasını yükleyin (.html)</span></label>
      <input type="file" id="yukle" accept=".html,.htm">
    </div>
    <button class="btn yalniz-cikar" id="btn">Çıkar (0 LLM)</button>
    <button class="btn purple yalniz-ogren" id="btn-ogren">Kuralı Öğren (LLM)</button>
  </div>

  <div class="row-mid">
    <div class="card">
      <div class="card-head">
        <div class="card-title">🗂 Ürün Sayfası (Örnek)</div>
        <span style="font-size:11.5px; color:var(--muted);" id="prev-name">—</span>
      </div>
      <div class="preview-box"><iframe id="prev-frame" sandbox=""></iframe></div>
      <div class="preview-meta">Güvenli önizleme (JS kapalı · ölçekli)</div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">✨ Çıkarılan Veri</div>
        <span class="pill-ok" id="verify-badge">Bekleniyor</span>
      </div>
      <div class="kv-list" id="kv-list"></div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">{} JSON Çıktısı</div>
        <div style="display:flex; gap:5px;">
          <button class="btn-ghost" id="btn-copy">Kopyala</button>
          <button class="btn-ghost" id="btn-csv">CSV İndir</button>
          <button class="btn-ghost" id="btn-dl">JSON İndir</button>
        </div>
      </div>
      <pre class="code" id="json-out">{}</pre>
    </div>
  </div>

  <div class="row-bot">
    <div class="card">
      <div class="card-head">
        <div class="card-title">📘 Kural Öğrenme Süreci</div>
        <span style="font-size:11.5px; color:var(--muted);" id="rule-count">0 alan</span>
      </div>
      <div class="rule-grid">
        <div class="timeline">
          <div class="tl-item"><div class="tl-dot">✓</div><div><div class="tl-title">Sayfa temizlenir</div><div class="tl-sub">Gereksiz kodlar atılır</div></div></div>
          <div class="tl-item"><div class="tl-dot">✓</div><div><div class="tl-title">Kural çıkarılır</div><div class="tl-sub">Yapay zekâ bir kez yazar</div></div></div>
          <div class="tl-item"><div class="tl-dot">✓</div><div><div class="tl-title">Tekrar kullanılır</div><div class="tl-sub">Sonraki sayfalarda çağrı yok</div></div></div>
        </div>
        <div class="selector-box" id="sel-box"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">📊 Performans Metrikleri</div>
        <span style="font-size:11.5px; color:var(--muted);" id="m-kume">—</span>
      </div>
      <div class="metrics">
        <div class="m-card blue"><div class="m-lbl">Precision</div><div class="m-val" id="m-p">—</div></div>
        <div class="m-card green"><div class="m-lbl">Recall</div><div class="m-val" id="m-r">—</div></div>
        <div class="m-card purple"><div class="m-lbl">F1 Skoru</div><div class="m-val" id="m-f1">—</div></div>
        <div class="m-card amber"><div class="m-lbl">Canlı Süre</div><div class="m-val" id="m-t">—</div></div>
      </div>
      <div class="banner" id="m-banner">Çıkarım bekleniyor.</div>
    </div>

    <div class="card">
      <div class="card-head"><div class="card-title">🔄 Kontrol Sonucu</div></div>
      <div class="err-alert ok" id="err-box">Doğrulama bekleniyor.</div>
      <div class="timeline" id="err-list"></div>
    </div>
  </div>
</div>

<script>
const ALAN_ETIKET = {{ etiketler | tojson }};
const layoutSel = document.getElementById('layout');
const dosyaSel = document.getElementById('dosya');
const yukleInp = document.getElementById('yukle');
const btnCikar = document.getElementById('btn');
const btnOgren = document.getElementById('btn-ogren');
let sonJson = {};

function esc(x) {
  return String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function secicileriGoster(kural) {
  const selBox = document.getElementById('sel-box');
  selBox.innerHTML = '';
  const entries = Object.entries(kural || {});
  document.getElementById('rule-count').textContent = entries.length + ' alan';
  entries.forEach(([k, v]) => {
    const d = document.createElement('div');
    d.className = 'sel-item';
    d.innerHTML = `<span style="color:#16a34a;">✓</span> <span><b>${esc(k)}</b>: ${esc(v?.secici)}</span>`;
    selBox.appendChild(d);
  });
}

function sonucGoster(data, ozelBanner) {
  sonJson = data.sonuc || {};
  document.getElementById('prev-name').textContent = data.kaynak || '—';
  document.getElementById('prev-frame').srcdoc = data.preview_html || '';
  document.getElementById('m-t').textContent = (data.sure_ms || 0) + ' ms';
  document.getElementById('st-run').textContent = (data.llm_cagri || 0) + ' LLM · ' + (data.sure_ms || 0) + ' ms';
  document.getElementById('json-out').textContent = JSON.stringify(sonJson, null, 2);

  const kv = document.getElementById('kv-list');
  kv.innerHTML = '';
  let bosSayi = 0, toplam = 0;
  for (const [k, v] of Object.entries(sonJson)) {
    toplam++;
    const row = document.createElement('div');
    row.className = 'kv-row';
    const isEmpty = (v === null || v === undefined || v === '');
    if (isEmpty) bosSayi++;
    const etiket = ALAN_ETIKET[k] || k;
    row.innerHTML = `<div class="kv-key">${esc(etiket)}</div><div class="kv-val ${isEmpty ? 'empty' : ''}">${isEmpty ? 'Bulunamadı / Yok' : (typeof v === 'number' && k.includes('fiyat') ? v.toLocaleString('tr-TR', {minimumFractionDigits: 2}) + ' TL' : esc(v))}</div>`;
    kv.appendChild(row);
  }

  const hatalar = data.hatalar || [];
  const badge = document.getElementById('verify-badge');
  const errBox = document.getElementById('err-box');
  const errList = document.getElementById('err-list');
  const banner = document.getElementById('m-banner');
  const sysStatus = document.getElementById('sys-status');

  errList.innerHTML = '';
  if (data.uyum) {
    const alanlar = Object.entries(data.uyum);
    const yanlis = alanlar.filter(([, ok]) => !ok).map(([k]) => ALAN_ETIKET[k] || k);
    const tam = yanlis.length === 0;
    const ozet = `${alanlar.length - yanlis.length}/${alanlar.length} alan etiketle uyumlu`;
    kv.querySelectorAll('.kv-val.empty').forEach(e => { e.textContent = 'Sayfada bulunamadı'; });
    badge.className = tam ? 'pill-ok' : 'pill-warn'; badge.textContent = ozet;
    errBox.className = tam ? 'err-alert ok' : 'err-alert';
    errBox.textContent = tam ? '✓ Çıktı, elle onaylanan etiketle birebir aynı.' : '⚠ Etiketten farklı alanlar: ' + yanlis.join(', ');
    banner.className = tam ? 'banner' : 'banner warn';
    banner.textContent = `${tam ? '✓' : '⚠'} ${ozet} · 0 LLM`;
    sysStatus.className = tam ? 'status-pill' : 'status-pill warn';
    sysStatus.textContent = `${tam ? '✓' : '⚠'} ${ozet}`;
  } else if (bosSayi > 0) {
    badge.className = 'pill-err'; badge.textContent = `${bosSayi} alan eksik`;
    errBox.className = 'err-alert err';
    errBox.textContent = `✕ ${toplam} alandan ${bosSayi} tanesi çıkarılamadı. Şablon uyuşmuyor olabilir.`;
    banner.className = 'banner err';
    banner.textContent = ozelBanner || `✕ Eksik alan tespit edildi (${toplam - bosSayi}/${toplam} dolu). Yeniden öğrenme önerilir.`;
    sysStatus.className = 'status-pill err';
    sysStatus.textContent = '✕ Eksik Alan / Şablon Uyuşmazlığı';
  } else if (hatalar.length > 0) {
    badge.className = 'pill-warn'; badge.textContent = `${hatalar.length} uyarı`;
    errBox.className = 'err-alert';
    errBox.textContent = `⚠ Tüm alanlar dolu ancak ${hatalar.length} doğrulama uyarısı var.`;
    banner.className = 'banner warn';
    banner.textContent = ozelBanner || `⚠ Doğrulama uyarısıyla tamamlandı (${toplam}/${toplam} dolu).`;
    sysStatus.className = 'status-pill warn';
    sysStatus.textContent = `⚠ Doğrulama Uyarısı (${data.llm_cagri || 0} LLM)`;
    hatalar.forEach(h => {
      const it = document.createElement('div');
      it.className = 'tl-item';
      it.innerHTML = `<div class="tl-dot warn">!</div><div><div class="tl-title">${esc(h)}</div><div class="tl-sub">Kontrol uyarısı</div></div>`;
      errList.appendChild(it);
    });
  } else {
    badge.className = 'pill-ok'; badge.textContent = 'Doğrulandı';
    errBox.className = 'err-alert ok';
    errBox.textContent = `✓ Şema uyumlu doğrulama geçti (${toplam}/${toplam} alan dolu).`;
    banner.className = 'banner';
    banner.textContent = ozelBanner || `✓ Kurallar başarıyla uygulandı (${toplam}/${toplam} alan · ${data.llm_cagri || 0} LLM).`;
    sysStatus.className = 'status-pill';
    sysStatus.textContent = `✓ Başarılı · ${data.llm_cagri || 0} LLM`;
    errList.innerHTML = '<div class="tl-item"><div class="tl-dot">✓</div><div><div class="tl-title">Doğrulama hatası yok</div><div class="tl-sub">Kapsam dışı alanlar elendi</div></div></div>';
  }
}

function bosDurum(mesaj) {
  sonJson = {};
  document.getElementById('prev-name').textContent = '—';
  document.getElementById('prev-frame').srcdoc = '';
  document.getElementById('kv-list').innerHTML = '';
  document.getElementById('json-out').textContent = '{}';
  document.getElementById('m-t').textContent = '—';
  document.getElementById('st-run').textContent = 'Sayfa bekleniyor';
  document.getElementById('err-list').innerHTML = '';
  [['verify-badge','pill-warn','Sayfa yok'], ['sys-status','status-pill warn','Sayfa bekleniyor'],
   ['m-banner','banner warn',mesaj], ['err-box','err-alert','Henüz doğrulanacak veri yok.']].forEach(([id, sinif, yazi]) => {
    const e = document.getElementById(id);
    e.className = sinif;
    e.textContent = yazi;
  });
}

async function dosyalariYukle() {
  const anahtar = layoutSel.value;
  const r = await fetch('/api/sayfalar?anahtar=' + encodeURIComponent(anahtar));
  const data = await r.json();

  document.getElementById('st-site').textContent = data.site || '—';
  document.getElementById('st-pages').textContent = (data.test_sayfa || data.sayfalar.length) + ' test sayfası';
  document.getElementById('m-kume').textContent = data.kume || '';
  document.getElementById('m-f1').textContent = data.test_f1 != null ? '%' + (data.test_f1 * 100).toFixed(1) : '—';
  document.getElementById('m-p').textContent = data.test_precision != null ? '%' + (data.test_precision * 100).toFixed(1) : '—';
  document.getElementById('m-r').textContent = data.test_recall != null ? '%' + (data.test_recall * 100).toFixed(1) : '—';

  dosyaSel.innerHTML = '';
  if (!data.sayfalar.length) dosyaSel.add(new Option('Kendi HTML dosyanızı yükleyin →', ''));
  data.sayfalar.forEach(s => {
    const o = document.createElement('option');
    o.value = s; o.textContent = s;
    dosyaSel.appendChild(o);
  });
  secicileriGoster(data.kural);
  if (data.sayfalar.length > 0) cikar(true);
  else bosDurum('Bu sitenin sayfaları telif nedeniyle sunucuda tutulmuyor. HTML dosyası yükleyip "Çıkar"a basın veya listeden "Kurgusal örnek"i seçin.');
}

async function cikar(otomatik = false) {
  const fd = new FormData();
  fd.append('anahtar', layoutSel.value);
  fd.append('dosya', dosyaSel.value);
  if (!otomatik && yukleInp.files.length > 0) fd.append('html_dosya', yukleInp.files[0]);

  const r = await fetch('/api/cikar', { method: 'POST', body: fd });
  const data = await r.json();
  if (!r.ok) { bosDurum('Önce bir HTML dosyası yükleyin.'); return; }
  document.getElementById('st-rule').textContent = 'Kayıtlı CSS kuralı';
  sonucGoster(data);
}

async function yeniKuralOgren() {
  if (yukleInp.files.length === 0) {
    alert('Önce dosya alanından bir e-ticaret ürün sayfası (.html veya .htm) seç.');
    return;
  }
  btnOgren.disabled = true;
  btnOgren.textContent = 'LLM Kural Öğreniyor...';
  const sysStatus = document.getElementById('sys-status');
  sysStatus.className = 'status-pill warn';
  sysStatus.textContent = '⏳ Gemini API ile CSS kuralları üretiliyor...';

  try {
    const fd = new FormData();
    fd.append('html_dosya', yukleInp.files[0]);
    const r = await fetch('/api/ogren', { method: 'POST', body: fd });
    const data = await r.json();
    if (!r.ok) {
      document.getElementById('err-box').className = 'err-alert err';
      document.getElementById('err-box').textContent = '✕ LLM Hatası: ' + (data.error || 'Bilinmeyen hata');
      sysStatus.className = 'status-pill err';
      sysStatus.textContent = '✕ LLM Hatası';
      return;
    }
    const opt = document.createElement('option');
    opt.value = data.anahtar;
    opt.textContent = `${data.site} — canlı (Yeni Öğrenildi)`;
    layoutSel.prepend(opt);
    layoutSel.value = data.anahtar;
    document.getElementById('layout-count').textContent = layoutSel.options.length;
    document.getElementById('st-site').textContent = data.site;
    document.getElementById('st-pages').textContent = '1 örnek (canlı)';
    document.getElementById('st-rule').textContent = `LLM (${data.model})`;
    document.getElementById('m-kume').textContent = `Canlı LLM · ${data.giris_token}+${data.cikis_token} token`;
    document.getElementById('m-p').textContent = '—';
    document.getElementById('m-r').textContent = '—';
    document.getElementById('m-f1').textContent = '—';

    dosyaSel.innerHTML = '';
    dosyaSel.add(new Option('Yüklediğiniz sayfa', ''));
    secicileriGoster(data.kural);
    sonucGoster(data, `✓ Yeni kural ${data.llm_sure_sn} sn'de öğrenildi! Sonraki sayfalarda 0 LLM ile çalışır.`);
  } finally {
    btnOgren.disabled = false;
    btnOgren.textContent = 'Kuralı Öğren (LLM)';
  }
}

document.getElementById('btn-copy').addEventListener('click', () => {
  navigator.clipboard.writeText(JSON.stringify(sonJson, null, 2));
});
document.getElementById('btn-dl').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(sonJson, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'cikarilan_urun.json';
  a.click();
});
document.getElementById('btn-csv').addEventListener('click', () => {
  const keys = Object.keys(sonJson);
  const vals = keys.map(k => '"' + String(sonJson[k] ?? '').replace(/"/g, '""') + '"');
  const csv = keys.join(',') + '\\n' + vals.join(',');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'cikarilan_urun.csv';
  a.click();
});

layoutSel.addEventListener('change', () => { yukleInp.value = ''; dosyalariYukle(); });
dosyaSel.addEventListener('change', () => { yukleInp.value = ''; cikar(true); });
btnCikar.addEventListener('click', () => cikar(false));
btnOgren.addEventListener('click', yeniKuralOgren);
document.querySelectorAll('.sekme').forEach(b => b.addEventListener('click', () => {
  document.body.dataset.mod = b.dataset.mod;
  document.querySelectorAll('.sekme').forEach(x => x.classList.toggle('secili', x === b));
  yukleInp.value = '';
  if (b.dataset.mod === 'cikar') { dosyalariYukle(); return; }
  secicileriGoster({});
  ['m-p', 'm-r', 'm-f1'].forEach(id => document.getElementById(id).textContent = '—');
  document.getElementById('m-kume').textContent = 'Canlı öğrenme';
  document.getElementById('st-site').textContent = '—';
  document.getElementById('st-pages').textContent = '1 örnek yeterli';
  document.getElementById('st-rule').textContent = 'Öğrenilecek';
  bosDurum('Bir ürün sayfası yükleyip "Kuralı Öğren"e basın. Öğrenilen kural ilk sekmedeki listeye eklenir.');
}));
dosyalariYukle();
</script>
</body>
</html>
"""


@app.route("/health")
def health():
    return jsonify({"status": "ok", "layouts": len(KURALLAR)})


@app.route("/detay")
def ana_sayfa():
    hazir = {k for k, i in KURALLAR.items() if sablon_sayfalari(i)}
    return render_template_string(SAYFA_HTML, kurallar=KURALLAR, hazir=hazir, etiketler=ALAN_ETIKETLERI)


@app.route("/api/sayfalar")
def api_sayfalar():
    anahtar = request.args.get("anahtar", "")
    info = KURALLAR.get(anahtar)
    if not info:
        return jsonify({"sayfalar": [], "kural": {}})
    sayfalar = sablon_sayfalari(info)
    return jsonify({
        "site": info["site"],
        "kume": info["kume"],
        "test_f1": info["test_f1"],
        "test_precision": info["test_precision"],
        "test_recall": info["test_recall"],
        "test_sayfa": info["test_sayfa"],
        "sayfalar": sayfalar,
        "kural": info["kural"],
    })


@app.route("/api/cikar", methods=["POST"])
def api_cikar():
    anahtar = request.form.get("anahtar", "")
    dosya = request.form.get("dosya", "")
    info = KURALLAR.get(anahtar)
    if not info:
        return jsonify({"error": "Layout bulunamadı"}), 404

    yuklenen = request.files.get("html_dosya")
    if yuklenen and yuklenen.filename:
        html = yuklenen.read().decode("utf-8", errors="replace")
        kaynak = f"Yüklenen: {yuklenen.filename}"
    else:
        yol = sayfa_klasoru(info["site"]) / Path(dosya).name
        if not yol.is_file():
            return jsonify({"error": "HTML dosyası bulunamadı"}), 404
        html = yol.read_text(encoding="utf-8", errors="replace")
        kaynak = f"{info['site']}/{dosya}"

    t0 = time.perf_counter()
    sonuc = sirala(C.uygula({"alanlar": info["kural"]}, html))
    sure_ms = round((time.perf_counter() - t0) * 1000, 1)
    hatalar = sema_uyumlu_dogrula(sonuc, set(info["kural"].keys()))

    yuklendi = bool(yuklenen and yuklenen.filename)
    uyum = None if yuklendi else karsilastir(info["site"], Path(dosya).name, sonuc, info["kural"])

    return jsonify({
        "uyum": uyum,
        "sonuc": sonuc,
        "hatalar": hatalar,
        "sure_ms": sure_ms,
        "kaynak": kaynak,
        "preview_html": onizleme(html),
        "llm_cagri": 0,
    })


class SinirDoldu(RuntimeError):
    pass


def kural_ogren(html):
    """Tek LLM cagrisiyla kural uretir; saatlik sinira tabidir."""
    simdi = time.time()
    _ogrenme_zamanlari[:] = [t for t in _ogrenme_zamanlari if simdi - t < 3600]
    if len(_ogrenme_zamanlari) >= OGRENME_SINIRI:
        raise SinirDoldu("Saatlik kural öğrenme sınırı doldu.")
    _ogrenme_zamanlari.append(simdi)

    ozet_html = html_llm_icin_hazirla(html)

    istem = (
        "Aşağıdaki e-ticaret ürün sayfası HTML parçasını incele ve ürün/fiyat/kampanya "
        "bilgilerini çıkarmak için dayanıklı CSS seçicileri üret.\n"
        "ÖNEMLİ: Tailwind veya utility sınıflarından (text-*, font-*, bg-*, p-*, m-*, flex, grid) "
        "mümkün olduğunca kaçın. Bunun yerine anlamsal data-*, id, itemprop, aria-label veya "
        "yapısal etiket seçicilerini tercih et.\n"
        "Sadece aşağıdaki JSON formatında yanıt ver:\n"
        "{\n"
        '  "urun_adi": {"secici": "...", "oznitelik": null, "hepsi": false},\n'
        '  "guncel_fiyat": {"secici": "...", "oznitelik": null, "hepsi": false},\n'
        '  "eski_fiyat": {"secici": "...", "oznitelik": null, "hepsi": false},\n'
        '  "sepette_indirim.nihai_fiyat": {"secici": "...", "oznitelik": null, "hepsi": false},\n'
        '  "indirim_orani": {"secici": "...", "oznitelik": null, "hepsi": false},\n'
        '  "kampanya_metni": {"secici": "...", "oznitelik": null, "hepsi": false}\n'
        "}\n"
        "Bir alan sayfada yoksa secici değerini boş string yap.\n\n"
        f"HTML:\n{ozet_html}"
    )

    try:
        yanit = LLM.cagir(istem, json_modu=True)
    except Exception as e:
        raise RuntimeError(str(e))

    ham_kural = yanit.get("json")
    if not isinstance(ham_kural, dict):
        raise RuntimeError("LLM geçerli bir JSON kuralı döndürmedi.")

    kural = {
        k: {
            "secici": v.get("secici", "") if isinstance(v, dict) else str(v or ""),
            "oznitelik": v.get("oznitelik") if isinstance(v, dict) else None,
            "hepsi": bool(v.get("hepsi", False)) if isinstance(v, dict) else False,
        }
        for k, v in ham_kural.items()
        if isinstance(v, dict) and v.get("secici")
    }

    return kural, yanit


def sayfalari_oku(dosyalar):
    """Yuklenen .html ve .zip dosyalarindan (ad, html) listesi."""
    sayfalar = []

    def ekle(ad, veri):
        if len(sayfalar) >= SAYFA_SINIRI:
            raise ValueError(f"En fazla {SAYFA_SINIRI} sayfa yüklenebilir.")
        if len(veri) > DOSYA_SINIRI:
            raise ValueError(f"{ad}: sayfa 5 MB sınırını aşıyor.")
        sayfalar.append((ad, veri.decode("utf-8", errors="replace")))

    for d in dosyalar:
        ad = d.filename or ""
        if ad.lower().endswith(".zip"):
            with zipfile.ZipFile(d.stream) as z:
                for b in z.infolist():
                    if b.filename.lower().endswith((".html", ".htm")):
                        with z.open(b) as f:
                            ekle(b.filename, f.read(DOSYA_SINIRI + 1))
        elif ad.lower().endswith((".html", ".htm")):
            ekle(ad, d.read())
    return sayfalar


def satir_yap(ad, anahtar, sonuc, durum, uyarilar):
    eski, simdi = sonuc.get("eski_fiyat"), sonuc.get("guncel_fiyat")
    sepet = sonuc.get("sepette_indirim.nihai_fiyat")
    son = min((x for x in (simdi, sepet) if x), default=None)
    liste = eski or simdi
    indirim = round((liste - son) / liste * 100, 1) if son and liste and liste > son else 0
    return {"dosya": ad, "kural": anahtar or "—", "durum": durum, "urun": sonuc.get("urun_adi"),
            "eski": eski, "guncel": simdi, "sepet": sepet, "son": son, "indirim": indirim,
            "kampanya": sonuc.get("kampanya_metni"), "uyari": ", ".join(uyarilar)}


@app.route("/api/toplu", methods=["POST"])
def api_toplu():
    try:
        sayfalar = sayfalari_oku(request.files.getlist("dosyalar"))
    except (ValueError, zipfile.BadZipFile, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400
    if not sayfalar:
        return jsonify({"error": "HTML veya ZIP dosyası yükleyin."}), 400

    t0 = time.perf_counter()
    satirlar, taninmayan = [], []
    for i, (ad, html) in enumerate(sayfalar):
        soup = C.corba(html)
        anahtar, sonuc, durum, uyarilar = S.sec(soup, KURALLAR)
        satirlar.append(satir_yap(ad, anahtar, sonuc, durum, uyarilar))
        if anahtar is None:
            taninmayan.append(i)

    # Toplu kural cikarimi: bir sayfadan ogren, kalan taninmayanlarda dene.
    llm, notlar, denenen = 0, [], set()
    if request.form.get("ogren") == "1":
        while taninmayan and llm < 3:
            aday = next((i for i in taninmayan if i not in denenen), None)
            if aday is None:
                break
            denenen.add(aday)
            html = sayfalar[aday][1]
            try:
                kural, _ = kural_ogren(html)
                llm += 1
            except RuntimeError as e:
                notlar.append(str(e))
                break
            soup = C.corba(html)
            deneme = S.uygula(soup, kural)
            if not all(deneme.get(a) for a in S.ZORUNLU):
                continue
            site = S.site_bul(soup) or Path(sayfalar[aday][0]).stem[:24]
            yeni = f"{site} | canli-{int(time.time())}-{llm}"
            kural_kaydet(yeni, site, kural)
            for i in list(taninmayan):
                anahtar, sonuc, durum, uyarilar = S.sec(C.corba(sayfalar[i][1]), {yeni: KURALLAR[yeni]})
                if anahtar:
                    satirlar[i] = satir_yap(sayfalar[i][0], anahtar, sonuc, durum, uyarilar)
                    taninmayan.remove(i)

    return jsonify({"satirlar": satirlar, "llm": llm, "notlar": notlar,
                    "sure_ms": round((time.perf_counter() - t0) * 1000)})


@app.route("/")
def toplu_sayfa():
    return render_template("rulelab.html")


@app.route("/api/ogren", methods=["POST"])
def api_ogren():
    yuklenen = request.files.get("html_dosya")
    if not yuklenen or not yuklenen.filename:
        return jsonify({"error": "Lütfen bir .html/.htm dosyası yükleyin."}), 400

    html = yuklenen.read().decode("utf-8", errors="replace")
    try:
        kural, yanit = kural_ogren(html)
    except SinirDoldu as e:
        return jsonify({"error": str(e)}), 429
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500

    t0 = time.perf_counter()
    sonuc = sirala(C.uygula({"alanlar": kural}, html))
    sure_ms = round((time.perf_counter() - t0) * 1000, 1)
    hatalar = sema_uyumlu_dogrula(sonuc, set(kural.keys()))

    site_adi = Path(yuklenen.filename).stem[:24]
    anahtar = f"{site_adi} | canli-{int(time.time())}"
    if all(sonuc.get(a) for a in S.ZORUNLU):
        kural_kaydet(anahtar, S.site_bul(C.corba(html)) or site_adi, kural)
    else:
        KURALLAR[anahtar] = {"site": site_adi, "layout": "canli", "kume": "Canlı (kaydedilmedi)",
                             "grup": "canli", "test_f1": None, "test_precision": None,
                             "test_recall": None, "test_sayfa": 1, "kural": kural}

    return jsonify({
        "anahtar": anahtar,
        "site": site_adi,
        "kural": kural,
        "sonuc": sonuc,
        "hatalar": hatalar,
        "sure_ms": sure_ms,
        "llm_sure_sn": yanit.get("sure_sn", 0),
        "giris_token": yanit.get("giris_token", 0),
        "cikis_token": yanit.get("cikis_token", 0),
        "model": yanit.get("model", ""),
        "kaynak": f"Canlı öğrenildi: {yuklenen.filename}",
        "preview_html": onizleme(html),
        "llm_cagri": 1,
    })



@app.route("/rulelab")
def rulelab_sayfa():
    return render_template("rulelab.html")




import urllib.parse

def _html_site_adi_bul(html: str, varsayilan: str = "yeni-site") -> str:
    """HTML içindeki canonical, og:url veya linklerden site domainini otomatik bulur."""
    desenler = [
        r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']',
        r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)["\']',
        r'https?://(?:www\.)?([a-zA-Z0-9-]+\.[a-zA-Z.]{2,})',
    ]
    for d in desenler:
        m = re.search(d, html, re.IGNORECASE)
        if m:
            deger = m.group(1).strip()
            if deger.startswith("http"):
                host = urllib.parse.urlparse(deger).netloc.lower()
                if host.startswith("www."):
                    host = host[4:]
                if host:
                    return host
            else:
                return deger.lower()
    return varsayilan


@app.route("/api/rulelab/ozet")
def api_rulelab_ozet():
    cikti = []
    for anahtar, bilgi in KURALLAR.items():
        cikti.append({
            "anahtar": anahtar,
            "site": bilgi["site"],
            "layout": bilgi.get("layout", "ogrenilen"),
            "kume": bilgi.get("kume", "??renilen (Kullan?c?)"),
            "grup": bilgi.get("grup", "ogrenilen"),
            "test_f1": bilgi.get("test_f1"),
            "test_precision": bilgi.get("test_precision"),
            "test_recall": bilgi.get("test_recall"),
            "test_sayfa": bilgi.get("test_sayfa"),
            "kural": bilgi["kural"],
        })
    if OGRENILEN.exists():
        try:
            ozel = json.loads(OGRENILEN.read_text(encoding="utf-8"))
            if isinstance(ozel, dict):
                for site_adi, veri in ozel.items():
                    cikti.append({
                        "anahtar": f"{site_adi} | ogrenilen",
                        "site": site_adi,
                        "layout": "otomatik-v1",
                        "kume": "Öğrenilen (Kullanıcı)",
                        "grup": "ogrenilen",
                        "test_f1": None,
                        "test_precision": None,
                        "test_recall": None,
                        "test_sayfa": 1,
                        "kural": veri.get("kural", veri),
                    })
        except Exception:
            pass
    return jsonify(cikti)


@app.route("/api/rulelab/siteler")
def api_rulelab_siteler():
    global_kurallar = kurallari_yukle() if "kurallari_yukle" in globals() else {}
    global_siteler = sorted(global_kurallar.keys()) if isinstance(global_kurallar, dict) else []

    user_id = session.get("user_id")
    ozel_kurallar = {}
    if user_id:
        try:
            ozel_kurallar = list_user_rules(user_id)
        except Exception as exc:
            print("Ozel kurallar okunamadi:", exc)

    ozel_siteler = [
        s for s in sorted(ozel_kurallar.keys())
        if s not in global_kurallar
    ]

    items = [{"site": s, "scope": "global", "label": s} for s in global_siteler] + [
        {"site": s, "scope": "private", "label": f"{s} (Ozel)"} for s in ozel_siteler
    ]

    return jsonify({
        "ok": True,
        "authenticated": bool(user_id),
        "user": {"id": user_id, "username": session.get("username")} if user_id else None,
        "siteler": [x["site"] for x in items],
        "items": items,
    })

@app.route("/api/rulelab/otomatik-cikar", methods=["POST"])

def _user_can_access_site(site: str) -> bool:
    if not site:
        return True
    global_kurallar = kurallari_yukle() if "kurallari_yukle" in globals() else {}
    if isinstance(global_kurallar, dict) and site in global_kurallar:
        return True
    uid = session.get("user_id")
    if not uid:
        return False
    try:
        return site in list_user_rules(uid)
    except Exception:
        return False

@app.route("/api/rulelab/otomatik-cikar", methods=["POST"])
def api_rulelab_otomatik_cikar():
    site = request.form.get("site", "").strip()
    yuklenen = request.files.get("html_dosya")
    html_icerik = ""
    if yuklenen and yuklenen.filename:
        html_icerik = yuklenen.read().decode("utf-8", errors="ignore")
        if not site:
            site = _html_site_adi_bul(html_icerik, varsayilan="bilinmeyen-site")
    else:
        return jsonify({"hata": "Lütfen bir HTML dosyası yükleyin."}), 400

    adaylar = [
        (anahtar, bilgi) for anahtar, bilgi in KURALLAR.items()
        if bilgi["site"].lower() == site.lower()
    ]
    if adaylar:
        en_iyi_anahtar, en_iyi_bilgi = max(
            adaylar, key=lambda kv: kv[1].get("test_f1") if kv[1].get("test_f1") is not None else -1
        )
        try:
            sonuc = sirala(C.uygula({"alanlar": en_iyi_bilgi["kural"]}, html_icerik))
        except Exception as e:
            sonuc = {"hata": str(e)}
        return jsonify({
            "durum": "basarili",
            "tespit_edilen_site": site,
            "otomatik_layout": en_iyi_bilgi.get("layout", "ogrenilen"),
            "kaynak": "kayıtlı kural (0 LLM)",
            "veri": sonuc,
            "kural": en_iyi_bilgi["kural"],
        })

    if OGRENILEN.exists():
        ozel = json.loads(OGRENILEN.read_text(encoding="utf-8"))
        if site in ozel:
            try:
                sonuc = C.uygula(html_icerik, ozel[site].get("kural", {}))
            except Exception as e:
                sonuc = {"hata": str(e)}
            return jsonify({
                "durum": "basarili",
                "tespit_edilen_site": site,
                "otomatik_layout": "ogrenilen-v1",
                "kaynak": "öğrenilen kural (0 LLM)",
                "veri": sonuc,
                "kural": ozel[site].get("kural", {}),
            })

    return jsonify({
        "durum": "yeni_site",
        "tespit_edilen_site": site,
        "mesaj": f"'{site}' için henüz kayıtlı bir kural yok. 'Yeni Siteden Kural Öğren' sekmesini kullanabilirsiniz."
    })


@app.route("/api/rulelab/kural-kaydet", methods=["POST"])
@login_required_api
def api_rulelab_kural_kaydet():
    _uid = session["user_id"]
    _body = request.get_json(silent=True) or request.form
    _site = (_body.get("site") or _body.get("site_id") or "").strip().lower()
    _rule = _body.get("kural") or _body.get("kural_json") or {}
    if _site:
        upsert_user_rule(_uid, _site, _rule if isinstance(_rule, dict) else {"raw": _rule})

    yuklenen = request.files.get("html_dosya")
    site = request.form.get("site", "").strip()
    kural_json = request.form.get("kural_json", "").strip()

    if yuklenen and yuklenen.filename and not site:
        html_icerik = yuklenen.read().decode("utf-8", errors="ignore")
        site = _html_site_adi_bul(html_icerik, varsayilan=Path(yuklenen.filename).stem)

    if not site:
        return jsonify({"hata": "Site adı tespit edilemedi."}), 400

    try:
        kural_obj = json.loads(kural_json) if kural_json else {}
    except Exception:
        return jsonify({"hata": "Geçersiz kural JSON formatı."}), 400

    OGRENILEN.parent.mkdir(parents=True, exist_ok=True)
    mevcut = {}
    if OGRENILEN.exists():
        try:
            mevcut = json.loads(OGRENILEN.read_text(encoding="utf-8"))
        except Exception:
            mevcut = {}

    mevcut[site] = {
        "site": site,
        "eklenme_zamani": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kural": kural_obj,
    }
    OGRENILEN.write_text(json.dumps(mevcut, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonify({"durum": "kaydedildi", "site": site, "dosya": str(OGRENILEN)})



SITE_SPLIT_PATH = Path("results/site_bazli_sayfa_split.json")

def site_bazli_split_yukle():
    if not SITE_SPLIT_PATH.exists():
        return []
    raw = json.loads(SITE_SPLIT_PATH.read_text(encoding="utf-8"))
    satirlar = []
    for site, info in sorted(raw.items()):
        test_sayfa = int(info.get("test_sayfa") or 0)
        satirlar.append({
            "site": site,
            "layout_sayisi": int(info.get("layout_sayisi") or 0),
            "egitim_sayfa": int(info.get("egitim_sayfa") or 0),
            "test_sayfa": test_sayfa,
            "precision": info.get("precision") if test_sayfa > 0 else None,
            "recall": info.get("recall") if test_sayfa > 0 else None,
            "f1": info.get("f1") if test_sayfa > 0 else None,
            "tp": int(info.get("tp") or 0),
            "fp": int(info.get("fp") or 0),
            "fn": int(info.get("fn") or 0),
            "layoutlar": info.get("layoutlar", []),
        })
    return satirlar

@app.route("/api/site-bazli-split")
def api_site_bazli_split():
    return jsonify({"siteler": site_bazli_split_yukle()})




@app.get("/api/overfitting-olcum")
def api_overfitting_olcum():
    p = Path(__file__).resolve().parent / "results" / "overfitting_siz_olcum.json"
    if not p.exists():
        return jsonify({"ok": False, "hata": "overfitting_siz_olcum.json bulunamadi"}), 404
    data = json.loads(p.read_text(encoding="utf-8"))
    return jsonify({"ok": True, "veri": data})



# TOPLU_LLM_CIKARIM_V1
import io, json, zipfile
from flask import request, jsonify

@app.route("/api/toplu-llm-cikarim", methods=["POST"])
def api_toplu_llm_cikarim():
    f = request.files.get("zip_dosyasi") or request.files.get("dosya")
    if not f:
        return jsonify({"ok": False, "hata": "ZIP dosyas? bulunamad?."}), 400

    site = (request.form.get("site") or "").strip()
    mod = (request.form.get("mod") or "llm").strip().lower()
    max_dosya = int(request.form.get("max_dosya") or 50)

    try:
        raw = f.read()
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except Exception as e:
        return jsonify({"ok": False, "hata": f"Ge?ersiz ZIP: {e}"}), 400

    html_uyeler = [
        info for info in zf.infolist()
        if not info.is_dir()
        and info.filename.lower().endswith((".html", ".htm"))
        and "__MACOSX/" not in info.filename
    ][:max_dosya]

    if not html_uyeler:
        return jsonify({"ok": False, "hata": "ZIP i?inde HTML/HTM dosyas? bulunamad?."}), 400

    # Proje icinde hazir LLM cikarim fonksiyonu varsa onu kullan
    llm_fn = None
    for cand in ("llm_ile_cikar", "cikarim_llm", "extract_with_llm"):
        if cand in globals() and callable(globals()[cand]):
            llm_fn = globals()[cand]
            break

    sonuclar = []
    basarili = 0
    for info in html_uyeler:
        dosya_adi = Path(info.filename).name
        try:
            html_metin = zf.read(info).decode("utf-8", errors="replace")
            if mod == "llm" and llm_fn is not None:
                cikti = llm_fn(html_metin, site=site)
                motor = "llm"
            else:
                # Guvenli fallback: mevcut kural/motor varsa onu kullan
                if "css_motor" in globals() and hasattr(css_motor, "uygula"):
                    kural_map = globals().get("SITELER_KURALLAR", {})
                    kural = kural_map.get(site, {}) if site else {}
                    cikti = css_motor.uygula(kural, html_metin)
                    motor = "css_fallback" if mod == "llm" else "css"
                else:
                    cikti = {"uyari": "LLM fonksiyonu ba?l? de?il; HTML al?nd?.", "uzunluk": len(html_metin)}
                    motor = "stub"

            sonuclar.append({
                "dosya": dosya_adi,
                "yol": info.filename,
                "durum": "ok",
                "motor": motor,
                "veri": cikti,
            })
            basarili += 1
        except Exception as e:
            sonuclar.append({
                "dosya": dosya_adi,
                "yol": info.filename,
                "durum": "hata",
                "hata": str(e),
            })

    return jsonify({
        "ok": True,
        "toplam": len(html_uyeler),
        "basarili": basarili,
        "hatali": len(html_uyeler) - basarili,
        "llm_bagli": llm_fn is not None,
        "sonuclar": sonuclar,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    print(f"Yüklenen layout sayısı: {len(KURALLAR)}")
    app.run(host="0.0.0.0", port=port, debug=debug)









@app.route("/api/rulelab/otomatik-cikar-toplu", methods=["POST"])
def api_rulelab_otomatik_cikar_toplu():
    import io, zipfile
    from flask import request, jsonify

    site_id = (request.form.get("site_id") or "").strip()
    files = request.files.getlist("files")
    if not files or all(not f.filename for f in files):
        return jsonify({"ok": False, "error": "En az bir HTML veya ZIP dosyasi yukleyin."}), 400

    items = []
    for f in files:
        name = f.filename or "isimsiz.html"
        low = name.lower()
        if low.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(f.read())) as zf:
                    for member in zf.namelist():
                        if member.endswith("/") or "__MACOSX" in member:
                            continue
                        if member.lower().endswith((".html", ".htm")):
                            items.append((member, zf.read(member).decode("utf-8", errors="ignore")))
            except Exception as exc:
                return jsonify({"ok": False, "error": f"ZIP okunamadi ({name}): {exc}"}), 400
        elif low.endswith((".html", ".htm")):
            items.append((name, f.read().decode("utf-8", errors="ignore")))

    if not items:
        return jsonify({"ok": False, "error": "Gecerli .html/.htm dosyasi bulunamadi."}), 400

    kurallar = kurallari_yukle() if "kurallari_yukle" in globals() else {}
    results, ok_count = [], 0

    for name, html_text in items:
        try:
            tespit = site_id or (_html_site_adi_bul(html_text, "") if "_html_site_adi_bul" in globals() else "")
            if "kural_ogren" in globals() and tespit not in kurallar:
                veri = kural_ogren(html_text)
            elif "sayfalari_oku" in globals():
                okunan = sayfalari_oku([(name, html_text)])
                veri = okunan[0][1] if okunan else {}
            else:
                veri = {"site": tespit, "karakter": len(html_text)}

            results.append({
                "dosya": name,
                "durum": "ok",
                "tespit_edilen_site": tespit,
                "veri": veri,
            })
            ok_count += 1
        except Exception as exc:
            results.append({
                "dosya": name,
                "durum": "error",
                "tespit_edilen_site": site_id,
                "hata": str(exc),
                "veri": None,
            })

    return jsonify({
        "ok": True,
        "toplam": len(items),
        "basarili": ok_count,
        "hatali": len(items) - ok_count,
        "sonuclar": results,
    })


@app.route("/api/auth/register", methods=["POST"])
def api_auth_register():
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    if len(username) < 3 or len(password) < 4:
        return jsonify({"ok": False, "error": "Kullanici adi en az 3, sifre en az 4 karakter olmali."}), 400
    try:
        create_user(username, password)
    except Exception:
        return jsonify({"ok": False, "error": "Bu kullanici adi zaten kayitli."}), 409
    return jsonify({"ok": True, "username": username.lower()})

@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    body = request.get_json(silent=True) or request.form
    user = verify_user(body.get("username") or "", body.get("password") or "")
    if not user:
        return jsonify({"ok": False, "error": "Kullanici adi veya sifre hatali."}), 401
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"ok": True, "user": user})

@app.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    session.clear()
    return jsonify({"ok": True})

@app.route("/api/auth/me", methods=["GET"])
def api_auth_me():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"authenticated": False, "user": None})
    return jsonify({"authenticated": True, "user": {"id": uid, "username": session.get("username")}})
