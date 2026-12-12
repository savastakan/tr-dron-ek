# Bağımsız Doğrulama Kümesi (`onay`) Notları

## Kimlik ve okuma sınırı

- **Model:** Gemini 4 Neon (Antigravity ortamı)
- **Kaynak etiketi:** `model_elle_2`, bölüm: `onay`
- **Okuma sınırına uyum:** Tam uyum sağlandı. Proje içinde yalnızca izin verilen üç dosya (`docs/onay/yazar-gorevi.md`, `docs/parcalar/01-veri.md`, `src/trdronek/sema.py`) okundu. `src/` altındaki öteki dosyalar (paket `__init__.py` dahil — `sema.py` doğrudan `importlib.util.spec_from_file_location` ile yüklendi), `veri/`, `docs/raporlar/`, `docs/tasarim.md`, `calisma/`, `egitim/` ve `testler/` hiçbir biçimde açılmadı, listelenmedi ve aranmadı.
- **Doğrulama aracı notu:** Görevde belirtilen `/arf/scratch/stakan/mlm/.venv/bin/python` bulunmadığı için doğrulama sistemdeki `python3` ile `src/trdronek/sema.py` üzerinden yapıldı; paket kurulmadı, GPU ve Slurm kullanılmadı.

---

## Sayısal özet

Toplam **500 öğe**: **200 minimal çift (400 öğe)** + **100 tekil ret öğesi**. Tüm 500 altın plan `sema.py` içindeki `dogrula()` denetiminden hatasız geçmiştir; 500 metnin tamamı (birebir ve küçük harf/noktalama normalizasyonuyla) benzersizdir; `01-veri.md` içindeki 32 örnek çiftle örtüşme sıfırdır.

### Kategori başına sayılar (200 çift = 400 öğe)

