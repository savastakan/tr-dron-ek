# Tek ekle ayrışan Türkçe dron komutları: sonuç raporu

Tarih: 9 Aralık 2026. Bu rapor tek başına okunabilir; ayrıntılar ve deney günlüğü `docs/tasarim.md`, ön kayıtlı ölçüm `docs/onay/` altındadır.

## Özet

- **Soru:** Dron üzerinde çalışacak yaklaşık 1 MB'lık bir Türkçe dil modeli, tek bir ekin anlamı değiştirdiği komutları ("in" / "inme", "beş metre çık" / "beş metreye çık") doğru ve güvenli biçimde eyleme çevirebilir mi?
- **Yanıt:** Bu çalışmadaki hâliyle hayır. Elle yazılmış kural tabanlı çözümleyici, kimsenin görmediği doğrulama kümesinde çift doğruluğunda %82,5 aldı; model %60–63'te kaldı.
- **Güvenlik:** Olumsuzluğu ters anlamayan tek sistem kural tabanı (%0). Model %1,8–5,5 oranında "inme" denildiğinde iniyor.
- **Tokenizer:** Ek tabanlı tokenizer'ın BPE'den iyi olduğuna dair kanıt çıkmadı.
- **Melez:** Kural tabanının reddettiği yerde modele düşmek çift doğruluğunu %86,8'e çıkardı, ama reddedilmesi gereken komutları yürütme oranını %12,8'den %18,3'e yükseltti. Bu ölçüm keşif amaçlıdır.

## Görev

Girdi yazılı bir Türkçe komuttur. Çıktı, 15 eylemlik kapalı bir kümeden en çok üç adımlık bir plan ya da "emin değilim, tekrar et" anlamına gelen rettir. Motor kapatma gibi tehlikeli komutlar çıktı kümesinde bilerek yoktur. Yer adları göreve özgü kapalı bir sözlükten gelir.

Ölçüm birimi minimal çifttir: iki cümle tek bir ekle ayrılır ve doğru planları farklıdır. Çift, iki üyesi de doğru yapılırsa doğru sayılır. Altı kategori vardır: olumsuzluk, hâl ekleri, kip, zaman ve koşul, soru, sayı ve ölçü.

## Kurulan parçalar

| Parça | Ne | Durum |
|---|---|---|
| Veri üretici | Çekim kurallarıyla şablon tabanlı üretim; 92 çekirdek kalıp, 306 yer adı, 33.300 eğitim öğesi | Çalışıyor, testli |
| Kural tabanı | Düzenli ifade ve elle yazılmış ek soyucu; yaklaşık 750 satır (kurallar ve sözlük) | Dondurulmuş iki sürüm |
| Model | 4 katmanlı kodlayıcı, 938.618 parametre; Türkçe Wikipedia'da maskeli ön eğitim | fp32; nicemleme yapılmadı |
| Uçuş simülasyonu | ArduPilot Copter 4.7.3 SITL; 15 eylemin yürütücüsü ve durum yüklemleri | Eylemler doğrulandı; sistem tahminleri simülasyonda puanlanmadı |
| Puanlayıcı | Çift doğruluğu, yanlış yürütme, olumsuzluğu ters anlama; çift düzeyinde bootstrap | Çalışıyor, testli |

Kural tabanının iki sürümü var. İlki kendi yerleşik yer adı listesini kullanır. İkincisi görevin kapalı yer sözlüğünü dışarıdan alır; model de aynı sözlüğü bir girdi özelliği olarak alır.

## Yöntem

1. **Geliştirme.** Pilot test kümesi ve altı zor küme (yeni kalıplar, yeni sözcükler, gürültü, bozuk ek, uzun cümleler, elle yazılmış serbest cümleler) iki tur boyunca kullanıldı. Model ve eğitim verisi bu kümelerin sonuçları görülerek iyileştirildi; bu yüzden o sayılar doğrulayıcı değildir.
2. **Dondurma ve ön kayıt.** Altı model ağırlığı ile kural tabanı dosyalarının özetleri kaydedildi. Ölçüler, karar kuralları ve beklenti, doğrulama kümesi yazılmadan önce yazıldı.
3. **Doğrulama kümesi.** 200 minimal çift ve 100 tekil ret öğesi. Projede hiçbir veri ya da sonuç görmemiş, başka bir model ailesinden bir işçi (Gemini 4 Neon) elle yazdı. İkinci bir işaretçi (Claude Opus 5.5) altınları görmeden yeniden etiketledi: 500 öğenin 500'ünde plan aynı çıktı.
4. **Ölçüm.** Her sistem bir kez çalıştırıldı. Model için üç ince ayar tohumu.

