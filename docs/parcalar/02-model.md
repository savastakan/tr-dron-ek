# 2. Model ve dağıtım

Bu bölümde yaklaşık 1 MB'lık int8 Türkçe maskeli kodlayıcının yapısı, tokenizasyonu, ön eğitimi, görev başlıkları, nicemlemesi ve mikrodenetleyiciye taşınması anlatılıyor. Sayıların hepsi aşağıdaki formüllerle Python'da (`~/miniconda3/envs/seal/bin/python`) hesaplandı. Tahmin olanlar **(tahmin)** diye işaretli. Bölüm tek bir önerilen yapılandırmayla bitiyor (§2.8).

## 2.1 Bütçenin tanımı

- **Sert sınır:** Flash'taki model dosyası (ağırlıklar, ölçekler, yanlılıklar, LayerNorm parametreleri) ≤ 1.000.000 bayt. Bunun üstüne tokenizer tabloları gelir; toplam 1 MiB'ı (1.048.576 bayt) geçmemeli. Böylece tokenizer'a yaklaşık 48 KB kalır. Tokenizer tabloları da bütçeye sayılıyor, çünkü ek tabanlı ile BPE'yi adil karşılaştırmanın koşulu bu (§2.3).
- **Ölçü birimi:** Opt.Gear-1M kartının önerdiği gibi kuramsal parametre sayısıyla yetinilmez, son ELF dosyasındaki `.rodata` boyutu ölçülür (bkz. §2.6).
- **Sayım kuralı (int8):** Matris ağırlığı 1 bayt; her çıkış satırı için fp32 ölçek (4 B) ve int32 yanlılık (4 B); LayerNorm γ/β fp32; gömme tablosu satır başına fp32 ölçekli int8.
- **Görev başlıkları** hesaba katıldı: 24 eylem sınıfı (ret dahil) ve 15 BIO argüman etiketi (7 yuva × 2 + O). MLM çıkış katmanı ağırlığını gömmeyle paylaşır; yalnızca ön eğitimde kullanıldığı için dağıtım boyutuna girmez, ama ayrı sütunda gösteriliyor.
- **Mimari:** BERT tarzı, LayerNorm'u alt katmandan önce uygulayan (pre-LN) kodlayıcı; konum bilgisi RoPE ile verilir. Öğrenilen mutlak konum tablosu seçilirse 64 konum × d ≈ 6–9 bin parametre ekler, sonuçları değiştirmez.

