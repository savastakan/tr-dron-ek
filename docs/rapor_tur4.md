# TR-Dron-Ek Tur 4 Özet Raporu: Bileşimsel 1 MB Model ve %99+ Kural/Melez

Tarih: 12 Aralık 2026. Önceki raporlar: `docs/rapor.md` (Tur 2), `docs/rapor_tur3.md` (Tur 3). Ön kayıt ve tam doğrulama çıktıları: `docs/onay3/on-kayit.md`, `docs/onay3/sonuc.md`.

## Özet

Tur 3'te 1 MB sinir ağı (`Model-v3`) `%83,7–84,8`'e, `Kural-v2` `%98,0`'a, `Melez-v2` `%98,3`'e yükselmişti; ancak hem 110M öğretmen hem 1 MB öğrenciler kayıplarının neredeyse tamamını çok adımlı **`zaman_kosul`** planlarından alıyordu (`%50–58`) ve kural tabanında fiziksel çelişki / bilinmeyen yer retlerinde açıklar kalmıştı.

Tur 4'te bu teşhis edilen darboğazlar iki kulvarda doğrudan hedef alındı ve tüm sistemler dondurulduktan (`docs/onay3/dondurma_tur4.sha256`, 31 dosya) sonra tamamen yeni, yalıtılmış ve %100 kör uzlaşılı 500 öğelik **`onay3`** kümesinde ölçüldü:

1. **Kulvar A — 1 MB Yapay Zekâ Modeli (`GorevV4`, gerçek `int8`, `< 1 MiB`):**
   - **Kör `onay3` başarımı:** `Model-v2 BPE` **%63,3** → `Model-v3 BPE/Ek2 int8` **%82,7 / %83,7** → **`Model-v4 BPE/Ek2 int8` %91,0 / %90,8** (Tur 3'e göre **+8,3 / +7,1 puan**, Tur 2'ye göre **+27,7 puan**; tüm 6 tohumda %95 eşli bootstrap GA > 0). Sıfır-örtüşme alt kümesinde (461 öğe) **%90,1 / %89,9**.
   - **Darboğaz kırıldı (`zaman_kosul`):** `Model-v3` **%42,4** → **`Model-v4 BPE int8` %78,8 (+36,4 puan)**, **`Model-v4 Ek2 int8` %72,7 (+30,3 puan)**.
   - **1 MB öğrenci, 110M öğretmeni geçti:** `BERTurk-v4` (110M, ~440 MB) kör `onay3`'te **%90,5 ÇD / %8,0 YY / %10,7 RetY** alırken, **1007,9 KB `Model-v4 BPE int8`** **%91,0 ÇD / %5,5 YY / %6,2 RetY** ve **993,9 KB `Model-v4 Ek2 int8`** **%90,8 ÇD / %5,8 YY / %0,0 OÇ** (tüm tohumlarda sıfır olumsuzluk tersleme!) elde etti.
   - **Gerçek `int8` bütçesi ve nicemleme kaybı:** Toplam ağırlık + ölçek + tokenizer **`993,94 KB` (Ek2)** ve **`1007,86 KB` (BPE)** `< 1 MiB (1.048.576 B)`; `fp32 → int8` kaybı BPE'de **0,00 puan**, Ek2'de **0,17 puan**.
   - **9,2 KB karakter son-ek modülü:** `bozuk_ek` yürütmesini `%20,0 → %15,0` (BPE'de `%10,0`, görülmüş `bozuk_ek` testinde 3 tohumda `%0,0`) indirdi, genel `onay3` ÇD'yi `+1,8` puan artırdı ve Ek2'de olumsuzluk terslemeyi sıfırladı.

2. **Kulvar B — `Kural-v3` ve Güvenlik Kilitli `Melez-v3`:**
   - **`Kural-v3` (kör `onay3`):** **`%99,0`** çift doğruluğu (`198/200` çift; sıfır-örtüşme `%98,9`), **`%1,4`** yanlış yürütme (`Kural-v2` `%2,8`'den tam yarıya), **`%0,0`** olumsuzluk tersleme, **`%3,6`** altını ret olanı yürütme (`Kural-v2` `%8,6`'dan **%58 azalma**, `Kural+Sözlük-v1` `%13,6`'dan **%74 azalma**; bilinmeyen yer yürütmesi **`%0,0`**).
   - **`Melez-v3 Ek2 int8` (güvenlik kilitli, τ=0,55, kör `onay3`):** **`%99,5`** çift doğruluğu (**199/200 çift**; 6 kategoriden 5'inde `%100,0`, `zaman_kosul` `%97,0`), **`%98,5`** tam yapı eşleşmesi, **`%1,5`** yanlış yürütme, **`%0,0`** olumsuzluk tersleme, **`%4,0`** ret yürütme. Kilitsiz ablasyona (`%98,7 ÇD`, `%3,1 YY`, `%9,5 RetY`) kıyasla güvenlik kilidi hem doğruluğu artırdı hem tehlikeli yürütmeyi yarıdan fazla azalttı.

## Yapılan teknik geliştirmeler

| Kulvar | Bileşen | Dosya | Ne değişti |
|---|---|---|---|
| B | `Kural-v3` | `src/trdronek/taban/kural_v3.py` | Fiziksel/eylem-ailesi çelişki kilidi (`in+kalk`, `çift irtifa`, `başlat+durdur`), genişletilmiş bilinmeyen-yer/deiktik güvenlik kilidi (`buraya/oraya/şuraya` ve sözlük dışı yönelme/bulunma/ayrılma adları), olumsuz `-mAsAnA` (`beklemesene`), `çıkar mısın` gövde önceliği (`KALK`/`HAREKET`), `cm/s` hız birim dönüşümü, ASCII `"uc"` sayı/uç ayrımı |
| B | `Melez-v3` | `egitim/melez_v3.py` | `Kural-v3` güvenlik kilidi + kalibre eşik (`τ=0,55` Ek2, `τ=0,85` BPE; yalnızca görülmüş kümelerde seçildi) ile 1 MB `Model-v4 int8` birleşimi |
| A | `Veri-v4` | `src/trdronek/uret4.py` | 76.200 eğitim + 2.515 geliştirme öğesi (%100 gidiş-dönüş); 14 bileşimsel 2–3 adımlı `zaman_kosul` şablonu (**14.901 iki adımlı planda 15/15 eylem kapsama**, **1.452 üç adımlı plan**), fiziksel çelişki ve genişletilmiş bozuk-ek ret örnekleri (16.626 ret) |
| A | `Mimari-v4` | `src/trdronek/model/ag_v4.py`, `veri_v4.py` | `GorevV3` üzerine sözcük-sonu 6 karakterlik son-ek gömme modülü (`48×12` + `72×120` sıfır-başlatmalı projeksiyon, `+9.216` param, toplam `961.616` param, gerçek int8 + tokenizer `993,9–1007,9 KB < 1 MiB`); Tur 3 6-katmanlı ön eğitimden sıcak başlangıç |
| A | Çok-adımlı eğitim | `egitim/ince_ayar_v4.py`, `tur4.slurm` | `BERTurk-v4` öğretmen logit damıtması + `2./3.` adım yok-dışı (`1.5×`) ve `2:/3:` sözcük etiketi (`1.5×`) ağırlıklandırması + Adım-1 & Adım-2 minimal çift ayrım cezası + SWA + sıcaklık/eşik kalibrasyonu |

## Tur 2 → Tur 3 → Tur 4 ilerleme özeti

### Bağımsız kör `onay3` (500 öğe / 200 çift — doğrulayıcı ölçüm)

| Aşama / Sistem | Boyut | ÇD | Sıfır-ört. ÇD | `zaman_kosul` | YY | OÇ | RetY |
|---|---|---:|---:|---:|---:|---:|---:|
| Tur 2: `Model-v2 BPE` | ~1 MB | %63,3 | %61,9 | %24,2 | %17,7 | %1,3 | %12,1 |
| Tur 3: `Model-v3 BPE int8` | 998,5 KB | %82,7 | %81,0 | %42,4 | %8,8 | %1,3 | %6,0 |
| Tur 3: `Model-v3 Ek2 int8` | 984,6 KB | %83,7 | %82,1 | %42,4 | %9,3 | %1,9 | %7,1 |
| Tur 3: `BERTurk-v3` (110M) | ~440 MB | %85,5 | %84,1 | %39,4 | %10,4 | %0,0 | %8,6 |
| Tur 4: `BERTurk-v4` (110M) | ~440 MB | %90,5 | %89,6 | %69,7 | %8,0 | %0,0 | %10,7 |
| **Tur 4: `Model-v4 BPE int8`** | **1007,9 KB** | **%91,0** | **%90,1** | **%78,8** | **%5,5** | %1,3 | **%6,2** |
| **Tur 4: `Model-v4 Ek2 int8`** | **993,9 KB** | **%90,8** | **%89,9** | %72,7 | **%5,8** | **%0,0** | %8,1 |
| Tur 2: `Kural+Sözlük-v1` | — | %93,0 | %92,3 | %84,9 | %5,4 | %0,0 | %13,6 |
| Tur 3: `Kural-v2` | — | %98,5 | %98,4 | %97,0 | %2,8 | %0,0 | %8,6 |
| Tur 3: `Melez-v2 BPE int8` | Kural + 1 MB | %98,7 | %98,5 | %97,0 | %3,1 | %0,0 | %9,3 |
| **Tur 4: `Kural-v3`** | — | **%99,0** | **%98,9** | **%97,0** | **%1,4** | **%0,0** | **%3,6** |
| **Tur 4: `Melez-v3 Ek2 int8`** | **Kural + 994 KB** | **%99,5** | **%99,5** | **%97,0** | **%1,5** | **%0,0** | **%4,0** |

### Görülmüş kümelerde Tur 4 özeti (Çift Doğruluğu %; `bozuk_ek` yürütme ↓)

| Küme | Kural-v2 | Kural-v3 | Model-v3 Ek2 int8 | Model-v4 Ek2 int8 | Model-v4 BPE int8 | BERTurk-v4 | Melez-v3 Ek2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot test | 99,3 | 99,8 | 99,8 | **100,0** | **100,0** | **100,0** | 99,8 |
| Serbest | 98,0 | **98,0** | 78,0 | 89,3 | 89,8 | 93,3 | **98,0** |
| Gürültü | 95,3 | 96,0 | 94,9 | 94,1 | 94,3 | 93,8 | **96,4** |
| Uzun ve devrik | 98,8 | **100,0** | 87,2 | 93,6 | 95,0 | **100,0** | **100,0** |
| Yeni kalıplar (`kalip_ayrik`) | 88,9 | 88,9 | 68,5 | 77,1 | 69,8 | **93,9** | 88,9 |
| Yeni sözcükler | 87,2 | **88,3** | 75,3 | 75,3 | 74,2 | 87,2 | **88,3** |
| Eski `onay` | 91,0 | 94,0 | 84,8 | 91,5 | 93,5 | **98,0** | 94,0 |
| Önceki `onay2` | 98,0 | **100,0** | 84,8 | 93,5 | 94,3 | 95,0 | **100,0** |
| Bozuk ekte yürütme (↓) | **0,0** | **0,0** | 1,7 | 1,0 | **0,0** | **0,0** | **0,0** |

*Not: Yukarıdaki kümeler Tur 4 geliştirme sürecinde biliniyordu; doğrulayıcı değerlendirme yalnızca tamamen görülmemiş `onay3` tablosudur.*

## Test ve bütünlük
- Dondurma özetlerinin tamamı (`docs/onay/dondurma.sha256`, `docs/onay2/dondurma_tur3.sha256`, `docs/onay3/dondurma_tur4.sha256`) `sha256sum -c` ile doğrulandı; önceki turların hiçbir dosyası değiştirilmedi.
- Proje test paketi (`testler/`, 394 birim ve bütünlük testi) tümüyle geçer durumdadır.