## Doğrulama sonucu

| Sistem | Çift doğruluğu (200 çift) | Yanlış yürütme | Olumsuzluğu ters anlama | Reddedilmesi gerekeni yürütme (149 öğe) |
|---|---|---|---|---|
| Kural, yerleşik yer listesi | %68,5 [62,1, 74,9] | %11,4 | %0 | %12,8 |
| Kural + yer sözlüğü | %82,5 [77,1, 87,6] | %6,4 | %0 | %12,8 |
| BPE modeli | %63,3 (62,5–64,5) | %12,8 | %1,8 | %11,2 |
| Ek tabanlı model | %60,3 (57,0–63,0) | %12,4 | %5,5 | %7,4 |

Köşeli parantez %95 güven aralığı; yuvarlak parantez üç tohumun en düşük ve en yüksek değeri.

Önceden yazılan sorulara yanıtlar:

- **Model yer sözlüklü kural tabanının gerisinde.** Fark 18 ile 26 puan; altı karşılaştırmanın altısında aralık sıfırın altında.
- **Yerleşik listeli kural tabanına karşı hüküm verilemiyor.** Model 4 ile 12 puan geride görünüyor, ama altı aralığın beşi sıfırı içeriyor.
- **Ek tabanlı ile BPE arasında fark gösterilemedi.** Ortalamalar %60,3 ve %63,3; tohum aralıkları ucundan örtüşüyor.
- **Ret öğelerinde model biraz daha az yürütüyor.** Fark 149 öğede 10 ile 19 öğe arası ve çoğu bilinmeyen yer adından geliyor; kesin sayılmamalı.

Kategoriye göre model en çok olumsuzlukta (%39–41) ve zaman-koşul eklerinde (%42–55) geride; sayı ve ölçüde kural tabanıyla aynı düzeyde (%77–82).

## Melez sistem (keşif amaçlı)

Önce kural tabanı çalışır; "anlamadım" ya da "argüman eksik" derse modelin tahmini kullanılır. Yapılandırma yalnızca görülmüş kümelerde seçildi.

| Ölçü (doğrulama kümesi) | Kural + yer sözlüğü | Melez |
|---|---|---|
| Çift doğruluğu | %82,5 | %86,8 (86,0–88,0) |
| Yanlış yürütme | %6,4 | %8,9 |
| Olumsuzluğu ters anlama | %0 | %0 |
| Reddedilmesi gerekeni yürütme | %12,8 | %18,3 |

Kazanç üç tohumda da sıfırdan ayrılıyor (+3,5 ile +5,5 puan; 7–11 çift kazanç, kayıp yok). Bedeli, kural tabanının haklı olarak reddettiği girdilerin bir kısmını modelin yürütmesi. Doğrulama kümesi bu ölçümden önce görüldüğü için sonuç yeni bir kümede yinelenmeden doğrulanmış sayılmaz.

## Geliştirme sırasında görülenler

Bunlar görülmüş kümelerden gelir; yön gösterir, kanıt değildir.