Formüller (bias'lar dahil):
- gömme = V·d (çarpanlı gömmede V·e + e·d)
- katman başına = 4d² + 4d (dikkat) + 2·d·f + f + d (ileri besleme) + 4d (iki LN)
- başlıklar = 24(d+1) + 15(d+1)
- MAC/çıkarım ≈ S·L·(4d² + 2df) + 2·L·S²·d + başlık

## 2.2 Somut yapılandırmalar

Beş yapılandırma hesaplandı. Hepsi 1.000.000 bayt sınırının altında (S = tipik komutun token cinsinden uzunluğu, **tahmin**: alt sözcük için 32, bayt için 96).

| Yapılandırma | V | d | L | f | Başlık sayısı | Gömme | Katmanlar | Görev başlıkları | Toplam param. (dağıtım) | Gömme payı | int8 bayt | int4 g32 bayt | MLM ek (yalnız eğitim) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A geniş sözlük | 6144 | 96 | 3 | 384 | 2 | 589.824 | 335.520 | 3.783 | 929.319 | %63 | 976.344 | 522.741 | 15.648 |
| B dengeli | 4096 | 112 | 4 | 288 | 2 | 458.752 | 463.936 | 4.407 | 927.319 | %49 | 973.768 | 521.616 | 16.976 |
| C derin-dar | 2048 | 128 | 5 | 256 | 2 | 262.144 | 662.400 | 5.031 | 929.831 | %28 | 978.104 | 523.029 | 18.816 |
| D bayt | 260 | 144 | 5 | 320 | 3 | 37.440 | 883.600 | 5.655 | 926.983 | %4 | 974.200 | 521.427 | 21.428 |
| E çarpanlı gömme (e=48) | 8000 | 128 | 4 | 256 | 2 | 390.144 | 529.920 | 5.031 | 925.351 | %42 | 990.136 | 520.509 | 24.768 |

Hesaplanan etkinlik belleği ve iş yükü. RAM sütunları eşzamanlı ara bellekleri kapsar: artık akış, LN çıktısı, q/k/v, sırayla işlenen başlıkların dikkat skorları ve FFN ara katmanı.

| Yapılandırma | MAC / çıkarım | Etkinlik RAM (fp32) | Etkinlik RAM (int8) |
|---|---|---|---|
| A | 11.255.040 | 118.784 B | 29.696 B |
| B | 15.654.016 | 116.736 B | 29.184 B |
| C | 25.324.032 | 139.392 B | 34.848 B |
| D | 97.531.776 | 509.952 B | 127.488 B |
| E | 18.086.912 | 122.880 B | 30.720 B |

Yorum:
- **Gömme payı.** Toraman ve ark. (2022, arXiv:2204.08832, özeti okundu) Türkçede gömme parametrelerinin toplam içindeki payı için BPE/WordPiece'e %20, morfolojik ve sözcük düzeyi tokenizer'lara %40 öneriyor. 1M ölçeğinde bu oranlar V'yi çok küçültür (%20 → d=128'de V≈1500). Bu yüzden B (%49) ile C (%28) iki uç olarak denenmeli. Söz konusu oranlar orta boy modellerde bulundu; 1M'ye taşınıp taşınmadığı ayrıca sınanacak bir varsayım.
- **D (bayt).** Gömme maliyeti neredeyse sıfır, bütçe derinliğe kalıyor. Ama dizi yaklaşık 3 kat uzun olduğu için MAC yükü B'nin yaklaşık 6 katı ve RAM'i en yüksek olan bu.
- **E (çarpanlı gömme, ALBERT tarzı).** Büyük sözlüğü ucuza taşır, ama araya bir e×d izdüşümü ekler ve e=48'de gömme kapasitesi düşer.

## 2.3 Tokenizasyon

### Seçenekler

| Seçenek | Araç ve lisans (doğrulandı) | Sözlük boyutu | Gömme maliyeti (d=112, int8) | Dizi uzunluğu etkisi |
|---|---|---|---|---|
| BPE / Unigram | SentencePiece (Apache-2.0), HF tokenizers (Apache-2.0) | 2k–8k | 4096 → 459 KB + 16 KB ölçek | Taban çizgisi; Türkçede ek sınırını sık sık bölmez **(tahmin)** |
| WordPiece | HF tokenizers (Apache-2.0) | 2k–8k | BPE ile aynı | BPE'ye yakın |
| Ek tabanlı, kural tabanlı çözümleyici | Zemberek-NLP 0.21.0 (Apache-2.0; Java; son işleme Aralık 2026); TRmorph (MIT; foma/xfst; son işleme 2018) | kök + ek envanteri, 4096'ya sabitlenir | BPE ile aynı (V eşitlenirse) | Sözcük başına ~2–3 parça **(tahmin)** |
| Ek tabanlı, denetimsiz | Morfessor 2.0 (BSD-2-Clause; PyPI 2.0.6; son işleme 2020) | ayarlanabilir | aynı | Morfeme yakın ama tutarsız bölüt olabilir |
| Karakter / bayt | yok (UTF-8 baytları + özel tokenlar) | 260 | 37 KB | ~3 kat daha uzun (yapılandırma D) |

### Cihaz üzerinde çalıştırma kısıtı

Hem Zemberek (Java) hem TRmorph mikrodenetleyicide çalışamaz. TRmorph'un README'si tam çözümleyici otomatı için "2.3 MB. 53564 states" diyor; bu, bütçenin iki katından fazla. Bu yüzden ek tabanlı tokenizer'ı iki aşamada kurmayı öneriyorum:

1. **Eğitim tarafında (çevrimdışı):** Derlem Zemberek'in çözümleme ve anlam ayrımı aşamalarından geçirilir. Kökler ve yüzey ekleri çıkarılır (ör. "binadan" → `bina` + `##dan`, "inme" → `in` + `##me`, "inebilirsin" → `in` + `##ebil` + `##ir` + `##sin`). En sık kökler ve ekler V=4096'lık sözlüğü oluşturur. Sözlükte olmayan parçalar alt sözcük ya da bayt yedeğine düşer.
2. **Cihazda:** C'de yazılmış küçük bir çözücü çalışır: en uzun kök eşleşmesi, ardından sonlu ek dizisi tablosu (ünlü uyumu ve ünsüz benzeşmesi allomorfları ayrı token olarak tutulur), sonra bayt yedeği. Kök listesi ve ek tablosu yaklaşık 30–45 KB **(tahmin)**, yani 48 KB'lık tokenizer payına sığar. Cihazdaki çözücünün Zemberek bölütlemesiyle ne kadar örtüştüğü, alan içi komutlarda ölçülüp rapor edilmeli. Hedef %98 ve üstü; bu bir hedef, ölçülmüş bir değer değil.

**Allomorf mu, soyut ek mi?** Önerim yüzey allomorflarını tutmak (`##dan` ile `##den` ayrı token). Gerekçesi: cihazdaki çözücü bağlamsal anlam ayrımı yapamaz, yüzey biçimi ise belirlenimci olarak çıkarılabilir. Soyut ek etiketleri (Abl, Neg, Able) yalnızca eğitimde, maskeleme kararları için kullanılır (§2.4).

### Adil karşılaştırma

Ana karşılaştırma şöyle kurulur: BPE ile ek tabanlı tokenizer'a **aynı V (4096)** ve **aynı mimari (B)** verilir. Böylece parametre sayısı ve int8 baytı birebir aynı olur. Tek fark bölütlemedir. Tokenizer tablolarının flash boyutu ayrıca ölçülüp toplam bütçeye eklenir.

İkincil karşılaştırmada **toplam flash baytı eşit** tutulur (model + tokenizer ≤ 1 MiB). Bayt modeli D, sözlükten kazandığı baytları derinliğe harcar.

Her koşulda şunlar rapor edilir: sözcük başına token sayısı (fertility), cihazdaki gecikme, ve çift doğruluğu (iki üyenin birlikte doğru olması). Her yapılandırma 3 tohumla eğitilir; farklar tohumlar arası değişkenlikle birlikte verilir.

## 2.4 Maskeli ön eğitim

### Derlem adayları (HF Hub API ve veri kartlarından doğrulandı)

| Derlem | Lisans | Büyüklük (kaynağa göre) | Not |
|---|---|---|---|
| FineWeb-2 `tur_Latn` (HuggingFaceFW/fineweb-2) | ODC-By 1.0 + Common Crawl kullanım koşulları | 41.933.799.420 sözcük, 95.129.129 belge, 125,53 GB disk | Tekilleştirilmiş, dile göre süzülmüş; asıl kaynak |
| Wikipedia tr, 20231101 (wikimedia/wikipedia) | Etiketler: CC BY-SA 3.0, GFDL | 534.988 madde, 997.254.242 bayt | Temiz, ansiklopedik, fiil kipi bakımından fakir |
| BellaTurca (turkish-nlp-suite) | CC BY-SA 4.0 | Tablo: 105.157.983 örnek, 30,89 milyar sözcük, 246,5 GB | Alt kümeleri: AkademikDerlem, ÖzenliDerlem, ForumSohbetleri (konuşma diline yakın), temiz-OSCAR, temiz-mC4. Kartta bir yerde 245 GB, özette 265 GB yazıyor |
| CulturaX (uonlp/CulturaX) | Erişim kapılı, kart okunamadı | — | Kullanılmayacak (bkz. Doğrulanmadı) |

1M parametre için birkaç milyar token yeter. Öneri: FineWeb-2 `tur_Latn` içinden yaklaşık 1 milyar sözcüklük rastgele bir alt küme, tüm Wikipedia tr, ve BellaTurca ForumSohbetleri'nden 200 milyon sözcük. Sonuncusu emir kipi ve ikinci tekil şahıs biçimlerini artırmak için konuyor.

### Alan içi karışım

1. **Aşama 1 (genel MLM):** Yaklaşık 2 milyar token; %95 genel derlem, %5 sentetik komut metni.
2. **Aşama 2 (alan uyarlaması):** Yaklaşık 200 milyon token; %50 genel, %50 sentetik komut ve drone/uçuş anlatımı.

Sentetik metin veri bölümünün şablon üretecinden gelir. **Test çiftlerinin şablonları ve sözcük birleşimleri ön eğitimden dışlanır**; aksi halde ölçüm sızıntıya açık olur.

