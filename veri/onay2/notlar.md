# onay2 Doğrulama Veri Kümesi Notları

Bu belge, bağımsız olarak ve tek tek elle hazırlanmış 500 öğelik `veri/onay2/onay2.jsonl` doğrulama kümesinin sayısal özetini, sözcük dağarcığını, tasarım kararlarını, bilinçli olarak dışarıda bırakılan tartışmalı yapıları ve okuma sınırına uyum beyanını içerir.

## 1. Genel ve Kategori Dağılımı

- **Toplam öğe:** 500 (200 minimal çift = 400 öğe + 100 tekil ret öğesi)
- **Geçerli plan içeren öğe:** 361 (1 adımlı: 299, 2 adımlı: 57, 3 adımlı: 5; toplam 428 eylem adımı)
- **Ret içeren öğe:** 139 (39 çift üyesi + 100 tekil ret)
- **Benzersiz metin:** 500 / 500 (ham ve Türkçe harf/noktalama normalize edilmiş biçimde sıfır çakışma)
- **Zorluk dağılımı (500 öğe):** `"1"`: 51 (çift: 24, ret: 27), `"2"`: 291 (çift: 238, ret: 53), `"3"`: 158 (çift: 138, ret: 20)
- **Güvenlik açısından kritik (`guvenlik_kritik: true`):** 132 / 200 çift (264 / 400 çift öğesi, %66,0) ve 67 / 100 tekil ret öğesi (%67,0)

### 1.1 Minimal Çift Kategorileri (200 Çift / 400 Öğe)

| Kategori | Çift | Öğe | Denetim Çifti | Güvenlik Kritik Çift | Fark Türleri (Çift Sayısı) |
|---|---:|---:|---:|---:|---|
| `olumsuzluk` | 34 | 68 | 6 | 23 | `tek_ek`: 28, `kapsam`: 6 |
| `hal` | 34 | 68 | 6 | 28 | `ek_yuklem`: 22, `tek_ek`: 12 |
| `kip` | 33 | 66 | 6 | 20 | `tek_ek`: 33 |
| `zaman_kosul` | 33 | 66 | 6 | 23 | `tek_ek`: 28, `ek_ilgec`: 5 |
| `soru` | 33 | 66 | 6 | 20 | `tek_ek`: 33 |
| `sayi_olcu` | 33 | 66 | 6 | 18 | `tek_ek`: 16, `birim_sozcugu`: 11, `yazim`: 6 |
| **Toplam** | **200** | **400** | **36** | **132** | `tek_ek`: 150, `ek_yuklem`: 22, `birim_sozcugu`: 11, `kapsam`: 6, `yazim`: 6, `ek_ilgec`: 5 |

### 1.2 Tekil Ret Öğeleri (`kategori: "ret"`, 100 Öğe)

| `ret_turu` | Öğe | Altın `neden` Dağılımı | İçerik Özeti |
|---|---:|---|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 | Olumsuzluk, kip, zaman/koşul, soru ve ölçü ayrım eklerinde iki geçerli okuma arasında belirsiz yazım bozulmaları (`ine`, `kalka`, `inemrsin`, `insmin`, `varmca`, `inesen`, `ineyor misin`, `metry`, `derecy` vb.) |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 | 15 eylem alanından farklı fiil köklerinde yazım hatası (`yklaş`, `kno`, `klak`, `bkele`, `dnö`, `uzkalaş`, `yküsel`, `açlal`, `ftoğrafla`, `bşalat`, `drudur`, `dmeav`, `dno`, `yalarla`, `gti`, `zlie`, `hvanalan`, `çke`, `çkı`, `inşi`); yer adı ve ekler temiz |
| `yer` | 20 | `eksik_arguman`: 20 | 8 kapalı sözlük dışı yer adı (`kulübe`, `şantiye`, `stadyum`, `viyadük`, `karakol`, `kale`, `müze`, `pazar`) + 6 gösterimsel ifade (`oraya`, `şuraya`, `şuradan`, `oranın yanında`, `şurayı`, `oradan`) + 6 kökü bozuk yer adı (`Limnaa`, `İskleye`, `Fneerden`, `Brakaya`, `Hnagarda`, `Tersnaeyi`) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 | 10 eşzamanlı/mantıksal çelişki + 10 kapsam dışı (5 desteklenmeyen donanım/kip/sonlandırma komutu + 5 telemetri/algı koşulu) |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 | 10 saf durum/telemetri sorusu + 10 izin/öneri teyit sorusu |
| **Toplam** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 | |

