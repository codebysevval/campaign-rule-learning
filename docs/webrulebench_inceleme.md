# WebRuleBench incelemesi (7 Aralık 2026)

Sürüm: 1.1.5 (yerel demo, localhost:5002). İnceleyen: Şevval Özer.

## Arayüz akışı (6 adım)
1. Data Collection  2. Templates & Prompts  3. Annotation  4. Ground Truth Approval  5. LLM Evaluation  6. Reports & Export

## Şablon (Templates & Prompts)
- Hazır şablonlar: article, listing, product (Product Page: 7 alan, 2 zorunlu).
- Alan ayarları: ad, etiket, açıklama (prompt ipucu), tip, metrik, zorunlu, merge.
- Metrikler: rouge, exact_match, jaccard. Tipler: text, date, price, list, url, image.
- Alan açıklaması doğrudan prompta girer.

## Otomatik prompt (Product Page, CSS)
- LLM HTML iskeletini görür: etiket, class, id, başlıklar ve kısa metin ipuçları. Uzun metinler kısaltılır; link, görsel adresi ve stil silinir.
- Her alan için tek CSS seçici ister; alan yoksa null. Çıktı yalnızca JSON.
- Eklenmiş promptlar: legacy v1, Detailed rules (css, xpath, regex). "Copy -> new prompt" ile kendi varyantımız oluşturulabilir.

## Bizim projeye etkisi (varsayım, denenmedi)
- Şablon alanları düz (alan başına tek değer). Şemamızdaki iç içe alanlar (kupon, sepette_indirim) düz alanlara bölünebilir. Karar Elif ile verilecek.
- İskelet ham HTML'den çıkarsa idefix kupon/kargo kutusu görünmez (p001'de ham HTML'de yok). Kaydedilmiş HTML kullanımı denenecek.

## Henüz yapılmadı
- Kampanya şablonu oluşturma (Elif, 8 Aralık).
- Sayfa yükleme, etiketleme ve ölçüm adımlarının denenmesi.
- LLM sağlayıcısı seçimi ve ÇMF-AI-LAB erişimi (hocaya soru).