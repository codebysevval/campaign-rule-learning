# Devir notu: Şevval -> Elif (7 Aralık 2026 akşamı)

Yarın (8 Aralık) senin günün. Planda görevin: WebRuleBench'te kampanya şablonunu tanımlamak.

## Önce
1. Depoyu güncelle: `git pull`
2. `docs/webrulebench_inceleme.md` dosyasını oku (arayüzün nasıl çalıştığı orada).
3. WebRuleBench klasöründe `webrulebench demo` çalıştır, tarayıcıda http://127.0.0.1:5002 aç. Giriş: kullanıcı `reviewer`, belirteç `demo\data\REVIEWER_LOGIN.txt` dosyasında.

## Yapılacak
- Templates & Prompts -> + New template ile yeni şablon oluştur (öneri kimlik: `campaign_product`).
- Alanları `schemas/urun_kampanya.schema.json` dosyasına bakarak belirle. WebRuleBench alanları düz (alan başına tek değer); şemadaki iç içe alanları (kupon, sepette_indirim) nasıl böleceğine sen karar ver, gerekçeni docs/ altına kısaca yaz.
- Her alanın açıklamasını (prompt ipucu) komut gibi yaz: değer nedir, ne değildir.
- Hazır `product` şablonunu değiştirme, kopyasını/yenisini kullan.

## Dikkat
- Yeni sayfa indirme. idefix kullanım koşulları belirsiz; izin kararı hocadan gelene kadar indirme duruyor (docs/izin/kayit.md).
- HTML dosyalarını, data/meta.csv ve yama.json dosyalarını commit'leme.
- Sabit kural adayları yalnızca p001–p006 (öğrenme havuzu) üzerinden çıkarılır; test sayfalarına (p007–p050) bakarak kural düzeltme.
- p022/p023 fiyat farkı hâlâ açık; 12 Aralık'ta bakılacak.

## Bitince
Yaptığını docs/ altındaki bir md dosyasına yaz, commit et ve push et. Takıldığın yeri bana mesajla yaz.