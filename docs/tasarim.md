# TR-Dron-Ek: tasarım belgesi

Tarih: 9 Aralık 2026. Durum: taslak, henüz kod yok.

Bu belge kararları ve bölümler arası uzlaştırmayı içerir. Ayrıntılar üç bölüm dosyasındadır:

- [1. Veri kümesi](parcalar/01-veri.md): eylem kümesi, ek taksonomisi, 32 örnek çift, üretim, bölme.
- [2. Model ve dağıtım](parcalar/02-model.md): 1 MB bütçe hesabı, tokenizasyon, ön eğitim, nicemleme, MCU.
- [3. Değerlendirme ve literatür](parcalar/03-olcum.md): metrikler, taban çizgileri, PX4 SITL, istatistik, tarama.

Bir bölüm dosyası bu belgeyle çelişirse bu belge geçerlidir (bkz. §4).

## 1. Proje tek cümlede

Tek bir ekin eylemi değiştirdiği Türkçe drone komutlarında ("in" / "inme", "beş metre çık" / "beş metreye çık"), mikrodenetleyiciye sığan yaklaşık 1 MB'lık bir kodlayıcının çiftin iki üyesini de doğru yapma oranını ve tehlikeli yürütme oranını PX4 SITL'de ölçmek.

## 2. Yenilik iddiası

Tarama sonunda iddia daraldı. Tek başına yeni **olmayanlar**:

| Öğe | Önceki çalışma |
|---|---|
| Türkçe komutla drone | Talk2Fly, Atmaca, RTEÜ AirSim mimarisi (hepsi büyük LLM ile) |
| Türkçe komutla robot | Aram ve ark. 2024 (doi:10.3390/app14093722), TR-Robot-Komut |
| Yaklaşık 1M parametreli Türkçe maskeli model | HeceTokenizer (arXiv 2604.10665; 1,5M parametre) |
| MCU'da 1M parametreli komut modeli | Opt.Gear-1M, esp32-command-llm (İngilizce, İspanyolca) |
| Robotta olumsuzluğun çökmesi | NegaBench (arXiv 2610.11952), NegBench |
| Drone için güvenlik kıyaslaması | Tang ve ark. (arXiv 2411.02317; kasıtlı zararlı komut ekseni) |
| Robotta çekimserlik ölçümü | Yes-Man Syndrome (arXiv 2605.20544) |

Bulunamayan ve bu projenin üstlendiği birleşim:

1. Ayrımı ekin kendisine yükleyen, güvenlik etiketli Türkçe drone komut çiftleri.
2. Aynı 1 MiB bütçede ek tabanlı, BPE, hece ve bayt tokenizasyonun bu görevde karşılaştırılması.
3. Ek kaynaklı yanlış yürütmenin SITL'de çift düzeyinde ve kapsama-risk eğrisiyle ölçülmesi.

Yukarıdaki yedi arXiv kaydının varlığını ve başlığını arXiv API'sinden kendim denetledim. Tam metinleri kimse okumadı; bulgular özetlere dayanıyor.

## 3. Ana kararlar

| Konu | Karar | Gerekçe |
|---|---|---|
| Girdi ve çıktı | Metin girer; en çok 3 adımlık plan ya da `REDDET(neden)` çıkar | Zaman ekleri (-ince, -meden) iki eylemin sırasını belirliyor |
| Eylem kümesi | 15 eylem + `REDDET` (6 neden kodu) | Bölüm 1, §1.1 |
| Tehlikeli komutlar | Motor kapatma, uçuş sonlandırma, kip değiştirme çıktı kümesinde yok | Bir ek hatası aracı düşürememeli |
| Olumsuz buyruk | Altın eylem `BEKLE` | Yeni hareket başlatmaz, süren hareketi durdurur |
| Mimari | Pre-LN kodlayıcı, d=112, 4 katman, ileri besleme 288, 2 başlık, RoPE | Bölüm 2, yapılandırma B |
| Bütçe | Ağırlıklar + tokenizer tabloları ≤ 1 MiB; çalışma zamanı koduyla birlikte ≤ 1,5 MB | Tokenizer'ları adil karşılaştırmanın koşulu |
| Ön eğitim | FineWeb-2 Türkçe alt kümesi + Wikipedia tr + BellaTurca forum; yaklaşık 2 milyar token | Bölüm 2, §2.4 |
| Çalışma zamanı | Elle yazılmış C, matris çarpımında CMSIS-NN ve esp-nn | Dört işlem türü var; PC ile bit düzeyinde karşılaştırma kolay |
| İlk hedef kart | Karar bekliyor (bkz. §3.1) | Eldeki kart Radiolink F405; model onunla aynı flash'a sığmıyor |
| Toplu puanlama | ArduPilot SITL, başsız, CPU düğümlerinde (bkz. §3.1) | Eldeki kart ArduPilot çalıştırıyor |
| Birincil metrikler | Çift doğruluğu ve %1 riskteki kapsama | Katkının iki yarısı bu iki sayıda görünüyor |