- **Ön eğitim işe yarıyor.** İlk turda ön eğitimsiz model her çift kümesinde 6–29 puan geride kaldı.
- **Yer sözlüğünü modele vermek işe yarıyor.** Özellik kapatılınca pilot testte çift doğruluğu 79,1'den 67,2'ye düştü (tek tohum); maliyeti 112 parametre.
- **Ret örnekleri güvenliği belirliyor.** Eğitimden çıkarılınca model bozuk ekli girdilerin %99'unu yürütüyor. Ama eğitimde görmediği bozulma türlerinde kazanç küçülüyor: görülmüş kümede %4, doğrulama kümesinde %15–35.
- **Uzun ve devrik cümlelerde model kural tabanından iyiydi** (%81–92'ye karşı %60–68). Eğitim verisi bu tür cümleler içerdiği için bu fark doğrulama kümesinde ayrıca sınanmadı.
- **Güven eşiği hedefi tutmadı.** Geliştirmede %2 yanlış yürütmeye ayarlanan eşik başka kümelerde %17'ye kadar çıktı.

## Başlangıçtaki iddialardan ne kaldı

| İddia | Durum |
|---|---|
| Tek ekle ayrışan, güvenlik etiketli Türkçe dron komut çiftleri veri kümesi | Kuruldu. İnsan doğrulaması yok |
| 1 MB bütçede ek tabanlı tokenizer BPE'den iyidir | Desteklenmedi |
| 1 MB'lık model bu görevi mikrodenetleyicide güvenle çözer | Desteklenmedi: kural tabanının gerisinde, olumsuzluğu ters anlıyor |
| Ek kaynaklı yanlış yürütmenin çift düzeyinde ölçülmesi | Ölçüm yöntemi kuruldu ve kullanıldı; simülasyonda yürütmeli puanlama yapılmadı |

Çıkan asıl bulgu başlangıçta aranan değil: kapalı bir eylem kümesi ve düzenli bir ek sistemi olan bu görevde, birkaç yüz satırlık elle yazılmış kurallar küçük öğrenilmiş modeli geçiyor ve olumsuzlukta hiç yanılmıyor; model yalnızca kuralların kapsamadığı girdilerde tamamlayıcı.

## Sınırlar

- **İnsan yok.** Bütün cümleleri ve etiketleri dil modelleri yazdı. Tam etiket uzlaşması, iki modelin aynı belgeyi aynı okuduğunu gösterir; cümlelerin gerçek operatör dilini temsil ettiğini göstermez.
- **Küçük doğrulama kümesi.** 200 çiftle tek bir sistemin aralığı yaklaşık ±7 puan; 5 puanlık farklar ayırt edilemiyor.
- **Az model çabası.** İki tur, yaklaşık 2,5 GPU-saat, tek ön eğitim tohumu, koşu başına 30–40 dakikalık ön eğitim. Daha uzun ön eğitim, damıtma ya da ek düzeyinde maskeleme denenmedi; sonuç "bu çabayla yetişemedi" demektir, "yetişemez" değil.
- **Kural tabanı da sınırlı.** Yalnızca yazarının öngördüğü fiilleri ve kalıpları tanıyor; yeni fiillerde %13–20'ye düştüğü görüldü.
- **Donanım ve yürütme yok.** Model nicemlenmedi, mikrodenetleyicide çalıştırılmadı; sistem tahminleri simülasyonda yürütülerek puanlanmadı. "1 MB" hedefi parametre hesabına dayanıyor, ölçüme değil.
- **Eldeki kart.** Radiolink F405'in 1 MB'lık flash'ı uçuş yazılımıyla dolu; model ayrı bir yardımcı kart gerektirir.

## Dosya haritası

| Yol | İçerik |
|---|---|
| `docs/onay/on-kayit.md`, `sonuc.md` | Ön kayıt ve doğrulama sonucu |
| `docs/onay/melez-plan.md`, `melez-sonuc.md` | Melez ölçüm |
| `docs/tasarim.md` | Tasarım kararları ve tur tur deney günlüğü (§7.1–7.6) |
| `docs/raporlar/` | İşçi raporları (A0–A6) |
| `src/trdronek/` | Üretici, çekim, çözücü, puanlayıcı, kural tabanları, model |
| `egitim/` | Ön eğitim, ince ayar, tahmin ve melez betikleri |
| `sitl/` | ArduPilot SITL yürütücüsü ve durum yüklemleri |
| `veri/pilot/`, `veri/egitim2/`, `veri/zor/`, `veri/onay/` | Pilot, genişletilmiş eğitim, zor kümeler, doğrulama kümesi |
| `calisma/tur2/`, `calisma/onay/`, `calisma/melez/` | Ağırlıklar, tahminler, puanlar |

Testler: `.venv/bin/python -m pytest -q testler` (318 test).
