# Etiketleme kılavuzu

Durum: ilk sürüm (01.12.2026). Şema v1.0'a ve proje kararlarına dayanır. Siteye özgü eksikler ve belirsizlikler ilk 3 sayfa birlikte etiketlendikten sonra **Ek: siteye özgü kurallar** bölümüne eklenecektir.

## Temel ilkeler

1. **Kaynak, indirilmiş HTML'dir.** Etiketi, `data/html/<tarih>/pNNN.html` dosyasını tarayıcıda açarak, orada gördüğüne bakarak yaz. İnternetteki canlı sayfaya bakma; fiyat ve kampanya değişmiş olabilir.
2. **Yalnızca sayfada yazılı olanı yaz.** Tahmin etme, hesaplama yapma, aklından bilgi ekleme.
3. **LLM kullanma ve LLM çıktısına bakma.** Etiketler, LLM'li yöntemi ölçmek için kullanılacak referans cevaplardır. Doldurma işini kendin yap.
4. **Çapraz etiketlemede** diğer kişinin etiketine bakma.
5. **Yalnızca ürünün kendi bölümüne bak.** "Benzer ürünler", "bunlara da bakın" gibi bölümlerdeki fiyat ve kampanyaları etikete katma.

## Üç durum: yok, var, bilmiyorum

| Durum | Nasıl yazılır |
|---|---|
| Sayfada **yok** (dikkatle baktım, gerçekten yok) | Nesne alanlarda `"var": false` ve diğer alanlar `null`. Düz alanlarda `null` |
| Sayfada **var** | Nesne alanlarda `"var": true` ve değerleri doldur |
| **Emin olamadım** / bulamadım | Nesne alanının kendisi `null` |

"Yok" ile "bilmiyorum" aynı şey değildir. İkincisi sistemin "bu alanı değerlendiremedi" durumunu ölçmek için ayrı tutulur.

## Alan alan kurallar

| Alan | Kural | Örnek |
|---|---|---|
| `urun_id` | Dosya adıyla aynı (`p021`). İskelette hazır gelir | `"p021"` |
| `url` | İskelette hazır gelir, değiştirme | |
| `urun_adi` | Sayfada görünen ürün adı, olduğu gibi | `"Logitech M240 Sessiz Mouse"` |
| `guncel_fiyat` | Sepete eklemeden önce ürün sayfasında görünen **ana satış fiyatı**. Sayı olarak yaz: nokta ondalık, binlik ayracı yok | `1199.9` |
| `para_birimi` | Büyük harf, üç harf | `"TRY"` |
| `eski_fiyat` | **Üstü çizili** fiyat. Yoksa `null` | `1499.0` |
| `indirim_yuzdesi` | Yalnızca tek başına duran bir yüzde rozeti varsa (ondalık olabilir). Cümle içindeki yüzde (örn. "Sepette %35 İndirim") buraya yazılmaz, sepette_indirim.deger içinde kalır (bkz. Ek). Yazmıyorsa `null`. Fiyatlardan hesaplama | `25.0` |
| `sepette_indirim` | Sayfada "sepette indirim / sepette X TL" gibi ifade varsa `var: true`. `deger`: yazan ifade. `nihai_fiyat`: sepette ödenecek fiyat **sayfada açıkça yazıyorsa** sayı, yazmıyorsa `null` | `{"var": true, "deger": "Sepette %10 indirim", "nihai_fiyat": 809.1}` |
| `kupon` | Ürün sayfasında tanımlı kupon varsa `var: true`, `kod` ve `kosul` yazan haliyle. Kod yazmıyorsa `kod: null` | `{"var": true, "kod": null, "kosul": "500 TL üzeri 50 TL kupon"}` |
| `ucretsiz_kargo` | Sayfada ücretsiz kargo ifadesi varsa `var: true`, `kosul` yazan haliyle. Koşul yoksa `null` | `{"var": true, "kosul": "300 TL ve üzeri siparişlerde"}` |
| `kampanya_metni` | Sayfadaki genel kampanya / promosyon ifadesi, yazıldığı gibi. Yoksa `null` | |
| `kampanya_kosullari` | **idefix için her zaman `null`** (bkz. Ek). Başka sitelerde: kampanyanın koşul metni (süre, sınır vb.), yazıldığı gibi. Yoksa `null` | |
| `kaynak` | İskelette hazır (`"yontem": "etiket"`), değiştirme | |

Sepette ödenecek fiyat, sayfada yalnızca sepete eklenince görünüyorsa **etikete yazma** (`nihai_fiyat: null`). Sepet ve ödeme sayfalarına bu proje kapsamında girilmez.

## Serbest metin alanları (kampanya_metni, kampanya_kosullari, deger, kosul, kod)

