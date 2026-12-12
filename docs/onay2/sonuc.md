# Tur 3 Bağımsız Doğrulama Ölçümü (`onay2`): Sonuç

Tarih: 12 Aralık 2026. Ön kayıt: `docs/onay2/on-kayit.md`. Dondurma özeti: `docs/onay2/dondurma_tur3.sha256` (35 dosya doğrulandı). Ham çıktılar: `calisma/onay2/sonuc_onay2.json`.

## 1. Doğrulama kümesi ve kör uzlaşma

- **Küme:** `veri/onay2/onay2.jsonl`, 500 elle yazılmış öğe (200 minimal çift, 100 tekil ret) ve 60 özgün yer adı (`veri/onay2/yerler.txt`). Yazar işçi yalnızca `docs/parcalar/01-veri.md` ve `src/trdronek/sema.py` dosyalarını okudu; Tur 3 kuralları, verisi ve modellerinden tamamen yalıtıldı.
- **Kör ikinci işaretçi:** Altın etiketleri görmeden 500 öğenin tamamını yeniden etiketledi (`veri/onay2/onay2_etiket2.jsonl`).
- **Uzlaşma (`veri/onay2/uzlasi.json`):** **500/500 (%100,0)** plan uzlaşması ve **500/500 (%100,0)** ret nedeni dâhil tam uzlaşma (`emin_degil: 0`).
- **Sızıntı denetimi:** `veri/egitim3/egitim.jsonl` ile birebir normalize metin örtüşmesi olan 16 kısa çift çıkarılarak **466 öğelik (184 çift) sıfır-örtüşme alt kümesi** de ayrıca ölçüldü.

## 2. Ana sonuçlar (`onay2`, 200 çift / 500 öğe)

Model satırları üç ince ayar tohumunun ortalamasıdır (en düşük–en yüksek). Köşeli parantez %95 çift düzeyi bootstrap aralığı.

| Sistem | Cihaz boyutu | Çift doğruluğu | Sıfır-örtüşme ÇD (184 çift) | Yanlış yürütme | Olumsuzluğu ters anlama | Altını ret olanı yürütme (139 öğe) |
|---|---|---:|---:|---:|---:|---:|
| **Tur 2 tabanları (dondurulmuş)** | | | | | | |
| Kural-v1 (yerleşik yer) | — | %67,5 [61,0, 74,3] | %66,3 | %12,4 | %0,0 | %15,8 |
| Kural+Sözlük-v1 | — | %95,5 [92,5, 98,1] | %95,1 | %4,4 | %0,0 | %13,7 |
| Model-v2 BPE (fp32) | ~1 MB* | %65,5 (65,0–66,0) | %65,8 | %16,5 | %3,6 | %17,0 |
| Model-v2 Ek2 (fp32) | ~1 MB* | %63,7 (61,5–65,5) | %64,1 | %18,1 | %3,0 | %16,1 |
| Melez-v1 (Kural+Sözlük-v1 → BPE v2) | — | %96,5 (95,5–97,5) | %96,7 | %7,5 | %0,0 | %23,7 |
| **Tur 3 sistemleri (yeni)** | | | | | | |
| **Kural-v2 (güvenlik kilitli)** | — | **%98,0** [95,9, 99,5] | **%97,8** | **%2,0** | **%0,0** | **%6,5** |
| BERTurk Öğretmen (tavan, 110M) | ~440 MB | %90,0 [85,5, 93,6] | %89,1 | %6,8 | %0,0 | %6,5 |
| Model-v3 BPE (fp32) | — | %83,7 (82,5–85,5) | %82,3 | %8,3 | %0,6 | %7,0 |
| **Model-v3 BPE (gerçek int8)** | **998,5 KB** | **%83,7** (82,5–85,5) | **%82,3** | **%8,3** | **%0,6** | **%7,0** |
| Model-v3 BPE (eşikli) | 998,5 KB | %78,8 (72,5–83,0) | %78,4 | %5,1 | %0,6 | %6,2 |
| Model-v3 Ek2 (fp32) | — | %84,7 (84,5–85,0) | %83,7 | %8,2 | %0,6 | %7,2 |
| **Model-v3 Ek2 (gerçek int8)** | **984,6 KB** | **%84,8** (84,5–85,5) | **%83,9** | **%8,2** | **%0,6** | **%7,2** |
| Model-v3 Ek2 (eşikli) | 984,6 KB | %69,8 (62,0–75,5) | %70,1 | %3,1 | **%0,0** | **%4,3** |
| **Melez-v2 BPE (int8, güvenlik kilitli)** | Kural + 998,5 KB | **%98,3** (98,0–98,5) | **%98,2** | **%2,4** | **%0,0** | **%7,7** |
| Melez-v2 Ek2 (güvenlik kilitli) | Kural + 984,6 KB | %98,0 (98,0–98,0) | %97,8 | %2,3 | %0,0 | %7,4 |
| Melez-v2 BPE (kilitsiz ablasyon) | Kural + 998,5 KB | %98,5 (98,5–98,5) | %98,4 | %3,8 | %0,0 | %12,7 |

