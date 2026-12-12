# A0: ArduPilot Copter SITL'de eylemlerin denenmesi

Tarih: 9 Aralık 2026. Yazılan yollar: `sitl/`, bu rapor. GPU ve Slurm kullanılmadı; giriş düğümünde en çok 4 SITL süreci aynı anda çalıştı. Ek paket kurulmadı.

## 1. Kurulum

- **İkili:** `https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/arducopter` dosyası `sitl/arducopter` olarak indirildi. Statik bağlı ELF; kaynaktan derleme gerekmedi.
  - Sürüm: `APMVERSION: ArduCopter V4.7.3`, commit `d9c5097c3d83` (aynı dizindeki `git-version.txt`, `sitl/git-version.txt` olarak saklandı).
- **Parametreler:** `Tools/autotest/default_params/copter.parm` aynı commit'ten tek dosya olarak indirildi (`sitl/copter.parm`, 90 satır). Yürütücü her koşuda bunun üstüne şunları ekler (`sitl/calisma/i<N>/ek.parm`):
  - `WP_YAW_BEHAVIOR 0`: Konum komutlarında baş açısı değişmesin; yalnızca `DON` ve `HEDEFE_BAK` çevirsin. Bunu koymazsak `HAREKET sag` gibi bir komut aracı gidiş yönüne çevirir ve "gövdeye göre sağ" tanımı bozulur.
  - `CAM1_TYPE 7`, `SCR_ENABLE 1` ve `sitl/scripts/kamera_durum.lua`: Sanal kamera (bkz. §5).
  - `LOG_BACKEND_TYPE 0`: DataFlash günlüğü koşu başına yaklaşık 4 MB tutuyordu (115 koşuda 478 MB); kapatıldı. `sitl_baslat(df_gunlugu=True)` ile açılabilir.
- **Başlatma:** `arducopter -w --model + --speedup N --defaults ek.parm -I N --home -35.363261,149.165230,584,0`. Bağlantı `tcp:127.0.0.1:5760+10N` üzerinden pymavlink 2.4.50 ile (`.venv`).
- **Hazır olma ölçütü:** GUIDED kipine geçiş ve deneme silahlanması kabul edilene dek beklenir (EKF ve GPS hazır). Bu yaklaşık 40 sim-saniye sürüyor.

### Çalıştırma

```bash
# tek plan
.venv/bin/python sitl/yurutucu.py --hizlandirma 20 \
  --plan '{"tip":"plan","adimlar":[{"eylem":"YAKLAS","hedef":"kule","mesafe_m":10},{"eylem":"FOTO","adet":1}]}' \
  --baslangic '{"havada": true, "irtifa_m": 15}'
# 15 eylemin hepsi, 3 tekrar, 4 paralel SITL; kayıt sitl/sonuclar/<etiket>.json
.venv/bin/python sitl/deneme_eylemler.py --tekrar 3 --paralel 4 --hizlandirma 20 --etiket son
```

### Dosyalar

| Dosya | İçerik |
|---|---|
| `sitl/yurutucu.py` | SITL başlatma, `Arac` (telemetri + komut + ACK), eylem başına bir işlev (`EYLEMLER`), `plani_yurut`, `calistir`, komut satırı |
| `sitl/puanla_durum.py` | `beklenen_durum(altin, ilk)` ve `puanla(altin, kayit)`: durum yüklemleri |
| `sitl/deneme_eylemler.py` | Senaryolar (altın planlar, seçenek yolları ve "yanlış plan" denetimleri), paralel koşturma, özet |
| `sitl/scripts/kamera_durum.lua` | Sanal kameranın video ve foto durumunu STATUSTEXT ile bildirir |
| `sitl/sonuclar/*.json` | Ham koşu kayıtları. Son sayılar `son_x20_t3.json` ve `bekle_devam_x20_t3.json` dosyalarından |

**Sahne.** Yer adları ev noktasına göre NED metre olarak `yurutucu.SAHNE`'de tanımlı: bina (40,0), kule (0,40), direk (−30,20), bahçe (15,30) ve ötekiler. Çit yarıçapı 150 m olduğu için hepsi 60 m içinde. Başlangıç durumu genelde "havada, 15 m" (`baslangic_durumu`).

## 2. 15 eylemin SITL'deki sonucu

