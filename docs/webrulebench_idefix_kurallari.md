# Idefix: WebRuleBench kural taslaklari (23 Aralik 2026)

Kaynak: rules/idefix_sabit_v1_pencere.json (elle yazilmis sabit kural). Burada CSS/XPath karsiliklari. Testle dogrulanacak.

| Alan | Kural | Dil |
|---|---|---|
| urun_adi | h1 | CSS |
| eski_fiyat | span.text-title-md.text-neutral-500 | CSS |
| sepette_indirim.deger | //span[contains(@class,'text-label-xs') and contains(.,'Sepette')] | XPath |
| kupon.kosul | //div[contains(@class,'text-purple-500')] | XPath |
| ucretsiz_kargo.kosul | //*[not(*) and contains(text(),'Kargo Bedava')] | XPath |
| kampanya_metni | span.text-left.line-clamp-2.text-label-xs.text-neutral-800 (birlestirme acik) | CSS |

Acik noktalar: fiyat alanlari (meta etiketinden okunuyordu), eski_fiyat'in indirimsiz sayfada davranisi, kupon "Alt Limit" metni.
