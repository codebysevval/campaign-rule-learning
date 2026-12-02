# E-ticaret Sayfalarında Kampanya ve Promosyon Bilgilerinin Çıkarımı için Büyük Dil Modeli Destekli Kural Öğrenme

Bitirme projesi. Danışman: Prof. Dr. Erdinç Uzun. Geliştiriciler: Şevval Özer, Elifnur Görmez.

## Yöntem
Hibrit yapı: büyük dil modeli yalnızca kural öğrenmede kullanılır. Çıkarım, yerel bir kural motoruyla (CSS/XPath ve Regex) yapılır. Çıktı JSON şeması v1.0.

## Durum (2 Aralık 2026)
- 50 ürün sayfası etiketlendi (data/labels). Öğrenme: p001–p006, test: p007–p050 (data/split.json).
- Çapraz etiketleme: 10 sayfa ikinci kez etiketlendi (data/labels_ikinci), uyum tablosu docs/etiket_uyumu_fark.csv.
- Modüller M1–M7 tasarlandı, henüz kodlanmadı.
- Kullanım şartları durumu: docs/izin/kayit.md (belirsiz, danışmana bildirildi).

## Yöntemsel not
Bazı etiketler (p001–p010 ve ikinci etiketler p011–p015, p021–p025) yapay zekâ desteğiyle hazırlandı.

## Dizinler
- docs: kılavuz, site seçimi, izin kaydı, istatistikler
- data/labels, data/labels_ikinci: etiketler
- scripts: etiketleme, kontrol ve istatistik betikleri
- Ham HTML dosyaları Git'e konmaz.