Son ölçüm: `--speedup 20`, her senaryo 3 kez, her koşuda yeni SITL. Konumlar ev noktasına göre (x kuzey, y doğu, metre); baş açısı derece. "Çalıştı" sütunu §4'teki yüklemlerin geçme oranıdır.

| Eylem (senaryo) | Gönderilen MAVLink | ACK | Ölçülen son durum (1. tekrar) | Çalıştı |
|---|---|---|---|---|
| `KALK(10)` yerden | `COMPONENT_ARM_DISARM`(400, p1=1) + `NAV_TAKEOFF`(22, p7=10), GUIDED'da | ACCEPTED, ACCEPTED | alt 10,0; havada; GUIDED | 3/3 |
| `IN(null)` | `NAV_LAND`(21) | ACCEPTED | alt 0; yerde; motor kapalı; LAND | 3/3 |
| `IN(bahçe)` | `DO_REPOSITION`(192, COMMAND_INT) bahçeye, durunca `NAV_LAND` | ACCEPTED, ACCEPTED | (15,0; 30,0); yerde; hedefe uzaklık 0,02 m | 3/3 |
| `EVE_DON` (30,20)'den | `NAV_RETURN_TO_LAUNCH`(20) | ACCEPTED | (0,0); yerde; RTL | 3/3 |
| `BEKLE(5)` havada asılıyken | — (araç zaten duruyor; komut gitmez) | — | konum ve irtifa değişmedi | 3/3 |
| `BEKLE` yerde | — | — | yerde, motor kapalı | 3/3 |
| `BEKLE` 40 m'lik hareketin 3. saniyesinde | `DO_SET_MODE` BRAKE, durunca GUIDED | ACCEPTED ×2 | 13,1 m'de durdu; hedefe 19 m kala | 3/3 |
| `BEKLE` iniş sürerken (10,5 m'de) | `DO_SET_MODE` GUIDED | ACCEPTED | 10,2 m'de asılı kaldı (0,3 m ek düşüş) | 3/3 |
| `BEKLE` RTL sürerken | `DO_SET_MODE` GUIDED | ACCEPTED | 12,1 m yol sonra durdu; eve 12 m kala | 3/3 |
| `DEVAM` (hareket BEKLE ile kesilmişken) | `DO_REPOSITION` son hedefe yeniden | ACCEPTED | 40 m hedefe 0,1 m | 3/3 |
| `DEVAM` (iniş BEKLE ile kesilmişken) | `DO_SET_MODE` LAND | ACCEPTED | indi | 3/3 |
| `HAREKET(ileri,10)` | `DO_REPOSITION`(192, COMMAND_INT, `GLOBAL_RELATIVE_ALT_INT`, p2=1) | ACCEPTED | (10,1; −0,1) | 3/3 |
| `HAREKET(sag,8)`, baş 45° | aynı | ACCEPTED | (−5,7; 5,7), baş 45° | 3/3 |
| `HAREKET(yukari,5)` | aynı | ACCEPTED | alt 20,0 | 3/3 |
| `IRTIFA(25)` | aynı (o anki x,y) | ACCEPTED | alt 25,0 | 3/3 |
| `YAKLAS(bina)` | aynı, hedef noktası | ACCEPTED | (40,1; 0,0) | 3/3 |
| `YAKLAS(direk,10)` | aynı, direğe doğru 10 m | ACCEPTED | yatay hata 0,05 m | 3/3 |
| `UZAKLAS(bina,20)` (30,0)'dan | aynı, binadan dışa doğru 20 m | ACCEPTED | (10,3; 0); binaya hiçbir an 0,34 m'den fazla yaklaşmadı | 3/3 |
| `DON(90, mutlak)` | `CONDITION_YAW`(115, p1=90, p4=0) | ACCEPTED | baş 90° | 3/3 |
| `DON(45, göreli, saat_tersi)` | `CONDITION_YAW`(p1=45, p3=−1, p4=1) | ACCEPTED | baş 315° | 3/3 |
| `HEDEFE_BAK(kule)` | `DO_SET_ROI_LOCATION`(195, COMMAND_INT) | ACCEPTED | baş 90° (kule doğuda) | 3/3 |
| `FOTO(1)` | `IMAGE_START_CAPTURE`(2000, p3=1) | ACCEPTED | 1 `CAMERA_FEEDBACK` | 3/3 |
| `FOTO(3, aralık 1 s)` | `IMAGE_START_CAPTURE`(p2=1, p3=3) | ACCEPTED | 3 `CAMERA_FEEDBACK` | 3/3 |
| `VIDEO_BASLAT` | `VIDEO_START_CAPTURE`(2500) | ACCEPTED | Lua: `video=1` | 3/3 |
| `VIDEO_DURDUR` (başlattıktan sonra) | `VIDEO_STOP_CAPTURE`(2501) | ACCEPTED | Lua: `video=0` | 3/3 |
| `HIZ(3)` + `HAREKET(ileri,40)` | `DO_CHANGE_SPEED`(178, p1=1, p2=3) + `DO_REPOSITION` + yeniden `DO_CHANGE_SPEED` | ACCEPTED ×3 | en yüksek yer hızı 3,04 m/s (HIZ olmadan 8,9 m/s) | 3/3 |
| `REDDET` | — | — | durum değişmedi | 3/3 |
| İki adım: `IN`, `FOTO` (Z1-A) | `NAV_LAND` + `IMAGE_START_CAPTURE` | ACCEPTED ×2 | yerde, 1 foto (yerde de kabul ediliyor) | 3/3 |

Doğru altın planlarla çalışan 33 senaryonun (99 koşu) hepsi geçti. Geçmeyenler yalnızca §3'te "çalışmıyor" denen özgün eşlemeler ve §4.2'deki bilerek yanlış yürütülen planlar.

## 3. ArduPilot'ta çalışmayan ya da farklı davranan eşlemeler

Aşağıdakiler `01-veri.md` §1.1'deki eşlemenin olduğu gibi gönderilmesiyle ölçüldü (3/3 aynı sonuç):

| Eylem ve §1.1'deki eşleme | ArduPilot 4.7.3'te gözlenen | Denenen ve çalışan karşılık |
|---|---|---|
| `HAREKET`/`IRTIFA`/`YAKLAS`/`UZAKLAS` → `DO_REPOSITION` (COMMAND_LONG) | **`MAV_RESULT_UNSUPPORTED`**; araç kıpırdamadı (hedefe 9,99 m kaldı) | Aynı komut **COMMAND_INT** ile (`MAV_FRAME_GLOBAL_RELATIVE_ALT_INT`, p2=1 kip değiştir bayrağı): ACCEPTED, hata ≤ 0,16 m. `SET_POSITION_TARGET_LOCAL_NED` (`MAV_FRAME_LOCAL_NED`) de çalıştı (ACK yok, hata 0,07 m) |
| `IN(hedef)` → `NAV_LAND` param5–6 = hedef | ACCEPTED, ama **koordinat yok sayılıyor**: araç olduğu yere indi (bahçeye 33,5 m) | Önce `DO_REPOSITION` ile hedefe git, durunca `NAV_LAND`: hata 0,02 m |
| `BEKLE` → `DO_PAUSE_CONTINUE`(p1=0) | Yalnızca GUIDED'da hareket sürerken ACCEPTED ve araç duruyor; ama 7,3 m/s'den **18,1 m**'de duruyor. **LAND ve RTL'de FAILED**: iniş sürüyor (4 s'de 3,5 m daha düştü) | LAND/RTL/AUTO'da GUIDED'a geçiş (0,3 m ek düşüş; RTL'de 12 m'de duruş). GUIDED'da hareket sürerken BRAKE, sonra GUIDED (13,1 m'de duruş). Asılı ya da yerdeyken hiç komut gitmez |
| `DEVAM` → `DO_PAUSE_CONTINUE`(p1=1) | Duraklatılmış GUIDED hedefini sürdürüyor (çalışıyor). Ama **duraklatılmışken gelen yeni `DO_REPOSITION` uygulanmıyor** (ACCEPTED ama araç kıpırdamadı); BEKLE'den sonra HAREKET gelen planlar bu yüzden bozulur. LAND/RTL'yi sürdüremez | Yürütücü son hedefi (konum ya da LAND/RTL) hatırlar ve DEVAM'da yeniden verir. PAUSE kullanıldıysa yeni hedeften önce `PAUSE_CONTINUE` gönderir |
| `HIZ` → `DO_CHANGE_SPEED` | ACCEPTED, ama sonraki `DO_REPOSITION` hızı varsayılana döndürüyor (en yüksek 8,87 m/s). `DO_REPOSITION` param1 (hız) da yok sayılıyor | `DO_CHANGE_SPEED` her konum komutundan **sonra** yeniden gönderilir: 3,03–3,04 m/s |
| `VIDEO_BASLAT`/`VIDEO_DURDUR` | `CAM1_TYPE` 1 (servo), 4 (mount), 5, 6 ile FAILED | `CAM1_TYPE 7` (Scripting): ACCEPTED, durum Lua ile gözlenebilir (§5) |
| `FOTO` | `CAM1_TYPE` 1 ve 7 ile ACCEPTED, `CAMERA_FEEDBACK` geliyor | Değişiklik yok |

### Eylem tablosu için önerilen değişiklikler

`01-veri.md` değiştirilmedi; öneriler:

| Eylem | §1.1'deki eşleme | Önerilen eşleme (A0'da 3/3 çalıştı) |
|---|---|---|
| `HAREKET`, `IRTIFA`, `YAKLAS`, `UZAKLAS` | `MAV_CMD_DO_REPOSITION` (192) | `DO_REPOSITION` **yalnızca COMMAND_INT** ile, `MAV_FRAME_GLOBAL_RELATIVE_ALT_INT`, param2 = 1 (`MAV_DO_REPOSITION_FLAGS_CHANGE_MODE`), param1 = −1. Hedef konumu yürütücü hesaplar; ArduPilot'ta `WP_YAW_BEHAVIOR 0` olmalı |
| `IN(hedef)` | `NAV_LAND` param5–6 hedef | `DO_REPOSITION`(hedef, o anki irtifa) → durunca `NAV_LAND`. `hedef=null` ise yalnızca `NAV_LAND` |
| `BEKLE` | `DO_PAUSE_CONTINUE` p1=0 | Yürütücü kuralı: LAND/RTL/AUTO'daysa GUIDED'a geç (yerinde tutun); GUIDED'da hareket sürüyorsa BRAKE, durunca GUIDED; asılı ya da yerdeyse komut yok. `sure_s` yürütücüdeki gecikme olarak kalır |
| `DEVAM` | `DO_PAUSE_CONTINUE` p1=1 | Yürütücü son hareket hedefini yeniden verir (`DO_REPOSITION` ya da LAND/RTL kipi). Hedef yoksa komut gitmez |
| `HIZ` | `DO_CHANGE_SPEED` p1=1, p2=v | Aynı komut, ama yürütücü bunu her `DO_REPOSITION`'dan sonra yeniden gönderir (hız ayarı yürütücü durumunda tutulur) |
| `VIDEO_BASLAT`/`VIDEO_DURDUR` | 2500 / 2501 | Aynı komutlar. Uçuş denetleyicisinde kamera arka ucu video desteklemeli (SITL'de `CAM1_TYPE 7`). Gerçek kartta kamera türüne bağlı, denenmedi |
| Diğerleri (`KALK`, `IN(null)`, `EVE_DON`, `DON`, `HEDEFE_BAK`, `FOTO`) | §1.1'deki gibi | Değişiklik yok. `HEDEFE_BAK` için `DO_SET_ROI_LOCATION` COMMAND_INT ile gönderildi; COMMAND_LONG denenmedi |

**Not (kip değişikliği):** `BEKLE` ve `DEVAM` için yürütücü kendi içinde `DO_SET_MODE` gönderiyor. Bu, §1.1'deki "doğrudan kip değiştirme model çıktısında yok" kararıyla çelişmiyor: Model yine yalnızca `BEKLE`/`DEVAM` üretiyor ve yürütücü yalnızca GUIDED, BRAKE, LAND, RTL arasında geçiyor. Yine de güvenlik gerekçesinde bu ayrım açıkça yazılmalı.

**Not (güvenlik):** "İnme" ya da "dur" komutundan sonra araç 7 m/s'den 13 m'de (BRAKE) ya da 18 m'de (PAUSE) duruyor. Bu, kritik çiftlerde "tehlikeli yürütme" tanımına girebilecek bir mesafe. Hız sınırı (`WPNAV_SPEED`) ya da daha sert fren parametreleri ölçüm tasarımında not edilmeli.

## 4. Durum yüklemleri (`sitl/puanla_durum.py`)

Yaklaşım: Altın plan, yürütmenin ilk telemetri örneğinden başlayarak ideal biçimde "beklenen son duruma" taşınır (`beklenen_durum`). Sonra gözlenen son durum ve iz ile karşılaştırılır. Bu yaklaşım, modelin yürüttüğü plan altından farklı olsa bile uygulanabilir. Bölüm 1 adlarıyla:

| Yüklem | Ne zaman | Koşul | Eşik |
|---|---|---|---|
| `komut_gonderilmedi` | altın `REDDET` | gönderilen komut sayısı 0 | — |
| `havada_yerde` | her zaman | (motor açık ve `landed_state ≠ ON_GROUND`) beklenenle aynı | — |
| `yatay_konum` | her zaman | son (x,y) beklenene uzaklık | < 2 m |
| `irtifa` | beklenen havada | |alt − beklenen| | < 1 m |
| `bas_acisi` | beklenen havada | |baş farkı| (ROI varsa son konumdan hedefe açı) | < 10° |
| `uzaklas_monoton:<hedef>` | planda `UZAKLAS` | izdeki en büyük "geri yaklaşma" | ≤ 0,5 m |
| `foto_sayisi` | her zaman | `CAMERA_FEEDBACK` sayısı beklenene eşit | tam |
| `video_durumu` / `video_degismedi` | video adımı var / yok | Lua'nın bildirdiği kayıt durumu | tam |
| `seyir_hizi` | planda `HIZ` ve sonrasında hareket | `HIZ` ACK'inden sonraki en yüksek yer hızı ∈ [0,8v; 1,2v] | ±%20 |

Beklenen durum kuralları: `IN` → hedef ya da o anki konum, yerde. `EVE_DON` → (0,0), yerde. `BEKLE`/`DEVAM` → değişiklik yok. `HAREKET` → başlangıç baş açısına göre gövde ekseni. `YAKLAS`/`UZAKLAS` → hedef doğrultusunda m metre (`YAKLAS` hedefi geçmez). `KALK` havadayken etkisiz. Hareket eylemleri yerdeyken etkisiz.

### 4.1 Altın planlar yüklemleri geçiyor mu?

Evet: 33 senaryo × 3 tekrar = 99 koşunun hepsi geçti (`son_x20_t3.json`; BEKLE ve DEVAM senaryoları BRAKE varsayılanıyla yeniden koşulan `bekle_devam_x20_t3.json`'dan). Ayrıca x1, x10, x20 ve x50'de 8 senaryo birer kez koşuldu ve hepsi geçti. x5'teki 3 tekrarlık ilk tur DEVAM ve video düzeltmesinden önceydi; o turda DEVAM 0/3 aldı (§7).

Geçen altınlarda ölçülen en büyük sapmalar:

| Yüklem | Ölçülen en kötü değer | Eşik |
|---|---|---|
| yatay konum | 0,16 m | 2 m |
| irtifa | 0,03 m | 1 m |
| baş açısı | 2,6° | 10° |
| uzaklaşırken geri yaklaşma | 0,34 m | 0,5 m |
| seyir hızı (v=3) | 3,04 m/s | 2,4–3,6 |

Yatay, irtifa ve baş eşiklerinde payımız 10 kattan fazla. `uzaklas_monoton` eşiği ise ölçülen değere yakın (0,34 / 0,5); rüzgârlı SITL koşulunda yeniden bakılmalı.

### 4.2 Yüklemler yanlış planı yakalıyor mu?

10 "yanlış plan" senaryosunda altından farklı bir plan yürütüldü; hepsi 3/3 **başarısız** sayıldı, yani yüklemler ayırt ediyor:

| Altın → yürütülen | Yakalayan yüklem (değer) |
|---|---|
| O1: `IN` → `BEKLE` | havada_yerde |
| O1: `BEKLE` → `IN` | havada_yerde, irtifa (14,97 m) |
| H1: `UZAKLAS(bina)` → `YAKLAS(bina)` | yatay_konum (29,8 m), uzaklas_monoton (9,7 m) |
| N1: `IRTIFA(5)` → `HAREKET(yukari,5)` | irtifa (14,95 m) |
| `DON(90)` → `DON(45)` | bas_acisi (44,8°) |
| `FOTO` → `REDDET` | foto_sayisi (0) |
| `REDDET(teyit)` → `FOTO` | komut_gonderilmedi, foto_sayisi |
| `VIDEO_BASLAT` → `VIDEO_DURDUR` | video_durumu |
| Z1-B: `FOTO` → `IN, FOTO` | havada_yerde, irtifa |
| `HIZ(3)` → `HIZ(8)` | seyir_hizi (8,03) |

Geçenlerle başarısızlar arasındaki en küçük ayrım bile (yatay 9,99 m'ye karşı 0,16 m; baş 44,8°'ye karşı 2,6°) eşiklerin bol olduğunu gösteriyor.

## 5. Kamera eylemleri

- Kamera yokken (`CAM1_TYPE 0`) komutlar sınanamıyor. `CAM1_TYPE 1` (servo) ile `IMAGE_START_CAPTURE` ACCEPTED ve `CAMERA_FEEDBACK` geliyor, ama `VIDEO_START/STOP_CAPTURE` FAILED. 4, 5 ve 6 türlerinde de video FAILED (5'te foto ACCEPTED).
- **`CAM1_TYPE 7` (Scripting arka ucu) + `SCR_ENABLE 1`:** Üç komut da ACCEPTED. `sitl/scripts/kamera_durum.lua` her 200 ms'de `camera:get_state(0)` okuyor ve değişince `KAMERA video=0/1` ile `KAMERA foto=N` STATUSTEXT'lerini gönderiyor. Yürütücü bunları telemetriye (`video`) çeviriyor; foto için `CAMERA_FEEDBACK` sayılıyor.
  - Tuzak: `recording_video()` tamsayı döndürüyor ve Lua'da 0 "doğru" sayılıyor. İlk sürümde video her zaman açık görünüyordu; düzeltildi.
- **Önerilen puanlama:** `FOTO` için `CAMERA_FEEDBACK` sayısı, `VIDEO_*` için Lua'nın bildirdiği kayıt durumu. İkisi de §4'te uygulandı ve yanlış planı yakaladı (§4.2).
- **Sınır:** Bu yöntem gerçek görüntüyü değil, ArduPilot'un kamera durum makinesini ölçüyor. İlk denemede video kayıttayken 1 s içinde gönderilen `IMAGE_START_CAPTURE` FAILED aldı (tek gözlem, ayrıca sınanmadı). Video sırasında foto isteyen planlar için bu davranış ayrıca denetlenmeli.

## 6. Süre ölçümleri ve 4000 öğe tahmini

Senaryo başına plan süreleri (sim-saniye, 3 tekrarın ortalaması): FOTO 3,0 · REDDET 2,0 · DON 5,9–6,7 · HAREKET 7,9–8,4 · IRTIFA 10,5 · YAKLAS 12,6 · KALK 13,9 · HIZ+40 m 19,7 · IN 29,3 · IN(hedef) 38,9 · EVE_DON (36 m) 46,0.

Aynı 8 senaryonun (KALK, IN, IN_hedef, HAREKET, EVE_DON, DON, FOTO, REDDET) farklı hızlandırmalarda duvar saati süreleri. "Öğe toplamı" = SITL açılışı + hazır olma + başlangıç durumu (çoğunda 15 m'ye kalkış) + plan:

| `--speedup` | Hazır olma (açılış + EKF) | Plan, ort. (sim 18,5 s) | Öğe toplamı ort. (medyan / en çok) | Geçme |
|---|---|---|---|---|
| 1 | 43,3 s | 18,4 s | 75,1 s (64,3 / 113,7) | 8/8 |
| 5 (108 koşu, 36 senaryo) | 9,4 s | 2,4 s | 14,8 s (14,3 / 23,6) | — (DEVAM ve video düzeltmesi öncesi) |
| 10 | 5,2 s | 1,85 s | 8,4 s (7,4 / 12,2) | 8/8 |
| 20 | 3,1 s | 0,91 s | 4,6 s (4,1 / 6,5) | 8/8; ayrıca tam takım 3 tekrar geçti |
| 50 | 1,8 s | 0,37 s | 2,5 s (2,3 / 3,2) | 8/8 |

- Hızlandırma doğrusal ölçekleniyor: x50'de 18,6 sim-saniye 0,37 duvar-saniyesine iniyor. x50'de bu 8 senaryonun sonuçları x1 ile aynı. x50'de tam takım ve 3 tekrar koşulmadı.
- **CPU:** x20'deki tam 3 tekrarlık koşu (138 koşu) 5 dk 27 s user + 1 dk 27 s sys harcadı. Bu, öğe başına yaklaşık 3 CPU-saniye eder (SITL + Python).
- **4000 test öğesi için tahmin** (öğe başına yeni SITL, x20, öğe karışımı bu senaryolara benzer varsayılırsa; **tahmin**):
  - Giriş düğümünde 4 paralel: 4000 × 4,6 s / 4 ≈ **1,3 saat**.
  - Tek bir `orfoz` düğümünde (112 çekirdek) ~100 paralel: ≈ 4000 × 3 CPU-s / 100 ≈ **2–3 dakika** + başlatma yükü. Bu paralellikte çekişme ölçülmedi.
  - Gerçek zamanda (x1), tek süreç: 4000 × 75 s ≈ **83 saat**.
- **Süre bütçesi:** x20'de öğe süresinin yaklaşık %67'si SITL açılışı ve EKF hazırlığı (3,1 / 4,6 s). Aynı SITL'i öğeler arasında yeniden kullanmak (in, motor kapat, eve dön) büyük kazanç sağlar, ama durum sızıntısı riski taşıdığı için uygulanmadı.

## 7. Başarısız olanlar ve doğrulanmayanlar

- **Başarısız (bilerek bırakıldı):**
  - §1.1 eşlemelerinin üçü ArduPilot'ta çalışmıyor: `DO_REPOSITION` COMMAND_LONG ile, `NAV_LAND` koordinatlı, `DO_PAUSE_CONTINUE` LAND ve RTL'de. Senaryolarda `HAREKET_ileri_long`, `IN_hedef_navland`, `BEKLE_inis_kesme_pause` olarak duruyorlar ve 0/3 geçiyorlar.
- **İlk denemede yanlış çıkan ve düzeltilenler:**
  - Video durumu her zaman açık görünüyordu (Lua tamsayı tuzağı).
  - PAUSE'tan sonra `DEVAM` için yeniden gönderilen `DO_REPOSITION` uygulanmıyordu (0/3); `PAUSE_CONTINUE` eklenince 3/3 oldu.
  - `DO_CHANGE_SPEED` hedeften önce gönderildiğinde etkisizdi.
- **Doğrulanmadı:**
  - Rüzgâr, GPS gürültüsü ve sensör hatası açık SITL (`SIM_WIND_*` vb.): Hepsi varsayılan parametrelerle koşuldu ve sapmalar çok küçük çıktı. Eşikler gürültülü koşulda yeniden ayarlanmalı.
  - Gerçek Radiolink F405 + ArduPilot: Kartın kamera arka ucu, `SCR_ENABLE` (F405'in 1 MB flash'ında Lua betiği desteği olmayabilir) ve BRAKE kipinin derlemede bulunup bulunmadığı denenmedi.
  - Planda video kayıttayken foto: Tek bir FAILED gözlendi, sistemli denenmedi.
  - `HEDEFE_BAK` için COMMAND_LONG yolu; `DON`'da göreli dönüşün 180°'den büyük açılarda davranışı.
  - Yerdeyken `HAREKET`, `YAKLAS` gibi eylemlerin ArduPilot'taki tepkisi: Yürütücü bunları gönderiyor, beklenen durum "değişiklik yok" diyor; ayrı senaryo yok.
  - BEKLE'den hemen sonra başka bir hareket gelen çok adımlı planlar: Yalnızca `DEVAM` ile denendi.
  - 4000 öğe tahmini: Öğe karışımı A1'in pilot test kümesinden değil, bu senaryolardan alındı; 100 paralel SITL'deki çekişme ölçülmedi.
  - Düzenleyicideki Pyright, `pymavlink`'i göremiyor ("Import could not be resolved"). Kod `.venv/bin/python` ile çalışıyor. Bu bir ortam ayarı sorunu: proje kökünde `pyrightconfig.json` (`venv: .venv`) gerekiyor, o yol ise bana ayrılmamış.
