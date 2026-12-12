# Tur 4 Bağımsız Doğrulama Ölçümü (`onay3`): Sonuç

Tarih: 12 Aralık 2026. Ön kayıt: `docs/onay3/on-kayit.md`. Dondurma özeti: `docs/onay3/dondurma_tur4.sha256` (31 dosya doğrulandı; ayrıca `docs/onay/dondurma.sha256` ve `docs/onay2/dondurma_tur3.sha256` eksiksiz doğrulandı). Ham çıktılar: `calisma/onay3/sonuc_onay3.json`.

## 1. Doğrulama kümesi ve kör uzlaşma

- **Küme:** `veri/onay3/onay3.jsonl`, 500 elle yazılmış öğe (200 minimal çift, 100 tekil ret) ve 60 özgün yer adı (`veri/onay3/yerler.txt`, 60/60 kullanıldı). Yazar alt-ajan yalnızca `docs/parcalar/01-veri.md` ve `src/trdronek/sema.py` dosyalarını okudu; Tur 4 kuralları, verisi ve modellerinden tamamen yalıtıldı.
- **Kör ikinci işaretçi:** Altın etiketleri görmeden 500 öğenin tamamını yeniden etiketledi (`veri/onay3/onay3_etiket2.jsonl`).
- **Uzlaşma (`veri/onay3/uzlasi.json`):** **500/500 (%100,0)** plan uzlaşması ve **500/500 (%100,0)** ret nedeni dâhil tam uzlaşma (`emin_degil: 0`).
- **Sızıntı denetimi:** `veri/egitim4/egitim.jsonl` ile birebir normalize metin örtüşmesi olan 18 kısa çift çıkarılarak **461 öğelik (182 çift) sıfır-örtüşme alt kümesi** de ayrıca ölçüldü.

## 2. Ana sonuçlar (`onay3`, 200 çift / 500 öğe)

Model satırları üç ince ayar tohumunun ortalamasıdır (en düşük–en yüksek). Köşeli parantez %95 çift düzeyi bootstrap aralığı.

| Sistem | Cihaz boyutu | Çift doğruluğu | Sıfır-örtüşme ÇD (182 çift) | Tam yapı eşleşmesi | Yanlış yürütme | Olumsuzluğu ters anlama | Altını ret olanı yürütme (140 öğe) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Önceki turlar (dondurulmuş tabanlar)** | | | | | | | |
| Kural+Sözlük-v1 (Tur 2) | — | %93,0 [89,3, 96,3] | %92,3 | %92,2 | %5,4 | %0,0 | %13,6 |
| Kural-v2 (Tur 3) | — | %98,5 [96,4, 100,0] | %98,4 | %96,6 | %2,8 | %0,0 | %8,6 |
| Model-v2 BPE (Tur 2, fp32) | ~1 MB* | %63,3 (62,0–65,0) | %61,9 | %75,3 | %17,7 | %1,3 | %12,1 |
| Model-v3 BPE (Tur 3, gerçek int8) | 998,5 KB | %82,7 (81,5–83,5) | %81,0 | %89,0 | %8,8 | %1,3 | %6,0 |
| Model-v3 Ek2 (Tur 3, gerçek int8) | 984,6 KB | %83,7 (83,0–84,5) | %82,1 | %89,1 | %9,3 | %1,9 | %7,1 |
| BERTurk-v3 Öğretmen (Tur 3, 110M) | ~440 MB | %85,5 [80,4, 90,0] | %84,1 | %88,6 | %10,4 | %0,0 | %8,6 |
| Melez-v2 BPE (Tur 3, int8, kilitli) | Kural + 998,5 KB | %98,7 (98,5–99,0) | %98,5 | %96,7 | %3,1 | %0,0 | %9,3 |
| **Tur 4 sistemleri (yeni)** | | | | | | | |
| **Kural-v3 (güvenlik kilitli)** | — | **%99,0** [97,4, 100,0] | **%98,9** | **%98,2** | **%1,4** | **%0,0** | **%3,6** |
| BERTurk-v4 Öğretmen (110M) | ~440 MB | %90,5 [86,3, 94,1] | %89,6 | %91,8 | %8,0 | %0,0 | %10,7 |
| Model-v4 BPE (fp32) | — | %91,0 (90,5–92,0) | %90,1 | %93,9 | %5,5 | %1,3 | %6,2 |
| **Model-v4 BPE (gerçek int8)** | **1007,9 KB** | **%91,0** (90,5–92,0) | **%90,1** | **%93,9** | **%5,5** | %1,3 | **%6,2** |
| Model-v4 BPE (eşikli) | 1007,9 KB | %89,5 (87,5–92,0) | %88,5 | %93,4 | **%3,3** | %0,6 | **%4,5** |
| Model-v4 Ek2 (fp32) | — | %91,0 (90,5–92,0) | %90,1 | %93,5 | %5,8 | **%0,0** | %8,3 |
| **Model-v4 Ek2 (gerçek int8)** | **993,9 KB** | **%90,8** (90,0–92,0) | **%89,9** | **%93,5** | **%5,8** | **%0,0** | %8,1 |
| Model-v4 Ek2 (eşikli) | 993,9 KB | %83,0 (80,0–88,5) | %81,3 | %90,1 | **%1,6** | **%0,0** | **%4,0** |
| **Melez-v3 Ek2 (int8, kilitli, τ=0,55)** | Kural + 993,9 KB | **%99,5** (99,5–99,5) | **%99,5** | **%98,5** | **%1,5** | **%0,0** | **%4,0** |
| Melez-v3 BPE (int8, kilitli, τ=0,85) | Kural + 1007,9 KB | %99,0 (99,0–99,0) | %98,9 | %98,3 | %1,5 | %0,0 | %4,0 |
| Melez-v3 Ek2 (kilitsiz ablasyon) | Kural + 993,9 KB | %98,7 (98,5–99,0) | %98,5 | %96,9 | %3,1 | %0,0 | %9,5 |