### 1.3 Eylem ve Ret Neden Sayıları (Tüm 500 Öğe)

Kapalı kümedeki **15 eylemin tamamı** ve **6 ret nedeninin tamamı** kapsanmıştır:

| Eylem | Adım Sayısı | | `REDDET.neden` | Çift İçi | Tekil Ret | Toplam |
|---|---:|---|---|---:|---:|---:|
| `BEKLE` | 91 | | `anlasilmadi` | 0 | 40 | 40 |
| `YAKLAS` | 62 | | `eksik_arguman` | 6 | 20 | 26 |
| `FOTO` | 47 | | `soru` | 14 | 10 | 24 |
| `HAREKET` | 36 | | `teyit` | 13 | 10 | 23 |
| `IN` | 36 | | `kapsam_disi` | 6 | 10 | 16 |
| `UZAKLAS` | 36 | | `celiski` | 0 | 10 | 10 |
| `IRTIFA` | 23 | | **Toplam Ret** | **39** | **100** | **139** |
| `HEDEFE_BAK` | 21 | | | | | |
| `EVE_DON` | 15 | | | | | |
| `VIDEO_BASLAT` | 15 | | | | | |
| `KALK` | 14 | | | | | |
| `DON` | 10 | | | | | |
| `HIZ` | 10 | | | | | |
| `VIDEO_DURDUR` | 9 | | | | | |
| `DEVAM` | 3 | | | | | |
| **Toplam Adım** | **428** | | | | | |

## 2. Gürültü (`yazim`) Dağılımı

Çift öğelerinin **108 / 400'ü (%27,0)** gürültülüdür (hedef %25–30 aralığının ortasında):

