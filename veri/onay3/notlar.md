# `veri/onay3` — Bağımsız Doğrulama Veri Kümesi Notları

Bu belge, `TR-Dron-Ek` eylem ve ek şemasına (`docs/parcalar/01-veri.md` §1.1–§1.2 ve `src/trdronek/sema.py`) göre sıfırdan elle oluşturulan **500 öğelik** `onay3` bağımsız doğrulama kümesinin istatistiklerini, sözlüklerini, karar gerekçelerini ve okuma sınırı uyum beyanını içerir.

## 1. Genel Özet ve Doğrulama Sonuçları

- **Toplam öğe:** 500 (`200 minimal çift = 400 öğe` + `100 tekil ret öğesi`)
- **Şema doğrulaması:** `500/500` öğe doğrudan `importlib.util.spec_from_file_location` ile yüklenen `src/trdronek/sema.py` içindeki `dogrula()` işlevinden geçti.
- **Benzersizlik:** `500/500` ham `metin`, `500/500` küçük harf/noktalama normalize metin ve `500/500` ASCII-katlanmış normalize metin benzersizdir; `01-veri.md`'deki 32 örnek çift (64 tümce) ve yer adlarıyla örtüşme sıfırdır.
- **Çift tutarlılığı:** 164 denetim dışı çiftin tamamında `altin(a) != altin(b)`, 36 denetim çiftinin tamamında (`6 kategori × 6 çift`) `altin(a) == altin(b)` doğrulanmıştır.
- **Yer adı kapsama:** Geçerli altın planlardaki bütün `hedef` değerleri `yerler.txt` içindedir ve `yerler.txt`'deki **60/60** yer adının tamamı en az bir geçerli planda (1–4 kez) kullanılmıştır.
- **Başlangıç durumu tutarlılığı:** `KALK` komutlarının tamamı `havada: false, irtifa_m: 0`, yükselme/alçalma komutları fiziksel yöne uygun başlangıç irtifalarıyla tanımlanmıştır.

## 2. Kategori, Çift ve Ret Dağılımları

### 2.1 Minimal Çift Kategorileri (200 çift / 400 öğe)

| Kategori | Çift | Normal (`a≠b`) | Denetim (`a=b`) | Öğe | Güvenlik Kritik Çift (`K`) | 1 Adım | 2 Adım | 3 Adım | `REDDET` Öğe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `olumsuzluk` | 34 | 28 | 6 | 68 | 22 | 67 | 1 | 0 | 0 |
| `hal` | 34 | 28 | 6 | 68 | 28 | 40 | 24 | 4 | 0 |
| `kip` | 33 | 27 | 6 | 66 | 18 | 65 | 1 | 0 | 0 |
| `zaman_kosul` | 33 | 27 | 6 | 66 | 24 | 19 | 34 | 9 | 4 |
| `soru` | 33 | 27 | 6 | 66 | 15 | 34 | 3 | 0 | 29 |
| `sayi_olcu` | 33 | 27 | 6 | 66 | 16 | 59 | 0 | 0 | 7 |
| **Toplam (Çift)** | **200** | **164** | **36** | **400** | **123 (246 öğe)** | **284** | **63** | **13** | **40** |

