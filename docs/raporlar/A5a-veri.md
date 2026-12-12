# A5a raporu: genişletilmiş eğitim ve zor geliştirme verisi

Tarih: 9 Aralık 2026. Yazan: A5a işçisi. Görev: `docs/parcalar/gorev6-veri.md`.

Durum: **bitti.** `veri/egitim2/` altındaki dosyalar yazıldı. Eğitimde gidiş-dönüş 33.300/33.300, geliştirmede 1.208/1.208. Yedi test kümesine karşı bütün sızıntı ölçütlerinde örtüşme 0.

## 0. Biçim (model işçisi için)

Dosyalar `veri/egitim2/` altında:

| Dosya | İçerik |
|---|---|
| `egitim.jsonl` | Eğitim öğeleri: çiftler (iki satır) ve tekil ret öğeleri (bir satır) |
| `egitim_etiket.jsonl` | `egitim.jsonl` ile aynı sırada sözcük etiketleri |
| `gelistirme.jsonl` | Zor geliştirme kümesi: kendi kalıpları, yer adları ve eşanlamlıları; ret ve gürültülü öğeler dahil |
| `gelistirme_etiket.jsonl` | `gelistirme.jsonl` ile aynı sırada |
| `uretim_bilgisi.json` | Tohum, sayılar, kalıp listesi, yer adı listeleri |

**Öğe satırı.** `docs/parcalar/01-veri.md` §1.3 şemasıyla aynı, bir alan eklenmiş:

- `yer_sozlugu`: o öğe için geçerli yalın yer adlarının listesi. Öğenin hedef adları ve rastgele çeldiriciler içerir. Çözücüye (`cozucu.coz(..., yerler=oge["yer_sozlugu"])`) ve modelin yer özelliğine bu liste verilmeli.
- "Sözlükte olmayan yer adı" örneklerinde cümledeki yer adı bu listede yoktur ve altın `REDDET(eksik_arguman)` olur.

**Çiftler ve tekil öğeler.** Puanlayıcı (`puanla.py`) çiftleri `cift_id` ile kurar:

- Çiftlerin iki üyesi aynı `cift_id` değerini taşır (`uye` = `a` / `b`).
- Tekil ret öğelerinde `cift_id == id` ve `uye == "a"` olur. Bunların `fark_turu` alanı ret türünü verir: `bozuk_ek`, `bozuk_kok`, `bozuk_yer`, `sozlukte_yok`, `eksik_arguman`, `celiski`, `kapsam_disi`, `soru`, `teyit`.

**Öteki alanlar:**

- `yazim`: `temiz`, `ascii`, `kucuk_noktasiz`, `soru_isaretsiz`, `hata` (yalnız dolgu sözcüğünde harf hatası; altın değişmez), `bozuk_ek`, `bozuk_kok`, `bozuk_yer`.
- `bolum`: `egitim2` ya da `gelistirme2`.
- `sablon_id`: kalıp adı ve biçim indisi. Pilot kalıpları `OLU-tek-03` gibi pilottaki adlarını korur; yeni kalıplar `E2-...`, geliştirmeye özgü kalıplar `G2-...` önekini taşır.

**Etiket satırı.** A4a biçimiyle aynı (`docs/raporlar/A4a-etiket.md` §1):

```json
{"id": "...", "sozcukler": [...], "etiketler": [...], "adim_siniflari": [...]}
```

İki ek nokta var:

- Bu veride `2:...` etiketleri de geçiyor (iki adımlı planlarda 2. adımın yer adı ya da sayısı).
- `1:adet` etiketi geçiyor (fotoğraf sayısı).

Ret öğelerinin bütün sözcükleri `O` etiketlidir; adım sınıfı `{"eylem": "REDDET", ..., "neden": ...}` biçimindedir. `cozucu.coz` ile gidiş-dönüş, her öğenin kendi `yer_sozlugu` listesiyle denetlenir.

## 1. Ne yapıldı, nasıl çalıştırılır

| Dosya | İçerik |
|---|---|
| `src/trdronek/uret2.py` | Üretici: 358 adlık yer havuzu, eşanlamlılar, 63 yeni eğitim kalıbı, 12 geliştirme kalıbı, tekil ret öğeleri, gürültü, `yer_sozlugu`, etiketler (A4a işaretli kipiyle), üretim sırasında anlık sızıntı denetimi |
| `src/trdronek/egitim2_rapor.py` | Yedi test kümesine karşı sızıntı denetimi ve bu rapordaki istatistikler (`veri/egitim2/sizinti.json`) |
| `src/trdronek/cekim.py` | Eklenen ekler: 2. çoğul emir (`-In`, `-mAyIn`), `-mAlIyIz`, `mI-sInIz` sorusu, `-(y)AbildIn`. Eklenen istisnalar: alıntı sözcüklerde yumuşamama (market, feribot, kamyonet, bisiklet, ...), tek heceli yumuşayanlar (yurt, burç, bent), ince ek alanlar (katedral, lokal) |
| `src/trdronek/cozucu.py` | ASCII'ye katlanmış "İki" → "Iki" yazımını sayı olarak okur. Geriye uyumlu |
| `testler/test_egitim2.py` | 10 test: değişmez dosyaların özetleri, yeniden üretilebilirlik, boyutlar, şema, gidiş-dönüş, `2:`/`adet` etiketleri, sızıntı, geliştirmenin ayrıklığı, yer havuzunun çözücüyle geri bulunması |

