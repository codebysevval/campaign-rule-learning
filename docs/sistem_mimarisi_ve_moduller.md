# Sistem mimarisi ve modüller (M1–M7)

Durum: tasarım belgesi, 01.12.2026. **Kodlanmış modül yoktur** (aşağıdaki tabloda hepsi "Tasarlandı").
Bu belge Ilerleme Raporu 1'deki taslak çerçeveyi plandaki dosya adıyla genişletir; kodlama ilerledikçe durum sütunu güncellenir.

## Tasarım ilkesi

Normal çıkarım yolunda sayfa başına LLM çağrısı yapılmaz. LLM yalnızca kural öğrenme ve yeniden öğrenme anlarında devreye girer.
Çıkarım, öğrenilen CSS/XPath kurallarını ve Regex doğrulamasını uygulayan yerel bir kural motoruyla yapılır. Çıktı, `schemas/urun_kampanya.schema.json` (v1.0) şemasındaki JSON kaydıdır.

## Veri akışı

```
HTML + etiketler ─► [M1 Veri Yükleyici] ─► [M2 LLM Kural Öğrenici] ─► [M4 Kural Deposu]

[M4 Kural Deposu] ─► [M3 Yerel Kural Motoru] ─► [M5 Doğrulayıcı] ─► JSON çıktı ─► [M7 Değerlendirme]

[M5] ─ şüpheli ─► [M6 Onarım / Yeniden Öğrenme Yöneticisi]
                    ├─ Düzey 1: yerel yeniden arama / onarım (LLM yok) ─► [M4]
                    └─ Düzey 2: yeni örnekle LLM ile yeniden öğrenme ([M2]) ─► [M4]
```

## Modül tablosu

| Modül | Sorumluluk | Girdi → Çıktı | Bağımlılık | Durum | Hedef |
|---|---|---|---|---|---|
| M1 Veri Yükleyici | Yerel HTML'i okuma, DOM ağacı oluşturma, `data/meta.csv` ile eşleme | HTML + meta → DOM | `data/html/`, `meta.csv` | Tasarlandı | 18.12.2026 |
| M2 LLM Kural Öğrenici | Az sayıda örnekte kampanya metni, fiyat ve koşulların tespiti; DOM konumundan CSS/XPath üretimi; Regex önerisi | Örnek DOM + etiket → aday kurallar | M1, M4, LLM (12.12'de seçilecek) | Tasarlandı | 25.12.2026 |
| M3 Yerel Kural Motoru | Öğrenilen kuralları diğer sayfalara LLM çağrısı olmadan uygulama | DOM + kural seti → ham alan değerleri | M1, M4 | Tasarlandı | 18.12.2026 |
| M4 Kural Deposu | Kuralların sürümlü saklanması (kural kimliği, sürüm, öğrenildiği örnekler, başarı sayacı) | Kural seti ↔ JSON dosyası | — | Tasarlandı | 18.12.2026 |
| M5 Doğrulayıcı | Şema, Regex ve tutarlılık kontrolleri; şüpheli kural işaretleme (bkz. `hata_yonetimi_ve_kontroller.md`) | Ham çıktı → geçerli / şüpheli + neden kodu | M3, şema | Tasarlandı | Ocak 2027 (MVP) |
| M6 Onarım / Yeniden Öğrenme Yöneticisi | Yerel yeniden arama, gerekirse LLM ile yeniden öğrenme, çağrı bütçesi sınırı | Şüpheli kayıt → onarılmış kural / başarısız | M2, M4, M5 | Tasarlandı | Şubat–Mart 2027 |
| M7 Değerlendirme | Çıktıların elle etiketlenmiş referansla karşılaştırılması | Çıktı + etiket → alan bazında precision / recall / F1, destek sayısı, doğru fiyat oranı | etiketler, `split.json` | Tasarlandı | 18.12.2026 (ilk ölçüm) |

## Kodlama sırası

M1 → M3 → M4 + sabit kural baz yöntemi → M7 → M2 → M5/M6.

Gerekçe: önce yöntemlerden bağımsız olan veri yükleme ve kural uygulama ayağı kurulur; sabit kural baz yöntemiyle M7'den ilk ölçüm alınır (18.12). LLM bileşeni (M2) ölçüm düzeni hazır olduktan sonra eklenir (25.12), böylece sabit kural ve LLM yöntemi aynı değerlendirmeyle karşılaştırılır.

## Karşılaştırılacak yöntemler

Sabit CSS/XPath kuralı, sayfa başına LLM, örnekten öğrenilen kural ve hibrit yöntem. M1, M5 ve M7 ortak kullanılır; yöntemler yalnızca çıkarıcı katmanında ayrışır.

## Kural kaydı (taslak alanlar)

Kural kimliği, alan adı (ör. `guncel_fiyat`), tür (CSS / XPath / Regex), seçici veya desen, sürüm, öğrenildiği sayfalar, başarı ve hata sayacı, son güncelleme. Biçim M4 kodlanırken kesinleştirilecektir.

## Depoda bulunan yardımcı bileşenler (modül değildir)

| Dosya | Görev | Durum |
|---|---|---|
| `src/fiyat.py` | Türkçe fiyat ve yüzde metnini sayıya çevirme | Kodlandı, birim testli |
| `src/robots_kontrol.py` | robots.txt denetimi (joker karakter destekli) | Kodlandı, birim testli |
| `scripts/download_pages.py` | Sayfa indirme (robots denetimi, bekleme, 403/429'da durma, `meta.csv`) | Kodlandı; yerel sahte sunucuda denendi, gerçek siteyle denenmedi |
| `scripts/check_format.py` | Etiketleri şemaya ve mantık kurallarına göre denetleme | Kodlandı, örnek etiketle denendi |
| `scripts/check_labels.py` | Etiket dosyalarının eksiksizlik ve tutarlılık denetimi | Kodlandı, sahte etiketlerle denendi |

## Açık kararlar

- Fiyat ve indirim bilgisi sayfa kaynağında (sunucudan gelen HTML) bulunuyor mu, yoksa JavaScript ile mi yükleniyor? İlk gerçek indirmeden sonra netleşecek; JavaScript ile geliyorsa sayfanın render edilmiş hali gerekir ve M1 buna göre değişir.
- LLM seçimi (yerel açık model veya ticari model) ve ÇMF-AI-LAB erişimi: 12.12.2026.
- WebRuleBench ile puanlama (replay): 12.12.2026'daki kurulumdan sonra karar verilecek.