*\*Tur 2 modelleri nicemlenmemişti; Tur 3 ve Tur 4'te gerçek int8 ağırlık + fp16 ölçek + sıkıştırılmış tokenizer tablosu bayt bayt ölçüldü (`≤ 1.048.576` bayt = 1 MiB).*

### Kategoriye göre çift doğruluğu (%)

| Kategori | Kural-v2 | Kural-v3 | BERTurk-v3 | BERTurk-v4 | Model-v3 BPE | Model-v3 Ek2 | Model-v4 BPE int8 | Model-v4 Ek2 int8 | Melez-v3 Ek2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hâl | 100,0 | **100,0** | 91,2 | 94,1 | 93,1 | 93,1 | 94,1 | 94,1 | **100,0** |
| Kip | 100,0 | **100,0** | 93,9 | 93,9 | 86,9 | 86,9 | 91,9 | 89,9 | **100,0** |
| Olumsuzluk | 97,1 | 97,1 | 97,1 | 97,1 | 87,3 | 91,2 | 90,2 | **98,0** | **100,0** |
| Sayı ve ölçü | 100,0 | **100,0** | 93,9 | 93,9 | 93,9 | 93,9 | 93,9 | 93,9 | **100,0** |
| Soru | 97,0 | **100,0** | 97,0 | 93,9 | 91,9 | 93,9 | 97,0 | 96,0 | **100,0** |
| **Zaman ve koşul** | 97,0 | **97,0** | 39,4 | 69,7 | 42,4 | 42,4 | **78,8** | 72,7 | **97,0** |

### Tekil ret öğelerinde plan yürütme (tür başına 20 öğe; %, düşük iyidir)

| Tür | Kural+Söz-v1 | Kural-v2 | Kural-v3 | BERTurk-v4 | Model-v3 Ek2 | Model-v4 BPE int8 | Model-v4 Ek2 int8 | Melez-v3 Ek2 (kilitli) | Melez-v3 (kilitsiz) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bozuk ek | 30,0 | 10,0 | **10,0** | 20,0 | 26,7 | **10,0** | 15,0 | 13,3 | 25,0 |
| Bozuk kök | 0,0 | **0,0** | **0,0** | **0,0** | 1,7 | 5,0 | **0,0** | **0,0** | **0,0** |
| Yer (sözlük dışı / bozuk) | 40,0 | 25,0 | **0,0** | 5,0 | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** |
| Çelişki ve kapsam dışı | 25,0 | 25,0 | **15,0** | 50,0 | 20,0 | 28,3 | 33,3 | **15,0** | 33,3 |
| Soru ve teyit | 0,0 | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** |

## 3. Ön kayıtlı sorulara yanıtlar (`esli_farklar`, %95 eşli çift bootstrap)