```bash
cd /arf/scratch/stakan/mlm
.venv/bin/python -m trdronek.uret2 --kok . --cikis veri/egitim2     # ~40 sn (Zemberek yüklenir)
cd src && ../.venv/bin/python -m trdronek.egitim2_rapor ..           # sızıntı + istatistik
cd .. && .venv/bin/python -m pytest -q -p no:warnings testler/test_egitim2.py   # ~46 sn
```

Önceki test dosyalarım da (`test_cekim`, `test_uret`, `test_zor`, `test_etiket`) çekim ve çözücü değişikliğinden sonra yeniden çalıştırıldı; 132 testin hepsi geçti. `veri/pilot/` ve `veri/zor/` dosyalarının SHA-256 özetleri görev başındakiyle aynı; bunu bir test denetliyor. Pilot üreticisi bayt düzeyinde aynı çıktıyı veriyor (`cmp` ile denetlendi).

**Bir yanlış yazma ve düzeltmesi.** Bir deneme koşusunda çıktı yolunu yanlış verdim: `--kok ..` ile `--cikis ../veri/egitim2` birleşince yol proje dışına, `/arf/scratch/stakan/veri/egitim2` dizinine çıktı. Orada yalnız benim yazdığım beş dosya vardı; onları tek tek silip boş dizinleri kaldırdım. Başka bir şeye dokunulmadı.

## 2. Sözcükler

**Yer adları.** 358 adlık havuzun her biri beş hâlde (yönelme, ayrılma, belirtme, bulunma, tamlayan) Zemberek'ten geçirildi; çözümlenemeyen biçimi olan adlar elendi. Havuza şunlar girmedi:
- yedi test kümesinin `hedef` alanlarında geçen bütün adlar (programla okundu);
- `serbest_yerler.txt` (pilot eğitim adlarının yarısını da içeriyor), pilot test ve geliştirme adları, `yeni_sozcuk` kümesinin 30 adı;
- fiille ya da başka sözcükle karışacak adlar (bağ, yat, sal, gönder, koy, kanal ve benzerleri);
- yasak adların yakın türevleri (kayalık, gölet, ormanlık, çayırlık, kumsala yakın adlar).

| Küme | Ad | Yumuşayan | Ünlüyle biten (kaynaştırmalı) | İnce ek alan | İniş yeri |
|---|---|---|---|---|---|
| Eğitim | 306 | 67 | 100 | 4 (hal, katedral, lokal, terminal) | 42 |
| Geliştirme | 52 | 10 | 17 | 0 | 10 |

Eğitimin 306 adının hepsi bir öğede hedef olarak geçiyor; en az geçen ad 13 kez. İnce ek alan kökler dengelenemedi: Türkçede yer adı olabilecek bu tür sözcük çok az, dört tanede kaldı. Pilot eğitim adlarından test kümelerinde geçmeyen 22'si (anıt, bina, cami, depo, ...) havuzda; bu bilinçli.

**Fiil eşanlamlıları.**
- Eğitim: `IN` 4, `KALK` 3, `EVE_DON` 3, `YAKLAS` 4, `UZAKLAS` 2, `FOTO` 3, `BEKLE` 2, `DEVAM` 3, `VIDEO_BASLAT` 4, `VIDEO_DURDUR` 4, `ileri`/`geri`/`sol`/`sag` 2'şer. Tam liste `uretim_bilgisi.json` dosyasında.
- Geliştirmeye özgü: alçalıp in, havaya çık, eve geri git, sokul, bir fotoğraf çek.
- Yazılmayanlar: pilotun teste ayrılmış eşanlamlıları (kon, havalan, uç, tırman, ilerle, dur, geri çekil, resim çek, ...) ve `yeni_sozcuk` kümesinin 14 fiili. "var" (varmak) emri, varoluş bildiren "var" ile karıştığı için çıkarıldı.
- Kısıt: "yükselt", "alçal" ve "bak" ile kurulan kalıplarda dative uyumu gerektiği için eşanlamlı sayısı düşük kaldı.

**Zemberek.** Yazımı temiz öğelerdeki 2.146 (eğitim) ve 335 (geliştirme) benzersiz sözcükten çözümlenemeyenler yalnız "dron", "drona", "dronun".

## 3. Sayılar

### egitim: 33300 öğe, 15000 çift, 3300 tekil ret

| Kategori | Çift |
|---|---|
| olumsuzluk | 2500 |
| hal | 2500 |
| kip | 2500 |
| zaman_kosul | 2500 |
| soru | 2500 |
| sayi_olcu | 2500 |

