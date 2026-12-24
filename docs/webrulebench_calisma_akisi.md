# WebRuleBench çalışma akışı (ADYS)

Kaynak: WebRuleBench `docs/custom_template.md` ve README. WebRuleBench bir web uygulamasıdır, terminalden çalışmaz.

## Giriş
- ADYS oturumuyla: https://adys.nku.edu.tr/eu/WebRuleBench/
- Hocanın verdiği token ile: https://adys.nku.edu.tr/eu/WebRuleBench/?token=1 (kullanıcı adı öğrenci numarası).
- Giremezsen hata ekranının görüntüsünü hocaya gönder.

## Etiketleme biçimi
Sayfa başına değer etiketlenmez. Her site (layout) için alan başına CSS veya XPath kuralı yazılır. Doğru küme, kuralın değer döndürdüğü sayfalardan oluşur.

1. Data Collection: + New site (site adresi). robots.txt her indirmeden önce otomatik kontrol edilir. Sayfalar tek tek indirilir ya da ⚡ Bulk add ile bir kategori sayfasından CSS seçiciyle ürün linkleri toplanır.
2. Annotation: site için New layout, şablon seçilir. Bazı ürünlerde olmayan alanlar (eski fiyat, sepette, kupon, kargo) "isteğe bağlı" işaretlenir.
3. Her alan için kural yazılır (elemente tıkla ya da kuralı yaz), Test ile denenir. Sonra toplu test kuralı diğer sayfalara uygular; kuralın çalıştığı sayfalar atanır.
4. Birden fazla etiketleyen varsa herkes kendi annotation dosyasına bağımsız yazar.
5. Ground Truth Approval: site seç, layout'ta Compile. Kurallar yan yana görünür, her kuralın kaç sayfada değer döndürdüğü ve etiketleyenler arası uyum (kural ve çıkan içerik) görünür. Alan başına bir kural seçilir ve kaydedilir.
6. LLM Evaluation: Quick test bir modeli bir layout üzerinde dener; tam deney birkaç modeli ve kural dilini tüm layoutlarda dener. LLM her layout için tek örnek sayfanın iskeletini görür; kuralları doğru kümedeki tüm sayfalara uygulanıp alan metriğiyle puanlanır.

## Bizim için notlar
- Hazır `shop_product` şablonunda sepette, kupon ve kargo alanları yok. Özel şablon gerekir. İkimiz de aynı şablonu kullanmalıyız.
- Ortak 3 sitede ikimiz de bağımsız kural yazarız (uyum ölçümü).
- Kuralın çalıştığı sayfa sayısı her alan için kaydedilir; seyrek alanlarda doğru küme küçük kalabilir. Raporda alan başına sayfa sayısı yazılır.
- Bulk add için kategori sayfasının düz adresi verilir (sıralama ve arama parametresi olmayan adres).
- İdefix için kural taslakları: `docs/webrulebench_idefix_kurallari.md`.