- Metni sayfada yazıldığı gibi **kopyala**; kendi cümlenle yeniden yazma.
- Baştaki ve sondaki boşlukları sil. Satır sonlarını tek boşluğa çevir.
- Aynı alanda birden fazla ifade varsa ` | ` (boşluk, dikey çizgi, boşluk) ile ayır.
- Değerlendirmede iki metin, **küçük harfe çevirip boşluk ve noktalamayı sadeleştirdikten sonra tam eşleşirse** aynı sayılır; ayrıca benzerlik eşiği kullanılabilir (ortak karar, `docs/etiket_uyumu.md` içinde yazılacak).

## Örnekler (biçim örneği, gerçek ürün değildir)

**1. Kampanyasız ürün:** `eski_fiyat: null`, `indirim_yuzdesi: null`, `sepette_indirim: {"var": false, "deger": null, "nihai_fiyat": null}`, `kupon: {"var": false, "kod": null, "kosul": null}`, `ucretsiz_kargo: {"var": false, "kosul": null}`, `kampanya_metni: null`.

**2. Üstü çizili fiyat ve yüzde var:** `eski_fiyat` ve `indirim_yuzdesi` dolu; sepette indirim, kupon ve kargo yoksa `var: false`.

**3. Emin olamadığın alan:** Örneğin kupon bölümü sayfada yarım yüklenmiş, görünmüyor. O zaman `"kupon": null` yaz ve notunu aşağıdaki "Belirsiz kayıtlar" listesine ekle. `"var": false` yazma.

## Etiketledikten sonra

1. `py scripts\check_format.py data\labels\p021.json` (şemaya ve mantık kurallarına uygunluk)
2. `py scripts\check_labels.py --aralik p011-p030` (eksik veya doldurulmamış alan)
3. Hata varsa düzelt, sonra commit'le. Doldurulmamış iskeletleri commit'leme.

## Belirsiz kayıtlar

Etiketlerken emin olamadığın ve `null` bıraktığın yerleri buraya yaz (`pNNN`, alan, neden).

## Ek: siteye özgü kurallar (idefix)

Kararlar 01.12.2026'da p001–p010 etiketlenirken alındı. Bu Ek, yukarıdaki tablo ve örneklerle çeliştiği yerde geçerlidir. Kaynak, tarayıcıdan "Web sayfası, tamamlandı" ile kaydedilen HTML'dir. Betikle indirilen ham HTML'de kampanya, kupon ve kargo bölümü yoktur (JavaScript sonradan doldurur).

### Fiyat alanları
- guncel_fiyat: sepette indirim uygulanmamış satış fiyatı. "Sepette İndirim" başlığı varsa altındaki iki fiyattan yüksek olanı, başlık yoksa sayfadaki tek satış fiyatı.
- sepette_indirim.nihai_fiyat: "Sepette İndirim" başlığı altındaki düşük fiyat. Başlık yoksa sepette_indirim.var false, diğer alanlar null.
- eski_fiyat: sepette indiriminden bağımsız, üstü çizili fiyat. Yoksa null.
- indirim_yuzdesi: yalnızca tek başına duran bir yüzde rozeti varsa. Cümle içinde geçen yüzde (örn. "Sepette %35 İndirim") sepette_indirim.deger alanına yazılır. Yoksa null.
- Grup Alışverişi: ana fiyat satırındaki büyük fiyat guncel_fiyat, üstü çizili fiyat eski_fiyat sayılır. Grup Alışverişi ayrıca kampanya olarak yazılmaz.

### Kampanya alanları
- sepette_indirim.deger: "Ürünün Kampanyaları" kutusundaki sepette indirim satırları, birden fazlaysa " | " ile. Kutuda yüzde yazan satır yoksa "Sepette İndirim" başlığı yazılır.
- ucretsiz_kargo.kosul: kutudaki kargo bedava satırı. Yoksa var false.
- kampanya_metni: kutudaki satırların tamamı " | " ile. Mağazaya özel kampanyalar (örn. "Perfume Point Mağazasında İndirim") buraya girer.
- kampanya_kosullari: null.
- kupon: "Kuponlar" bölümündeki tüm kartlar (kaydırma okları olabilir). kod null. kosul: "tutar Alt Limit: tutar", kartlar " | " ile. "Son N gün" yazılmaz (her gün değişen geri sayım).

### Etikete girmeyenler
"Kazancını gör" tutarı, taksit ve alışveriş kredisi satırları, puan / Premium / hediye promosyonları, Premium avantaj listesindeki "Ücretsiz Kargo", satıcının minimum sepet tutarı, teslimat tarihi, "Ürün Koruma Ek Hizmetleri", "Diğer Satıcılar" bölümü, benzer ürün kartları.

### Yazım ve araçlar
- urun_adi: başlıktaki marka ve model satırları boşlukla birleştirilir. Kopyalanan metinde görünmez karakter olabilir, temizlenir. Ürün adında " işareti varsa JSON'da \" yazılır.
- Sayfa özeti: py scripts\sayfa_ozet.py pNNN --klasor data\html\2026-12-01-tarayici --urun
- Alanları yazıp kontrol etmek: py scripts\etiket_yaz.py pNNN yama.json