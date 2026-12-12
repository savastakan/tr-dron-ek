Görevin: docs/parcalar/03-olcum.md dosyasına tasarım belgesinin DEĞERLENDİRME VE LİTERATÜR bölümünü yaz. İki kısım var.

KISIM A, değerlendirme planı:
1. Metrikler: çift doğruluğu (iki üye de doğru), tam eylem eşleşmesi, argüman F1, tehlikeli hata oranı (yanlış eylemin yürütülmesi), reddetme için kapsama-risk eğrisi; her birinin tanımı.
2. Taban çizgileri: kural tabanlı (düzenli ifade artı morfolojik çözümleyici), ön eğitimsiz aynı mimari, BPE ile ek tabanlı tokenizasyon, büyük LLM üst sınırı, çok dilli küçük model.
3. Ablasyonlar.
4. Yürütme tabanlı puanlama: PX4 SITL (Gazebo ya da jMAVSim) ve MAVSDK ile düzen; resmi belgelerden doğrula; hangi durum değişkenleriyle doğruluk ölçülür.
5. İstatistik: tohum sayısı, güven aralıkları, eşli testler, çoklu karşılaştırma.
6. MCU ölçümleri: gecikme, en yüksek RAM, enerji.
7. Geçerlilik tehditleri ve başarı ölçütleri (projenin başarısız sayılacağı eşikler dahil).

KISIM B, eksik literatür taraması. Orkestratörün araması şu üç konuda kotaya takıldı, sen tamamla:
a. Biçimbilimce zengin dillerde hâl eki ile uzamsal ilişkinin robot ya da drone talimatına bağlanması.
b. Robot ya da İHA doğal dil komutlarında olumsuzluğun yanlış anlaşılması ve güvenlik kıyaslamaları.
c. Bir milyon parametre altı ya da civarı Türkçe BERT ve biçimbilim tabanlı tokenizasyon çalışmaları.
Her konu için bulduğun çalışmaları bağlantısıyla, tek cümlelik bulgu ve projeye etkisiyle listele; hangi sorguyu hangi kaynakta çalıştırdığını yaz. Sonunda yenilik iddiasının ayakta kalıp kalmadığını açıkça söyle; bulduğun bir çalışma iddiayı çürütüyorsa bunu en başa yaz.
