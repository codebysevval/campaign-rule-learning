# Sıkça sorulanlar (Elif için)

**Çalışma günleri hangileri?** 25, 27, 29, 31 Aralık ve 3, 5, 7, 9, 11 Ocak. 1 Ocak teslim günü, 12 Ocak prova, 13 Ocak sunum. Ayrıntı: `docs/plan/Plan_1Ocak_Poster.pdf`.

**Hangi siteler benim?** `docs/site_listesi.md`. Ortak 3 site: teknosa, boyner, gratis.

**Alanlar ve etiket kuralları nerede?** `docs/etiket_kurallari.md`.

**WebRuleBench'e nasıl girerim?** `docs/webrulebench_calisma_akisi.md`. Şifreyi depoya yazma.

**Neden sayfa başına etiket yok?** WebRuleBench site başına kural istiyor; doğru küme kuralın çalıştığı sayfalardan oluşuyor.

**Test sayfalarına bakabilir miyim?** Hayır. Tek seferlik ve `--test-onay` ile. Eşikler öğrenme ve doğrulama sayfalarında ayarlanır.

**Sabit kuralın 1,0 sonucu neden başarı değil?** Aynı sayfalardan yazılıp aynı sayfalarda ölçüldü (resubstitution). Gerçek ölçüm test sayfalarında yapılır.

**Sayfa nasıl kaydedilir?** Tarayıcıda "Web Sayfası, Tamamı" (yalnızca HTML değil). "Yalnızca HTML" kayıtları yaklaşık yarı boyutta ve içerik eksik.

**robots.txt?** `docs/izin/robots/`. 403 veren sitelerin dosyası tarayıcıdan elle kaydedilir.

**Yeni sitelerin HTML'ini GitHub'a koyayım mı?** Hayır. Depoya URL listesi, kurallar, etiketler ve sonuç dosyaları girer.

**Doğrulama ve yeniden öğrenme kodu nerede?** `src/dogrulama.py`, `src/yeniden_ogren.py`. Testler `tests/`. Gerçek motora ve LLM'e bağlamak sonraki iş.

**Poster?** Boyut ve teslim tarihi hocaya soruldu; cevap gelince içerik belirlenecek.
