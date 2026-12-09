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

## Henüz bakılmadı
urun_adi, indirim_yuzdesi, sepette_indirim.deger, kupon, ucretsiz_kargo, kampanya_metni, kampanya_kosullari.