### Maskeleme stratejisi

- **Taban:** Tokenların %15'i maskelenir (80/10/10 kuralı), bütün sözcük maskeleme ile.
- **Ek düzeyinde maskeleme (önerilen katkı):** Maskelerin yarısı ek tokenlarına, özellikle olumsuzluk (-me/-ma), hâl (-dan/-a/-da), yeterlik (-ebil) ve gereklilik (-meli) eklerine ayrılır. Hangi tokenın hangi morfeme denk geldiği çevrimdışı Zemberek etiketlerinden bilinir. BPE modeline de aynı uygulama yapılır: BPE parçaları Zemberek'in morfem sınırlarına hizalanır ve sınırı içeren parça maskelenir. Böylece iki tokenizer'ın maskeleme hedefi eşitlenmiş olur.
- **Ablasyon:** (i) yalnız taban, (ii) taban + ek maskeleme. Bu karşılaştırma, katkının maskelemeden mi yoksa tokenizer'dan mı geldiğini ayırır.

### Damıtma

- **Öğretmen:** dbmdz/bert-base-turkish-cased (BERTurk; MIT; 111.243.010 parametre). Daha küçük bir aday olarak ytu-ce-cosmos/turkish-tiny-bert-uncased (MIT; 4.624.130 parametre; d=128, L=2, V=32000) de var, ama zaten 1M ölçeğine yakın ve parametrelerinin büyük kısmı gömme.
- **Öneri:** Yalnızca **görev düzeyinde damıtma**. Öğretmen komut verisinde ince ayarlanır; öğrenci, eylem ve argüman logitlerini KL kaybıyla taklit eder. Sözlükler farklı olduğu için MLM logit damıtması uygulanamaz. Gizli durum damıtması da sözcük düzeyinde havuzlama gerektirir ve karmaşıklığına değmez.

## 2.5 İnce ayar başlıkları

- **Eylem sınıflandırma:** [CLS] çıkışı (ya da ortalama havuzlama) → doğrusal katman → 24 sınıflı softmax. Sınıflardan biri açık bir `ANLAŞILAMADI` sınıfıdır ve olumsuz örneklerle eğitilir. esp32-command-llm de reddi aynı biçimde, olumsuz örneklerle öğretiyor.
- **Argüman çıkarma:** Token düzeyinde BIO etiketleme; yuvalar yön, mesafe, birim, irtifa, hız, açı ve hedef. Sayıların değeri modelden değil, C'deki belirlenimci bir ayrıştırıcıdan gelir ("on beş metre" → 15). Rakamlar tek tek token yapılır; esp32-command-llm de sayıları rakam rakam tokenlıyor. Bu ayrıştırıcı, çıkan eylem için bir de geçerlilik denetimi yapar (irtifa sınırı, geofence). Modelin yanılması en kötü ihtimalle "reddet" sonucunu doğurur.
- **Reddetme için güven kestirimi:**
  1. En yüksek softmax olasılığı, geliştirme kümesinde sıcaklık ölçeklemesiyle kalibre edilir.
  2. Eşik τ, geliştirme kümesinde "yanlış yürütme ≤ %1" koşulunu sağlayan en küçük değer olarak seçilir.
  3. Argüman yuvalarının BIO olasılıklarının en küçüğü de eşiğe girer: eylem net, argüman belirsizse yine reddedilir.
  4. Kapsam–risk eğrisi rapor edilir.

  Bunlar MCU'da yalnızca birkaç yüz işlem tutar. Ensemble ve MC-dropout ise çıkarım maliyetini katladığı için dışarıda bırakıldı.
- **Kayıp:** Eylem CE + BIO CE + (varsa) damıtma KL. Tek ekle ayrışan çiftler aynı mini yığına konur. Ek bir çift tutarlılık kaybı yalnızca ablasyon olarak denenir.

## 2.6 Nicemleme

