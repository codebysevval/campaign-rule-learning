# Zamansal veri: haftalık yeniden indirme düzeni

Kampanyalar zamanla başlar, değişir ve biter. Aynı ürün sayfasının farklı haftalardaki hali, kural öğrenme yaklaşımını
"sayfa yapısı veya içerik değiştiğinde ne olur?" sorusuyla sınamamızı sağlar. Bu belge, indirme takvimini ve kayıt düzenini tanımlar.

> Durum: öneri taslağı. Elifnur Görmez ile teyit edilecek; gerekirse danışmanla konuşulacak.

## Takvim

| Hafta | Tarih | Amaç |
|---|---|---|
| Hafta-0 | 01.12.2026 (plan: 30.11; bir gün kaydı) | Ana veri kümesi ve zamansal verinin ilk anlık görüntüsü. Elle etiketleme bu sürüm üzerinden yapılır. |
| Hafta-1 | 07.12.2026 | Yeniden indirme |
| Hafta-2 | 14.12.2026 | Yeniden indirme |
| Hafta-3 | 21.12.2026 | Yeniden indirme |

Her indirme aynı 50 bağlantıyı (p001–p050, data/urun_listesi.csv) kullanır; klasör adı indirme tarihidir ve haftalık indirmeler her Pazartesi yapılır. Saat farkı sonuçları etkileyebileceğinden indirmeler mümkünse günün aynı saatinde yapılır.

## Dosya düzeni

```
data/html/2026-12-01/p001.html ... p050.html
data/html/2026-12-07/p001.html ...
data/meta.csv
```

`data/html/` Git'e girmez (`.gitignore`). Ham HTML paylaşılmaz; yalnızca `data/meta.csv` ve etiketler depoya alınır.

`data/meta.csv` sütunları: `urun_id, url, klasor, indirme_zamani, http_durum, dosya, sha256, boyut, fiyat_ipucu, not`

- `indirme_zamani`: ISO 8601 (örn. 2026-12-01T14:05:00+03:00)
- `http_durum`: 200 dışındakiler (404, 403, yönlendirme) olduğu gibi kaydedilir; sayfa kaybolduysa bu da bir bulgudur.
- `sha256`: dosya içeriğinin özeti. Haftalar arasında sayfanın değişip değişmediğini hızlıca gösterir.

## Etiketleme ve kullanım

- **Elle etiket yalnızca Hafta-0 için hazırlanır** (`data/labels/pNNN.json`). Etiketler Hafta-0 HTML'ine aittir.
- Hafta-1…3 sayfaları etiketlenmez. Bunlar şu analizlerde kullanılır:
  - Öğrenilen kuralın yeni haftada hâlâ sonuç verip vermediği (çalışabilirlik oranı).
  - Şüpheli kural tespitinin (E_BOS, E_EKSIK, E_SABLON) tetiklenme sayısı.
  - Hangi alanların (fiyat, indirim, kupon, kargo) haftalar arasında değiştiği (sha256 ve alan karşılaştırması).
- Haftalık sayfalarda doğruluk (precision/recall) iddia edilmez; referans etiket olmadan bu hesaplanamaz. Gerekirse küçük bir alt küme için ayrıca etiketlenir ve bu açıkça belirtilir.
- Sentetik şablon değişiklikleri (Hafta-0 HTML'inde sınıf adı değiştirme vb.) gerçek haftalık değişimlerden ayrı raporlanır.

## Erişim kuralları (her indirmede aynı)

- İstekler arasında 2–3 sn bekleme, tek seferde tek istek.
- Kimliği belirten `User-Agent` (proje e-postası ile).
- Her URL indirilmeden önce robots.txt kuralıyla programatik olarak denetlenir.
- Giriş, sepet, ödeme ve arama yollarına istek yapılmaz.
- Kişisel veri (kullanıcı yorumları vb.) saklanmaz.

## Riskler

- Ürün kaldırılabilir veya sayfa yapısı değişebilir (404, yönlendirme): kayıtta `http_durum` ile işaretlenir, sonuçlara dahil edilmez.
- Kampanya çeşitliliği haftadan haftaya azalabilir: Hafta-0'da dört kategori dengeli seçildiği için temel veri korunur.
