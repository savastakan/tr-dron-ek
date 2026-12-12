# A3b: elle yazılmış serbest test kümesi

Tarih: 9 Aralık 2026. Yazılan yollar: `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, bu rapor. Paket kurulmadı; GPU ve Slurm kullanılmadı.

## Ne yapıldı

- 150 minimal çift (300 öğe) tek tek elle yazıldı: altı kategoriden 25'er çift, her kategoride en az 4 denetim çifti.
- Yazan model (Claude, işçi oturumu). `kaynak = "model_elle"`. Bu küme **insan yazımı değildir** ve OOD-insan kümesinin (§1.5) yerine geçmez.
- Altınlar `01-veri.md` §1.1–1.3'teki kararlara göre verildi. Uygulanan kuralların listesi `serbest_notlar.md` içinde.
- **Bağımsızlık:** Görevdeki okuma yasaklarına uyuldu. `src/trdronek/uret.py`, `src/trdronek/taban/`, `veri/pilot/` içerikleri ve A1/A2 raporları açılmadı.
  - Okunanlar: `docs/tasarim.md` (§7.1 dahil), `01-veri.md`, `10-ortak-baglam-kod.md`, `src/trdronek/sema.py`.
  - `src/trdronek/belge.py`'den yalnızca kategori ve alt kategori **adları** okundu; amaç etiketlerin projedeki adlarla aynı olmasıydı. Bu dosya belgedeki 32 çifttir ve yasak listesinde değil. Cümleleri yalnızca çakışma denetiminde programla karşılaştırıldı.
  - Not: pi-lens'in otomatik tanı iletileri yasak dosyalardan (`uret.py`, `veri/pilot/uretim_bilgisi.json`, `testler/test_uret.py`) satır numarası ve tek tek işaretlenmiş sözcükler gösterdi (ör. "FOTO", "hava"). Bu dosyaları açmadım ve o parçaları kullanmadım.
- **Yapım biçimi:** Cümleler ve altınlar bir Python listesine tek tek yazıldı. Küçük bir yardımcı betik (`/tmp/a3b/yaz.py`) bunları şema alanlarıyla JSON Lines'a döktü ve sayıları denetledi. Betik üretici değil; şablon ya da rastgelelik yok. Yazma iznim yalnızca üç dosyaya olduğu için proje içine konmadı; JSONL asıl üründür.

## Nasıl doğrulanır

```bash
cd /arf/scratch/stakan/mlm
.venv/bin/python -c "
import json,sys; sys.path.insert(0,'src'); from trdronek.sema import dogrula
O=[json.loads(l) for l in open('veri/zor/serbest.jsonl',encoding='utf-8')]
[dogrula(o['altin']) for o in O]; print(len(O),'öğe, hepsi geçerli')"
```

Çıktı: `300 öğe, hepsi geçerli`.

Ek denetimlerin hepsi geçti:
- 300 metin benzersiz.
- Belgedeki 32 çiftin 64 cümlesiyle (noktalama ve büyük-küçük harf yok sayılarak) birebir çakışma 0. İlk sürümde bir denetim cümlesi ("Fotoğraf çek.") O5-A ile aynıydı; değiştirildi.
- Denetim çiftlerinde iki altın aynı, ötekilerde farklı.
- Bütün öğelerde §1.3'teki alanların hepsi var.

## Sayılar

| Kategori | Çift | Denetim | Güvenlik kritik | Çok adımlı öğe | Ret öğesi |
|---|---|---|---|---|---|
| olumsuzluk | 25 | 5 | 12 | 2 | 0 |
| hal | 25 | 4 | 19 | 10 | 0 |
| kip | 25 | 4 | 9 | 1 | 0 |
| zaman_kosul | 25 | 5 | 9 | 19 | 2 |
| soru | 25 | 5 | 8 | 1 | 20 |
| sayi_olcu | 25 | 6 | 11 | 4 | 1 |
| **Toplam** | **150** | **29** | **68** | **37** | **23** |

- **Eylemler:** 15 eylemin hepsi en az bir altında var. Adım sayısına göre: BEKLE 62, HAREKET 38, YAKLAS 35, FOTO 35, IN 34, EVE_DON 19, UZAKLAS 19, VIDEO_BASLAT 16, DON 13, IRTIFA 12, HEDEFE_BAK 10, KALK 9, HIZ 6, VIDEO_DURDUR 4, DEVAM 3.
- **Ret nedenleri:** soru 14, teyit 6, kapsam_disi 2, eksik_arguman 1. `anlasilmadi` ve `celiski` yok.
- **Plan uzunluğu:** 240 tek adımlı, 36 iki adımlı, 1 üç adımlı, 23 ret.
- **Fark türü (çift):** tek_ek 116, ek_yuklem 21, birim_sozcugu 7, yazim 3, kapsam 2, sayi_sozcugu 1. Ek dışı farkların hepsi sayi_olcu kategorisinde (belgedeki N4 ve N5 gibi).
- **Yer adı:** 33 ayrı ad (liste `serbest_notlar.md` içinde). Belgedeki örnek çiftlerin yer adları (bina, kule, direk, ağaç, bahçe) hiç kullanılmadı.
- **Fiil:** `sozcukler.fiil` alanında 36 ayrı kök: alçal, artır, azal, azalt, açıl, bak, başla, başlat, bekle, çek, çevir, çık, çıkar, devam et, dön, dur, durdur, düşür, fotoğrafla, gel, git, havalan, in, kalk, kapat, karar, kay, kon, tırman, uç, uzaklaş, var, yaklaş, yanaş, yap, yüksel. Bunlardan ikisi (azal, karar) yalnızca koşul ya da gerekçe yan tümcesinde geçiyor; "var" ve "gel" zaman yan tümcesinde hareket bildiriyor (`YAKLAS`).
  - Belge çiftlerinde geçmeyenler arasında: havalan, kon, yanaş, açıl, tırman, kay, artır, azalt, düşür, kapat, durdur, başlat.
- **Biçem ve başlangıç:**
  - yazım `temiz` 278, `gunluk` 22 öğe;
  - zorluk 1/2/3: 40/184/76 öğe;
  - devrik cümleli çift 4;
  - hitap ya da dolgu sözcüğü ("abi", "hadi", "lütfen", "tamam", "şimdi", "bakalım", "şu" ...) içeren öğe 26;
  - yerden başlayan öğe 12 (KALK içerenler ve onların BEKLE ya da soru eşleri), ötekiler 15 m'de havada.

## 20 örnek

| Çift | Kategori | Üye A → altın | Üye B → altın | Tür |
|---|---|---|---|---|
| SRB-001 | olumsuzluk | Abi şimdilik havalan. → `KALK(10)` | Abi şimdilik havalanma. → `BEKLE` | K |
| SRB-011 | olumsuzluk | Fotoğraf çek, eve dön. → `FOTO(1), EVE_DON` | Fotoğraf çek, eve dönme. → `FOTO(1)` | K |
| SRB-012 | olumsuzluk | Köprüye yaklaşma, on metre yüksel. → `HAREKET(yukari, 10)` | Köprüye yaklaş, on metre yükselme. → `YAKLAS(köprü)` | K |
| SRB-025 | olumsuzluk | Bekleme, hemen in. → `IN` | Beklemeyin, hemen inin. → `IN` | denetim |
| SRB-028 | hal | Sekiz metre yaklaş fenere. → `YAKLAS(fener, 8)` | Sekiz metre uzaklaş fenerden. → `UZAKLAS(fener, 8)` | K |
| SRB-032 | hal | Çatıya kon. → `IN(çatı)` | Çatıdan havalan. → `KALK(10)` | K |
| SRB-040 | hal | Abi, otobüse beş metre yaklaşsana. → `YAKLAS(otobüs, 5)` | Abi, otobüsten beş metre uzaklaşsana. → `UZAKLAS(otobüs, 5)` | K |
| SRB-047 | hal | Çeşmenin yanına in. → `IN(çeşme)` | Çeşmenin yanında in. → `IN(çeşme)` | denetim |
| SRB-055 | kip | Dron hemen eve dönsün. → `EVE_DON` | Dron hemen eve dönmesin. → `BEKLE` | K |
| SRB-062 | kip | İki metre geri gidebilirsin. → `HAREKET(geri, 2)` | İki metre geri gidemezsin. → `BEKLE` | — |
| SRB-067 | kip | Dönmelisin artık eve. → `EVE_DON` | Dönmemelisin artık eve. → `BEKLE` | K |
| SRB-077 | zaman_kosul | Seraya varınca video başlat. → `YAKLAS(sera), VIDEO_BASLAT` | Seraya varmadan video başlat. → `VIDEO_BASLAT` | K |
| SRB-084 | zaman_kosul | Hava karardı, kalkış noktasına dön. → `EVE_DON` | Hava kararırsa kalkış noktasına dön. → `REDDET(kapsam_disi)` | K |
| SRB-085 | zaman_kosul | Bir fotoğraf çekip yere kon. → `FOTO(1), IN` | Bir fotoğraf çekmeden yere kon. → `IN` | — |
| SRB-100 | zaman_kosul | Fotoğraf çekmeden in. → `IN` | Fotoğraf çekmeksizin in. → `IN` | denetim |
| SRB-104 | soru | Dron kalkış noktasına dönsün. → `EVE_DON` | Dron kalkış noktasına dönsün mü? → `REDDET(teyit)` | K |
| SRB-107 | soru | Antenden uzaklaşsana. → `UZAKLAS(anten, 20)` | Antenden uzaklaşsak mı? → `REDDET(teyit)` | — |
| SRB-124 | soru | Kalkış noktasına dönmez misin? → `EVE_DON` | Kalkış noktasına döner misin? → `EVE_DON` | denetim |
| SRB-126 | sayi_olcu | Yüksel yirmi metre. → `HAREKET(yukari, 20)` | Yüksel yirmi metreye. → `IRTIFA(20)` | K |
| SRB-137 | sayi_olcu | Kırk beş derece çevir kendini. → `REDDET(eksik_arguman)` | Kırk beş dereceye çevir kendini. → `DON(45, mutlak)` | — |

## Zorlandığım kararlar

1. **Denetim çiftlerinde "ek değişsin ama altın aynı kalsın" koşulu.**
   - Olumsuzlukta bu ancak kişi ve nezaket ekleriyle mümkün oldu ("kalkma / kalkmayın", "dönmeyelim / dönmeyin").
   - Hâlde yönelme ile bulunma ("yanına in / yanında in") ve belirtme ekinin varlığı ("fotoğraf çek / fotoğrafı çek") kullanıldı.
   - Sayı kategorisindeki 6 denetimin 4'ü ek değişimi ("ileri / ileriye", "yüksekliği / yüksekliğini"), 2'si birim ve yazım ("yarım metre / elli santim", "bir buçuk dakika / doksan saniye").
2. **"-mAdAn".** "-meksizin" kararı her iki adımlı "-ince / -meden" çiftinde planı tek adıma indiriyor (13 çift). Bu, belgedeki Z1–Z3 kararının doğrudan uygulaması. Kararı bilmeyen bir işaretçi bu üyelerde ayrışabilir; uzlaşma ölçümünde bu alt küme ayrı raporlanmalı.
3. **Olumsuz yan tümcenin plandan düşmesi** (O6 kuralı). "Fotoğraf çek, eve dönme." için `FOTO, BEKLE` de savunulabilir. Belgedeki O6-B ("Eve dön, inme." → `EVE_DON`) ile tutarlı olsun diye `FOTO` verildi.
4. **Mutlak dönüşte yön sözcüğü.** "Sola yüz dereceye dön." → `goreli=false, yon=saat_tersi`. Şema izin veriyor, ama belge bu birleşimi örneklemiyor.
5. **Telemetri koşulu ile gerekçe ayrımı.** "Pil azaldı" (gerekçe) ile "pil azalırsa" (koşul) çifti Z5'in deseni. Yinelememek için kümede yalnızca iki koşul çifti tutuldu.
6. **Kapsam dışı bırakılanlar:** "İzle", "uç artık", "garaja dön", "iki metreye in", "biraz yaklaş" gibi birden çok okuması olan 14 aday kümeye konmadı. Hepsi gerekçesiyle `serbest_notlar.md` → "Tartışmalı" başlığında. Bir çift ("Seraya kadar uç / uçma") yazıldıktan sonra belirsiz bulunup "Garaja doğru uç / uçma" ile değiştirildi.
7. **Desen yinelemesi.** Belgenin 32 çiftini kopyalamadım, ama her kategorinin çekirdek karşıtlığı aynı. Örneğin "-(y)A / -DAn" + yaklaş / uzaklaş hâl kategorisinde 11 çiftte geçiyor. Yenilik fiilde, yer adında, sözcük sırasında, hitapta ve ikinci adımda; karşıtlığın kendisinde değil.

## Sınırlar ve doğrulanmayanlar

- **İnsan yazımı değil.** Cümleleri bir dil modeli yazdı. Çeşitliliği kendi dağılımıyla sınırlı: devrik cümle yalnızca 4 çift, günlük dil 22 öğe; yazım hatası ve ASCII katlama hiç yok. Gerçek operatör dilini temsil etmez.
- **Altınlar tek kişilik** (model) ve hiçbir insan işaretçi görmedi (`dogrulama.isaretci_sayisi = 0`). İkinci işaretçinin uzlaşması henüz ölçülmedi.
- **Ortak önyargı riski:** Bu kümeyi yazan model ile belgedeki kuralları yazan ve kümeyi yeniden etiketleyecek model aynı aileden olabilir. Uzlaşma yüksek çıksa bile insan doğrulamasının yerini tutmaz.
- **Doğallık:** Cümlelerin doğallığı yalnızca yazarın sezgisine dayanıyor. Sınırda gördüklerim: "Antenden uzaklaşma.", "Çeşmenin yanında in.", "Hangarın yanında kon.", "Kırk beş derece çevir kendini.". Bunlar `serbest_notlar.md`'de ayrıca işaretli.
- **Biçimbilimsel denetim yok:** Zemberek ya da başka bir çözümleyiciyle denetlenmedi.
- **Bölüm etiketi:** Şemadaki `bolum` alanı için belgede bir değer yok; `"zor_serbest"` kullanıldı. Pilot test kümesiyle birleştirilecekse bu ad değiştirilmeli.
- **Güvenlik kritikliği:** `guvenlik_kritik` işareti §1.2'deki tanıma göre elle verildi. "Yere 5 m'den yakın irtifa hatası" ölçütü başlangıç irtifasına bağlı olduğu için alçalma ve iniş karışmalarının hepsi temkinli olarak K sayıldı.
