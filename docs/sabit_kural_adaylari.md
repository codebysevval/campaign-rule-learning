# Sabit kural adayları (9 Aralık 2026)

Kaynak: yalnızca öğrenme sayfaları p001–p006 (data/html/2026-12-01-tarayici). Test sayfalarına (p007–p050) bakılmadı. Kurallar bu sayfaların etiketleriyle karşılaştırıldı.

## Doğrulananlar (p001–p006 etiketleriyle)

| Alan | Kural | Eşleşme |
|---|---|---|
| guncel_fiyat | meta[property="og:price:amount"], özniteliği content | 6/6 |
| sepette_indirim.var | og:price:sale_price değeri og:price:amount değerinden küçükse true, eşitse false | 6/6 |
| sepette_indirim.nihai_fiyat | meta[property="og:price:sale_price"], özniteliği content (yalnızca var=true iken) | 4/4 |
| eski_fiyat | span.text-title-md.text-neutral-500 metni; og:price:amount ile aynıysa veya span yoksa null | 6/6 (eski fiyatlı sayfa: yalnızca p005) |

## Notlar
- Alan başına destek çok düşük (eski_fiyat: öğrenme sayfalarında 1 örnek). Sonuçlar destek sayısıyla birlikte verilmeli.
- Meta kuralları kararlı ama WebRuleBench alan değerini öğenin metninden okur; meta etiketinin değeri content özniteliğinde. Bu kurallar WebRuleBench'te puanlanamayabilir, kendi kural motorumuzda öznitelik okuma gerekir.
- eski_fiyat kuralı Tailwind class adlarına dayanır; site tasarımı değişince bozulması beklenir (baz yöntem için kabul edilebilir).
- "Sepette İndirim" yazısının sayfada bulunması indirimin varlığını göstermez (p004 ve p005'te yazı var, indirim yok); varlık ölçütü olarak kullanılmadı.

## Doğrulananlar (devam)

| Alan | Kural | Eşleşme |
|---|---|---|
| kupon.var, kupon.kosul | Sayfadaki her "Alt Limit:" kutusu için tutar (XPath: //div[contains(text(),'Alt Limit')]/preceding-sibling::div[1]/div[1]) + " Alt Limit: " + alt limit metni (kutudaki span); kuponlar " | " ile birleştirilir; kutu yoksa var=false | 6/6 (p003'te 3 kupon) |
| kupon.kod | null (öğrenme sayfalarında kupon kodu yok) | 6/6, destek 0 |
| ucretsiz_kargo | //*[contains(text(),'Kargo Bedava')] metni varsa var=true ve kosul=metin, yoksa var=false | 6/6 (kargosuz sayfa: yalnızca p003) |

Not: Öğrenme sayfalarının hepsinde kupon var; kuponsuz sayfa örneği yok, bu yüzden kupon.var=false davranışı bu sayfalarla sınanamadı.

## Henüz bakılmadı
urun_adi, indirim_yuzdesi, sepette_indirim.deger, kampanya_metni, kampanya_kosullari.