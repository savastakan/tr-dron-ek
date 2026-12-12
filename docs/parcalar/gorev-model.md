Görevin: docs/parcalar/02-model.md dosyasına tasarım belgesinin MODEL VE DAĞITIM bölümünü yaz. İçermesi gerekenler:
1. 1 MB int8 bütçesinin parametre hesabı: gömme tablosu, katman sayısı, gizli boyut, ileri besleme boyutu, başlıklar için en az 3 somut yapılandırma; her birinin parametre sayısını ve bayt boyutunu bir Python hesabıyla doğrula ve tabloya koy.
2. Tokenizasyon seçenekleri: BPE/WordPiece, ek tabanlı (morfolojik çözümleyici ya da denetimsiz bölütleme; Zemberek, TRMorph, Morfessor gibi araçların varlığını ve lisansını web üzerinden doğrula), karakter ya da bayt; her birinin sözlük boyutu, gömme maliyeti ve dizi uzunluğu etkisi. Adil karşılaştırma için bütçenin nasıl eşitleneceği.
3. Maskeli ön eğitim: Türkçe derlem adayları (varlığını ve lisansını doğrula), alan içi sentetik komut metni ile karışım, maskeleme stratejisi (ek düzeyinde maskeleme dahil), damıtma seçeneği.
4. İnce ayar başlıkları: eylem sınıflandırma, argüman çıkarma, reddetme için güven kestirimi.
5. Nicemleme: eğitim sonrası ve nicemleme farkındalıklı eğitim, int8 ve 4 bit seçenekleri.
6. MCU dağıtımı: STM32H7 ve ESP32-S3 için flash, RAM, gecikme tahmini (tahmin olduğunu belirt; Opt.Gear-1M ve esp32-command-llm sayfalarındaki ölçümleri açıp kıyas noktası olarak kullan), çalışma zamanı seçenekleri (TFLite Micro, CMSIS-NN, elle yazılmış C).
7. Eğitim için hesap kaynağı tahmini (tek H100 GPU varsay).
Tek bir önerilen yapılandırma ile bitir.
