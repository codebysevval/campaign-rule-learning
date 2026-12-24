# Etiket kuralları (Şevval ve Elif için ortak)

Aynı şablonu ve aynı kuralları kullanmak, etiketlerin birleşmesi ve uyumun ölçülebilmesi için şarttır.

## Alanlar (11)
guncel_fiyat, urun_adi, eski_fiyat, sepette_indirim.var, sepette_indirim.deger, sepette_indirim.nihai_fiyat, kupon.var, kupon.kosul, ucretsiz_kargo.var, ucretsiz_kargo.kosul, kampanya_metni

## Kurallar
- Etiketler kaydedilen sayfadan okunur, canlı siteden değil.
- guncel_fiyat: sepette indirimi uygulanmadan önceki fiyat.
- sepette_indirim.var: yalnızca ürüne özel ikinci bir fiyat varsa evet. Öneri kartlarındaki veya diğer satıcılardaki "Sepette İndirim" yazısı sayılmaz.
- sepette_indirim.nihai_fiyat: kalın yazılı sepette fiyatı.
- eski_fiyat: üstü çizili fiyat. "Son 30 Günün En Düşük Fiyatı" etiketli üstü çizili fiyat da eski_fiyat sayılır.
- kupon.kosul: birden fazla koşul " | " ile birleştirilir; "Son 29 gün" gibi ek yazılmaz.
- Alan sayfada yoksa boş bırakılır; tahmin yazılmaz.
- Seyrek alanlar (eski_fiyat, sepette, kupon, kargo) layout'ta "isteğe bağlı" işaretlenir.
- Kuralın çalıştığı sayfa sayısı (toplu test) kaydedilir; raporda her alan için yazılacak.

## Ortak 3 site
teknosa.com, boyner.com.tr, gratis.com: ikimiz de kendi kuralımızı bağımsız yazarız, birbirimizin kuralına bakmayız. Compile ekranı uyumu hesaplar.