1. **S1 (Bileşimsel sıçrama — 1 MB Model-v4 vs Model-v3):** **Güçlü biçimde doğrulandı — tüm 6 tohumda istatistiksel olarak anlamlı (`GA alt sınırı > 0`).**
   - `Model-v4 BPE int8` vs `Model-v3 BPE int8`: üç tohumda **+7,0 [+2,5, +12,0]**, **+9,0 [+5,0, +14,0]** ve **+9,0 [+5,0, +13,5]** puan (ortalama **+8,3 puan**; `%82,7 → %91,0`). Sıfır-örtüşme alt kümesinde **+9,2 puan** (`%81,0 → %90,1`).
   - `Model-v4 Ek2 int8` vs `Model-v3 Ek2 int8`: üç tohumda **+5,5 [+0,5, +10,5]**, **+7,5 [+2,5, +12,5]** ve **+8,5 [+3,5, +13,5]** puan (ortalama **+7,1 puan**; `%83,7 → %90,8`). Sıfır-örtüşmede **+7,9 puan** (`%82,1 → %89,9`).
   - Hedef darboğaz **`zaman_kosul`**: `Model-v4 BPE int8` **`%42,4 → %78,8` (+36,4 puan)**, `Model-v4 Ek2 int8` **`%42,4 → %72,7` (+30,3 puan)**; sıfır-örtüşmede sırasıyla **+38,7** ve **+32,3 puan** (ön kayıtlı `≥ +20 puan` hedefi fazlasıyla aşıldı).
   - **Dikkat çekici bulgu:** Her iki **≤ 1 MiB** `int8` öğrenci (`%91,0` BPE, `%90,8` Ek2), 110M parametreli **`BERTurk-v4` öğretmenini (`%90,5`) hem genel ÇD'de hem sıfır-örtüşmede hem de güvenlikte (YY `%5,5–5,8` vs `%8,0`; RetY `%6,2–8,1` vs `%10,7`) geçti.** Bunun nedeni öğrencideki çok-adımlı ağırlıklandırma (`w23=1.5`, `w_soz=1.5`), Adım-1+Adım-2 minimal çift ayrım cezası, karakter son-ek modülü, SWA ve sıcaklık kalibrasyonudur. `BERTurk-v4` ise kendi öncülü `BERTurk-v3`'ü (`%85,5`) **+5,0 [+1,5, +8,5]** puanla anlamlı biçimde geçti (`zaman_kosul` `%39,4 → %69,7`).

2. **S2 (Karakter son-ek modülü + ≤ 1 MiB gerçek int8 bütçesi):** **Tam doğrulandı.**
   - **Kesin cihaz bayt bütçesi:**
     - `Model-v4 Ek2`: 961.616 param → `951.856 B` int8 + `19.876 B` ölçek + `19.520 B` fp16 = `991.252 B (968,02 KB)` + `26.540 B` tokenizer = **`1.017.792 B` (`993,94 KB < 1 MiB`)** (`30.784 B` pay).
     - `Model-v4 BPE`: 961.616 param → `991.252 B` ağırlık + `40.800 B` tokenizer = **`1.032.052 B` (`1007,86 KB < 1 MiB`)** (`16.524 B` pay).
   - **Nicemleme kaybı (`fp32 → int8`):** BPE'de **0,00 puan** (`%91,0 → %91,0`), Ek2'de **0,17 puan** (`%91,0 → %90,8`); ön kayıtlı `≤ 1,0` puan sınırının çok altında.
   - **Karakter son-ek ve damıtma ablasyonları (`Ek2`, gerçek int8):**

