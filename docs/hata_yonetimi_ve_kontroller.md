# Hata yönetimi ve son kontroller

Durum: tasarım belgesi, 01.12.2026. **Henüz kodlanmamıştır** (M5 ve M6, bkz. `sistem_mimarisi_ve_moduller.md`).
Eşik değerleri başlangıç değerleridir; doğrulama kümesinde ayarlanacaktır.

## Temel zorluk

Meşru boşluk (üründe gerçekten kampanya yok) ile kural hatasının (kampanya var, kural bulamadı) ayrılması gerekir.
Bu yüzden çıktıda üç durum ayrı tutulur (şema v1.0):

| Durum | Gösterim |
|---|---|
| Öğe sayfada yok (kontrol edildi) | nesne alanlarda `"var": false`, düz alanlarda `null` |
| Öğe var | `"var": true` ve değer alanları dolu |
| Değerlendirilemedi / belirsiz | nesne alanının kendisi `null`; `cikarim_durumu` içinde `"bulunamadi"` veya `"belirsiz"` |

Sepet fiyatı sayfada açıkça yazmıyorsa `nihai_fiyat` hesaplanmaz, `null` bırakılır.

## Hata kodları ve şüpheli kural koşulları

| Kod | Durum | Tespit ölçütü (başlangıç) |
|---|---|---|
| `E_BOS` | Boş sonuç | Zorunlu alan (ürün adı, güncel fiyat) boş; ya da ürün kapsayıcısında kampanya ipucu varken kampanya alanları boş |
| `E_EKSIK` | Eksik alan | Daha önce başarıyla çıkarılan bir alan bu sayfada kayıp; zorunlu alan eksik |
| `E_BICIM` | Regex / biçim hatası | Fiyat Regex'i, yüzde Regex'i, para birimi veya tarih biçimi uyuşmuyor |
| `E_TUTARSIZ` | Tutarsızlık | Eski fiyat ≤ güncel fiyat; yüzde ile fiyatlardan hesaplanan yüzde arasında 2 puandan fazla fark; `"var": true` iken değer `null` |
| `E_SEMA` | Şema ihlali | Çıktı JSON Schema'ya uymuyor |
| `E_SABLON` | DOM / şablon değişimi | Son 5 sayfada kural başarı oranı %80 eşiğinin altına düştü veya seçici sayfada hiç eşleşmiyor |

## Sayfa ipucu araması

Kampanya ipuçları ("indirim", "kupon", "ücretsiz kargo", yüzde ifadesi, üstü çizili fiyat öğesi vb.) **yalnızca ürün kapsayıcısı içinde** aranır.
Neden: "benzer ürünler", "sizin için seçtiklerimiz" gibi bölümlerde başka ürünlerin kampanya ifadeleri bulunur; bunlar yanlış alarm üretir.
Ürün kapsayıcısının seçicisi `docs/02_sayfa_yapisi_formu.md` içindeki gerçek seçicilerden alınacaktır (şu an boş).

## Onarım ve yeniden öğrenme akışı

1. **Çalıştır ve doğrula (M3 → M5).** Hata yoksa çıktı kabul edilir, kuralın başarı sayacı güncellenir.
2. **Şüpheli işaretleme.** Kayıt ve kural "şüpheli" işaretlenir, neden kodu günlüğe yazılır.
3. **Düzey 1: yerel yeniden arama / onarım (LLM çağrısı yok).** Seçicinin gevşetilmiş varyantları (üst/alt düğüm, sınıf adı yerine metin ve öznitelik tabanlı arama), JSON-LD veya gömülü JSON üzerinden yedek okuma, Regex'in sayfa metninde taranması. Sonuç M5'ten yeniden geçirilir; geçerliyse aday kural olarak M4'e kaydedilir.
4. **Düzey 2: LLM ile yeniden öğrenme.** Düzey 1 başarısızsa hatalı sayfa (gerekirse birkaç başarılı sayfayla) yeni örnek olarak M2'ye verilir. Aday kural, etiketli sayfalarda gerileme testinden geçer; önceden doğru çıkan sayfaları bozmuyorsa M4'e yeni sürüm olarak yazılır, eski sürüm geri dönüş için saklanır.
5. **Bütçe ve durdurma.** Bir kural için en fazla 3 LLM çağrısı (başlangıç değeri). Başarısız olursa kayıt "manuel inceleme" kuyruğuna alınır; ilgili alanlar `null`, `cikarim_durumu` `"bulunamadi"` bırakılır; hatalı değer üretilmez.
6. **Kayıt.** Her olay (neden kodu, uygulanan düzey, sonuç, LLM çağrı sayısı) günlüğe yazılır; değerlendirmede LLM çağrı sayısı, maliyet ve değişiklik tespit başarısı bu günlükten ölçülür.

## Son kontroller

- Çıktının JSON Schema ile doğrulanması (`scripts/check_format.py` etiketler için bunu zaten yapar).
- Alan tipleri ve para biriminin kontrolü; var / null kurallarının tutarlılık denetimi.
- Yinelenen kayıt kontrolü; kural sürümünün çıktıya yazılması (`kaynak.kural_surumu`).
- Etiket dosyalarının eksiksizlik denetimi (`scripts/check_labels.py`).

## Ölçüm planı (henüz ölçüm yoktur)

- İpucu tabanlı şüpheli tespitinin precision ve recall değeri, elle etiketlerden ölçülecek (25.12.2026 hedefi, M2 ile birlikte).
- Eşikler (2 puan, 5 sayfa, %80, çağrı bütçesi 3) doğrulama kümesinde ayarlanacak; test sayfaları eşik ayarı için kullanılmaz.
- Şablon değişikliğini tespit başarısı için sentetik değişiklikler (sınıf adı değiştirme, sarmalayıcı `div` ekleme, kampanya bloğunu taşıma) ayrıca üretilecek.