| Yöntem | Ne yapılır | Ne zaman |
|---|---|---|
| PTQ int8 | Ağırlıklar kanal başına simetrik int8; etkinlikler tensör başına int8, ~500 komutluk kalibrasyon kümesiyle | İlk dağıtım |
| QAT int8 | İnce ayarın son 1–2 döneminde sahte nicemleme (PyTorch FX/eager) | PTQ'nun çift doğruluğunu 1 puandan fazla düşürmesi durumunda |
| Karma | Matris çarpımları int8; LayerNorm, softmax ve GELU fp32. STM32H7 ve ESP32-S3'te donanım FPU'su var; d≤144 için bu işlemler ucuz **(tahmin)** | Varsayılan |
| W4 (int4 ağırlık, g=32) | Ağırlık başına 4 bit + grup başına fp16 ölçek (~4,5 bit) | İkincil deney |

- **int4 deneyi:** Tablodaki int4 sütununa göre aynı yapılar ~0,52 MB tutuyor. Yani 1 MB'ta yaklaşık 1,8M parametrelik bir model taşınabilir. Opt.Gear-1M de dağıtımda W4A32 kullanıyor (q4 ağırlık, q16 gömme/LM başı). CMSIS-NN README'sinin operatör tablosunda Fully Connected ve Conv için "int4 weights + int8 activations" var, Batch Matmul için yok. Sabit ağırlıklı katmanlar int4'e geçebilir; dikkat skorlarındaki Q·Kᵀ çarpımı ise int8 kalmalı.
- **Önerilen deney sırası:** Önce PTQ int8. Kayıp büyükse QAT int8. Ardından "aynı 1 MB'ta 1,8M parametre W4" ile "1M parametre int8" karşılaştırılır.
- **Gömme tablosu:** Satır başına ölçekli int8. V=4096'da ölçekler 16 KB tutar; fp16 ölçekle bu 8 KB'a iner.

## 2.7 MCU dağıtımı

### Hedef donanım (üretici sayfalarından)
- **STM32H743:** Cortex-M7, 480 MHz, 2 MB flash'a kadar, 1 MB SRAM, 16+16 KB L1 önbellek.
- **ESP32-S3:** Çift çekirdek Xtensa LX7, 240 MHz, 512 KB SRAM, 384 KB ROM, harici octal flash/PSRAM, yapay sinir ağı için vektör (PIE) komutları.

Model drone'un uçuş denetleyicisinde (PX4) değil, ona MAVLink ile bağlanan yardımcı MCU'da çalışır.

### Kıyas noktaları (sayfalar açılıp okundu)
- **Opt.Gear-1M:**
  - Donanım ve yazılım: STM32H747I-DISCO, Cortex-M7 400 MHz; W4A32; gömülü C çalışma zamanı.
  - Ölçülen hız: **20 token/s, 50 ms/token**.
  - Ölçülen bellek: `.text/.rodata` 1.596.400 B (çalışma zamanı kodu, 4 bit ağırlıklar, 16 bit gömme ve LM başı dahil); toplam statik RAM 449.032 B.
  - Model: d=128, 5 katman, V=2048 bayt düzeyinde BPE, gömmeler bağlı değil.
  - Benim türetmem **(tahmin)**: token başına ~0,74M MAC × 20 token/s ≈ **15 MMAC/s**. Bu, matris-vektör (otoregresif) çalışmanın etkin hızı.
- **esp32-command-llm:**
  - Model ve donanım: 580K parametre (`base`: dim 96, 5 katman, 6/3 başlık, hidden 256), fp32, ESP32-S3-WROOM-1-N16R8 (16 MB flash, 8 MB PSRAM); model PSRAM'e eşleniyor.
  - Boyut: `base` fp32 hâlinde 2,2 MB; depodaki `data/en/model.bin` 2.332.828 B.
  - **Cihazda ölçülmüş gecikme yayımlanmamış.** Bellenim her yanıtta ms ve token/s bastığı hâlde README'de sayı yok.
  - Ölçülen doğruluk: şablon içi doğrulamada %98,9 (İng.) ve %99,1 (İsp.); elle yazılmış 31 komutluk testte 30/31 (İng.) ve 31/31 (İsp.).
  - Dayandığı DaveBben/esp32-llm portu: 260K'lık stories260K ile **19,13 token/s** (240 MHz, iki çekirdek, ESP-DSP). Benim türetmem **(tahmin)**: ≈ **5 MMAC/s** fp32.

### Gecikme tahmini (hepsi tahmin; cihazda ölçülmeden yayımlanmaz)