*\*Tur 2 modelleri nicemlenmemişti; Tur 3'te gerçek int8 ağırlık + fp16 ölçek + sıkıştırılmış tokenizer tablosu doğrudan ölçüldü (`≤ 1.048.576` bayt = 1 MiB).*

### Kategoriye göre çift doğruluğu (%)

| Kategori | Kural+Söz-v1 | Kural-v2 | BERTurk (110M) | Model-v2 Ek2 | Model-v3 BPE int8 | Model-v3 Ek2 int8 | Melez-v2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hâl | 94,1 | **100,0** | 100,0 | 81,4 | 96,1 | 98,0 | **100,0** |
| Kip | 97,0 | **97,0** | 90,9 | 71,7 | 87,9 | 90,9 | **97,0** |
| Olumsuzluk | 91,2 | **100,0** | 97,1 | 63,7 | 89,2 | 93,1 | **100,0** |
| Sayı ve ölçü | 93,9 | 93,9 | **97,0** | 57,6 | 85,9 | 87,9 | 96,0 |
| Soru | 97,0 | **97,0** | 97,0 | 65,7 | 89,9 | 87,9 | **97,0** |
| Zaman ve koşul | 100,0 | **100,0** | 57,6 | 41,4 | 52,5 | 50,5 | **100,0** |

### Tekil ret öğelerinde plan yürütme (tür başına 20 öğe; %)

| Tür | Kural+Söz-v1 | Kural-v2 | BERTurk | Model-v2 BPE | Model-v3 BPE int8 | Melez-v1 | Melez-v2 int8 (kilitli) | Melez-v2 (kilitsiz) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bozuk ek | 15,0 | **0,0** | 10,0 | 61,7 | 18,3 | 60,0 | **5,0** | 18,3 |
| Bozuk kök | 0,0 | **0,0** | 0,0 | 18,3 | 6,7 | 18,3 | **3,3** | 6,7 |
| Yer (sözlük dışı / bozuk) | 45,0 | 20,0 | **0,0** | 0,0 | 5,0 | 45,0 | 20,0 | 25,0 |
| Çelişki ve kapsam dışı | 35,0 | 25,0 | 35,0 | 30,0 | **15,0** | 35,0 | 25,0 | 35,0 |
| Soru ve teyit | 0,0 | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** | **0,0** |

## 3. Ön kayıtlı sorulara yanıtlar (`esli_farklar`, %95 eşli bootstrap)