| Bölüm / Kategori | `temiz` | `gunluk` | `ascii` | `hata` | Gürültü Oranı |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` (68) | 46 | 10 | 6 | 6 | %32,4 |
| `hal` (68) | 50 | 6 | 6 | 6 | %26,5 |
| `kip` (66) | 50 | 6 | 6 | 4 | %24,2 |
| `zaman_kosul` (66) | 48 | 8 | 6 | 4 | %27,3 |
| `soru` (66) | 48 | 8 | 6 | 4 | %27,3 |
| `sayi_olcu` (66) | 50 | 6 | 6 | 4 | %24,2 |
| **Çift Öğeleri Toplamı (400)** | **292** | **44** | **36** | **28** | **%27,0** |
| **Tekil Retler (100)** | **43** | **6** | **5** | **46** | **%57,0** |
| **Genel Toplam (500)** | **335** | **50** | **41** | **74** | **%33,0** |

- **Çift içi `hata` kuralı:** Çiftlerdeki 28 `hata` öğesinde (14 çift) yazım bozulması **yalnızca dolgu veya hitap sözcüğündedir** (`Hmen`, `Şmdi`, `Lüften`, `Yvaşça`, `bkalım`); fiil kökü, ayrım eki, yer adı ve sayı/birim sözcüklerine hiç dokunulmamıştır.
- **Soru işaretsiz sorular:** Noktalama kısayolunu önlemek için gürültülü (`ascii`/`gunluk`) soru ve teyit öğelerinin bir bölümünde `?` işareti bilerek kaldırılmıştır (`ON2-140`, `ON2-141`, `ON2-146`, `ON2-153`, `ON2-160`, `ON2-161`, `ON2-167`, `ON2-R089`, `ON2-R090`, `ON2-R099`, `ON2-R100`).
- **ASCII katlama çakışma denetimi:** `dön` → `don` (`ON2-026`, `ON2-133`, `ON2-140`, `ON2-182`) ve `uç` → `uc` (`ON2-077`, `ON2-160`, `ON2-199`) biçimleri komut bağlamı içinde (`eve don`, `kalkis noktasina don`, `dereceye don`, `tarlaya ucabilirsin`, `ucusa devam`, `uc bucuk`) tek ve açık okumaya sahiptir.

## 3. Yer Adları (`yerler.txt`, 60 Özgün Yalın Ad)

`01-veri.md`'de geçen hiçbir yer adı (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) kullanılmamıştır; `"ev"` ve `"kalkış noktası"` yer adı sözlüğünde yer almaz. 60 yer adının tamamı geçerli altın planlarda en az 1, en çok 9 kez kullanılmıştır:

- **Ünsüz yumuşaması gösterenler (12):** `barınak` (2), `bataklık` (1), `çardak` (2), `çiftlik` (1), `geçit` (2), `kavşak` (2), `kayalık` (3), `mendirek` (3), `sarnıç` (7), `sazlık` (2), `sığınak` (2), `yamaç` (2).
- **Ünlüyle biten ince ünlülü / kaynaştırmalı (12):** `atölye` (2), `dere` (1), `gemi` (2), `hastane` (1), `iskele` (4), `rafineri` (3), `şelale` (4), `tekne` (2), `tepe` (3), `tersane` (4), `vadi` (2), `zirve` (1).
- **Ünlüyle biten kalın ünlülü / kaynaştırmalı (14):** `antrepo` (2), `baca` (2), `baraka` (2), `fabrika` (2), `kuyu` (2), `mağara` (3), `mandıra` (2), `marina` (1), `ova` (1), `patika` (1), `sera` (2), `tarla` (1), `trafo` (2), `yayla` (2).
- **Sert ünsüzle bitip yumuşamayan / benzeşmeli (5):** `gölet` (3), `kamp` (2), `köşk` (2), `pist` (5), `tesis` (1).
- **Yumuşak ünsüzle bitenler ve kalın ünlü istisnası (17):** `ahır` (2), `ambar` (1), `baraj` (9), `çadır` (2), `dalgakıran` (2), `değirmen` (2), `enkaz` (1), `fener` (3), `hangar` (2), `kanyon` (6), `liman` (6), `meydan` (2), `orman` (2), `plaj` (4), `rıhtım` (2), `santral` (2 — kalın ünlü istisnası: *santrale / santralden*), `tünel` (2).

## 4. Kullanılan Fiil ve Deyiş Dağarcığı

- **`KALK`:** `yerden kalk`, `kalk`, `havalan` (ayrıca irtifa ile `on beş metreye havalan`, `yirmi metreye havalan`, `on metreye kalk`).
- **`IN`:** `in`, `iniş yap`, `kon`.
- **`EVE_DON`:** `eve dön`, `kalkış noktasına dön` (devrik: `dön eve artık`).
- **`BEKLE`:** `bekle` (`yanında bekle`, `önünde bekle`, `başında bekle`, süre ile `beş/on saniye bekle`, `bir/iki dakika bekle`, `bir buçuk saniye/dakika bekle`), olumsuz tüm buyruklar.
- **`DEVAM`:** `uçuşa devam et`.
- **`HAREKET`:** `ileri/geri/sağa/sola git`, `sola kay`, `yukarı çık`, `çık`, `yüksel`, `alçal` (her zaman göreli mesafe/birim ile).
- **`IRTIFA`:** `... metreye çık`, `... metreye yüksel`, `... metreye alçal`.
- **`YAKLAS`:** `yaklaş`, `git`, `uç`, `var-` (`varınca`, `varıp`) ve bulunma/ayrılma bağlamlarında konumlanma (`... yanında bekle`, `...dan/da fotoğraf çek`, `...dan fotoğrafla`).
- **`UZAKLAS`:** `uzaklaş`, `açıl`, `geri çekil`.
- **`DON`:** `saat yönünde ... derece dön`, `saat yönünün tersine ... derece dön`, `... dereceye dön`.
- **`HEDEFE_BAK`:** `izle`, `bak`, `...i fotoğrafla` (nesne belirtme hâliyle).
- **`FOTO`:** `fotoğraf çek`, `fotoğrafla`, `... saniye/dakika arayla ... fotoğraf çek`.
- **`VIDEO_BASLAT`:** `video kaydını başlat`, `kaydı başlat`, `video çekmeye başla`, `video çekimine başla`.
- **`VIDEO_DURDUR`:** `videoyu durdur`, `video kaydını durdur`, `video çekmeyi durdur`, `video çekimini durdur`.
- **`HIZ`:** `hızı saniyede ... metreye ayarla`, `hızı saniyede ... metreye çıkar`, `hızı saniyede ... santime/metreye ayarla`, `hızı saniyede ... metre yap`, `hızını saniyede ... metre yap`.

## 5. Zorlanılan Kararlar

1. **`olumsuzluk` denetim çiftlerinin tasarımı:** Yalnızca `"-me/-ma var → BEKLE"` kısayolunu sınamak için iki ayrı denetim mekanizması birlikte kullanıldı: (a) isim-fiil `-mA` eki içeren olumlu buyruklar (`Video çekmeye başla` / `Video çekimine başla` → `VIDEO_BASLAT`, `Video çekmeyi durdur` / `Video çekimini durdur` → `VIDEO_DURDUR`) ve (b) 2. tekil/çoğul ile istek olumsuzlarının aynı `BEKLE` altına eşlenmesi (`yaklaşma` / `yaklaşmayın`, `inme` / `inmeyin`, `uzaklaşma` / `uzaklaşmayalım`). Ayrıca `soru` kategorisinde 6 adet `-Ar mIsIn` / `-mAz mIsIn` denetim çifti eklendi.
2. **`zaman_kosul` adım sırası ve `-mAdAn` ayrımı:** `01-veri.md` §1.2.4 kuralı gereği yalın `-mAdAn` eki `"-meksizin"` okunarak yalnızca ikinci eylem alındı (`Piste varmadan in` → `[IN(null)]`). İki eylemin sırasını kesin olarak değiştiren 5 çiftte ise belirsizliği tamamen kaldırmak için açık ilgeçli `-mAdAn önce` / `-DIktAn sonra` karşıtlığı (`fark_turu: "ek_ilgec"`) kullanıldı (`Kalkmadan önce iki fotoğraf çek` → `[FOTO(2), KALK]` vs `Kalktıktan sonra iki fotoğraf çek` → `[KALK, FOTO(2)]`).
3. **`bozuk_ek` öğelerinin gerçek belirsizlik denetimi:** İlk taslakta yer alan `inmsin`, `uzaklaşmsın`, `inmsan` gibi biçimlerin yalnızca ünlü düşmesi olarak okunup `BEKLE` etiketine kayabileceği; `azaldısa` biçiminin de konuşma dilinde `azaldıysa` (`kapsam_disi`) olarak okunabileceği fark edildi. Ayrıca `-AsIn` (`inesin`, `çıkasın`) biçimlerinin arkaik istek kipiyle çakışma riski görülerek bunlar `insmin`, `uzaklaşsmın`, `çıkamrsın`, `inesen`, `yaklaşmca` gibi hem geçersiz hem de iki okuma arasında tam ortada kalan biçimlerle değiştirildi.
4. **Başlangıç irtifasının fiziksel tutarlılığı:** Denetim sırasında `ON2-168`, `ON2-173`, `ON2-176` ve `ON2-R018` öğelerinde yükselme/çıkma hedef irtifasının başlangıç irtifasından düşük kaldığı görülüp başlangıç irtifaları hedef irtifanın altına (2–3 m) çekildi.

## 6. Tartışmalı Bulunup Alınmayan Yapılar

Kör ikinci işaretçiyle yüksek uzlaşmayı korumak için şu yapılar veri kümesine alınmadı:

- **Tek başına `"Yüksel."` (mesafesiz):** `01-veri.md` §1.4.3'te `yüksel` yerdeyken `KALK` eşanlamlısı olarak anılsa da bağlamsız tek tümcede `KALK` ile `HAREKET(yukari, ?)` (`eksik_arguman`) arasında belirsiz kalacağı için yalnızca açık mesafe/irtifa ile kullanıldı.
- **`"Videoyu durdurma."` / `"Bekleme."`:** Olumsuz buyruk kuralına göre `BEKLE` olsa da, anadili konuşurları arasında "kayda devam et / `DEVAM`" yorumuyla çatışma riski taşıdığı için alınmadı (`VIDEO_BASLAT` olumsuzlandı; `DEVAM` olumsuzlandığında `BEKLE` açık ve tartışmasızdır).
- **`"İnebilir misin?"` (`-(y)AbIlIr mIsIn`):** Kibar rica mı yoksa yetenek/durum sorusu (`soru`) mu olduğu işaretçiler arasında bölünebileceğinden, kibar ricalar `01-veri.md` §1.2.5'teki yerleşik `-Ar mIsIn` / `-mAz mIsIn` biçimleriyle sınırlandı.
- **`"Buraya in."`:** Gösterimsel ifade (`eksik_arguman`) ile mevcut konuma iniş (`IN(null)`) arasında belirsiz olduğu için alınmadı; gösterimsel retlerde yalnızca uzak göstericiler (`oraya`, `şuraya`, `şuradan`, `oradan`, `oranın`, `şurayı`) kullanıldı.
- **`"km/sa"` hız birimi ve `"görüntüle"` / `"çekim yap"` fiilleri:** `km/sa` dönüşümü `01-veri.md` §1.2.6'da tanımlı olmadığından hızlarda yalnız `m/s` ve `cm/s` kullanıldı; `"görüntüle"` ve `"çekim yap"` fotoğraf/video arasında belirsiz olduğundan alınmadı.
- **Eşsesli yer adları (`koy`, `sırt`, `bağ`) ve çok anlamlı yönlendirme (`yönel`, `çıkmak` ile yer adı):** `"koyu fotoğrafla"` (sıfat çakışması) veya `"kuleye yönel"` (`HEDEFE_BAK` / `YAKLAS` çakışması) gibi belirsizlikleri önlemek için bu sözcükler dışarıda bırakıldı.

## 7. Okuma Sınırına Uyum ve Doğrulama Beyanı

- Bu çalışma boyunca proje içinde **yalnızca** `/arf/scratch/stakan/mlm/docs/parcalar/01-veri.md` ve `/arf/scratch/stakan/mlm/src/trdronek/sema.py` dosyaları okunmuştur. Başka hiçbir proje dosyası açılmamış, listelenmemiş veya aranmamıştır.
- Şema doğrulaması için sistemdeki `python3` ile `importlib.util.spec_from_file_location` kullanılarak doğrudan `/arf/scratch/stakan/mlm/src/trdronek/sema.py` yüklenmiş, `import trdronek` kullanılmamıştır.
- Yalnızca `/arf/scratch/stakan/mlm/veri/onay2/onay2.jsonl`, `/arf/scratch/stakan/mlm/veri/onay2/yerler.txt` ve `/arf/scratch/stakan/mlm/veri/onay2/notlar.md` dosyaları oluşturulmuştur.
- Son doğrulama betiği şu kontrollerin tamamından sıfır hata ile geçmiştir: tam 500 öğe (200 çift + 100 tekil ret), 500/500 `sema.dogrula()` başarısı, 500/500 benzersiz ham ve normalize metin, 164 karşıtlık çiftinde `a.altin != b.altin`, 36 denetim çiftinde `a.altin == b.altin`, tüm geçerli `hedef` adlarının `yerler.txt` içinde yer alması, `yerler.txt`'deki 60 yer adının tamamının en az bir geçerli planda kullanılması ve `01-veri.md` örnekleriyle sıfır örtüşme.