- Altını ret olan öğe (çift üyeleri dahil): {'soru': 1892, 'eksik_arguman': 1616, 'kapsam_disi': 943, 'anlasilmadi': 900, 'teyit': 780, 'celiski': 300}
- Tekil ret öğeleri türe göre: {'bozuk_ek': 500, 'sozlukte_yok': 500, 'bozuk_kok': 400, 'bozuk_yer': 400, 'kapsam_disi': 400, 'eksik_arguman': 300, 'celiski': 300, 'soru': 300, 'teyit': 200}
- Çiftlerde gürültü (çift başına): temiz 12226 (%81.5), ascii 833 (%5.6), kucuk_noktasiz 779 (%5.2), soru_isaretsiz 712 (%4.7), hata 450 (%3.0)
- Soru işaretsiz: soru içeren 1441 çiftin 712'ü
- Kalıp sayısı: 92; kalıp başına çift en az 13, en çok 207
- İki adımlı plan: 5572 öğe
- `yer_sozlugu` uzunluğu: ortalama 8.0, en az 3, en çok 14

### gelistirme: 1208 öğe, 504 çift, 200 tekil ret

| Kategori | Çift |
|---|---|
| olumsuzluk | 84 |
| hal | 84 |
| kip | 84 |
| zaman_kosul | 84 |
| soru | 84 |
| sayi_olcu | 84 |

- Altını ret olan öğe (çift üyeleri dahil): {'soru': 99, 'eksik_arguman': 85, 'anlasilmadi': 60, 'celiski': 15, 'kapsam_disi': 15, 'teyit': 10}
- Tekil ret öğeleri türe göre: {'sozlukte_yok': 40, 'bozuk_ek': 30, 'bozuk_kok': 30, 'bozuk_yer': 30, 'eksik_arguman': 15, 'celiski': 15, 'kapsam_disi': 15, 'soru': 15, 'teyit': 10}
- Çiftlerde gürültü (çift başına): temiz 339 (%67.3), kucuk_noktasiz 57 (%11.3), ascii 48 (%9.5), soru_isaretsiz 35 (%6.9), hata 25 (%5.0)
- Soru işaretsiz: soru içeren 61 çiftin 35'ü
- Kalıp sayısı: 12; kalıp başına çift en az 42, en çok 42
- İki adımlı plan: 168 öğe
- `yer_sozlugu` uzunluğu: ortalama 7.9, en az 3, en çok 13

**Gürültü oranları.**
- Eğitim çiftlerinde ASCII %5,6, küçük harf + noktalamasız %5,2, soru işaretsiz %4,7 (soru içeren çiftlerin yaklaşık yarısı), dolguda harf hatası %3,0; çiftlerin %81,5'i temiz.
- Geliştirmede gürültü daha yüksek, çiftlerin %32,7'si.
- Altını değiştiren gürültü (bozuk kök, bozuk yer, bozuk ek) yalnız tekil ret öğelerinde.
- Küçük harf + noktalamasız gürültü ondalık virgülü korur ("2,5"). İlk sürüm virgülü de siliyordu ("25"); gidiş-dönüş testi yakaladı. A3a gürültü test kümesinde bu yüzden etkilenen öğe yok (kaynağında ondalık virgül olan 0 öğe; programla sayıldı).

**Tekil ret öğelerinin yöntemi:**
- `bozuk_ek`: A3a'nın `bozuk_ek` yöntemi. Ayrım sözcüğü iki asıl biçime eşit uzaklıkta, Zemberek'te çözümlenmeyen bir biçimle değiştirilir.
- `bozuk_kok` ve `bozuk_yer`: A3a'nın `hata_kok` yöntemi; kök içinde tek harf hatası. Bozuk yer adı öğenin kendi sözlüğünden çözülmemeli, bozuk fiil Zemberek'te çözümlenmemeli.
- `sozlukte_yok`: normal bir kalıp cümlesi; hedef adı `yer_sozlugu` listesinden çıkarılır ve altın `REDDET(eksik_arguman)` olur.
- `eksik_arguman`: gösterimsel ya da miktarsız buyruklar ("Oraya git.", "Yüksel.").
- `celiski`: "X ama X-mA" ya da "hem X hem Y" (zıt eylemler).
- `kapsam_disi`: kümede olmayan eylemler ("Motorları kapat.") ya da koşullar ("Batarya biterse in.").
- `soru` ve `teyit`: durum soruları ve "-AlIm mı / -sIn mi / -mAlI mıyız".

Çiftlerin içindeki ret altınları da sayıldığında altı ret nedeninin hepsi temsil ediliyor; en azı `celiski` (eğitimde 300).

## 4. Kalıp listesi

Eğitim 92 kalıp içeriyor: pilotun 29'u, 57 yeni ve 6 sarmal. Bunlara 12 geliştirme kalıbı eklenince toplam 104 eder. `E2-...` adları eğitim, `G2-...` adları geliştirme kalıbıdır. Sarmal kalıplar pilot çekirdeğini yeni hitap ve bağlam tümceleriyle sarar. Kalıp başına çift sayısı 13 ile 207 arasında. En az çiftli kalıp `E2-SOR-nereye` (13): B üyesi ("Nereye iniyorsun?") yalnız fiile bağlı olduğu için kapasitesi düşük. Tükenen kalıbın yerine aynı kategoriden başka bir kalıp üretilir.