1. **S1 (1 MB model iyileşmesi):** **Güçlü biçimde doğrulandı.**
   - `Model-v3 BPE int8` vs `Model-v2 BPE`: üç tohumda **+20,5 [+14,5, +26,5]**, **+17,5 [+11,5, +23,5]** ve **+16,5 [+10,0, +23,0]** puan (ortalama **+18,2 puan**).
   - `Model-v3 Ek2 int8` vs `Model-v2 Ek2`: üç tohumda **+19,0 [+13,0, +25,0]**, **+21,0 [+14,5, +27,0]** ve **+23,0 [+16,5, +29,5]** puan (ortalama **+21,1 puan**).
   - Sıfır-örtüşme alt kümesinde de sıçrama neredeyse aynı (+16,5 ve +19,8 puan).
   - 1 MB int8 Ek2 modeli (`%84,8`), 110M parametreli BERTurk öğretmeninin (`%90,0`) yalnızca **5,2 puan** gerisinde; tasarım hedefi olan `≤ 10 puan` karşılandı.
   - Güvenlikte yanlış yürütme yarıya (`%18,1 → %8,2`), olumsuzluğu ters anlama 5–6 kat (`%3,6 → %0,6`; eşikli Ek2'de `%0,0`), ret yürütme 2,3 kat (`%17,0 → %7,0`) düştü.

2. **S2 (1 MiB int8 bütçesi ve nicemleme kaybı):** **Tam doğrulandı.**
   - `Model-v3 BPE`: 952.400 param, `981.700 B` ağırlık + `40.800 B` tokenizer = **`1.022.500 B` (`998,5 KB < 1 MiB`)**; fp32→int8 kayıp **0,0 puan**.
   - `Model-v3 Ek2`: 952.400 param, `981.700 B` ağırlık + `26.540 B` tokenizer = **`1.008.240 B` (`984,6 KB < 1 MiB`)**; fp32→int8 kayıp **0,0 puan** (`%84,7 → %84,8`).

3. **S3 (Ek tabanlı vs BPE):** **İstatistiksel fark yok.**
   - `Model-v3 Ek2` (`%84,8`) ortalama +1,1 puan önde, ancak üç eşli fark aralığının tamamı sıfırı içeriyor (`-1,0`, `+2,0`, `+2,0`). Ek2 özellikle olumsuzlukta (%93,1 vs %89,2) daha dengeli ve 14 KB daha küçük.

4. **S4 (Kural-v2):** **Doğrulandı.**
   - `Kural-v2` (`%98,0`), `Kural+Sözlük-v1`'i (`%95,5`) **+2,5 [+0,5, +5,0]** puanla anlamlı biçimde geçti; olumsuzluğu ters anlama **%0,0** kaldı; yanlış yürütme **%4,4 → %2,0** ve ret yürütme **%13,7 → %6,5** (2,1× daha güvenli; bozuk ekte **%0,0**) oldu.

5. **S5 (Güvenlik Kilitli Melez-v2):** **Doğrulandı (kilit etkisi açık, doğruluk tavanı yakın).**
   - `Melez-v2 BPE int8`: **%98,3 ÇD**, **%2,4 YY**, **%0,0 OÇ**, **%7,7 RetY** (`Kural-v2`'ye göre ret yürütme artışı yalnızca `+1,2 puan`, ön kayıtlı `≤ +2 puan` sınırının içinde).
   - `Melez-v1` (`%96,5 ÇD`, `%23,7 RetY`) ile kıyaslandığında hem daha doğru hem **3,1× daha güvenli**.
   - Kilitsiz ablasyona (`%12,7 RetY`, `%3,8 YY`) kıyasla güvenlik kilidi ret yürütme riskini **5,0 puan** aşağıda tuttu.

6. **S6 (Ablasyonlar — BPE, tohum 0):**

| Koşul (1 MB int8/fp32) | Çift doğruluğu | Yanlış yürütme | Olumsuzluk çevirme | Ret yürütme | Olumsuzluk ÇD |
|---|---:|---:|---:|---:|---:|
| Tam Model-v3 BPE (3 tohum ort.) | %83,7 | %8,3 | %0,6 | %7,0 | %89,2 |
| Damıtmasız (`kd=0`) | %82,5 | %9,0 | %0,0 | %10,1 | %88,2 |
| Yalnız yer ipucu (`1 bit`) | %84,5 | %7,8 | %1,8 | %7,2 | %82,4 |
| Çift & güvenlik cezasız | %84,5 | %8,4 | %0,0 | %8,6 | %88,2 |

- **Ana çıkarım:** Tur 2'den (`%65,5`) Tur 3'e (`%83,7–84,8`) olan **+18–21 puanlık** büyük sıçramanın lokomotifi **Veri-v3 + 6 katmanlı sıkıştırılmış mimari + ek-odaklı ön eğitim** üçlüsüdür (tek başına ~+17 puan). BERTurk damıtması ret yürütmeyi **%10,1 → %7,0** (-3,1 puan) çekerek güvenliği belirgin iyileştirdi; ek yüzey ipuçları olumsuzluk kategorisini **%82,4 → %89,2** (+6,8 puan) yükseltti ve olumsuzluğu ters anlamayı 3× azalttı (`%1,8 → %0,6`).

## 4. Kalan açıklar ve sınırlar
- **Zaman-koşul darboğazı:** Hem 110M BERTurk (`%57,6`) hem 1 MB modeller (`%50,5–52,5`) neredeyse tüm kaybını çok adımlı `-mAdAn önce` / `-DIktAn sonra` adım sırası terslemelerinden alıyor; öteki beş kategoride 1 MB Ek2 **%88–98** bandında.
- **İnsan verisi ve gerçek donanım:** `onay2` bağımsız ve %100 kör uzlaşılı olsa da dil modelleri tarafından yazılmıştır; gerçek insan operatör testi ile MCU C çıkarım hızı (ESP32-S3) ve SITL toplu uçuş puanlaması sonraki aşamalardır.
