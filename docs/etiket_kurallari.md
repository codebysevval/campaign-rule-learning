# Etiket kurallari (Sevval ve Elif icin ortak)

- Etiketler kaydedilen sayfadan okunur, canli siteden degil.
- guncel_fiyat: sepette indirimi uygulanmadan onceki fiyat.
- sepette_indirim.var: yalnizca urune ozel ikinci bir fiyat varsa true. Oneri kartlarindaki veya diger saticilardaki "Sepette Indirim" yazisi sayilmaz.
- sepette_indirim.nihai_fiyat: kalin yazili sepette fiyati.
- eski_fiyat: ustu cizili fiyat. "Son 30 Gunun En Dusuk Fiyati" etiketli ustu cizili fiyat da eski_fiyat sayilir.
- kupon.kosul: birden fazla kosul " | " ile birlestirilir. "Son 29 gun" gibi ek yazilmaz.
- Alan sayfada yoksa bos birakilir (null), tahmin yazilmaz.
- Ortak 3 sitede ikiniz de bagimsiz kural yazarsiniz; uyum Compile ekraninda olculur.