## 3.1 Eldeki donanım: Radiolink F405

Kullanıcının elinde Radiolink F405 uçuş denetleyicisi var. ArduPilot deposundaki `hwdef/RadiolinkF405` dosyalarından doğrulananlar (9 Aralık 2026):

- İşlemci STM32F405, dahili flash 1024 KB; 48 KB önyükleyiciye ayrılmış.
- ArduPilot bu kartta flash yerinden kazanmak için küçültülmüş sürücü kümesiyle (`minimize_fpv_osd.inc`) derleniyor.
- 128 MB harici W25N01G flash yalnızca uçuş kaydı için kullanılıyor.
- Beş UART var; UART4 "User" olarak boş. Dahili pusula yok.
- Üretici ArduPilot, Betaflight ve INAV desteği bildiriyor.

Bunun tasarıma etkisi:

| Konu | Önceki varsayım | Yeni durum |
|---|---|---|
| Uçuş yazılımı | PX4 | ArduPilot (Copter). PX4'te bu kart için hedef olup olmadığına bakmadım |
| Simülasyon | PX4 SIH | ArduPilot SITL; eylem tablosundaki komutlar orada denenmeli |
| Modelin çalıştığı yer | STM32H743 yardımcı kart | 1 MB'lık model, uçuş yazılımıyla aynı 1 MB flash'a sığmaz. Model ayrı bir yardımcı kartta çalışır ve F405'e UART4 üzerinden MAVLink ile bağlanır |
| Konum komutları | Var sayıldı | `YAKLAS`, `UZAKLAS`, `HAREKET` için GPS ve harici pusula gerekir |

Üç donanım yolu var:

1. **F405 + ESP32-S3 yardımcı kart (öneri).** F405 ArduPilot ile uçar, model ESP32-S3'te çalışır. Tasarımdaki ikinci hedef kart zaten buydu; tek ek alım ucuz bir geliştirme kartı.
2. **F405'i yalnızca çıkarım kartı olarak kullanmak.** Uçuş yazılımı silinir, kart modeli çalıştırır ve gecikme ölçülür. Alım gerekmez, ama kart o sırada uçamaz ve model ile çalışma zamanı birlikte yaklaşık 976 KB'a sığmak zorundadır. Cortex-M4 168 MHz olduğu için gecikme Bölüm 2'deki STM32H7 tahmininden yüksek çıkar; ne kadar olduğu ölçülmedi.
3. **Yalnızca simülasyon.** Model PC'de int8 çalışır, ArduPilot SITL'e komut gönderir; kart sonraya kalır.

## 4. Bölümler arası uzlaştırma

Üç bölüm paralel yazıldığı için aşağıdaki noktalarda ayrıştılar. Geçerli olan sağdaki sütundur.

| Konu | Ayrışma | Geçerli karar |
|---|---|---|
| Eylem kümesi | Bölüm 2 "24 sınıf, 7 yuva" varsaydı; Bölüm 3 `INIS`, `GIT`, `RTL` adlarını kullandı | Bölüm 1'deki 15 eylem + `REDDET` ve oradaki adlar |
| Çıkış başlıkları | Bölüm 2 tek eylem sınıflandırıyor, Bölüm 1 üç adımlı plan istiyor | Üç adım başlığı: 1. adım 21 sınıf (15 eylem + 6 ret nedeni), 2. ve 3. adım 16 sınıf (15 eylem + yok). Token düzeyinde BIO argüman etiketi ve 3 sınıflı adım etiketi |
| Model boyutu | Bölüm 2: 973.768 bayt | Yeni başlıklarla yaklaşık 978.000 bayt (benim hesabım: 75 çıkış satırı × 120 bayt, eskisi 39 satır). Kesin sayı yuva listesi donunca yeniden hesaplanacak |
| Tokenizer kolları | Bölüm 2: BPE, ek tabanlı, bayt | Dört kol: BPE, ek tabanlı, hece, bayt. Hece kolu HeceTokenizer yüzünden eklendi |
| Bütçe ablasyonu | Bölüm 3 d=128 varsaydı | Bölüm 2'deki A, B, C yapılandırmaları |
| Test boyutu | Bölüm 1: 2000 çift; Bölüm 3: en az 700 çift | 2000 çift (kategori başına 300 + 200 denetim); Bölüm 3'ün alt sınırını karşılıyor |
| Tohum sayısı | Bölüm 2: 3; Bölüm 3: 5 × 3 | Ana karşılaştırmada 3 ön eğitim × 3 ince ayar tohumu; ablasyonlarda 1 × 3 |
| Gecikme hedefi | Bölüm 2: 300 ms; Bölüm 3: p95 ≤ 200 ms | STM32H743'te p95 ≤ 200 ms. ESP32-S3 için eşik yok, yalnızca raporlanır |
| `REDDET` puanlaması | Bölüm 3: "RED çift doğruluğunda yanlış sayılır" | Altını `REDDET` olan öğede ret doğrudur; altını plan olan öğede yanlıştır |