Kodlayıcı tüm komutu tek ileri geçişte işler. Çıktı token token üretilmediği için ağırlıklar S token boyunca yeniden kullanılır; bu nedenle yukarıdaki matris-vektör hızları kötümser alt sınırdır. Aralıklar varsayımdır: STM32H7'de CMSIS-NN int8 için 0,25–0,5 MAC/çevrim (480 MHz), ESP32-S3'te esp-nn int8 için 50–200 MMAC/s, ağırlıklar flash ya da PSRAM'den önbellekle okunur.

| Yapılandırma | Kötümser (15 MMAC/s, Opt.Gear'dan) | STM32H7 (120–240 MMAC/s) | ESP32-S3 (50–200 MMAC/s) | ESP32-S3 kötümser (5 MMAC/s) |
|---|---|---|---|---|
| A | 750 ms | 47–94 ms | 56–225 ms | 2,3 s |
| B | 1044 ms | 65–130 ms | 78–313 ms | 3,1 s |
| C | 1688 ms | 106–211 ms | 127–506 ms | 5,1 s |
| D bayt | 6502 ms | 406–813 ms | 488–1951 ms | 19,5 s |
| E | 1206 ms | 75–151 ms | 90–362 ms | 3,6 s |

Sesli komut gecikmesiyle kıyaslanınca 300 ms altı yeterli **(tahmin)**. B, STM32H7'de rahatça, ESP32-S3'te ise ancak iyimser aralıkta bu sınırın altına iner.

### Flash ve RAM
- **STM32H743:** ~0,98 MB model + ≤48 KB tokenizer + bellenim. 2 MB flash'a sığar. Etkinlik RAM'i B için 29 KB (int8) ya da 117 KB (fp32), 1 MB SRAM'in çok altında.
- **ESP32-S3:** 1 MB'lık ağırlık 512 KB SRAM'e sığmaz. Ağırlıklar ya harici flash'tan MMU/önbellek üzerinden okunur ya da açılışta PSRAM'e kopyalanır. Her ikisi de bant genişliği darboğazı yaratır; ESP32-S3 için verilen aralığın geniş olmasının nedeni bu.

### Çalışma zamanı seçenekleri

| Seçenek | Lisans (GitHub API) | Artı | Eksi |
|---|---|---|---|
| TFLite Micro + CMSIS-NN / esp-tflite-micro + esp-nn | Apache-2.0 (tümü) | Hazır araç zinciri, int8 kernelleri, CMSIS-NN'de Batch Matmul int8 | LayerNorm birden çok işleme ayrışır; yorumlayıcı ve arena ek yük getirir; int4 desteği doğrulanmadı |
| ESP-DL | MIT | ESP32-S3'e özgü nicemleme araçları | Yalnız Espressif |
| Elle yazılmış C + CMSIS-NN / esp-nn kernel çağrıları | — | Opt.Gear-1M ve esp32-command-llm de böyle yapıyor; statik bellek, öngörülebilir gecikme, tek kaynak hem iki MCU'da hem PC'de çalışır | Bit uyumluluğunu kendimiz sağlamalıyız |

**Öneri:** Elle yazılmış C çalışma zamanı, matris çarpımları için CMSIS-NN (STM32) ve esp-nn (ESP32-S3) kernelleriyle. Gerekçe: yalnızca 4 işlem türü var (matris çarpımı, LN, softmax, GELU/ReLU) ve PC'deki referans çıktıyla bit düzeyinde karşılaştırma bu yolda kolay. esp32-command-llm'in uyarısı da önemli: RoPE'nin aralıklı ve yarım biçimleri karıştırılırsa model PC'de doğru, kartta çöp üretiyor. TFLite Micro yalnızca çapraz doğrulama için kullanılır.

## 2.8 Hesap kaynağı (tek H100)

- **Ön eğitim FLOP'u:** ≈ 6·N·D. Yapılandırma B için MLM başı dahil N = 944.295.
  - 2 milyar token: 1,17·10¹⁶ FLOP. 20 TFLOP/s etkin hızda 0,16 saat, 5 TFLOP/s'de 0,65 saat. d=112 matrisleri GPU'yu doyuramayacağı için etkin hız düşük varsayıldı **(tahmin)**.
  - 5 milyar token: 0,41–1,62 saat.
- **Gerçekçi darboğaz:** Veri yükleme ve tokenizasyon. 1 milyar sözcüğün Zemberek'ten geçirilmesi CPU işidir ve süresi ölçülmedi. `orfoz` bölümünde paralel işlerle günler değil saatler sürmesi beklenir **(tahmin)**.
- **Deney matrisi:**
  - Ön eğitim: 3 tokenizer (BPE, ek tabanlı, bayt) × 2 maskeleme × 3 tohum = 18 koşu, koşu başına ≤2 saat → ≤36 GPU-saat.
  - İnce ayar, QAT ve damıtma: her biri dakikalar; toplam ~10 GPU-saat **(tahmin)**.
  - BERTurk öğretmeninin ince ayarı: ~1 GPU-saat **(tahmin)**.
- **Toplam:** ≈ 50 H100-saat **(tahmin)**. `kolyoz-cuda`'da 16 çekirdekli tek GPU'luk işlerle 2–3 güne sığar. Küçük modeller aynı GPU'yu paylaşan birden çok süreçle paralel koşturulabilir.

## 2.9 Önerilen yapılandırma

| Ögesi | Seçim |
|---|---|
| Mimari | B dengeli: pre-LN kodlayıcı, d=112, L=4, f=288, 2 başlık (başlık boyutu 56), RoPE (aralıklı), GELU (LUT ya da tanh yaklaşımı) |
| Tokenizer | Ek tabanlı, V=4096: Zemberek'ten türetilmiş kök + yüzey ek sözlüğü; cihazda C ile en uzun kök + ek tablosu + bayt yedeği. Karşılaştırma: aynı V ve mimaride SentencePiece BPE |
| Parametre / boyut | 927.319 parametre; int8 ile 973.768 B; tokenizer ≤48 KB; toplam ≤1 MiB |
| Ön eğitim | FineWeb-2 tr (~1 milyar sözcük) + Wikipedia tr + BellaTurca ForumSohbetleri; 2 milyar token, ek düzeyinde maskeleme; ardından %50 alan içi 200 milyon token |
| Görev | Eylem (24 sınıf, ret dahil) + BIO argüman; sıcaklık ölçeklemeli güven eşiği; BERTurk'ten görev düzeyinde damıtma |
| Nicemleme | PTQ int8 (kanal başına) + gerekirse QAT; LN/softmax fp32; W4 ikincil deney |
| Hedef | Önce STM32H743 + elle C + CMSIS-NN (tahmini 65–130 ms); ardından ESP32-S3 + esp-nn |
| Hesap | ≈50 H100-saat (tahmin) |

## Doğrulanmadı

- Komut başına token sayıları (S=32 alt sözcük, S=96 bayt) ve fertility değerleri tahmin; hiçbir tokenizer'la ölçülmedi.
- Etkin MAC/s aralıkları (STM32H7 için 120–240, ESP32-S3 için 50–200 MMAC/s) varsayım. CMSIS-NN ve esp-nn için yayımlanmış bir ölçüm okumadım. 15 ve 5 MMAC/s değerleri, Opt.Gear ve stories260K'nın token/s ölçümlerinden benim türettiğim kaba sayılar; iki modelin tam parametre dökümü okunmadı (stories260K için yalnızca README'deki "260K").
- esp32-command-llm'in cihazdaki gecikmesi yayımlanmamış; kıyas DaveBben portunun 19,13 token/s'sine dayanıyor.
- TFLite Micro'nun int4 ağırlık desteği, GELU ve LayerNorm işlemleri ile esp-nn'in transformer için uygunluğu kontrol edilmedi.
- Zemberek'in işleme hızı ve cihazdaki C çözücünün Zemberek ile örtüşme oranı bilinmiyor.
- Toraman ve ark.'nın %20/%40 gömme payı önerisinin 1M ölçeğine taşınıp taşınmadığı bilinmiyor; makalenin yalnızca özetini okudum.
- CulturaX'in lisansı (veri kartı kapalı) ve BellaTurca alt kümelerinin tek tek lisansları ile kartındaki boyut tutarsızlığı (245/246,5/265 GB) çözülmedi.
- H100'de 1M'lik modelin etkin TFLOP/s değeri (5–20) ve toplam 50 GPU-saat tahmin.
- Tokenizer tablolarının 30–45 KB'a sığacağı ve 300 ms'lik kullanılabilirlik sınırı tahmin.
