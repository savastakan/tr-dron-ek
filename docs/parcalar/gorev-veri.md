Görevin: docs/parcalar/01-veri.md dosyasına tasarım belgesinin VERİ KÜMESİ bölümünü yaz. İçermesi gerekenler:
1. Kapalı eylem kümesi ve argüman şeması: her eylem için alanlar, birimler, karşılık gelen MAVLink komutu (MAV_CMD adlarını resmi MAVLink belgesinden doğrula), ayrıca "reddet/tekrar sor" çıktısı.
2. Ek kategorileri taksonomisi: olumsuzluk, hâl ekleri (yönelme, ayrılma, bulunma, belirtme), kip ve yeterlilik (-ebil, -meli, -sin, -me), zaman ve koşul (-ince, -meden, -se), soru eki, sayı ve ölçü ifadeleri; her kategori için en az 4 gerçek minimal çift ve çiftin iki üyesinin altın eylemi. Hangi çiftlerin güvenlik açısından kritik olduğunu işaretle.
3. Öğe şeması (JSON alanları, çift kimliği, kategori, zorluk).
4. Üretim yöntemi: şablon artı morfolojik üretim (ünlü uyumu, ünsüz yumuşaması, kaynaştırma), sözcük dağarcığı, günlük dil ve yazım hatası çeşitlemeleri, insan doğrulaması.
5. Bölme: eğitim, geliştirme, test ayrımında şablon ve sözcük sızıntısını önleme; dağılım dışı test kümesi.
6. Boyut hedefleri ve gerekçesi.
7. Bilinen sınırlar ve TR-Robot-Komut ile farkın açık ifadesi (o sayfayı aç ve oku).
Türkçe örneklerin dilbilgisel doğruluğunu tek tek denetle.