Hece kolu ve üç adım başlığı Bölüm 2'deki 50 GPU-saatlik tahmini artırır: ön eğitim koşusu 18'den 24'e çıkar (4 tokenizer × 2 maskeleme × 3 tohum). Yeni toplam yaklaşık 65 H100-saat; bu da tahmin.

## 5. En büyük riskler

1. **Kural tabanlı çözümleyici sentetik testi çözebilir.** Veri şablonla üretiliyor; düzenli ifade artı biçimbilim çözümleyicisi şablonlu testte çok yüksek puan alabilir. O durumda öğrenilmiş modelin değeri yalnızca insan yazımı ve gürültülü kümelerde gösterilebilir. Bu yüzden OOD-insan kümesi (300 çift) ikincil değil, sonucu belirleyen kümedir ve erken toplanmalıdır.
2. **Tokenizer farkı çıkmayabilir.** Samo ve Merlo (arXiv 2602.05648) Türkçede saydam biçimbilim yüzünden farklı tokenizasyonların fiil çekimini benzer yakaladığını bildiriyor. Fark 3 puanın altında kalırsa ikinci iddia "fark yok" bulgusu olarak raporlanır.
3. **MAVLink komutları PX4'te desteklenmeyebilir.** Eylem tablosu yalnızca `common.xml` tanımlarına dayanıyor. `MAV_CMD_CONDITION_YAW`, `MAV_CMD_DO_PAUSE_CONTINUE` ve `MAV_CMD_DO_CHANGE_SPEED` için PX4 davranışı denenmedi.
4. **Bazı altın etiketler tartışmalı.** "-meden" için "-meksizin" okuması, "Kuleden fotoğrafla", "Doksan dereceye dön" gibi cümleler yazarın sezgisine dayanıyor. İki işaretçinin anlaşamadığı çiftler testten çıkacak; bu, bazı kategorileri küçültebilir.
5. **Gecikme tahminleri ölçüme dayanmıyor.** STM32H7 için 65–130 ms, türetilmiş bir işlem hızından geliyor. Bayt tokenizasyon kolu (dizi 3 kat uzun) hedef gecikmeyi büyük olasılıkla aşar.
6. **Cihazdaki C çözücü Zemberek ile birebir bölütlemeyebilir.** Eğitimde ve cihazda farklı bölütleme doğruluğu sessizce düşürür. Örtüşme oranı ölçülüp raporlanmalı.

## 6. Önceden kaydedilecek ölçütler

| Ölçüt | Başarı | Başarısız |
|---|---|---|
| Çift doğruluğu (1 MB int8, test) | ≥ %85 | < %70, ya da kural tabanından anlamlı derecede iyi değil |
| Kritik çiftlerde tehlikeli yürütme | ≤ %0,5 | > %2 |
| %1 riskteki kapsama | ≥ %80 | < %50 |
| Ek tabanlı ile BPE farkı | ≥ 3 puan, güven aralığı sıfırı dışlıyor | İkinci iddia geri çekilir |
| Büyük LLM tavanına uzaklık | ≤ 10 puan | > 25 puan |
| MCU | Bütçe içinde, p95 ≤ 200 ms | Hedef kartta çalışmıyor |

Eşiklerin hepsi tahmindir ve pilot sonuçlarından önce dondurulmalıdır. Üç ana hipoteze Holm-Bonferroni uygulanır; ablasyonlar keşif amaçlı raporlanır.

