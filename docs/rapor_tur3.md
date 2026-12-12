# TR-Dron-Ek Tur 3 Özet Raporu: İki Kulvarda Başarım Artışı

Tarih: 12 Aralık 2026. Önceki rapor: `docs/rapor.md` (Tur 2). Ön kayıt ve tam doğrulama çıktıları: `docs/onay2/on-kayit.md`, `docs/onay2/sonuc.md`.

## Özet

Tur 2 sonunda 1 MB yapay zekâ modeli doğrulama kümesinde `%60–63` bandında kalmış, kural tabanı `%82,5` almış ve kilitsiz melez yaklaşım güvenliği bozmuştu (`%12,8 → %18,3` ret yürütme). Tur 3'te **iki kulvar birlikte** geliştirildi ve tüm sistemler dondurulduktan sonra kimsenin görmediği, %100 kör uzlaşılı 500 öğelik yeni **`onay2`** kümesinde ölçüldü:

1. **Kulvar A — 1 MB Yapay Zekâ Modeli (`GorevV3`, gerçek `int8`, `< 1 MiB`):**
   - `Model-v2` → `Model-v3` (gerçek int8): **`onay2`'de %65,5 → %83,7 (BPE)** ve **%63,7 → %84,8 (Ek2)** (**+18,2 ile +21,1 puan** artış; üç tohumda da %95 eşli güven aralığı sıfırın üstünde).
   - Görülmüş eski `onay` kümesinde de **%63,3 → %87,2** (+23,9 puan, **%0,0** olumsuzluk tersleme).
   - Yanlış yürütme yarıya (`%18,1 → %8,2`), olumsuzluğu ters anlama 5–6 kat (`%3,6 → %0,6`; eşikli Ek2'de **`%0,0`**), reddedilmesi gerekeni yürütme 2,3 kat (`%17,0 → %7,0`) düştü.
   - 110M parametreli BERTurk öğretmen tavanının (`%90,0`) yalnızca **5,2 puan** gerisinde; gerçek **int8** nicemleme kaybı **0,0 puan** ve toplam cihaz boyutu **984,6 KB** (Ek2) / **998,5 KB** (BPE) ile kesin olarak **≤ 1 MiB**.

2. **Kulvar B — Kural-v2 ve Güvenlik Kilitli Melez-v2:**
   - **Kural-v2** (`onay2`): **`%98,0`** çift doğruluğu (v1+sözlük `%95,5`, `+2,5` puan anlamlı kazanç), **`%2,0`** yanlış yürütme (v1 `%4,4`), **`%0,0`** olumsuzluk tersleme, **`%6,5`** ret yürütme (v1 `%13,7`; bozuk ekte **`%0,0`**).
   - **Güvenlik Kilitli Melez-v2 (int8)** (`onay2`): **`%98,3`** çift doğruluğu, **`%2,4`** yanlış yürütme, **`%0,0`** olumsuzluk tersleme, **`%7,7`** ret yürütme. `Melez-v1`'e (`%96,5 ÇD`, `%23,7 RetY`) göre hem daha doğru hem **3,1× daha güvenli**; güvenlik kilidi kilitsiz ablasyona (`%12,7 RetY`) göre 5 puanlık tehlikeli yürütmeyi engelledi.

## Yapılan teknik geliştirmeler

| Kulvar | Bileşen | Dosya | Ne değişti |
|---|---|---|---|
| B | Kural-v2 | `src/trdronek/taban/kural_v2.py` | İsim-fiil + yardımcı yüklemler (`-mAk zorunda`, `-mAn gerek/lazım`, `-mAyI unutma/unut`, `-mAyA çalış/başla`, `-dIğIndA`), devrik cümle penceresi, genişletilmiş genel fiil/ilişki sözlüğü, ünlü-ünlü bozuk birim denetimi, bozuk ek/kök/bilinmeyen yer güvenlik kilidi |
| B | Melez-v2 | `egitim/melez_v2.py` | Sert güvenlik reddinde (`guvenlik_kilidi=True`) modele düşmeyi yasaklar; yalnız temiz ama tanınmayan fiil/yapılarda kalibre eşikle 1 MB modele devreder |
| A | Veri-v3 | `src/trdronek/uret3.py` | 63.000 eğitim + 2.120 geliştirme öğesi (128 kalıp, zengin doğal fiiller, 5 gerçekçi bozulma ailesiyle 9.000 çeşitli ret öğesi); %100 gidiş-dönüş doğrulamalı |
| A | Mimari-v3 | `src/trdronek/model/ag_v3.py`, `veri_v3.py` | Sıkıştırılmış gömme (`4096×40 → 120`) ile aynı 1 MiB bütçede **6 katman / 4 başlık** (4 katman / 2 başlık yerine), 3 adımlı dikkat havuzlaması, 8 hafif yüzey dil ipucu (fiil sözlüğü yok), toplam 952.400 parametre |
| A | Ek-odaklı ön eğitim | `egitim/onegitim_v3.py` | Sözcük-içi/ek token'larını 2,8× daha sık maskeleyen MLM + %15 eğitim alan dili karışımı (doğrulama kaybı Ek2 `2,29 → 1,58`) |
| A | Öğretmen damıtma + çift kaybı | `egitim/ogretmen.py`, `ince_ayar_v3.py` | BERTurk-110M öğretmenden tüm başlıklara KL logit damıtması + minimal çift ayrım cezası + güvenlik ağırlıklı kayıp + SWA |
| A | Gerçek int8 nicemleme | `src/trdronek/model/nicem.py` | Satır-başı simetrik int8 ağırlık + fp16 ölçek paketleme, kesin cihaz bayt hesabı (`984,6–998,5 KB < 1 MiB`) ve gerçek int8 çıkarım ölçümü |

## Görülmüş kümelerde ilerleme özeti (Tur 2 → Tur 3, Çift Doğruluğu %)

| Küme | Kural+Söz-v1 | Kural-v2 | Model-v2 BPE | Model-v3 BPE int8 | Model-v3 Ek2 int8 | BERTurk (110M) | Melez-v2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot test | 93,5 | 99,3 | 78,4 | **100,0** | 99,8 | 99,0 | 99,3 |
| Serbest | 88,7 | **98,0** | 60,9 | 78,7 | 78,0 | 86,7 | **98,0** |
| Gürültü | 90,3 | 95,3 | 71,0 | 95,0 | 94,9 | 92,5 | **96,1** |
| Uzun ve devrik | 67,9 | **98,8** | 92,5 | 94,4 | 87,2 | 100,0 | **98,8** |
| Yeni kalıplar | 51,9 | **88,9** | 34,8 | 62,6 | 68,5 | 82,5 | **88,9** |
| Yeni sözcükler | 40,0 | **87,2** | 40,2 | 72,7 | 75,3 | 87,2 | **87,2** |
| Eski `onay` | 82,5 | 91,0 | 63,3 | 87,2 | 84,8 | 92,5 | **92,0** |
| Bozuk ekte yürütme (↓) | 28,8 | **0,0** | 3,6 | 1,9 | 1,7 | **0,0** | **0,0** |
| **Yeni kör `onay2`** | 95,5 | **98,0** | 65,5 | **83,7** | **84,8** | 90,0 | **98,3** |

*Not: Görülmüş kümeler geliştirme sürecinde biliniyordu; doğrulayıcı ölçüm yalnızca son satırdaki bağımsız `onay2` kümesidir.*

## Test ve bütünlük
- Tüm dondurulmuş Tur 2 (`docs/onay/dondurma.sha256`) ve Tur 3 (`docs/onay2/dondurma_tur3.sha256`) özetleri `sha256sum -c` ile doğrulandı.
- Proje test paketi (`testler/`, eski + yeni birim testleri) tümüyle geçer durumda.