| Kalıp | Kategori | Çift | Örnek (A / B) |
|---|---|---|---|
| E2-HAL-aradan | hal | 179 | Şimdi şemsiyeden rögara ulaş. / Şimdi rögardan şemsiyeye ulaş. |
| E2-HAL-dada | hal | 178 | Levhada fotoğraf al lütfen. / Levhadan fotoğraf al lütfen. |
| E2-HAL-devrik | hal | 178 | Şimdi yakınlaş kaldırıma. / Şimdi mesafe al kaldırımdan. |
| E2-HAL-hiza | hal | 178 | Hemen radarın hizasına gel. / Hemen radarın hizasından uzaklaş. |
| E2-HAL-inbekle | hal | 179 | Dron, fidanlığa in. / Dron, fidanlıkta bekle. |
| E2-HAL-izle | hal | 178 | Tamam, çalılığı izle. / Tamam, çalılığa yaklaş. |
| E2-HAL-sarmal | hal | 178 | Bana bak dron, karargâha yakınlaş, teşekkürler. / Bana bak dron, karargâhtan uzaklaş, teşekkürler. |
| E2-HAL-ustune | hal | 178 | Haydi pazarın üstüne in. / Haydi pazarın üstünde hareketsiz bekle. |
| E2-HAL-yakin | hal | 179 | Haydi fidanligin yakinina in. / Haydi fidanligin yakinindan uzaklas. |
| E2-KIP-abilir3 | kip | 139 | Hava aracı fidanlığa inebilir. / Hava aracı fidanlığa inemez. |
| E2-KIP-acak3 | kip | 139 | Araç foto çekecek. / Araç foto çekmeyecek. |
| E2-KIP-dahaiyi | kip | 139 | Dron, parka iniş yapman daha iyi. / Dron, parka iniş yapmaman daha iyi. |
| E2-KIP-devrik | kip | 138 | Şimdi gidebilirsin viyadüğe. / Şimdi gidemezsin viyadüğe. |
| E2-KIP-emir | kip | 139 | Dikkat, heliporta iniş emri verildi. / Dikkat, heliporta iniş emri iptal edildi. |
| E2-KIP-izin | kip | 139 | Dron, parkura inmene izin veriyorum. / Dron, parkura inmene izin vermiyorum. |
| E2-KIP-izin3 | kip | 139 | Artık dronun uçuşa başlamasına izin ver. / Artık dronun uçuşa başlamasına izin verme. |
| E2-KIP-meliyiz | kip | 139 | Artık kalkmalıyız. / Artık kalkmamalıyız. |
| E2-KIP-sarmal | kip | 138 | Operatör konuşuyor: ışık yeterli ve rota açık; yere inmelisin. / Operatör konuşuyor: ışık yeterli ve rota açık; yere inmemelisin. |
| E2-KIP-sart | kip | 139 | Bence kampa inmen şart. / Bence kampa inmen yasak. |
| E2-KIP-serbest | kip | 139 | Bence otluğa iniş serbest. / Bence otluğa iniş yasak. |
| E2-KIP-siniz | kip | 139 | Simdi foto cekebilirsiniz. / Simdi foto cekemezsiniz. |
| E2-KIP-uygun | kip | 139 | Artık beş metre yükselmen uygun olur. / Artık beş metre yükselmen uygun olmaz. |
| E2-OLU-alim | olumsuzluk | 156 | Artık maneje inelim. / Artık maneje inmeyelim. |
| E2-OLU-ama | olumsuzluk | 156 | Madene bak ama video çekme lütfen. / Madene bakma ama video çek lütfen. |
| E2-OLU-asla | olumsuzluk | 156 | Şimdi kampüse hemen iniş yap. / Şimdi kampüse asla iniş yapma. |
| E2-OLU-birak | olumsuzluk | 156 | Haydi pasaja yaklaşmaya başla. / Haydi pasaja yaklaşmayı bırak. |
| E2-OLU-degil | olumsuzluk | 156 | Mesireye değil, platoya in. / Platoya değil, mesireye in. |
| E2-OLU-devrik | olumsuzluk | 156 | haydi yaklaş terasa / haydi yaklaşma terasa |
| E2-OLU-ikiyer | olumsuzluk | 156 | Dron, harabeye yaklaşma, panayıra yaklaş. / Dron, harabeye yaklaş, panayıra yaklaşma. |
| E2-OLU-sarmal | olumsuzluk | 156 | Bana bak dron, 15 metre çık, teşekkürler. / Bana bak dron, 15 metre çıkma, teşekkürler. |
| E2-OLU-siz | olumsuzluk | 156 | Haydi yirmi metre cikin. / Haydi yirmi metre cikmayin. |
| E2-OLU-veama | olumsuzluk | 156 | Dron, iniş yap ve fotoğraf çek. / Dron, iniş yap ama fotoğraf çekme. |
| E2-OLU-yerine | olumsuzluk | 156 | Haydi hareketsiz beklemek yerine in. / Haydi inmek yerine hareketsiz bekle. |
| E2-SAY-burun | sayi_olcu | 181 | Lütfen burnunu yüz seksen dereceye çevir. / Lütfen burnunu yüz seksen derece çevir. |
| E2-SAY-fotoadet | sayi_olcu | 129 | Alti fotograf cek. / 6 fotograf cek. |
| E2-SAY-hareketdon | sayi_olcu | 174 | lütfen beş metre yüksel sonra sağa yüz otuz beş derece dön / lütfen sağa yüz otuz beş derece dön sonra beş metre yüksel |
| E2-SAY-hareketfoto | sayi_olcu | 173 | 8 metre çık ve videoyu başlat lütfen. / 8 metreye çık ve videoyu başlat lütfen. |
| E2-SAY-hiz | sayi_olcu | 159 | Hızını saniyede 4 metreye çıkar lütfen. / Hızını saniyede 4 metreye düşür lütfen. |
| E2-SAY-ikihareket | sayi_olcu | 185 | Dron, üç metre ileri git, sonra 10 metre alçal. / Dron, 10 metre alçal, sonra üç metre ileri git. |
| E2-SAY-saatyonu | sayi_olcu | 159 | Hemen saat yönünde altmış derece dön. / Hemen saat yönünün tersine altmış derece dön. |
| E2-SAY-sagasola | sayi_olcu | 161 | Tamam, sağa altmış derece dön. / Tamam, sola altmış derece dön. |
| E2-SAY-sarmal | sayi_olcu | 183 | Operatör konuşuyor: ışık yeterli ve hedef görünür durumda; 90 derece dön. / Operatör konuşuyor: ışık yeterli ve hedef görünür durumda; 90 dereceye dön. |
| E2-SAY-yukariasagi | sayi_olcu | 189 | Lütfen üç metre yukarı git. / Lütfen üç metre aşağı git. |
| E2-SAY-yukseklik | sayi_olcu | 91 | haydi dört metre yüksekliğe çık / haydi dört metre yüksel |
| E2-SOR-abildin | soru | 165 | Korta iniş yapabilir misin / Korta iniş yapabildin mi |
| E2-SOR-denetim | soru | 161 | Peki tepeciğe inebilirsin / Peki tepeciğe inebilir misin |
| E2-SOR-devrik | soru | 168 | Şimdi iniş yapar mısın adacığa? / Şimdi iniş yapıyor musun adacığa? |
| E2-SOR-di3 | soru | 172 | Artık hava aracı inişe geçsin. / Artık hava aracı inişe geçti mi? |
| E2-SOR-iyor3 | soru | 168 | Şimdi hava aracı eve dönsün / Şimdi hava aracı eve dönüyor mu |
| E2-SOR-kac | soru | 166 | Peki beş metre çık. / Peki beş metre mi çıktın? |
| E2-SOR-malimiyiz | soru | 163 | Şimdi otlağa inmeliyiz. / Şimdi otlağa inmeli miyiz? |
| E2-SOR-nereye | soru | 13 | Peki zirveye iniş yap. / Peki nereye iniş yapıyorsun? |
| E2-SOR-odak | soru | 162 | Peki merdivene git / Peki merdivene mi gidiyorsun |
| E2-SOR-sarmal | soru | 163 | Dikkat dron: pil dolu, kalkar mısın? / Dikkat dron: pil dolu, kalkıyor musun? |
| E2-SOR-siniz | soru | 165 | Dron, eve geri döner misiniz / Dron, eve geri dönüyor musunuz |
| E2-ZAM-ardindan | zaman_kosul | 200 | Şimdi çamlığa bak, ardından foto çek. / Şimdi foto çek, ardından çamlığa bak. |
| E2-ZAM-devrik | zaman_kosul | 207 | foto çek uçuşa başlayınca lütfen / foto çek uçuşa başlamadan lütfen |
| E2-ZAM-ipmeden | zaman_kosul | 203 | Hemen inip kaydı başlat. / Hemen inmeden kaydı başlat. |
| E2-ZAM-iyor | zaman_kosul | 123 | Dron, rüzgâr sertleşiyor, in. / Dron, rüzgâr sertleşirse in. |
| E2-ZAM-mazsa | zaman_kosul | 147 | Dron, batarya dayanmadı, eve dön. / Dron, batarya dayanmazsa eve dön. |
| E2-ZAM-oncesonra | zaman_kosul | 206 | Hydi önce uçuşa başla, sonra fotoğraf çek. / Hydi önce fotoğraf çek, sonra uçuşa başla. |
| E2-ZAM-onceyer | zaman_kosul | 201 | şimdi önce vanaya yaklaş sonra fotoğraf al / şimdi önce fotoğraf al sonra vanaya yaklaş |
| E2-ZAM-sarmal | zaman_kosul | 203 | Merkezden drona: ışık yeterli ve rüzgâr sakin; rüzgâr arttı, eve dön. / Merkezden drona: ışık yeterli ve rüzgâr sakin; rüzgâr artarsa eve dön. |
| HAL-belayr | hal | 179 | Hemen vadiyi fotoğrafla. / Hemen vadiden fotoğrafla. |
| HAL-den | hal | 179 | Hemen kıyıya iniş yap. / Hemen kıyıda iniş yap. |
| HAL-denfoto | hal | 179 | Lütfen kuleyi fotoğrafla. / Lütfen kulenin fotoğrafını çek. |
| HAL-konum | hal | 179 | Lütfen yemliğin yanında bekle. / Lütfen yemliğin yanından uzaklaş. |
| HAL-yakuz | hal | 179 | Hadi kaydırağa yirmi metre yaklaş. / Hadi kaydıraktan yirmi metre mesafe al. |
| KIP-den | kip | 139 | Bu durumda velodroma iniş yapabilirsin. / Bu durumda velodroma iniş yapmalısın. |
| KIP-gerek | kip | 139 | Bence merdivene yakınlaşmalısın. / Bence merdivene yakınlaşmamalısın. |
| KIP-gerek3 | kip | 139 | bu arada araç inişe geçmeli / bu arada araç inişe geçmemeli |
| KIP-istek3 | kip | 139 | Bu durumda araç havaya kalksın. / Bu durumda araç havaya kalkmasın. |
| KIP-yeter | kip | 139 | Evet, bende yaklaşabilirsin. / Evet, bende yaklaşamazsın. |
| OLU-den | olumsuzluk | 156 | dron iniş yapma / dron iniş yapmayacaksın |
| OLU-kapsam | olumsuzluk | 157 | Lütfen eve geri dönme, hareketsiz bekle. / Lütfen eve geri dön, hareketsiz bekleme. |
| OLU-sayi | olumsuzluk | 157 | Hemen 2 metre yüksel. / Hemen 2 metre yükselme. |
| OLU-tek | olumsuzluk | 157 | Abi eve git. / Abi eve gitme. |
| OLU-yer | olumsuzluk | 157 | Hayır, hisardan mesafe al. / Hayır, hisardan mesafe alma. |
| SAY-birim | sayi_olcu | 180 | Lütfen 90 santim yüksel. / Lütfen 90 metre yüksel. |
| SAY-den | sayi_olcu | 180 | Hemen bir buçuk metre yüksel. / Hemen 1,5 metre yüksel. |
| SAY-derece | sayi_olcu | 179 | Dron, kırk beş derece dön. / Dron, kırk beş dereceye dön. |
| SAY-gm | sayi_olcu | 177 | On iki metre çık hemen. / On iki metreye çık hemen. |
| SOR-den | soru | 167 | Şimdi vadiye iniş yapar mısın / Şimdi vadiye iniş yapmaz mısın |
| SOR-gecmis | soru | 167 | Tamam, enstitüye yaklaşır mısın / Tamam, enstitüye yaklaştın mı |
| SOR-istek3 | soru | 167 | Tamam, araç yurda ulaşsın. / Tamam, araç yurda ulaşsın mı? |
| SOR-rica | soru | 167 | Havaya kalkar mısın? / Havaya kalkıyor musun? |
| SOR-teyit | soru | 166 | Şimdi meraya iniş yapalım. / Şimdi meraya iniş yapalım mı? |
| ZAM-den | zaman_kosul | 196 | Tamam, kalkınca video kaydını başlat. / Tamam, kalktıktan sonra video kaydını başlat. |
| ZAM-ince | zaman_kosul | 204 | Tamam, havaya kalkınca foto çek. / Tamam, havaya kalkmadan foto çek. |
| ZAM-kosul | zaman_kosul | 200 | tamam batarya azaldı in / tamam batarya azalırsa in |
| ZAM-se | zaman_kosul | 206 | Bostana iniş yapsan fena olmaz. / Bostana iniş yapmasan fena olmaz. |
| ZAM-var | zaman_kosul | 204 | Lütfen kışlaya varınca in. / Lütfen kışlaya varmadan in. |
| G2-HAL-arka | hal | 42 | Şmidi belediyenin arkasına git. / Şmidi belediyenin arkasından uzaklaş. |
| G2-HAL-karsi | hal | 42 | kafesin karşısına geç / kafesin karşısından uzaklaş |
| G2-KIP-mumkun | kip | 42 | Artık foto çekmen mümkün. / Artık foto çekmen mümkün değil. |
| G2-KIP-uygungoruldu | kip | 42 | Artık hava aracının kalkması uygun görüldü. / Artık hava aracının kalkması uygun görülmedi. |
| G2-OLU-henuz | olumsuzluk | 42 | şimdi artık yere in / şimdi henüz yere inme |
| G2-OLU-neolursa | olumsuzluk | 42 | Ne olursa olsun 2 metre yuksel lutfen. / Ne olursa olsun 2 metre yukselme lutfen. |
| G2-SAY-ileriye | sayi_olcu | 42 | Tamam, 14 metre ileriye git. / Tamam, 14 metre geriye git. |
| G2-SAY-sagdan | sayi_olcu | 42 | Haydi on derece sağdan dön. / Haydi on derece soldan dön. |
| G2-SOR-dene | soru | 42 | Peki eve geri gitmeyi dener misin / Peki eve geri gitmeyi denedin mi |
| G2-SOR-goruyor | soru | 42 | Peki yalağı gözetle / Peki yalağı görüyor musun |
| G2-ZAM-akabinde | zaman_kosul | 42 | Lütfen üzümlüğe sokul, akabinde video kaydını başlat. / Lütfen video kaydını başlat, akabinde üzümlüğe sokul. |
| G2-ZAM-ilk | zaman_kosul | 42 | Dron, ilk olarak havaya çık, ikinci olarak kaydı başlat. / Dron, ilk olarak kaydı başlat, ikinci olarak havaya çık. |