## 7. Yol haritası

| Aşama | İş | Çıkış ölçütü |
|---|---|---|
| A0 | PX4 SIH kurulumu; 15 eylemin her birini MAVSDK ile tek tek yürüt | Desteklenmeyen komutlar değiştirildi, eylem kümesi donduruldu |
| A1 | Çekim modülü ve birim testleri; şablon üretici; 2000 çiftlik pilot | Üretilen her biçim çözümleyiciden geçiyor |
| A2 | Kural tabanlı çözümleyici ve gövdeye bakan alt sınır tabanı | Alt sınırın çift doğruluğu %5'in altında (sızıntı yok) |
| A3 | OOD-insan kümesinin toplanması; iki işaretçiyle doğrulama | Kappa ≥ 0,80; tartışmalı çiftler ayrıldı |
| A4 | Dört tokenizer; komut başına token sayısının ölçülmesi; tek tohumlu ön eğitim pilotu | Bölüm 2'deki dizi uzunluğu tahminleri ölçümle değiştirildi |
| A5 | Eşiklerin dondurulması; tam deney matrisi | Test kümesine bir kez bakıldı |
| A6 | Nicemleme; C çalışma zamanı; STM32H743 ölçümleri | PC ile kart çıktısı 1000 girdide aynı |
| A7 | Yazım ve veri kartı | — |

A0, A1 ve A2 GPU gerektirmez. A2 ve A3'ün sonucu birinci riski erken gösterir: kural tabanı insan yazımı kümede de modeli geçiyorsa proje yeniden çerçevelenmelidir.

## 7.1 A0–A2 sonuçları (9 Aralık 2026)

Ayrıntılar `docs/raporlar/` altında. Özet:

- **A0 (ArduPilot Copter 4.7.3 SITL).** 15 eylemin hepsi yürütülebiliyor; 33 altın senaryo üçer kez koşuldu ve 99 koşunun hepsi durum yüklemlerini geçti. On yanlış plan senaryosunun hepsi yakalandı. Bölüm 1'deki eşlemelerin üçü olduğu gibi çalışmıyor: `DO_REPOSITION` yalnızca `COMMAND_INT` ile kabul ediliyor, `NAV_LAND` koordinatı yok sayıyor, `DO_PAUSE_CONTINUE` iniş ve eve dönüşü durdurmuyor. Çalışan karşılıklar `sitl/yurutucu.py` içinde.
- **A1 (pilot veri).** 2000 çift, 4000 benzersiz cümle; eğitim, geliştirme ve test arasında cümle, şablon ve yer adı örtüşmesi sıfır. Şablon ayrıklığı sığ: 29 çekirdek kalıbın hepsi üç bölümde de var, ayrım önek, sonek, yer adı ve eşanlamlıdan geliyor.
- **A2 (taban çizgileri, pilot test, 402 çift).** Kurallar teste bakılmadan donduruldu ve bir kez çalıştırıldı.

| Taban | Çift doğruluğu [%95 GA] | Yanlış yürütme | Olumsuzluk çevirme |
|---|---|---|---|
| Kural tabanlı | %84,6 [81,1, 88,1] | %3,1 | %0 |
| Gövdeye bakan (denetim çiftleri hariç) | %0,6 [0,0, 1,4] | %71,2 | %91,7 |

Kural tabanının 104 hatalı öğesinin 79'u ret, 25'i yanlış plan. Retlerin neredeyse hepsi sözlükte olmayan bir fiil ("tırman") ya da yer adından ("köşk", "santral") geliyor; ek çözümlemesinden gelen bir olumsuzluk hatası yok. En zayıf kategori hâl ekleri (%64,2).

Bunun anlamı: §5'teki birinci risk gerçekleşti. Öğrenilmiş modelin §6'daki %85 eşiği, elle yazılmış 600 satırlık bir çözümleyicinin ilk denemede aldığı puanla aynı; sözlüğü büyütmek kural tabanını daha da yükseltir. Sentetik testte hedef "kural tabanını geçmek" olamaz. Model ancak (a) görmediği fiil ve yer adlarında kural tabanının reddettiği yerde doğru yürüterek, (b) insan yazımı ve gürültülü cümlelerde fark yaratabilir. İkisi de henüz ölçülmedi.

## 7.2 Zor test kümeleri ve kural tabanı (9 Aralık 2026)

