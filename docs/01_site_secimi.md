# Site seçimi (29.11.2026)

**Karar:** Ana site **idefix.com**, yedek site **dr.com.tr** (D&R). Aday olarak bkmkitap.com da incelendi.

> Bu belge bir taslaktır. [ ] ile işaretli alanlar, ikimizin yaptığı kontrollerin gerçek sonucuyla doldurulmalıdır.
> robots.txt kopyaları `docs/izin/` altındadır.

## 1. robots.txt incelemesi (29.11.2026 tarihli kopyalar)

| Konu | idefix.com | dr.com.tr | bkmkitap.com |
|---|---|---|---|
| Crawl-delay | Yok | Yok | Yok |
| Yapay zekâ sinyali | `ai-train=no, search=yes, ai-input=yes` | Yok | `search=yes, ai-train=no, use=reference` + AB 2019/790 md. 4 hak saklama notu |
| Ürün sayfaları | Yasaklanmamış; liste/kategori sayfaları (`*-l-<rakam>`) çoğunlukla yasak | Yasaklanmamış | `Allow: /` |
| Yasak yollar | Arama, sepet, ödeme, hesap, sıralama/filtre parametreleri, `*/degerlendirmeler`, `*/detay` | Hesap, sepet, ödeme, arama, `?SortOrder=` | Üyelik, sipariş yolları; Python ve Wget istemcileri tamamen yasak |
| Site haritası | products.xml dahil | products.xml dahil | sitemap.xml |

**Not:** robots.txt izin belgesi değildir; kullanım koşulları ayrıca kontrol edilir (bkz. Bölüm 2).

## 2. Kullanım şartları

| Site | İncelenen sayfa (URL) | Tarih | Otomatik veri toplamayı yasaklayan madde var mı? | Not |
|---|---|---|---|---|
| idefix.com | [ ] | [ ] | [E / H] | [ ] |
| dr.com.tr | [ ] | [ ] | [E / H] | [ ] |
| bkmkitap.com | [ ] | [ ] | [E / H] | [ ] |

Ekran görüntüleri ve kopyalar `docs/izin/` altına eklenecek.

## 3. Altı ölçüt (idefix.com için, sonra yedek için)

| Ölçüt | idefix.com | dr.com.tr |
|---|---|---|
| robots.txt uygun | [E / H] | [E / H] |
| Kullanım şartları uygun | [E / H] | [E / H] |
| Tutarlı ürün sayfası şablonu | [ ] | [ ] |
| Sunucu taraflı HTML (fiyat sayfa kaynağında görünüyor) | [ ] | [ ] |
| En az 50 ürün sayfası, en az 4 kategori | [ ] | [ ] |
| Seyrek öğeler (kupon / sepette indirim / ücretsiz kargo) yeterince görünüyor | [ ] | [ ] |

## 4. Seçim gerekçesi

- idefix.com, robots.txt'inde `ai-input=yes` ile sayfa içeriğinin yapay zekâ modeline girdi olarak verilmesine açıkça izin veren tek adaydır. `ai-train=no` kısıtı projeyi etkilemez, çünkü model eğitimi veya ince ayar yapılmayacaktır; LLM yalnızca kural üretimi için girdi olarak kullanılacaktır.
- dr.com.tr en sade robots.txt'e sahiptir ve yapay zekâ kullanımı hakkında kısıt içermez; bu yüzden yedek olarak seçildi.
- bkmkitap.com; `ai-train=no`, hak saklama notu ve Python/Wget istemci yasakları nedeniyle seçilmedi.
- Seçim, Bölüm 2 ve 3'teki kontroller tamamlanınca kesinleşir. idefix.com bu kontrolleri geçmezse dr.com.tr ana site olur.

## 5. Erişim önlemleri

- İstekler arasında en az 2–3 saniye bekleme, düşük eşzamanlılık.
- Kendini tanıtan bir `USER_AGENT` (proje adı ve iletişim adresi).
- Ürün bağlantıları site haritasından (products.xml) alınır; kategori sayfaları gezilmez.
- Yalnızca herkese açık ürün sayfaları indirilir; giriş, sepet, ödeme ve yorum alanları kullanılmaz; kişisel veri saklanmaz.
- Ham HTML herkese açık depoya yüklenmez (`data/html/` .gitignore'dadır).
- 403 veya 429 yanıtında indirme durdurulur.

## 6. Doğrulama

- Seçilen sitenin adresi tarayıcıda açılarak doğrulandı mı: [E / H]
- Seyrek öğe gözlemi: [ ]


## Güncelleme (2 Aralık 2026): §2, §3 ve §6 sonuçları
Bu bölüm, yukarıdaki yer tutucuların yerine geçer.

**§2 Kullanım şartları:** idefix için belirsiz (Madde 6 geniş, otomatik erişim açıkça yasaklanmıyor). dr.com.tr için site kullanım şartları bulunamadı. İki site aynı şirkete ait. Ayrıntı: docs/izin/kayit.md

**§3 Altı ölçüt:**
- Sunucu taraflı HTML: KISMEN. Fiyat ham HTML içinde görünüyor (p001: fiyat ifadesi 2 kez). Kupon (Alt Limit) ve kargo (Kargo Bedava) ifadeleri ham HTML içinde yok (p001: 0), kutu JavaScript ile yükleniyor. Etiketleme için tarayıcıda kaydedilmiş HTML kullanıldı. Kontrol yalnızca p001 üzerinde yapıldı.
- Örneklem: 50 sayfa, 4 ürün grubu (evet).
- Kampanya öğeleri 50 sayfada: sepette indirim 33, kupon 48, ücretsiz kargo 43, eski fiyat 3, indirim yüzdesi 2. Son iki alan çok seyrek.

**§6 Doğrulama:** Etiketler ve sayıları docs/alan_istatistigi.md içinde.