- **Fark türü (`fark_turu`, 200 çift):** `tek_ek`: 157, `ek_yuklem`: 20, `birim`: 13, `kapsam`: 7, `yazim`: 3.
- **Denetim çifti stratejileri (36 çift):**
  - `olumsuzluk` (6): 3 eylem adı `-mA` / ad karşıtlığı (`Video çekmeye başla` / `Video çekimine başla` → `VIDEO_BASLAT`; `Video kaydetmeyi durdur` / `Video kaydını durdur` → `VIDEO_DURDUR`) + 3 tekil/çoğul olumsuz emir (`-mA` / `-mAyIn` → `BEKLE`).
  - `hal` (6): 4 yönelme/bulunma iniş (`Tarlaya iniş yap` / `Tarlada iniş yap` → `IN`) + 2 bulunma/ayrılma çekim (`Yaylada fotoğraf çek` / `Yayladan fotoğraf çek` → `YAKLAS, FOTO`).
  - `kip` (6): 2 `-(y)AbIl` / `-mAlI` olumlu + 2 `-AmA` / `-mAmAlI` olumsuz (`BEKLE`) + 2 emir / kibar-günlük emir (`-Ø` / `-sAnA`, `-Ø` / `-(y)In`).
  - `zaman_kosul` (6): 2 `-(y)IncA` / `-DIktAn sonra` (2 ve 3 adımlı) + 2 `-(y)IncA` / `-dIğIndA` + 2 `-(y)Ip` / `-(y)IncA` ve `-DIktAn sonra`.
  - `soru` (6): 3 olumlu/olumsuz geniş zamanlı rica (`-(A)r mIsIn` / `-mAz mIsIn`, S5 modeli) + 2 tekil/çoğul rica (`mIsIn` / `mIsInIz`) + 1 şimdiki/geçmiş durum sorusu (ikisi de `REDDET(soru)`).
  - `sayi_olcu` (6): 3 sözcük/rakam (`İki buçuk` / `2,5`, `On beş` / `15`, `dört` / `4`) + 3 eşdeğer birim (`Yarım metre` / `Elli santim`, `Çeyrek metre` / `Yirmi beş santim`, `Bir dakika` / `Altmış saniye`).

### 2.2 Tekil Ret Öğeleri (`kategori: "ret"`, 100 öğe)

| `ret_turu` | Öğe | Altın `neden` Dağılımı | Kapsanan Alt Türler |
|---|---:|---|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 | Olumsuzluk (`ine`, `kalka`, `konm`), hâl (`Vadiyd`), kip (`inmsin`), soru (`kalksın m`, `indr misin`), ölçü (`metrey`, `derecey`), zaman/koşul (`varıncm`, `kalkıdm`, `başladsa`) |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 | 15 eylem alanından 20 farklı fiil kökü bozulması (`klak`, `hvalan`, `kno`, `ypa`, `dno`, `bkele`, `dvam`, `gti`, `yküsel`, `alçla`, `ykalaş`, `uzkalaş`, `drn`, `çveir`, `ftoğrafla`, `çke`, `bşalat`, `drudur`, `ayrala`, `çkı`) |
| `yer` | 20 | `eksik_arguman`: 20 | 8 sözlük dışı yer adı (`hastane`, `stadyum`, `otel`, `müze`, `garaj`, `plaj`, `anıt`, `belediye`), 6 gösterimsel (`oraya`, `şuraya`, `oradan`, `şurayı`, `şuradan`), 6 kökü bozuk yer adı (`trübine`, `iskleye`, `tarfodan`, `bajarı`, `hagnara`, `çfitlikten`) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 | 10 aynı tümcede çelişen ikili buyruk; 10 kapsam dışı (motor kapatma, uçuş sonlandırma, kip değiştirme, tutucu/yük, telemetri koşulu, ışık/projektör, çoklu dron, otonom rota) |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 | 10 durum/telemetri sorusu (`kaç`, `-Iyor mu`, `-DI mı`, ad sorusu); 10 izin/öneri sorusu (`-(y)AlIm mı`, `-sIn mı`) |
| **Toplam (Ret)** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 | Güvenlik kritik: 63/100 |

### 2.3 Eylem ve Ret Neden Sayıları (Tüm 500 Öğe)

- **Geçerli planlar:** 360 öğe (`1 adım`: 284, `2 adım`: 63, `3 adım`: 13) — toplam 449 eylem adımı, **15/15** eylem kapsanmıştır:
  - `BEKLE`: 84, `YAKLAS`: 62, `FOTO`: 54, `HAREKET`: 35, `IN`: 32, `UZAKLAS`: 32, `EVE_DON`: 25, `IRTIFA`: 22, `VIDEO_BASLAT`: 22, `HEDEFE_BAK`: 20, `KALK`: 17, `DON`: 16, `VIDEO_DURDUR`: 15, `HIZ`: 8, `DEVAM`: 5.