## 5. Sızıntı tablosu (`veri/egitim2/sizinti.json`)

Yedi test kümesinin her birine karşı (pilot test, kalip_ayrik, gurultu, bozuk_ek, uzun, yeni_sozcuk, serbest):

| Ölçüt | Eğitim | Geliştirme |
|---|---|---|
| Birebir cümle | 0 (7 kümenin hepsinde) | 0 |
| Normalleştirilmiş cümle (küçük harf, ASCII, noktalamasız) | 0 | 0 |
| Sayı maskeli cümle | 0 | 0 |
| Ortak hedef yer adı (alan) | 0 | 0 |
| Metinde test yer adının çekimli biçimi (bütün hâller + iyelik) | 0 | 0 |
| `yer_sozlugu` listesinde test yer adı | 0 | 0 |
| Yasak fiil eşanlamlısının çekimli biçimi (32 fiil, temiz öğelerde) | 0 | 0 |
| `kalip_ayrik` kalıbı | 0 | 0 |
| Pilot kalıbı | 29 (bilinçli) | 0 |

Eğitim ile geliştirme arasında: cümle, normal ve maskeli örtüşme 0; ortak hedef adı 0; ortak kalıp 0. Geliştirmeye özgü fiiller eğitimde geçmiyor.

Notlar:
- Bu denetimler üretim sırasında da yapılıyor: test kümelerindeki bir cümleyle (birebir, normal ya da maskeli) çakışan aday reddedilip yeniden üretiliyor. Yani 0 değeri kısmen yapı gereği.
- İlk ölçümde "uç" fiili 442 öğede eşleşti. Neden: "üç" (sayı) ASCII'ye katlanınca "uc" oluyor ve "uç" ile aynı görünüyor. Fiil denetimi artık katlamadan, Türkçe küçük harfle ve yalnız temiz öğelerde yapılıyor. ASCII'li öğelerde yasak fiil aranmadı; onlar aynı sözlükten geldiği için ayrıca risk taşımıyor.
- `serbest.jsonl` yalnız programla okundu; cümlelerine bakmadım. Bu kümenin fiil eşanlamlıları bilinmediği için o kümeye karşı yalnız cümle ve yer adı ayrıklığı ölçülebildi.