| Kategori | Çift | Öğe | Denetim çifti | Güvenlik kritik çift (K) | Gürültülü çift (`yazim != temiz`) |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` | 34 | 68 | 6 | 23 | 10 |
| `hal` | 34 | 68 | 6 | 27 | 9 |
| `kip` | 33 | 66 | 6 | 21 | 10 |
| `zaman_kosul` | 33 | 66 | 6 | 25 | 9 |
| `soru` | 33 | 66 | 6 | 20 | 9 |
| `sayi_olcu` | 33 | 66 | 6 | 19 | 8 |
| **Toplam çift** | **200** | **400** | **36** | **135** | **55 (%27,5)** |

- Anlam ayrımlı 164 çiftin 118'i (%72,0) güvenlik açısından kritik (`guvenlik_kritik: true`), tüm 500 öğenin 339'u (%67,8) güvenlik kritiktir.
- Fark türü dağılımı (200 çift): `tek_ek`: 158, `ek_yuklem`: 21, `birim`: 12, `kapsam`: 8, `yazim`: 1.
- Zorluk dağılımı (500 öğe): `1`: 10, `2`: 321, `3`: 169.
- Adım sayısı dağılımı (plan döndüren 351 öğe): 1 adım: 297, 2 adım: 53, 3 adım: 1.

### Tekil ret öğeleri (100 öğe, `kategori: "ret"`)

| `ret_turu` | Öğe | Altın `REDDET.neden` dağılımı |
|---|---:|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 |
| `yer` | 20 | `eksik_arguman`: 20 (8 sözlük dışı yer adı, 2 gösterimsel ifade, 10 kökü bozuk yer adı) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 |
| **Toplam** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 |

Tüm 500 öğede `REDDET` neden dağılımı (çift içi retler dahil, toplam 149 ret): `anlasilmadi`: 40, `eksik_arguman`: 27, `soru`: 29, `teyit`: 24, `kapsam_disi`: 19, `celiski`: 10.

### Eylem dağılımı (tüm altın plan adımları)

Kapalı eylem kümesindeki 15 eylemin tamamı kullanılmıştır:
`BEKLE`: 81, `YAKLAS`: 55, `FOTO`: 40, `HAREKET`: 38, `UZAKLAS`: 36, `IN`: 34, `EVE_DON`: 20, `IRTIFA`: 18, `HEDEFE_BAK`: 16, `DON`: 15, `VIDEO_BASLAT`: 15, `VIDEO_DURDUR`: 15, `KALK`: 11, `DEVAM`: 6, `HIZ`: 6.

### Yer adı ve fiil sayısı

- **Geçerli yer adı sayısı (`veri/onay/yerler.txt`):** **58** benzersiz yalın yer adı. `01-veri.md` içindeki hiçbir yer adı (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) ve `ev` / `kalkış noktası` kullanılmamıştır. Ünsüz yumuşaması (`kavşak`, `mendirek`, `sarnıç`, `yamaç`, `geçit`, `bataklık`, `çardak`, `barınak`, `koruluk`, `konak`, `kayalık`, `durak`, `çiftlik`), kaynaştırma (`iskele`, `kulübe`, `atölye`, `şantiye`, `vadi`, `kuyu`, `trafo`, `sera`, `tarla` vb.), sert ünsüz benzeşmesi (`pist`, `teras`, `köşk`, `kampüs`, `hendek`, `gölet`, `tesis`) ve ince ünlü uyumu istisnaları (`santral`, `terminal`) dengeli biçimde temsil edilmiştir. 58 yer adının tamamı en az bir geçerli altın planda `hedef` olarak geçer.
- **Sözlük dışı yer adları (`ret_turu: "yer"` içinde, `yerler.txt`'ye eklenmeyen):** 8 adet (`müze`, `kütüphane`, `otogar`, `marina`, `şelale`, `lunapark`, `plaj`, `bostan`) + 2 gösterimsel ifade (`oraya`, `şuradan`) + 10 bozuk yazılı yer kökü (`hagnar`, `fbarika`, `isleke`, `paltform`, `tüenl`, `stdayum`, `kulbüe`, `braja`, `hastnae`, `çiftilk`).
- **Fiil / eylem deyişi sayısı:** Çift öğelerinde **45** ayrı fiil kökü veya birleşik eylem deyişi kullanılmıştır (`kalk`, `havalan`, `yerden kesil`, `kalkış yap`, `in`, `kon`, `iniş yap`, `inişe geç`, `dön`, `bekle`, `dur`, `sabit kal`, `havada asılı kal`, `devam et`, `git`, `kay`, `geri gel`, `çık`, `yüksel`, `tırman`, `alçal`, `yaklaş`, `yanaş`, `sokul`, `uç`, `ilerle`, `var`, `ulaş`, `uzaklaş`, `açıl`, `ayrıl`, `geri çekil`, `çevir`, `yönel`, `doğrult`, `odaklan`, `fotoğrafla`, `fotoğraf/kare/resim çek`, `kaydı aç`, `başlat/başla`, `kaydetmeye başla`, `durdur`, `kapat`, `sonlandır`, `hızı yap/çıkar/düşür`).

### Gürültülü öğe sayısı

- **400 çift öğesinde:** **110 öğe (%27,5)** gürültülü (`ascii`: 48, `gunluk`: 36, `hata`: 26), **290 öğe (%72,5)** `temiz`. Çift içindeki `hata` öğelerinde yazım hatası yalnızca dolgu/hitap sözcüklerindedir (`lüften`, `hcam`, `kaptna`, `hemn`, `zhamet`, `şimdii`, `dostmu`, `bakalm`, `hyadi`, `şimddi`, `üstadm`, `mümknse`, `artkı`); hiçbirinde fiil kökü, ayrım eki, sayı, birim ya da yer adı bozulmamıştır.
- **100 tekil ret öğesinde:** `temiz`: 38, `hata`: 52 (20 `bozuk_ek` + 20 `bozuk_kok` + 10 bozuk yer adı + 2 dolgu hatalı `soru_teyit`), `ascii`: 5, `gunluk`: 5.
- **Tüm 500 öğede:** `temiz`: 328 (%65,6), gürültülü toplam: **172 (%34,4)** (`hata`: 78, `ascii`: 53, `gunluk`: 41).
- Noktalama işareti olmayan öğe sayısı: **124 / 500**; `soru` kategorisinde soru işaretsiz (`?` olmadan) öğe sayısı: **25 / 66**.

---

## Zorlandığım kararlar

1. **`olumsuzluk` kategorisinde denetim çifti tasarımı:** Ek değiştiği hâlde altın planın aynı kaldığı ve özellikle naif "`-mA` görürsen `BEKLE` ver" kısayolunu yakalayan doğal çiftler kurmak özen gerektirdi. Türkçe eylem adı eki `-mA` ile `-Iş`/`-Im`/`-I` eklerinin karşıtlığını (`Piste inmeye başla` / `Piste inişe başla`, `Video çekmeyi durdur` / `Video çekimini durdur`, `Video kaydetmeye başla` / `Video kaydına başla`, `Eve dönmeye başla` / `Eve dönüşe başla`) ve olumsuz emirde tekil/nezaket eki değişimini (`-mA` / `-mAyIn(Iz)`) seçtim.
2. **`sayi_olcu` kategorisinde yön zarfına gelen `-(y)A` denetim çiftleri:** `Beş metre çık` / `Beş metreye çık` çiftinde yönelme eki göreli hareketi mutlak irtifaya çevirirken, yön zarfına gelen yönelme eki (`On metre yukarı çık` / `On metre yukarıya çık`, `Beş metre aşağı in` / `Beş metre aşağıya in`, `Sekiz metre ileri git` / `Sekiz metre ileriye git`) anlamı değiştirmiyor. Bu ayrım hem doğal hem de yüzeysel `-(y)A → IRTIFA` kestirimini yakalıyor.
3. **`bozuk_ek` öğelerinin gerçekten çözümlenemez olması:** Bazı tek harf eksiltmeleri (ör. `inebilr` veya `kalkalm m`) insan okuyucu için tek bir okumaya kolayca geri kurtarılabiliyordu. Bu yüzden yalnızca iki farklı geçerli altın arasında gerçekten kararsız bırakan ek bozulmalarını seçtim (`Hangara inm.`, `Vadiyd fotoğrafla.`, `Piste inemrsin.`, `Yere inmce fotoğraf çek.`, `Yağmur başldsa hemen in.`, `Piste inymusun`, `On metry çık.` gibi).
4. **`santral` yer adının sözlük kapsama denetimi:** İlk taslakta `santral` yalnızca olumsuz emir denetim çiftinde (`BEKLE`) geçtiği için otomatik `hedef` taramasında `yerler.txt` dışında kalma riski doğdu; `ONY-139` çiftinde pozitif `YAKLAS(santral)` eylemiyle de kullanılarak hem sözlükte hem altın planlarda tutarlılık sağlandı.
5. **Fiziksel tutarlılık (`baslangic_durumu`):** Altın plan `baslangic_durumu`'ndan bağımsız olsa da, `IRTIFA` içeren `yüksel/çık/tırman` çiftlerinde başlangıç irtifası hedef irtifadan düşük, `alçal` çiftlerinde hedef irtifadan yüksek seçildi.

---

## Tartışmalı (kümeye koyulmayanlar)

Aşağıdaki kalıplar ikinci bir işaretçinin farklı altın seçme riski taşıdığı için bilerek kümeye alınmadı:

1. **`Bekleme.` / `Durma.` (olumsuz `BEKLE`):** Kurala göre olumsuz buyruk `BEKLE` verir; ancak `"Bekleme"` sözcüğü günlük kullanımda `"DEVAM"` (beklemeyi bırak, ilerle) olarak okunabilir. İki okuma çatıştığı için alınmadı.
2. **`Videoyu durdurma.` / `Kaydı kapatma.` (olumsuz `VIDEO_DURDUR`):** Süren video kaydının devam etmesi (`DEVAM` ya da "hiçbir şey yapma") ile `BEKLE` (uçuşu durdurma/askıda kalma) arasında çakışma yaratır; alınmadı.
3. **`İnecek misin?` / `Kalkacak mısın?` (gelecek zaman sorusu `-AcAk mIsIn`):** Türkçe kullanımda hem durum/plan sorusu (`REDDET(soru)`) hem de sabırsız bir rica/buyruk olarak okunabildiğinden alınmadı.
4. **`Terası izle.` / `Kuyuyu görüntüle.` (`izle`, `görüntüle` fiilleri):** `izle` yalnız `HEDEFE_BAK` mı yoksa `HEDEFE_BAK + VIDEO_BASLAT` mı; `görüntüle` `FOTO` mu yoksa `VIDEO_BASLAT` mı belirsizliği taşır; yerine açık `fotoğrafla` ve `kamerayı ... çevir/doğrult` kullanıldı.
5. **`Üç saniyede bir fotoğraf çek.` (toplam adetsiz aralıklı çekim):** `FOTO` şemasında `adet` varsayılanı `1` olduğu için toplam fotoğraf sayısı belirtilmeden verilen aralık (`aralik_s: 3`) ile `adet: 1` anlamsal olarak çelişir (ya `eksik_arguman` ya da sürekli çekim gerekir). Alınmadı; bunun yerine her zaman açık adetli `"üç saniye arayla dört fotoğraf çek"` biçimi kullanıldı.
6. **`Tepeden biraz uzaklaş.` / `Biraz ileri git.` (belirsiz niceleyici `"biraz"`):** `HAREKET` için `mesafe_m` zorunludur (`eksik_arguman`); `UZAKLAS` için varsayılan `20 m` olsa da `"biraz"` ifadesinin varsayılan 20 m mi yoksa eksik argüman mı sayılacağı işaretçiler arasında ayrışabilir. Alınmadı.
7. **`Kuzeye dön.` / `Güneye yönel.` (pusula yönleri):** Mutlak `DON(0, goreli=false)` / `DON(180, goreli=false)` eşlemesi `01-veri.md` içinde tanımlanmadığından ikinci işaretçinin bunu kabul mü yoksa `eksik_arguman`/`kapsam_disi` mi sayacağı belirsizdir; yalnızca açık derece ifadeleri kullanıldı.
8. **`Kaptan, acele etmeden ...` (hız çağrışımlı zarf):** Doğal dolgu gibi görünse de bir işaretçi `"acele etmeden"` ifadesini hız düşürme (`HIZ`) veya belirsiz argüman olarak yorumlayabileceği için taslaktan çıkarıldı.
9. **`Başlangıca dön.` (kısaltılmış `EVE_DON`):** `"başlangıç noktasına dön"` ve `"kalkış noktasına dön"` açıkça `EVE_DON` iken, çıplak `"başlangıca dön"` görevin ilk adımına dönmek gibi okunabileceği için tüm örneklerde `"başlangıç noktasına"` / `"kalkış noktasına"` / `"kalkış yerine"` / `"eve"` biçimleri kullanıldı.
10. **`On beş metre kalk.` / `Yirmi metreye yüksel.` (yerdeyken `KALK` vs havadayken `IRTIFA`):** `yüksel` fiilinin yerdeyken `KALK` olarak kullanılması, altının `baslangic_durumu`'ndan bağımsız olması ilkesiyle çakışır; `KALK` için yalnızca `kalk`, `havalan`, `kalkış yap`, `yerden kesil` kullanıldı.
