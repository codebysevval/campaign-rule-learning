# Devir notu (Elif için): projenin bugünkü durumu

Son güncelleme: 24 Aralık 2026. Bu not, depoya ve projeye ilk kez bakan birinin sormayacağı hâle gelmesi için yazıldı. Eksik kalan veya bilmediğimiz yerler "Bilinmeyenler" bölümünde açıkça yazılıdır.

## 1. Proje
E-ticaret ürün sayfalarından kampanya ve promosyon bilgisini çıkarmak. Büyük dil modeli (LLM) bir sitenin birkaç örnek sayfasından alan başına kural (CSS/XPath/regex) üretir. Bu kural yerel olarak tüm sayfalara LLM çağrısı olmadan uygulanır. Kural bozulursa doğrulama bunu yakalar, önce yerel onarım, sonra LLM ile yeniden öğrenme denenir.
Danışman: Prof. Dr. Erdinç Uzun. Teslim: 1 Ocak 2027 (rapor ve poster). Sunum: 13 Ocak 2027.

## 2. Karşılaştırılan dört yöntem
1. Sabit kural (elle yazılmış CSS/XPath/regex).
2. Sayfa başına LLM (her sayfa için model çağrısı).
3. Örnekten öğrenilen kural (k = 1, 3, 5 örnek sayfa).
4. Hibrit (öğrenilen kural + doğrulama + yeniden öğrenme).

## 3. Çıkarılan 11 alan
guncel_fiyat, urun_adi, eski_fiyat, sepette_indirim.var, sepette_indirim.deger, sepette_indirim.nihai_fiyat, kupon.var, kupon.kosul, ucretsiz_kargo.var, ucretsiz_kargo.kosul, kampanya_metni.
Etiket ve alan kuralları: `docs/etiket_kurallari.md`.

## 4. Ölçüm kuralları (bunlara uyulmazsa sonuç geçersiz sayılır)
- Öğrenme sayfaları: p001–p006. Test sayfaları: p007 ve sonrası. Test sayfalarına yalnızca `--test-onay` ile ve bir kez bakılır.
- Eşikler (tolerans, pencere, yüzde) öğrenme ve doğrulama sayfalarında ayarlanır, test sayfalarında değil.
- Sabit kuralın öğrenme sayfalarındaki sonucu (hepsi 1,0) gerçek başarı değildir (aynı sayfalarda ölçüm). Raporda başarı olarak sunulmaz.
- Her alan ayrı raporlanır, yanında var/yok destek sayısı yazılır. Alanlar ortalanmaz.
- Ölçülmeyen şey için kazanım yazılmaz.

## 5. Veri
- Idefix: 50 ürün sayfası (p001–p050), gerçek tarayıcıda "Web Sayfası, Tamamı" olarak kaydedildi. Ham HTTP ile alınan sayfada JavaScript ile gelen kupon, sepette ve kargo içeriği eksik kalıyor (örnek: p015, ham yaklaşık 675 KB, tarayıcı kaydı yaklaşık 1,3 MB).
- Idefix etiketleri: `data/labels/p001–p050.json`. Etiketler canlı siteden değil, kaydedilen HTML'den okundu. `python scripts\etiket_html_kontrol.py` 50 sayfanın hepsinin uyumlu olduğunu gösteriyor.
- Diğer 19 site: `docs/site_listesi.md`. Etiketleme artık WebRuleBench üzerinde (ADYS), site başına kural olarak yapılıyor: `docs/webrulebench_calisma_akisi.md`.

## 6. Depo yapısı (bildiğimiz kadarıyla)
- `data/html/`: kaydedilmiş sayfalar (tarihli klasörler). `data/labels/`: etiketler. `data/urun_listesi.csv`: 50 ürün.
- `rules/idefix_sabit_v1_pencere.json`: idefix sabit kural.
- `results/`: ölçüm çıktıları (ör. `degerlendirme_idefix_sabit_v1_pencere.json`).
- `scripts/`: `degerlendir.py`, `etiket_html_kontrol.py`, `etiket_html_fiyat.py`, `etiket_uyumu.py` ve 17 Aralık düzeltme betikleri.
- `src/`: `html_temizle.py` (HTML temizleyici), `fiyat.py` (`parse_fiyat`, `parse_yuzde`), `dogrulama.py`, `yeniden_ogren.py`.
- `docs/`: bu not, site listesi, etiket kuralları, WebRuleBench akışı, karar günlüğü, SSS, izinler (`docs/izin/`).

## 7. Durum
| İş | Durum |
|---|---|
| İdefix 50 sayfa ve etiket | Tamam |
| Etiket kuralları birleştirildi | Tamam |
| Sabit kural, idefix, öğrenme sayfalarında | Ölçüldü (gerçek başarı değil) |
| Sabit kural, idefix test sayfalarında | Yapılmadı |
| LLM ile kural öğrenme döngüsü | Hiç çalıştırılmadı (`prompts/istem_k3.txt` hazır) |
| Sayfa başına LLM yöntemi | Yapılmadı |
| Doğrulama ve yeniden öğrenme | İskelet ve testler yazıldı, gerçek motora bağlanmadı |
| 19 yeni site | Başlamadı |
| robots.txt kopyaları | 16 site indirildi, 6 site (403) elle kaydedilecek |

## 8. Bilinmeyenler
- WebRuleBench'in kendi sayfa indirmesinin JavaScript içeriğini (kupon, sepette, kargo) getirip getirmediği.
- WebRuleBench'ten doğru kümenin sayfa başına dışa aktarma biçimi.
- Özel şablonu (11 alan) sunucuya kimin ve nasıl ekleyeceği.
- `rules/idefix_llm_k3.json` geçerli bir JSON değil (eski metin içeriyor), kullanılmıyor.

## 9. Erişim
WebRuleBench: https://adys.nku.edu.tr/eu/WebRuleBench/ (ADYS oturumu) veya `?token=1` ile hocanın verdiği token. Token ve şifreler depoya yazılmaz.
