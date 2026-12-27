# Idefix ölçüm sonuçları (27 Aralık 2026)

Veri: idefix, 50 sayfa. Öğrenme sayfaları p001–p006, test sayfaları p007–p050 (44 sayfa). Test sayfalarına tek sefer dokunuldu. Model: gemini-3.5-flash-lite. Tüm sayılar tek koşudur, LLM çıktısı koşudan koşuya değişebilir.

## 1. Test sayfalarında yöntem karşılaştırması (p007–p050)

| Yöntem | P | R | Toplam F1 | LLM çağrısı |
|---|---|---|---|---|
| Sabit kural (elle yazılmış) | 0,833 | 0,819 | **0,826** | 0 |
| Hibrit (k=3, öğrenilen kural + doğrulama + yeniden öğrenme) | 0,786 | 0,771 | 0,778 | öğrenmede 3, test sayfalarında 0 |
| Tek atış (k=3, öğrenilen kural) | 0,702 | 0,655 | 0,678 | öğrenmede 1, test sayfalarında 0 |
| Sayfa başına LLM | 0,647 | 0,642 | 0,644 | 44 (122,6 sn, 352.417 giriş / 9.263 çıkış token) |

## 2. Alan bazında F1 (test, destek = etiketi dolu sayfa sayısı)

| Alan (destek) | Sabit | Tek atış k=3 | Hibrit k=3 | Sayfa başına LLM |
|---|---|---|---|---|
| guncel_fiyat (44) | 1,00 | 1,00 | 1,00 | 1,00 |
| urun_adi (44) | 0,95 | 0,70 | 0,70 | 0,75 |
| eski_fiyat (3) | 0,00 | 0,04 | 0,00 | 0,50 |
| sepette_indirim.var (26) | 1,00 | 0,32 | 1,00 | 1,00 |
| sepette_indirim.deger (26) | 0,27 | 0,13 | 0,16 | 0,00 |
| sepette_indirim.nihai_fiyat (26) | 1,00 | 0,32 | 1,00 | 1,00 |
| kupon.var (42) | 0,94 | 0,94 | 0,94 | 0,94 |
| kupon.kosul (42) | 0,72 | 0,72 | 0,72 | 0,00 |
| ucretsiz_kargo.var (38) | 0,97 | 0,97 | 0,97 | 0,91 |
| ucretsiz_kargo.kosul (38) | 0,89 | 0,89 | 0,89 | 0,63 |
| kampanya_metni (42) | 0,46 | 0,36 | 0,36 | 0,22 |

## 3. Öğrenme sayfalarında k etkisi (sadece öğrenme sayfaları, gerçek başarı değildir)

Örnek sayfalar p001..pk, kalan öğrenme sayfaları "ayrılan" olarak etiketsiz doğrulama için kullanıldı. F1 değerleri ayrılan sayfalardandır.

| k | Tek atış F1 | Hibrit F1 | Hibrit LLM çağrısı |
|---|---|---|---|
| 1 | 0,874 | 0,879 | 3 |
| 3 | 0,898 | 0,960 | 3 |
| 5 | geçerli kural çıkmadı | 0,737 | 3 |

Test ölçümü yalnızca k=3 için yapıldı. k=3, öğrenme sayfalarındaki sonuca göre seçildi.

## 4. Bulgular

- Hibrit yöntem, tek atıştan ve sayfa başına LLM'den daha yüksek F1 aldı (0,778 > 0,678 > 0,644). Fark en çok sepette indirim alanlarından geldi (var ve nihai_fiyat: 0,32 → 1,00): doğrulama aşaması tek atışın kaçırdığı durumu yakaladı ve yeniden öğrenmede düzeldi.
- Hibrit yöntem elle yazılan sabit kuralı geçemedi (0,778 < 0,826). Fark çoğunlukla urun_adi alanından (0,70 / 0,95).
- Sayfa başına LLM, düz alanlarda (guncel_fiyat, sepette var/nihai) iyi, ama metin alanlarını özetliyor: kupon.kosul 0,00, kampanya_metni 0,22. Etiketler sayfadaki metni birebir istiyor, kurallar bu biçimi kopyalayabiliyor.
- Maliyet: sayfa başına LLM her test sayfası için bir çağrı yaptı (44). Kural yönteminde LLM yalnızca öğrenmede kullanıldı (1–3 çağrı), uygulama çağrısızdır.

## 5. Sınırlılıklar

- Tek site (idefix), tek koşu, tek model. LLM çıktısı koşudan koşuya değişir (örneğin k=3 tek atışın bir koşusu geçersiz biçimde döndü).
- Küçük örnek: 44 test sayfası. eski_fiyat testte yalnızca 3 sayfada dolu, bu alanın puanı güvenilir değil.
- p002 urun_adi etiketi ("D's Damat Ds Damat ...") sayfadaki başlıkla tutarsız görünüyor, 3 yeniden öğrenme denemesinde de düzeltilemedi.
- sepette_indirim.deger ve kampanya_metni uzun, birebir metin gerektirdiği için tüm yöntemlerde düşük.
- Sabit kuralın test sayfalarına bakılarak yazılmadığı varsayılıyor; raporda yazılırken doğrulanmalı.
- Kupon ve ücretsiz kargo gibi alanlar WebRuleBench'in indirilen HTML'inde bulunmayabilir (JavaScript ile yükleniyor), bu yüzden 19 siteye genişletmede yalnızca fiyat, ürün adı ve benzeri çekirdek alanlar ölçülebilir.
