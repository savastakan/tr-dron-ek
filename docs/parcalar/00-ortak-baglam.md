# Ortak bağlam (üç işçi için)

## Proje
Drone üzerindeki mikrodenetleyicide (STM32H7 ya da ESP32-S3 sınıfı) internetsiz çalışan, diskte yaklaşık 1 MB yer tutan (int8, yaklaşık 1M parametre) Türkçe maskeli dil modeli (kodlayıcı). Model yazılı Türkçe komutu kapalı bir eylem kümesine ve argümanlarına çevirir; eylemler MAVLink komutlarına eşlenir. Ses tanıma kapsam dışı; girdi metindir.

## İddia edilen katkı (üçü birlikte)
1. Veri kümesi: tek ekle ayrışan Türkçe drone komut çiftleri (olumsuzluk: "in" / "inme"; hâl: "binaya git" / "binadan uzaklaş"; kip: "inebilirsin" / "inmelisin"), altın etiket eylem.
2. Model: yaklaşık 1 MB maskeli ön eğitimli kodlayıcı; ek tabanlı tokenizasyon ile BPE aynı bütçede karşılaştırılır.
3. Ölçüm: çiftin iki üyesini de doğru yapma oranı ve "emin değilim, tekrar et" reddi; PX4 SITL'de yürütülerek puanlanır.

## Bilinen komşu çalışmalar (orkestratör taradı, 9 Aralık 2026)
- Türkçe komutla drone, büyük LLM ile: Talk2Fly (Bilkent, https://ee.bilkent.edu.tr/fuar/2025/group_a5/a5_booklet.pdf), Atmaca (https://github.com/furkanisikay/llm-uav), RTEÜ AirSim mimarisi (https://avesis.erdogan.edu.tr/publication/details/bb291c03-2769-4bcd-9371-92214066d16e/oai).
- MCU'da küçük komut modeli, Türkçe değil, drone değil: Opt.Gear-1M (https://huggingface.co/OptGear/Opt.Gear-1M; ~1M parametre, nedensel, İngilizce, STM32H747, W4 nicemleme), esp32-command-llm (https://github.com/BareiroJorge/esp32-llm-commands; 580K parametre), tinycue (https://github.com/avionicharshit-byte/tinycue).
- İngilizce küçük modelle drone komutu: QuickCommand (https://doi.org/10.1109/issrew67781.2025.00086), TinyLink (https://github.com/grep265/tinylink), FunctionGemma-270M yönlendiriciler (https://huggingface.co/datasets/llama-farm/drone-router-dataset-navlink-v2), MAVLingo (https://doi.org/10.1109/ceii65291.2024.00025).
- Türkçe robot komut kıyaslaması: TR-Robot-Komut (https://huggingface.co/datasets/mvdelibas/tr-robot-komut; masa üstü robot kol, 750 eşli grup, çiftler belirsizlik üzerine, sentetik şablon, yalnız büyük API modelleri ölçülmüş).
- Türkçe minimal çiftler: TurBLiMP (https://aclanthology.org/2025.emnlp-main.834/), BLiMPPI (https://doi.org/10.48550/arxiv.2610.13607).

## Herkes için kurallar
- İşçi olarak çalışıyorsun; başka işçi ya da pane başlatma, `ask_user_question` kullanma.
- Yalnızca sana verilen tek dosyaya yaz. Kod yazma, eğitim başlatma, Slurm işi gönderme, paket kurma.
- Türkçe yaz. Uzunluk 150 ile 300 satır arası Markdown.
- Sayıları hesapla ya da kaynağını göster; tahminse "tahmin" diye işaretle. Açıp okumadığın kaynağı okumuş gibi aktarma; kaynak uydurma. Doğrulayamadığın her şeyi belgenin sonunda "Doğrulanmadı" başlığı altında topla.
- Web araması kotaya takılırsa OpenAlex, arXiv ve Semantic Scholar API'lerini `curl` ile kullan (giriş düğümünde internet doğrudan çalışır).
- Python gerekirse `~/miniconda3/envs/seal/bin/python` kullan.
- Karar gerektiren yerlerde tek bir öneri yap, gerekçesini bir iki cümleyle ver, seçenekleri kısa tut.
- Bitince son mesajında yalnızca şunları yaz: dosya yolu, en çok 6 maddelik özet, açık kalan sorular.