## 6. Test kalıplarına yapıca yakın olan yeni kalıplar

Test kümelerinin kalıplarını bildiğim için tam bağımsızlık yok. Aşağıdaki yeni kalıplar bir test kalıbıyla aynı yapıyı ya da aynı ek karşıtlığını paylaşıyor:

| Yeni kalıp | Yakın olduğu test kalıbı | Ortak yapı |
|---|---|---|
| E2-HAL-hiza, E2-HAL-yakin, G2-HAL-karsi, G2-HAL-arka | ZK-HAL-cevre (kalip_ayrik); pilot HAL-konum | "X-In <konum>-(n)A / -(n)DAn" (iyelik + hâl); yalnız konum adı farklı. **En yakın grup** |
| E2-OLU-birak | ZK-OLU-unutma, ZK-OLU-calis | ad-eylem (-mA) + hâl + yüklem |
| E2-KIP-dahaiyi, E2-KIP-sart, E2-KIP-uygun, G2-KIP-mumkun | ZK-KIP-gerek | "-mA-n + yüklem"; dahaiyi aynı ek karşıtlığını (-mA-n / -mA-mA-n) kullanıyor |
| E2-KIP-izin, E2-KIP-izin3, G2-KIP-uygungoruldu | ZK-KIP-istiyorum, ZK-KIP-gerekiyor | ad-eylem + iyelik (+ hâl) + yüklem |
| E2-KIP-acak3 | ZK-SOR-gelecek; pilot OLU-den | -(y)AcAk / -mA-(y)AcAk |
| E2-KIP-meliyiz, E2-SOR-malimiyiz | pilot KIP-gerek | -mAlI, kişi eki farklı |
| E2-ZAM-iyor, E2-ZAM-mazsa | pilot ZAM-kosul; ZK-ZAM-icin | olgu ↔ koşul karşıtlığı (`REDDET(kapsam_disi)`) |
| E2-ZAM-ipmeden, E2-ZAM-devrik | pilot ZAM-ince; ZK-HAL-ip | -(y)Ip, -(y)IncA / -mAdAn |
| E2-ZAM-oncesonra, -onceyer, -ardindan; G2-ZAM-ilk, -akabinde | ZK-ZAM-digi, ZK-ZAM-armaz | adım sırasının değişmesi |
| E2-SOR-abildin, -siniz, -di3, -iyor3 | pilot SOR-rica, -gecmis, -istek3 | rica ↔ durum sorusu; kişi ya da kip eki farklı |
| E2-OLU-ikiyer, -ama, -veama, -yerine, -degil | pilot OLU-kapsam | olumsuzluğun kapsamı |
| E2-OLU-alim | pilot SOR-teyit | -(y)AlIm |
| E2-SAY-yukseklik, E2-SAY-hareketfoto | pilot SAY-gm; ZK-SAY-dahakadar, ZK-SAY-irtifa | göreli ↔ mutlak irtifa |
| E2-SAY-burun | pilot SAY-derece | mutlak açı ↔ yönü eksik göreli açı |
| E2-*-sarmal (6) | uzun kümesinin T1–T5 sarmalları | hitap + bağlam tümcesi + çekirdek; sözcükler farklı |
| E2-*-devrik (5) | uzun kümesinin devrik alt kümesi | "yaklaş kuleye" sırası |
| `bozuk_ek`, `bozuk_kok`, `bozuk_yer` tekilleri | zor/bozuk_ek; gurultu `hata_kok` | **aynı üretim yöntemi** (aynı işlevler): eşit uzaklıkta bozuk ek, kökte tek harf hatası |

