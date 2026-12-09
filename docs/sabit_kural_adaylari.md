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
| urun_adi | h1 öğesinin metni (HTML karakterleri çözülmüş) | 6/6 |
| sepette_indirim.deger | span.text-left.line-clamp-2.text-label-xs.text-neutral-800 öğelerinden "Sepette" geçen ilki; yoksa "Sepette İndirim" (yalnızca var=true iken) | 4/4 |
| kampanya_metni | Aynı span öğelerinin metinleri sırayla " \| " ile birleştirilir | 6/6 |

## Kural yazılamayanlar (öğrenme sayfalarında destek yok)
indirim_yuzdesi ve kampanya_kosullari: p001–p006 etiketlerinde boş (0/6), bu yüzden kural yazılmadı. (50 sayfanın tümünde dolu sayfa sayısı: indirim_yuzdesi 2, kampanya_kosullari 0.)

## Açık sorular
- p006: kampanya_metni "Perfume Point Mağazasında İndirim" içerirken sepette_indirim.deger "Sepette İndirim". İki alanın etiketleme ölçütü tutarsız olabilir; etiketler gözden geçirilecek.
- Sayfada gömülü JSON var (ör. discountVendorPromotionTitle, discountPercentage). Ek kural türü olarak değerlendirilebilir.

## Sınırlama
Bu kurallar p001–p006 sayfalarına bakılarak yazıldı ve aynı sayfalarda ölçüldü (scripts/sabit_kural_baz.py, 11 alanda 6/6). Bu sonuç öğrenme kümesine uyumu gösterir, genellemeyi göstermez. Genelleme ölçümü test sayfalarında (18 Aralık) yapılacaktır.