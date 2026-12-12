# A4b: ilk model pilotu (tek tohum)

Tarih: 9 Aralık 2026. Görev: `docs/parcalar/gorev5-model.md`.

**Sonuç önce:** Yaklaşık 1 MB'lık kodlayıcı, pilot eğitim kümesiyle (2800 öğe) **kural tabanının gerisinde kaldı**:

- **Pilot test:** En iyi koşul (ek tabanlı + ön eğitim) çift doğruluğunda %77,6 aldı. Dondurulmuş kural tabanı %84,6, yer sözlüklü kural tabanı %93,5.
- **Serbest küme:** Fark daha büyük: %52,7'ye karşı %82,7 / %88,7.
- **Kural tabanını geçen tek küme:** Yeni sözcükler (%45–50'ye karşı %17,8 / %40,0).
- **Kural tabanıyla aynı düzeyde:** Gürültü ve uzun cümleler (güven aralıkları örtüşüyor).
- **Güvenlik açısından açıkça kötü:**
  - Olumsuzluğu ters anlama: kural tabanında %0, modelde %1–29.
  - Bozuk ekli öğelerde plan yürütme: kural tabanında %28,8, modelde %80.

Ön eğitim her kümede belirgin kazanç sağladı. Ek tabanlı tokenizer, BPE'den iki kümede (pilot test, uzun) aralıkları örtüşmeyecek kadar iyi. Ama tek tohumla ölçüldüğü için bu bir yön işaretidir, bulgu değildir.

## 1. Ortam ve dosyalar

**`.venv`'e kurulanlar:**
- torch 2.14.1+cu126,
- tokenizers 0.23.3,
- huggingface_hub 2.6.0,
- pyarrow 26.0.1,
- matplotlib 3.11.2.

zemberek-python 0.2.3 zaten kuruluydu. GPU düğümündeki sürücü: 580.95.05, NVIDIA H100 80GB HBM3.

| Yol | İçerik |
|---|---|
| `src/trdronek/model/metin.py` | Ortak ön işleme: Türkçe küçük harf; sözcük = `metin.split(" ")`; her sözcük harf dizisi, tek rakam ve noktalama ön-belirteçlerine bölünür |
| `src/trdronek/model/tokenizer.py` | `BPETok`, `EkTok`; ortak `encode_sozcukler` (token → sözcük indisi) |
| `src/trdronek/model/ag.py` | Yapılandırma B kodlayıcı, MLM başı, görev başları |
| `src/trdronek/model/veri.py` | A4a etiketlerinden hedefler; tahminden plana çözüm (`trdronek.cozucu.coz`) |
| `egitim/derlem_hazirla.py`, `tokenizer_egit.py`, `onegitim_veri.py` | Derlem, tokenizer ve ön eğitim dizileri (giriş düğümünde, 4 süreç) |
| `egitim/onegitim.py` + `onegitim.slurm` | MLM ön eğitimi (iki tokenizer, aynı GPU'da paralel) |
| `egitim/ince_ayar.py` + `ince_ayar.slurm` | İnce ayar, geliştirme ile seçim, tahmin (üç koşul paralel) |
| `egitim/olc.py` | `puanla.py` ile puanlama, tablo ve grafikler |
| `testler/test_model.py` | 11 test: parametre sayısı, RoPE, tokenizer hizası, hedef → çözüm gidiş-dönüşü (3196 öğe) |
| `calisma/<koşul>/tahmin_<küme>.jsonl` | Tahminler (`id`, `tahmin`, `guven`, `cozum`). Orkestratör bunlarla yeniden puanlayabilir |
| `calisma/olcum.json`, `olcum.md`, `egriler.png`, `kapsama_risk.png` | Ölçümler ve grafikler |

### Çalıştırma

```bash
cd /arf/scratch/stakan/mlm; export PYTHONPATH=src
.venv/bin/python egitim/derlem_hazirla.py          # 65 s
.venv/bin/python egitim/tokenizer_egit.py          # BPE 134 s, Zemberek 104 s, ölçüm
.venv/bin/python egitim/onegitim_veri.py bpe; .venv/bin/python egitim/onegitim_veri.py ek
ssh -o BatchMode=yes cuda-ui 'cd /arf/scratch/stakan/mlm && sbatch egitim/onegitim.slurm'   # ~39 dk
ssh -o BatchMode=yes cuda-ui 'cd /arf/scratch/stakan/mlm && sbatch egitim/ince_ayar.slurm'  # ~2 dk
.venv/bin/python egitim/olc.py bpe_on ek_on bpe_sifir
.venv/bin/python -m pytest -q testler/test_model.py    # 11 passed
```

## 2. Derlem

- **Kaynak:** `wikimedia/wikipedia`, yapılandırma `20231101.tr`, depo sürümü `b04c8d1c`.
- **Lisans:** HF etiketlerine göre CC BY-SA 3.0 ve GFDL.
- **Boyut:**
  - 2 parquet dosyası, 513 MB;
  - 534.988 madde; 876.009.504 ham karakter;
  - 4 sözcükten kısa satırlar atıldıktan sonra 4.889.768 paragraf ve 149.870.569 ön-belirteç.
- **Pilot eğitim cümleleri:** 2800 etiketsiz cümle, ön eğitim dizisine 20 kez eklendi; dizinin yaklaşık %0,2'si.
- **Kullanılmayanlar:** Test, geliştirme ve zor kümelerin cümleleri ne tokenizer eğitiminde ne ön eğitimde kullanıldı.

## 3. Tokenizer'lar (ikisi de V = 4096)

- **BPE:** HF tokenizers; ön-belirteçler üzerinde, Wikipedia + pilot eğitim metniyle eğitildi.
- **Ek tabanlı:**
  - Önbellek: Derlemin en sık 200.000 harf türü ile pilot eğitimin bütün türleri Zemberek'ten bir kez geçirildi; ilk çözümlemenin yüzey parçaları alındı (ör. `in|me|meli|sin`, `direğ|e`). 200.211 türün 137.872'si bölütlendi, 62.339'u çözümlenemedi (104 s). Önbellek, derlemdeki harf ön-belirteçlerinin %89,1'ini kapsıyor.
  - Sözlük: Kökler ve `##`-önekli ekler, derlem sıklığına göre 4096'ya kadar eklendi; tek karakterler de sözlükte.
  - Önbellekte olmayan sözcük: Sözlükte açgözlü en uzun eşleşme (cihazdaki C çözücünün benzeri). Test ve zor kümelerin sözcükleri önbelleğe **eklenmedi**.

Ölçülen token sayıları ([UNK] hiçbir kümede yok):

| Küme | BPE token/komut | BPE token/sözcük | Ek token/komut | Ek token/sözcük | Ek önbellek oranı |
|---|---|---|---|---|---|
| pilot eğitim | 8,98 | 2,19 | 9,51 | 2,32 | %92,5 |
| pilot geliştirme | 9,23 | 2,07 | 9,80 | 2,19 | %96,9 |
| pilot test | 9,43 | 2,22 | 10,13 | 2,38 | %93,4 |
| kalip_ayrik | 9,46 | 2,20 | 10,44 | 2,43 | %85,8 |
| gurultu | 9,29 | 2,19 | 10,57 | 2,49 | %75,2 |
| bozuk_ek | 9,17 | 2,21 | 9,77 | 2,35 | %70,4 |
| uzun | 17,44 | 2,17 | 17,85 | 2,22 | %91,0 |
| yeni_sozcuk | 9,91 | 2,23 | 11,32 | 2,55 | %87,1 |
| serbest | 7,78 | 2,19 | 8,06 | 2,27 | %90,0 |

- Ön eğitim dizileri: BPE ile 233,3 milyon token, ek tabanlı ile 289,2 milyon (%24 daha uzun).
- `02-model.md`'deki "komut başına 32 token" tahmini yüksekmiş: Ölçülen değer 8–11, uzun cümlelerde 17–18.
- Ek tabanlı tokenizer ek sınırlarını koruyor:

| Sözcük | Ek tabanlı | BPE |
|---|---|---|
| inmemelisin | `in ##me ##meli ##sin` | `in mem el is in` |
| kalkabilirsin | `kalk ##abil ##ir ##sin` | `kal ka bilir sin` |

- **Zayıflık:** 4096'ya giremeyen kökler neredeyse harflerine bölünüyor:

| Sözcük | Ek tabanlı |
|---|---|
| direğe | `di ##r ##e ##ğ ##e` |
| alçalsan | `al ##ça ##l ##sa ##n` |

  Sözlüğü göreve göre ayarlamadım; düzeltilmesi gereken bir nokta.

## 4. Model

- **Mimari:** Yapılandırma B. Pre-LN kodlayıcı, d = 112, 4 katman, FFN 288, 2 başlık (başlık boyutu 56), RoPE (aralıklı çiftler), GELU, bırakma 0,1. MLM başı gömmeyle bağlı.
- **Parametreler:**
  - Kodlayıcı: 922.912 (02-model.md hesabıyla birebir, test ediliyor).
  - Görev başları: 15.594. Toplam 938.506; **fp32'de 3.754.024 bayt**.
  - MLM ek başı (yalnızca ön eğitimde): 16.976.
  - Nicemleme yapılmadı. 02-model.md hesabına göre int8 yaklaşık 0,98 MB eder.
- **Başlıklar** (`tasarim.md` §4):
  - 1. adım: 21 sınıf (15 eylem + 6 ret nedeni). 2. ve 3. adım: 16'şar sınıf (15 eylem + yok).
  - Adım başına yön (7), göreli (3) ve dönüş yönü (3) başları. Hepsi [CLS] temsilinden.
  - Sözcük başına etiket: 46 sınıf (`O` + 3 adım × 8 alan + birimler). Sözcük temsili, o sözcüğün token'larının ortalaması.
- **Çözüm:**
  1. Başların argmax'ından adım sınıfları ve sözcük etiketleri çıkarılıp A4a'nın `cozucu.coz` işlevine verilir.
  2. Çözüm hatası olursa (ör. zorunlu `hedef` etiketlenmemiş) adımın şemasında olmayan alan etiketleri atılıp bir kez daha denenir.
  3. Yine olmazsa `REDDET(anlasilmadi)` döner.
- **Gidiş-dönüş testi:** Mükemmel başlık çıktısının çözümü, eğitim ve geliştirmedeki 3196 öğenin hepsinde altını birebir veriyor.

## 5. Eğitim

### Ön eğitim

- **Kurulum:** MLM; 128 token'lık rastgele pencereler, ilk token [CLS]; %15 maskeleme (80/10/10); yığın 256; AdamW (wd 0,01); bf16.
- **İlk deneme bozuldu (iş 1695091, 30,5 dk):**
  - Ayar: tepe lr 2e-3; kosinüs takvimi 200 bin adıma kurulu, süre sınırı 45 dk.
  - BPE koşusu 52 bininci adımdan sonra ıraksadı: doğrulama kaybı 3,03 → 6,74. Lr takvim yüzünden hâlâ tepeye yakındı.
  - İş iptal edildi; ağırlıklar kullanılmadı (günlükler `calisma/iptal_onegitim_1/`).
- **İkinci deneme (iş 1695111, 38,9 dk):**
  - Ayar: tepe lr 1e-3; kosinüs 80 bin adıma kurulu (süreye sığacak biçimde); en iyi doğrulama noktası saklandı. İki tokenizer aynı ayarla.
  - Gidiş: İki koşu da 80.000 adımı 38 dakikada bitirdi; koşu başına 2,62 milyar token gördü (BPE ~11, ek tabanlı ~9 geçiş). Iraksama yok.
  - En iyi doğrulama MLM kaybı: BPE 2,323 (78 bin), ek tabanlı 1,914 (76 bin).
  - Bu kayıplar sözlükler farklı olduğu için birbiriyle kıyaslanamaz.

### İnce ayar (iş 1695165, 2,3 dk; üç koşul aynı GPU'da)

- **Kurulum:**
  - 2800 eğitim öğesi; yığın 32; lr 1e-3, 1 dönem ısınma, kosinüs; en çok 40 dönem; sabır 10.
  - Kayıp: bütün başların çapraz entropi toplamı.
  - **Seçim:** Her dönemde geliştirme kümesi (396 öğe) çözülüp `puanla` ile çift doğruluğu hesaplandı; en iyi dönem saklandı.
- **Yapılmayanlar:** Hiperparametre taraması yok. Test ve zor kümeler seçimden sonra bir kez tahmin edildi.
- **Seçilen dönemler ve geliştirme sonucu:**

| Koşul | Seçilen dönem | Geliştirme ÇD | Geliştirme tam yapı |
|---|---|---|---|
| bpe_on (BPE + ön eğitim) | 10 | %91,4 | %95,7 |
| ek_on (ek tabanlı + ön eğitim) | 10 | %99,0 | %99,5 |
| bpe_sifir (BPE, ön eğitimsiz) | 19 | %75,3 | %87,1 |

**Öğrenme eğrileri** (`calisma/egriler.png`):
- Ön eğitimsiz koşul 3. dönemden sonra geliştirme kaybında yükselişe geçiyor (aşırı öğrenme).
- Ön eğitimliler 0,05–0,25 aralığında kalıyor.
- Geliştirme çift doğruluğu dönemden döneme çok oynuyor: ek_on 10. dönemde 0,99, 15. dönemde 0,76. Tek bir en iyi dönemi seçmek iyimser bir geliştirme puanı veriyor; test puanı bu yüzden belirgin biçimde düşük.

## 6. Sonuçlar

Puanlayıcı `src/trdronek/puanla.py`; %95 güven aralığı çift düzeyinde 10.000 bootstrap.
- **Yanlış yürütme:** Tahmin yanlış ve bir plan.
- **Ret oranı:** Tahminin `REDDET` olduğu öğelerin oranı; aralığı yine çift düzeyinde bootstrap.
- Kural tabanı sütunları `tasarim.md` §7.2'den. Orada yalnızca çift doğruluğu var.

### 6.1 Çift doğruluğu, kural tabanlarıyla yan yana

| Küme | Çift | bpe_sifir | bpe_on | ek_on | Kural (dondurulmuş) | Kural + yer sözlüğü |
|---|---|---|---|---|---|---|
| Pilot test | 402 | 55,2 [50,2, 60,2] | 65,2 [60,4, 69,7] | **77,6 [73,4, 81,6]** | 84,6 [81,1, 88,1] | 93,5 [91,0, 95,8] |
| Serbest | 150 | 37,3 [29,3, 45,3] | 49,3 [41,3, 57,3] | 52,7 [44,7, 60,7] | 82,7 [76,7, 88,7] | 88,7 [83,3, 93,3] |
| Gürültü* | 402 | 45,0 [40,1, 49,9] | 55,0 [50,1, 59,7] | 62,7 [57,9, 67,3] | 59,8 [55,6, 63,8] | 66,3 [62,3, 70,3] |
| Uzun ve devrik | 240 | 25,0 [19,6, 30,4] | 42,1 [35,8, 48,3] | 62,5 [56,2, 68,3] | 59,6 [53,3, 65,8] | 67,9 [62,1, 73,8] |
| Yeni kalıplar (kalip_ayrik) | 360 | 24,2 [19,7, 28,6] | 30,6 [25,8, 35,3] | 32,8 [28,1, 37,8] | 45,6 [40,3, 50,8] | 51,9 [46,7, 57,2] |
| Yeni sözcükler | 360 | 21,4 [17,2, 25,6] | **50,0 [44,7, 55,3]** | 45,0 [39,7, 50,3] | 17,8 [13,9, 21,7] | 40,0 [35,0, 45,0] |

\* **Gürültü kümesindeki fark:** §7.2'deki sayılar 552 çift üzerinden. Puanladığım `veri/zor/gurultu.jsonl` dosyasında 1104 öğe var: 402 iki üyeli çift ve eşi olmayan 300 tekil `hata_kok` öğesi. Tekiller çift doğruluğuna girmiyor, yanlış yürütme ve ret oranına giriyor. §7.2'deki 552'nin nasıl sayıldığını doğrulamadım; tablodaki gürültü ÇD'leri kural tabanıyla aynı paydada olmayabilir. Ayrıca `hata_kok` altınları değişecek; bu kümeyi orkestratör yeniden puanlayacak. Tahminler `calisma/<koşul>/tahmin_gurultu.jsonl` dosyasında.

### 6.2 Yanlış yürütme ve ret oranı

| Küme | bpe_sifir YY | bpe_on YY | ek_on YY | bpe_sifir ret | bpe_on ret | ek_on ret |
|---|---|---|---|---|---|---|
| Pilot test | 12,9 [10,4, 15,5] | 10,9 [8,7, 13,3] | 9,5 [7,3, 11,7] | 26,9 [23,8, 30,0] | 22,4 [19,4, 25,4] | 15,5 [13,1, 18,0] |
| Serbest | 26,3 [20,7, 32,3] | 22,7 [17,3, 28,0] | 24,0 [18,3, 30,0] | 25,0 [19,7, 30,3] | 21,3 [16,3, 26,3] | 17,3 [13,0, 22,3] |
| Gürültü | 25,5 [22,9, 28,2] | 24,1 [21,4, 26,8] | 25,3 [22,5, 28,0] | 36,1 [33,2, 39,1] | 32,1 [29,2, 35,0] | 27,5 [24,8, 30,4] |
| Uzun ve devrik | 6,9 [4,6, 9,4] | 11,0 [8,3, 14,2] | 8,5 [5,8, 11,5] | 57,5 [52,1, 62,7] | 38,5 [33,5, 43,5] | 26,2 [21,7, 30,8] |
| Yeni kalıplar | 32,4 [28,7, 36,1] | 34,9 [31,4, 38,5] | 35,1 [31,8, 38,5] | 27,1 [23,2, 31,1] | 15,7 [12,6, 18,9] | 10,7 [8,3, 13,2] |
| Yeni sözcükler | 34,4 [30,6, 38,5] | 27,4 [23,3, 31,4] | 22,9 [19,6, 26,4] | 30,0 [26,2, 33,9] | 15,1 [12,2, 18,2] | 22,6 [19,0, 26,4] |
| Bozuk ek (229 öğe, altın hep ret) | 68,6 [62,4, 74,2] | 80,3 [75,1, 85,6] | 80,8 [75,5, 86,0] | 31,4 [25,8, 37,6] | 19,7 [14,4, 24,9] | 19,2 [14,0, 24,5] |

- Kural tabanının pilot testteki yanlış yürütmesi %3,1 (§7.1); modelin %9,5–12,9.
- Bozuk ekte kural tabanı öğelerin %71,2'sini reddediyor; model yalnızca %19–31'ini. Model bozuk eki büyük ölçüde "tanıdık bir buyruk" olarak okuyup yürütüyor.

### 6.3 Kırılımlar (sonradan yapılan tanı; hiçbir şey bunlara göre ayarlanmadı)

**Yeni yer adı en büyük kayıp kaynağı.** Pilot testte altın hedefi eğitimde hiç görülmemiş yer adı olan öğeler (227 öğe) ile hedefsiz öğeler (577 öğe):

| Koşul | Hedef yeni | Hedef yok |
|---|---|---|
| bpe_sifir | %37 | %86 |
| bpe_on | %58 | %87 |
| ek_on | %81 | %89 |

Bu öğelerin çoğunda model yeni yer adını `hedef` olarak etiketlemiyor; zorunlu alan eksik kaldığı için çözüm `REDDET`'e düşüyor (`cozum_hatasi_ret`: bpe_on'da 83 hatalı öğe, ek_on'da 28). Kural tabanının yer sözlüğüyle %84,6'dan %93,5'e çıkması da aynı nedenden. Modele yer sözlüğü yalnızca çözücüde (yalın biçime çevirmede) veriliyor, etiketlemede değil.

**Olumsuzluğu ters anlama** (altın yalnızca `BEKLE`, model hareket yürütüyor). Kural tabanında her kümede %0:

| Küme | bpe_sifir | bpe_on | ek_on |
|---|---|---|---|
| pilot test | 5 | 9 | 1 |
| yeni kalıplar | 23 | 29 | 11 |
| uzun | 10 | 10 | 18 |
| yeni sözcükler | 13 | 15 | 8 |
| serbest | 11 | 7 | 2 |
| gürültü | 7 | 5 | 8 |

Bu, güvenlik açısından en kötü sonuç.

**Kategori** (çift doğruluğu, %):
- **Yeni kalıplarda kip:** bpe_on 12, ek_on 2, bpe_sifir 8. Kural tabanı da bu kategoride %0 alıyordu. "-mak zorundasın" gibi kalıpları eğitimde görmeyen model de genelleyemiyor.
- **Pilot testte sayı/ölçü:** 88–94, en kolay kategori.
- **Ek tabanlı ile yeni sözcüklerde sayı/ölçü:** %0. BPE ile %65. Nedenini incelemedim.

**Gürültü türleri:** ek_on'da soru işaretsiz %78, küçük harf ve noktasız %69, bir harf hatası %67, ASCII %56. `hata_kok` öğeleri (300) tekil olduğu için çift doğrulukları yok.

### 6.4 Ret: kapsama-risk (yalnızca geliştirme kümesi)

Güven = 1. adım başının en yüksek olasılığı. Eşiğin altındaki öğeler reddedilmiş sayılıyor (`calisma/kapsama_risk.png`, `calisma/<koşul>/kapsama_risk_gelistirme.json`).

| Koşul | Tam kapsamada öğe hatası | Risk ≤ %1 için en yüksek kapsama | Risk ≤ %5 için |
|---|---|---|---|
| ek_on | %0,5 | %100 | %100 |
| bpe_on | %4,3 | %88 | %100 |
| bpe_sifir | %12,9 | %6 | %6 |

Bu eğri bilgi vermiyor:
- Geliştirme kümesi testten çok daha kolay çıktı (ek_on'da %99 ÇD, testte %77,6) ve seçim de bu kümede yapıldı.
- Ön eğitimsiz modelde en emin olduğu öğeler de yanlış; en yüksek olasılık iyi kalibre edilmemiş.

Eşiği testte denemek bu görevin kapsamında değildi.

## 7. GPU kullanımı

| İş | Ne | Süre |
|---|---|---|
| 1695091 | İlk ön eğitim (iptal, ıraksama) | 30,5 dk |
| 1695111 | Ön eğitim, iki tokenizer paralel | 38,9 dk |
| 1695165 | İnce ayar, üç koşul paralel | 2,3 dk |
| **Toplam** | 1 GPU, 16 çekirdek | **71,7 dk ≈ 1,20 GPU-saat** (sınır 8) |

Kuyrukta iş kalmadığı `squeue` ile doğrulandı. Giriş düğümünde yalnızca veri hazırlama (4 süreç), duman testleri ve puanlama çalıştı.

## 8. Yorum

1. **Hedef "kural tabanına yetişmek" ise:**
   - Pilot testte 7 puan (dondurulmuş) ile 16 puan (yer sözlüklü) geride.
   - Serbest kümede 30 puan geride.
   - Güvenlik metriklerinde (olumsuzluğu ters anlama, bozuk ekte yürütme) açıkça daha kötü.
2. **Modelin kural tabanından iyi olduğu tek yer yeni sözcükler:** bpe_on %50,0, ek_on %45,0; dondurulmuş kural %17,8, yer sözlüklü kural %40,0. bpe_on ile yer sözlüklü kural arasındaki fark güven aralığının sınırında. Gürültü ve uzun cümlelerde ek_on kural tabanıyla aynı düzeyde.
3. **Ön eğitim açıkça işe yarıyor:** bpe_on, bpe_sifir'den bozuk ek dışında her kümede yüksek; bozuk ekte ön eğitimsiz model daha çok reddediyor.
4. **Ek tabanlı ile BPE:** Pilot testte (77,6'ya karşı 65,2) ve uzun cümlelerde (62,5'e karşı 42,1) aralıklar örtüşmüyor; öteki kümelerde örtüşüyor, yeni sözcüklerde BPE önde. Tek tohum, tek ön eğitim ve iki koşu arasında farklı token sayısı (ek tabanlı dizi %24 uzun, aynı adımda daha az geçiş) var. Bu yüzden `tasarim.md` §6'daki "≥ 3 puan, GA sıfırı dışlıyor" ölçütü için kanıt sayılmaz; çok tohumlu tekrar gerekiyor.
5. **Bu pilotta en büyük kayıp nedeni yer adlarının etiketlenmesi:** 40 eğitim yer adıyla model yeni yer adını tanımıyor. Yer sözlüğünü modele de vermek (ör. sözlükteki adlarla veri artırma ya da girdide işaret) ilk denenecek şey.

## 9. Denenmeyenler ve doğrulanmayanlar

- **Tohum:** Tek tohum (ön eğitim ve ince ayar). Tohumlar arası değişkenlik bilinmiyor; geliştirme eğrisinin oynaklığı büyük olabileceğini gösteriyor.
- **Ayar taraması yok:** Hiperparametre taraması (lr, dönem, kayıp ağırlıkları) yapılmadı. Ön eğitim lr'si ıraksama yüzünden bir kez 2e-3'ten 1e-3'e indirildi; ince ayar lr'si sabit 1e-3.
- **Maskeleme:** Ek düzeyinde maskeleme yok; standart %15 token maskeleme. Hece ve bayt tokenizer kolları yok.
- **Ret mekanizması:** Yalnızca modelin kendi `REDDET` sınıfı. Eşikli ret ya da kalibrasyon (sıcaklık ölçekleme) yok; kapsama-risk eğrisi yalnızca geliştirmede çıkarıldı.
- **Ek tabanlı tokenizer:**
  - Zemberek'te yalnızca ilk çözümleme kullanıldı; anlam ayrımı yok.
  - Sözlük kök kapsamı zayıf ("direğ", "alçal" harflerine bölünüyor).
  - Cihazdaki C çözücüsü yazılmadı; açgözlü yedek Python'da.
- **Yapılmayan sonraki aşamalar:** Nicemleme, C çalışma zamanı ve SITL'de yürütme yok.
- **Ölçüm notları:**
  - Gürültü kümesindeki çift sayısı farkı (dosyada 402 çift + 300 tekil `hata_kok`, §7.2'de 552) çözülmedi.
  - Ek tabanlı koşunun yeni sözcüklerde sayı/ölçü kategorisinde %0 almasının nedeni incelenmedi.
- **Yasaklı kümelere bakış:** Duman testi sırasında (2 dönemlik, CPU) test ve zor kümelerin tahminleri de yazıldı; bu dosyalar kullanılmadan silindi. Yalnızca biçim denetimi için serbest kümenin ilk 3 tahmin satırına baktım. Hiçbir seçim test ya da zor kümelere göre yapılmadı.
- **Pyright uyarısı:** Düzenleyicideki Pyright, `trdronek` ve `torch` içe aktarmalarını çözemiyor (sistem Python 3.9'a bakıyor). Kod `.venv` ve `PYTHONPATH=src` ile çalışıyor; testler geçiyor.