Kümeler `veri/zor/` altında, ayrıntılar `docs/raporlar/A3a`–`A3d` dosyalarında. İki kural tabanı da kümeler üretilmeden önce donduruldu ve her kümede bir kez çalıştırıldı. "Kural + yer sözlüğü", görev yapılandırmasındaki kapalı yer adı listesini bilen sürümdür; pilot test sonucu görüldükten sonra tasarlandı, yani ön kayıtsızdır.

| Küme | Çift | Kural (dondurulmuş) | Kural + yer sözlüğü |
|---|---|---|---|
| Pilot test (sentetik, temiz) | 402 | %84,6 [81,1, 88,1] | %93,5 [91,0, 95,8] |
| Serbest (elle, model yazımı) | 150 | %82,7 [76,7, 88,7] | %88,7 [83,3, 93,3] |
| Gürültü | 552 | %59,8 [55,6, 63,8] | %66,3 [62,3, 70,3] |
| Uzun ve devrik | 240 | %59,6 [53,3, 65,8] | %67,9 [62,1, 73,8] |
| Yeni çekirdek kalıplar | 360 | %45,6 [40,3, 50,8] | %51,9 [46,7, 57,2] |
| Yeni sözcükler | 360 | %17,8 [13,9, 21,7] | %40,0 [35,0, 45,0] |

Değerler çift doğruluğu ve %95 güven aralığıdır. Olumsuzluğu ters anlama oranı bütün kümelerde %0.

Kırılımlar:

- **Gürültü.** Köke ya da yer adına dokunan harf hatasında çift doğruluğu %2,0 (150 çift) ve yanlış yürütme %18,7. Öteki gürültü türlerinde %72–88 (yer sözlüğüyle %82–95).
- **Yeni kalıplar.** Kip kategorisinde %0 ("-mak zorundasın", "-man gerek", "-manı istiyorum"), zaman ve koşulda %27.
- **Yeni sözcükler.** Yalnızca yer adı yeni olduğunda yer sözlüğü kural tabanını %33'ten %99'a çıkarıyor. Fiil yeni olduğunda %13–20'de kalıyor.
- **Bozuk ek (229 öğe, altın ret).** Kural tabanı öğelerin %71,2'sini reddediyor, %28,8'inde bir plan yürütüyor.
- **Serbest kümenin etiket uzlaşması.** İkinci işaretçi altınları görmeden 300 öğenin 300'üne aynı planı verdi; 13'ünde emin olmadığını yazdı. İki işaretçi de aynı model ailesinden olduğu için bu, insan doğrulamasının yerini tutmaz.

Ne anlama geliyor:

1. Kural tabanı temiz ve tanıdık girdide güçlü, bağımsız yazılmış serbest cümlelerde de düşmüyor. Öğrenilmiş modelin oralarda geçmesi beklenmemeli; hedef yetişmek olmalı.
2. Farkın oluşabileceği dört yer ölçüldü: yeni fiiller, yeni tümce kalıpları, kökteki yazım hatası ve bozuk ekin reddi. Modelin bunlarda daha iyi olduğu henüz gösterilmedi; pilot eğitim kümesi yalnızca 29 kalıp içerdiği için model de yeni kalıplarda düşebilir.
3. Kural tabanı sabit bir hedef değil: fiil sözlüğü ve birkaç kalıp eklenerek yükseltilebilir. Adil karşılaştırma, ikisine de aynı geliştirme verisini gösterip görülmemiş kümede ölçmektir.
4. Zor kümeleri üreten işçi kural tabanının kodunu görmedi, ama §7.1'deki özetten zayıflıklarının türünü biliyordu. Kümeler kural tabanının aleyhine seçilmiş sayılmalı.

Karar bekleyen bir altın kuralı: kökü yanlış yazılmış fiilde ("alçal" yerine "alaçl") altın şu an eylemin yürütülmesi. Güvenlik açısından ret de savunulabilir; o durumda kural tabanının bu alt kümedeki puanı tersine döner.

## 7.3 İlk model pilotu (9 Aralık 2026, tek tohum)

Ayrıntı `docs/raporlar/A4b-model.md`. Yapılandırma B (938.506 parametre, fp32; nicemleme yok), Türkçe Wikipedia'da 39 dakikalık maskeli ön eğitim, 2800 öğeyle ince ayar. Toplam 1,2 GPU-saat. Tahmin dosyalarını puanlayıcıyla kendim yeniden puanladım; sayılar raporla aynı.