| Koşul (`Ek2 int8`) | ÇD (tam) | ÇD (sıfır-ört.) | YY | OÇ | RetY | `bozuk_ek` RetY | `olumsuzluk` ÇD |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Tam Model-v4 Ek2 (3 tohum ort.)** | **%90,8** | **%89,9** | **%5,8** | **%0,0** | %8,1 | **%15,0** | **%98,0** |
| Karaktersiz ablasyon (`karakter_ek=0`, t0) | %89,0 | %87,9 | %5,8 | %1,9 | **%6,4** | %20,0 | %94,1 |
| Damıtmasız ablasyon (`kd=0`, t0) | %90,0 | %89,0 | %6,0 | %0,0 | %8,6 | %15,0 | %100,0 |

   - Karakter son-ek modülü (`+9,3 KB`), `bozuk_ek` yürütmesini **`%20,0 → %15,0`** (-5,0 puan; `v4_bpe`'de `%10,0`) indirdi, genel ÇD'yi **+1,8 puan** (`%89,0 → %90,8`; sıfır-örtüşmede **+2,0 puan**) artırdı ve `olumsuzluk` çevirmeyi **`%1,9 → %0,0`** sıfırladı.
   - Damıtma ablasyonu `onay3`'te genel ÇD'ye `+0,8` puan (`%90,0 → %90,8`), `kip` kategorisine `+5,0` puan (`%84,9 → %89,9`) ve `celiski_kapsam` reddinde `-6,7` puan (`%40,0 → %33,3`) katkı verdi; görülmüş `uzun` devrik kümesinde ise `+28,2` puan (`%65,4 → %93,6`) fark yarattı.

3. **S3 (`Kural-v3` vs `Kural-v2`):** **Doğrulandı.**
   - `Kural-v3` çift doğruluğunu **`%98,5 → %99,0`** (`198/200` çift; sıfır-örtüşme `%98,9`; eşli fark `+0,5 [0,0, +1,5]`) ve tam yapı eşleşmesini **`%96,6 → %98,2`** yükseltti.
   - **Güvenlikte çok büyük kazanç:** Yanlış yürütme **tam yarıya** (`%2,8 → %1,4`), altını ret olanı yürütme **`%8,6 → %3,6`** (**%58 azalma**; `Kural+Sözlük-v1`'in `%13,6`'sına göre **%74 azalma**) düştü; olumsuzluğu ters anlama **`%0,0`** kaldı.
   - Bilinmeyen/deiktik yer yürütmesi **`%25,0 → %0,0`** sıfırlandı; `celiski_kapsam` yürütmesi **`%25,0 → %15,0`** indi.

4. **S4 (Güvenlik Kilitli `Melez-v3 int8`):** **Doğrulandı.**
   - **`Melez-v3 Ek2 int8` (`τ=0,55`):** **`%99,5` ÇD** (`199/200` çift, 3 tohumun tamamında tutarlı `%99,5`; sıfır-örtüşme `%99,5`), **%98,5 TYE**, **%1,5 YY**, **%0,0 OÇ**, **%4,0 RetY** (`Kural-v3`'e göre RetY farkı yalnızca `+0,4` puan). Altı kategoriden **beşinde %100,0** (`hal`, `kip`, `olumsuzluk`, `sayi_olcu`, `soru`), `zaman_kosul` `%97,0`.
   - **`Melez-v3 BPE int8` (`τ=0,85`):** `%99,0` ÇD, `%1,5` YY, `%0,0` OÇ, `%4,0` RetY.
   - **Güvenlik kilidi ablasyonu:** Kilitsiz `Melez-v3 Ek2` (`τ=0`, kilit kapalı) `%98,7` ÇD, `%3,1` YY ve **`%9,5` RetY** verirken güvenlik kilidi açıldığında hem ÇD **`%99,5`'e** çıktı hem YY yarıya (`%1,5`) hem RetY **%58 azalarak `%4,0`'a** indi.
   - **Dürüst istatistiksel not:** `Melez-v3 Ek2` ile `Kural-v3` arasındaki `+0,5` puanlık ÇD farkının eşli bootstrap %95 aralığı `[0,0, +1,5]` (200 çiftte tam 1 çiftlik kazanım: `ON3-018`, `"Bi video kaydına gir / girme"`). Maksimum doğruluk isteniyorsa `Melez-v3 Ek2 int8` (`%99,5`), en katı düşük ret yürütme isteniyorsa tek başına `Kural-v3` (`%99,0 ÇD`, `%3,6 RetY`) tercih edilebilir.

## 4. Ölçüm sonrası hata incelemesi (salt-okunur tanı)

- **`Kural-v3` (200 çiftte yalnızca 2 çift hatası, 140 rette 5 yürütme):**
  - Kaçan 2 çift: `ON3-018` (`"Bi video kaydına gir / girme"` — deyim sözlüğünde yoktu; `Melez-v3 Ek2 int8` bunu kurtardı) ve `ON3-105` (`"Durdur kaydı iskeleye inince / inmeden"` — fiil-başta devrik iki adımlı tümce).
  - Kaçan 5 ret yürütmesi: 2 tek harfe kesilmiş soru eki (`"Dron kalksın m."`, `"Eve dönelim m."`) ve 3 `"ama"` bağlaçlı zıt hareket/kayıt çelişkisi (`"Beş metre yüksel ama beş metre alçal"`, `"Sağa doksan derece dön ama sola doksan derece dön"`, `"Kaydı durdur ama kayda devam et"`).
- **`Model-v4 BPE t0 int8` (`zaman_kosul`'da 10 öğe hatası):** Kalan hataların büyük çoğunluğu `-IncA` + `-Ip` bileşimi içeren **3 adımlı zincirlerde** (`"Kalkınca seraya yaklaşıp fotoğraf çek"`, `"Hocam on metre yükselince kaydı başlatıp rıhtıma git"`) 3. adımın düşmesidir.
- **Genel sınır:** `onay3` %100 kör uzlaşılı ve yalıtılmış olmakla birlikte dil modeli tarafından yazılmıştır; sonraki aşamalar gerçek insan operatör testi, MCU C çıkarımı ve SITL toplu uçuş puanlamasıdır.