- **`REDDET` dağılımı (140 öğe: 40 çift üyesi + 100 tekil ret):**
  - `anlasilmadi`: 40, `eksik_arguman`: 27, `soru`: 26, `teyit`: 23, `kapsam_disi`: 14, `celiski`: 10.
- **Zorluk dağılımı (`"1"` / `"2"` / `"3"`):**
  - Çiftler (400): `"1"`: 36, `"2"`: 234, `"3"`: 130.
  - Tekil retler (100): `"1"`: 9, `"2"`: 45, `"3"`: 46.
  - Toplam (500): `"1"`: 45, `"2"`: 279, `"3"`: 176.
- **Güvenlik kritik (`guvenlik_kritik`):** Çiftlerde 246/400 (%61,5), tekil retlerde 63/100 (%63,0), toplamda 309/500 (%61,8).

## 3. Gürültü (`yazim`) Dağılımı

Çift öğelerinde gürültü oranı tam **%28,0** (`112/400` öğe; 56 çift) olarak dengelenmiştir. Çift içi `hata` öğelerinde yazım bozulması yalnızca hitap/dolgu sözcükleriyle (`Lüfen`, `Hcoam`, `Şmid`, `Rcia etsem`, `Lütfe`, `Hmeen`, `Abii`, `Şfeim`, `Tmam`, `Bi zhamet`, `Aclien`, `Lütfeen`, `Dikkalti`, `Hadii`) sınırlandırılmış; fiil kökü, ayrım eki, yer adı ve sayı/birime dokunulmamıştır. Soru kategorisinde ve `soru_teyit` retlerinde noktalama kısayolunu önlemek amacıyla gürültülü soru çiftlerinin bir bölümü soru işaretsiz bırakılmıştır.