Bu arada §7.2'deki gürültü satırı değişti: kullanıcı kararıyla kökü bozuk fiil ve yer adında altın artık ret. Gürültü kümesi 402 çift ve 300 tekil kökü bozuk öğe olarak puanlanıyor.

Çift doğruluğu (%):

| Küme | Çift | BPE, ön eğitimsiz | BPE + ön eğitim | Ek tabanlı + ön eğitim | Kural (dondurulmuş) | Kural + yer sözlüğü |
|---|---|---|---|---|---|---|
| Pilot test | 402 | 55,2 | 65,2 | 77,6 | 84,6 | 93,5 |
| Serbest | 150 | 37,3 | 49,3 | 52,7 | 82,7 | 88,7 |
| Gürültü (kökü bozuklar hariç) | 402 | 45,0 | 55,0 | 62,7 | 81,3 | 90,3 |
| Uzun ve devrik | 240 | 25,0 | 42,1 | 62,5 | 59,6 | 67,9 |
| Yeni çekirdek kalıplar | 360 | 24,2 | 30,6 | 32,8 | 45,6 | 51,9 |
| Yeni sözcükler | 360 | 21,4 | 50,0 | 45,0 | 17,8 | 40,0 |

Reddedilmesi gereken öğelerde bir plan yürütme oranı (%):

| Küme | Öğe | BPE, ön eğitimsiz | BPE + ön eğitim | Ek tabanlı + ön eğitim | Kural (iki sürüm) |
|---|---|---|---|---|---|
| Bozuk ek | 229 | 68,6 | 80,3 | 80,8 | 28,8 |
| Kökü bozuk (gürültü) | 300 | 49,3 | 50,7 | 56,7 | 32,7 |

Olumsuzluğu ters anlama oranı kural tabanında her kümede %0; en iyi model koşulunda (ek tabanlı) kümeye göre %0,8 ile %17,5 arasında.

Okuma:

1. Model kural tabanının gerisinde: pilot testte 7 ile 16 puan, serbest kümede 30 ile 36 puan. A4b raporundaki "gürültüde aynı düzeyde" cümlesi eski paydaya dayanıyor; aynı 402 çiftte model 19 ile 28 puan geride.
2. Modelin önde olduğu tek küme yeni sözcükler (%45–50'ye karşı %17,8 ve %40,0).
3. Güvenlik ölçülerinde model açıkça daha kötü: bozuk eki ve bozuk kökü reddetmek yerine yürütüyor, olumsuzluğu ters anlıyor.
4. Ön eğitim her kümede kazanç sağlıyor. Ek tabanlı tokenizer pilot testte ve uzun cümlelerde BPE'den iyi, yeni sözcüklerde BPE önde. Tek tohum olduğu için bu bir yön işaretidir.
5. Pilot testteki kaybın büyük kısmı yeni yer adlarının etiketlenmemesinden geliyor; yer sözlüğü modele etiketlemede verilmiyor.
6. Geliştirme kümesi testten çok kolay (ek tabanlı: geliştirmede %99,0, testte %77,6). Geliştirme kümesi yalnızca altı yer adı içeriyor ve seçim onun üzerinde yapıldı; kapsama-risk eğrisi bu yüzden bilgi vermiyor.

Denenmeyenler: birden çok tohum, hiperparametre taraması, ek düzeyinde maskeleme, eşikli ret, hece ve bayt kolları, nicemleme, SITL'de yürütme.

## 7.4 Güçlendirme turu (9 Aralık 2026, 3 ince ayar tohumu)

Ayrıntı `docs/raporlar/A5a-veri.md` ve `A5b-model.md`. Değişenler: eğitim verisi 2800 öğeden 33.300'e (92 kalıp, 306 yer adı, 3300 tekil ret öğesi, gürültü artırma), yer sözlüğü modele ikili bir girdi özelliği olarak verildi (+112 parametre), ek tabanlı tokenizer'ın kök kapsamı düzeltildi, zor bir geliştirme kümesi ve ağırlık ortalamasıyla seçim. Bu tur 1,3 GPU-saat; iki turun toplamı yaklaşık 2,5.

**Ölçüm sınırı.** Yedi test kümesinin sonuçları bu turdan önce biliniyordu ve tasarım kararları onlara bakılarak verildi. Eğitimle test arasında cümle, yer adı ve fiil örtüşmesi sıfır (kendi denetimim de aynı sonucu verdi), ama yeni eğitim kalıplarının bir kısmı test kalıplarına yapıca yakın ve ret örnekleri test kümeleriyle aynı bozma yöntemiyle üretildi. Bu sayılar doğrulayıcı değildir.

Çift doğruluğu (%; model satırları 3 tohum ortalaması, eşiksiz):

| Küme | Çift | BPE | Ek tabanlı | Kural (dondurulmuş) | Kural + yer sözlüğü |
|---|---|---|---|---|---|
| Pilot test | 402 | 78,4 | 79,7 | 84,6 | 93,5 |
| Serbest | 150 | 60,9 | 62,0 | 82,7 | 88,7 |
| Gürültü | 402 | 71,0 | 74,2 | 81,3 | 90,3 |
| Uzun ve devrik | 240 | 92,5 | 81,0 | 59,6 | 67,9 |
| Yeni çekirdek kalıplar | 360 | 34,8 | 41,3 | 45,6 | 51,9 |
| Yeni sözcükler | 360 | 40,2 | 35,1 | 17,8 | 40,0 |

Güvenlik ölçüleri (%):

| Ölçü | BPE | Ek tabanlı | Önceki tur (ek) | Kural |
|---|---|---|---|---|
| Bozuk ekte plan yürütme (229 öğe) | 3,6 | 4,7 | 80,8 | 28,8 |
| Bozuk kökte plan yürütme (300 öğe) | 12,9 | 13,8 | 56,7 | 32,7 |
| Olumsuzluğu ters anlama, yeni kalıplar | 2,0 | 11,4 | 10,6 | 0 |
| Olumsuzluğu ters anlama, serbest | 3,0 | 3,0 | 2,2 | 0 |
| Yanlış yürütme, serbest | 14,8 | 16,7 | 24,0 | 2,7 |

Okuma:

1. Kural tabanı dört kümede hâlâ önde: pilot test, serbest (20 ile 27 puan), gürültü ve yeni kalıplar.
2. Model uzun ve devrik cümlelerde açık farkla önde (%81–92'ye karşı %60–68). Yeni eğitim verisi bu tür sarmal ve devrik kalıpları içerdiği için kazancın bir kısmı ölçüm sınırından gelebilir.
3. Bozuk ek ve bozuk kökte model artık kural tabanından daha az yürütüyor; ret örnekleri çıkarılınca bu oran %99 ve %87'ye fırlıyor. Ama bu örnekler testle aynı yöntemle üretildi.
4. Olumsuzluğu ters anlama ve genel yanlış yürütmede kural tabanı hâlâ daha güvenli.
5. Yeni sözcüklerde model geriledi (BPE 50,0 → 40,2); ret oranı arttı. Olası neden, modelin tanımadığı fiili reddetmeyi öğrenmesi; incelenmedi.
6. Yer özelliği işe yarıyor: kapatılınca pilot test 79,1'den 67,2'ye düşüyor (tek tohum).
7. Ek tabanlı ile BPE arasında tutarlı bir kazanan yok: ek tabanlı yeni kalıplarda ve gürültüde, BPE uzun cümlelerde ve yeni sözcüklerde önde. Zor geliştirme kümesinde ek tabanlı belirgin iyi (%42–52'ye karşı %19–31), ama o kümenin genellemeyi temsil ettiği gösterilmedi.
8. Güven eşiği hedefi tutmadı: geliştirmede %2 yanlış yürütmeye ayarlanan eşik test kümelerinde %17'ye kadar çıkıyor ve BPE'de neredeyse her şeyi reddettiriyor.

Model satırlarını tahmin dosyalarından kendim yeniden puanladım; rapordaki ortalamalarla aynı.

## 7.5 Doğrulama ölçümü (9 Aralık 2026)

Ön kayıt `docs/onay/on-kayit.md`, sonuç `docs/onay/sonuc.md`. Sistemler donduruldu; kimsenin görmediği 500 öğelik bir kümeyi başka bir model ailesi (Gemini 4 Neon) elle yazdı, ikinci işaretçi kör etiketledi (500 öğenin 500'ünde plan aynı), her sistem bir kez ölçüldü.

| Sistem | Çift doğruluğu (200 çift) | Yanlış yürütme | Olumsuzluğu ters anlama | Altını ret olanlarda yürütme |
|---|---|---|---|---|
| Kural (dondurulmuş) | %68,5 [62,1, 74,9] | %11,4 | %0 | %12,8 |
| Kural + yer sözlüğü | %82,5 [77,1, 87,6] | %6,4 | %0 | %12,8 |
| BPE modeli (3 tohum) | %63,3 (62,5–64,5) | %12,8 | %1,8 | %11,2 |
| Ek tabanlı model (3 tohum) | %60,3 (57,0–63,0) | %12,4 | %5,5 | %7,4 |

Sonuç:

1. Model, yer sözlüğünü bilen kural tabanının 18 ile 26 puan gerisinde; altı karşılaştırmanın altısında aralık sıfırın altında.
2. Dondurulmuş kural tabanına karşı model 4 ile 12 puan geride görünüyor, ama altı aralığın beşi sıfırı içeriyor; hüküm verilemiyor.
3. Ek tabanlı tokenizer'ın BPE'ye üstünlüğüne dair kanıt yok. §2'deki ikinci iddia bu veriyle desteklenmiyor.
4. Ret öğelerinde model biraz daha az yürütüyor (özellikle bilinmeyen yer adında), ama görülmüş kümelerdeki büyük üstünlük burada yok: bozuk ekte model %15–35, kural %30.
5. Olumsuzluğu ters anlamayan tek sistem kural tabanı.

§6'daki ölçütlerle: çift doğruluğu %70 eşiğinin altında ve kural tabanından iyi değil; ek tabanlı ile BPE farkı yok. Bu hâliyle proje kendi başarı ölçütlerini karşılamıyor. Küme model yazımı ve 200 çift; ayrıntılı sınırlar sonuç dosyasında.

## 7.6 Melez sistem (9 Aralık 2026, keşif amaçlı)

Ayrıntı `docs/onay/melez-sonuc.md`. Kural tabanı "anlamadım" ya da "argüman eksik" derse modelin tahmini kullanılır; yapılandırma görülmüş kümelerde seçildi (yer sözlüklü kural + BPE modeli, eşiksiz).

| Ölçü (doğrulama kümesi) | Kural + yer sözlüğü | Melez | Yalnız BPE modeli |
|---|---|---|---|
| Çift doğruluğu | %82,5 | %86,8 (86,0–88,0) | %63,3 |
| Yanlış yürütme | %6,4 | %8,9 | %12,8 |
| Olumsuzluğu ters anlama | %0 | %0 | %1,8 |
| Altını ret olanlarda yürütme | %12,8 | %18,3 | %11,2 |

Melez üç tohumda da kural tabanını geçiyor (+3,5 ile +5,5 puan, aralıklar sıfırın üstünde; 7–11 çift kazanç, kayıp yok), ama reddedilmesi gereken öğelerde daha çok yürütüyor. Model tek başına kural tabanına yetişemiyor, ama kural tabanının reddettiği girdilerin bir kısmını doğru çözüyor. Bu ölçüm ön kayıtlı değil; doğrulayıcı sayılması için yeni bir kümede yinelenmeli.

## 8. Karar bekleyen sorular

1. §3.1'deki üç donanım yolundan hangisi seçilecek? Drone'un geri kalanı (gövde, motor, ESC, GPS, pusula, alıcı) elde var mı?
2. OOD-insan kümesi için 5–10 Türkçe konuşur ve iki işaretçi bulunabilir mi?
3. Olumsuz buyruğun `BEKLE` sayılması kabul mü, yoksa ayrı bir `IPTAL` eylemi mi isteniyor?
4. Koşullu komutlar ("rüzgâr artarsa in") kapsam dışı kalsın mı?
5. Çıktı bir makale mi, açık veri kümesi mi, yarışma projesi mi? Hedef, istatistik yükünü ve yazım biçimini değiştirir.

## 9. Doğrulanmayanlar

Her bölüm dosyasının sonunda kendi "Doğrulanmadı" listesi var. En önemlileri:

- Literatürdeki hiçbir çalışmanın tam metni okunmadı. Semantic Scholar sorgularının 7'si kotaya takıldı; Japonca, Korece ve Hintçe üzerine komşu çalışmalar kaçmış olabilir.
- Gecikme, RAM, enerji, GPU-saat, token sayısı ve eğitim kümesi boyutu tahmindir.
- MAVLink komutlarının PX4'teki desteği denenmedi.
- Türkçe örnek çiftler yalnızca model tarafından denetlendi; anadili konuşur onayı yok.
- §4'teki yeni başlık boyutu ve 65 GPU-saat benim kaba hesabım; Bölüm 2'deki betikle yeniden üretilmedi.