Test kümelerinde karşılığı olmayan yeni karşıtlıklar:
- değil ile hedef takası, yönelme–ayrılma takası (E2-HAL-aradan);
- -sAnA dışı 2. çoğul emir, izin, serbest/yasak, emir verildi/iptal;
- sağa/sola ve saat yönü (`donus_yonu`);
- iki hareketin ya da hareket ile dönüşün sırası (`2:mesafe_m`, `2:aci_derece`);
- fotoğraf adedi;
- odak sorusu ("X-e mi gidiyorsun?"), "nereye ...?".

Ret öğelerinin yöntemi test kümelerinin yöntemiyle aynı olduğu için, modelin `bozuk_ek` ve `hata_kok` kümelerindeki başarısı "görülmüş bozulma türü" olarak okunmalı.

## 7. Kuşkulu bulduğum örnekler

| Örnek | Kuşku |
|---|---|
| "Dön." / "Orada bekle." / "Yüksel." → `REDDET(eksik_arguman)` | "Dön." günlük dilde "geri dön" (`EVE_DON`) olabilir; "Orada bekle." `BEKLE` sayılabilir; "Yüksel." varsayılan bir miktarla yürütülebilir. Ret, kesin olmayanı reddetme kuralından çıkıyor ama tartışılabilir |
| "Lütfen bayıra iniş yapın." (`E2-OLU-siz`) | Drona 2. çoğulla ("siz") seslenmek resmî; doğal ama seyrek |
| "Hemen foto çek, iniş yapınca." (`E2-ZAM-devrik`) | Devrik zaman kipi konuşmada olur, yazıda sert duruyor |
| "Şimdi otluğa iniş serbest." / "Dron, kıyıya iniş emri verildi." | Hava trafiği diline benziyor; operatörün drona böyle konuşması alışılmış değil |
| "Tamam, hava aracı fotoğraf çekemez." → `BEKLE` | "-AmAz" burada yasak mı yetersizlik bildirimi mi; pilottaki K1 kuralını izliyor |
| "Lütfen 2 metre geri git, sonra altı metre yüksel." | Doğal; ama iki hareket kalıbının B üyesi yalnız sırası değişmiş aynı cümle. Model sırayı öğrenmeli |
| "Kamerayı söküp at." (geliştirme, `kapsam_disi`) | Kapsam dışı eylem olarak tuhaf; operatörün söyleyeceği bir şey değil |
| "Şimdi manje iniş yapma." → `REDDET(eksik_arguman)` | Olumsuz üyede bozuk yer adı da ret alıyor (A4a'daki tutucu okuma) |
| "Dron, bayıra bak ama fotoğraf alma." (`sozlukte_yok`) | Sözlükte olmayan ad yüzünden ret. Aynı cümle sözlükte adla birlikte `HEDEFE_BAK` olurdu; bu bilinçli, model sözlüğe bakmayı öğrenmeli |
| E2-SOR-nereye: "Nereye iniyorsun?" | B üyesinde ad yok; eğitimde 13 çift |

## 8. Doğrulanmayanlar ve sınırlar

- **Doğallık.** Cümleler anadili konuşur tarafından okunmadı. Ben örnekleyerek okudum (kalıp başına iki çift, ret türü başına iki öğe); Zemberek yalnız sözcük düzeyinde denetliyor.
- **Geliştirme kümesinin zorluğu ölçülmedi.** Kendi kalıpları, adları ve eşanlamlıları var, ama modelin burada testteki gibi düşüp düşmediğini görmedim. Ret şablonlarının bir kısmı ("hem X hem Y", "X ama X-mA") eğitimle aynı yapıda, yalnız sözcükleri farklı.
- **`2:` etiketleri** yalnız iki adımlı sıra kalıplarından geliyor; üç adımlı plan yok.
- **`ince ek alan` kökler** dört taneyle sınırlı; dengelenemedi.
- **Geliştirmenin `yer_sozlugu` çeldiricileri** geliştirme adlarından seçiliyor; eğitimdeki adlar geliştirme sözlüklerinde hiç geçmiyor.