| Küme / Kategori | `temiz` | `ascii` | `gunluk` | `hata` | Toplam Gürültülü |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` (68) | 48 | 8 | 6 | 6 | 20 (%29,4) |
| `hal` (68) | 48 | 8 | 6 | 6 | 20 (%29,4) |
| `kip` (66) | 46 | 8 | 6 | 6 | 20 (%30,3) |
| `zaman_kosul` (66) | 48 | 8 | 6 | 4 | 18 (%27,3) |
| `soru` (66) | 48 | 6 | 6 | 6 | 18 (%27,3) |
| `sayi_olcu` (66) | 50 | 6 | 6 | 4 | 16 (%24,2) |
| **Çift Toplamı (400)** | **288** | **44** | **36** | **32** | **112 (%28,0)** |
| **Tekil Retler (100)** | **43** | **5** | **6** | **46** | **57 (%57,0)** |
| **Genel Toplam (500)** | **331** | **49** | **42** | **78** | **169 (%33,8)** |

## 4. Yer Adı ve Fiil Sözlüğü

### 4.1 Yer Adları (`yerler.txt`, 60 özgün yalın ad)

`01-veri.md`'deki yer adlarının (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) hiçbiri kullanılmamıştır. Altı denetim sahasından 10'ar ad seçilmiştir:

- **Enerji ve rüzgâr (10):** `baca`, `baraj`, `gölet`, `istasyon`, `jeneratör`, `kuyu`, `pano`, `sarnıç`, `trafo`, `türbin`
- **Maden ve sanayi (10):** `atölye`, `fabrika`, `fırın`, `galeri`, `hangar`, `kantar`, `ocak`, `rampa`, `şantiye`, `vinç`
- **Denizcilik ve kıyı (10):** `ada`, `dalgakıran`, `falez`, `fener`, `iskele`, `kumsal`, `liman`, `marina`, `rıhtım`, `tersane`
- **Dağcılık, doğa ve orman (10):** `barınak`, `bataklık`, `geçit`, `hendek`, `kayalık`, `mağara`, `şelale`, `vadi`, `yamaç`, `zirve`
- **Tarım ve köy (10):** `ağıl`, `ambar`, `çardak`, `çiftlik`, `değirmen`, `mandıra`, `sera`, `tarla`, `yayla`, `zeytinlik`
- **Altyapı, ulaşım ve yapılar (10):** `baraka`, `çeşme`, `kale`, `kavşak`, `konak`, `kulübe`, `peron`, `pist`, `tünel`, `viyadük`

Biçimbilimsel denge: 15 ünsüz yumuşamalı kök (`barınak`, `bataklık`, `çardak`, `çiftlik`, `geçit`, `hendek`, `kavşak`, `kayalık`, `konak`, `ocak`, `sarnıç`, `vinç`, `viyadük`, `yamaç`, `zeytinlik`), 25 ünlüyle bitip kaynaştırma alan kök, 20 ünsüzle biten yumuşamasız/benzeşmeli kök.

### 4.2 Kullanılan Fiiller ve Eşanlamlılar

- `KALK`: `kalk`, `havalan`, `kalkış yap`
- `IN`: `in`, `iniş yap`, `yere kon`, `kon`
- `EVE_DON`: `eve dön`, `kalkış noktasına dön`, `eve geri dön`
- `BEKLE`: `bekle`, `dur` (ve olumsuz buyruklar)
- `DEVAM`: `göreve devam et`, `uçuşa devam et`
- `HAREKET`: `ileri git`, `geri git`, `sola kay`, `sağa git`, `yüksel`, `çık`, `tırman`, `alçal`
- `IRTIFA`: `... metreye çık`, `... metreye yüksel`, `... metreye tırman`, `... metreye alçal`
- `YAKLAS`: `yaklaş`, `git`, `uç`, `var`, `ulaş`
- `UZAKLAS`: `uzaklaş`, `açıl`, `geri çekil`
- `DON`: `dön` (`sağa` / `sola` / `... dereceye`)
- `HEDEFE_BAK`: `bak`, `kamerayı ... çevir`, (ve `-(y)I fotoğrafla` içinde ilk adım)
- `FOTO`: `fotoğraf çek`, `fotoğrafla`, `resim çek`, `kare fotoğraf çek`
- `VIDEO_BASLAT`: `videoyu başlat`, `video kaydını başlat`, `kaydı başlat`, `video kaydına gir`, `video çekmeye/kaydetmeye başla`
- `VIDEO_DURDUR`: `videoyu durdur`, `kaydı durdur`, `video kaydetmeyi/kaydını durdur`, `video kaydını kapat`
- `HIZ`: `hızı saniyede ... metre yap`

## 5. Zorlanılan Kararlar ve Tartışmalı Olup Dışarıda Bırakılanlar

### 5.1 Zorlanılan ve Bilinçli Çözülen Kararlar

1. **Olumsuzluk denetim çiftleri:** Yalnızca `-mA` / `-mAyIn` çiftleriyle yetinmek yerine, olumlu komut içinde adlaşmış `-mA` (`Video çekmeye başla` / `Video çekimine başla`, `Video kaydetmeyi durdur` / `Video kaydını durdur`) kullanılarak modelin yüzeysel `"-me/-ma → BEKLE"` kestirmesini sınayan 3 denetim çifti eklendi.
2. **`-mAdAn` ile `-mAdAn önce` ayrımı (`zaman_kosul`):** `01-veri.md` §1.2.4 kuralına sıkı bağlı kalındı: yalın `-mAdAn` daima `-meksizin` okumasını alır (`X-IncA Y → [X, Y]` karşısında `X-mAdAn Y → [Y]`), `önce` sözcüğü açıkça yazıldığında ise adım sırası tersine çevrilir (`X-DIktAn sonra Y → [X, Y]` karşısında `X-mAdAn önce Y → [Y, X]`). Bu iki yapı birbirine karıştırılmadı.
3. **`bozuk_ek` seçimi:** Yazım hatasına rağmen tek bir okumaya açıkça çözümlenebilecek biçimler (ör. `inebilrsin`, `inemzsin`) yerine gerçekten iki geçerli okuma arasında belirsizlik doğuran biçimler (`ine`, `kalka`, `konm`, `Vadiyd`, `inmsin`, `kalksın m`, `metrey`, `derecey`, `varıncm`, `başladsa`, `indr misin`) seçildi.
4. **Sözcük sırası ve doğallık:** Operatör dilini yansıtmak için devrik tümceler (`Yaklaş şimdi istasyona`, `Yaklaş panoya, altı metre`, `Dön kalkış noktasına`, `Devam et göreve`, `Durdur kaydı iskeleye inince`, `İner misin limana?`, `Çık on iki metre.`) ile hitap/dolgu ifadeleri (`Abi`, `Hocam`, `Şef`, `Usta`, `Hadi`, `Lütfen`, `Rica etsem`, `Bi zahmet`) dengeli biçimde dağıtıldı.

### 5.2 Tartışmalı Bulunup Dışarıda Bırakılanlar

- **`buraya` / `burada` gösterimselleri:** `"Buraya in"` komutu kör işaretçi tarafından `"o anki konuma in"` (`IN(null)`) olarak da okunabileceği için `ret_turu: "yer"` kümesine alınmadı; yalnızca `oraya`, `şuraya`, `oradan`, `şurayı`, `şuradan` kullanıldı.
- **`yüksel` fiilinin `KALK` için kullanımı:** `01-veri.md` §1.3 altın planın `baslangic_durumu`'ndan bağımsız olmasını şart koştuğu için, `yüksel` yalnızca `HAREKET(yukari)` ve `IRTIFA` için kullanıldı; `KALK` için `kalk / havalan / kalkış yap` ayrıldı.
- **Yalın `"geri dön"` ve `"aşağı in"`:** `"Geri dön"` (`EVE_DON` vs `DON(180)` vs `HAREKET(geri)`) ve mesafesiz `"aşağı in"` (`IN` vs `HAREKET(asagi)`) belirsiz olduğu için hiç kullanılmadı; yön/hedef her zaman açık yazıldı (`eve dön`, `kalkış noktasına dön`, `beş metre geri git`, `beş metre alçal`).
- **Olumsuz `"durma / bekleme / videoyu durdurma"` ve `"inebilir misin?"`:** Çifte olumsuzluk sezgisi (`DEVAM` vs `BEKLE`) ve yetenek sorusu belirsizliği (`soru` vs rica) yaratabileceği için kümeden dışarıda bırakıldı.
- **`santral`, `koy`, `yönel`, `"fenerleri aç"`:** Ünlü uyumu ikircikli alıntı (`santrale`/`santrala`), eşsesli (`koy`/`koyu`), eylem belirsiz (`yönel`: `YAKLAS` vs `HEDEFE_BAK`) ve yer adıyla çakışan (`fener`) kullanımlar ayıklandı.
- **Kapsam (`kapsam`) çiftlerinde eksik argümanlı ya da ardışık okunabilecek ikililer:** Yalnızca her iki yan tümcesi de tek başına geçerli ve birbirini dışlayan eylemler seçildi.

## 6. Okuma Sınırına Uyum Beyanı

Bu çalışma boyunca projede **yalnızca** şu iki dosya okunmuştur:
- `/arf/scratch/stakan/mlm/docs/parcalar/01-veri.md`
- `/arf/scratch/stakan/mlm/src/trdronek/sema.py`

Projedeki başka hiçbir dosya veya dizin açılmamış, listelenmemiş ve aranmamıştır. Şema doğrulaması için sistemdeki `python3` ile `importlib.util.spec_from_file_location` kullanılarak yalnızca `/arf/scratch/stakan/mlm/src/trdronek/sema.py` doğrudan yüklenmiş, `import trdronek` yapılmamıştır. SLURM, GPU, paket kurulumu ve ağ erişimi kullanılmamış; yalnızca istenen üç dosya (`onay3.jsonl`, `yerler.txt`, `notlar.md`) yazılmıştır.
