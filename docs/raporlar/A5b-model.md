# A5b: modeli güçlendirme turu

Tarih: 9 Aralık 2026. Görev: `docs/parcalar/gorev6-model.md`. Önceki tur: `docs/raporlar/A4b-model.md`.

> **Ölçüm sınırı.** Bu turdaki yedi kümenin (pilot test ve altı zor küme) sonuçları önceki turdan biliniyordu. Bu turun tasarım kararları o sonuçlara bakılarak verildi: yer özelliği, kök kapsamı, ret örnekleri ve A5a'nın yeni kalıpları. Aşağıdaki sayılar bu yüzden **geliştirme sürecinde görülmüş test kümeleri** üzerinde alındı; bağımsız bir sınama değildir. Bu turda bu kümelere bakarak hiçbir ayar yapılmadı: tarama, sıcaklık, eşik ve SWA yalnızca A5a'nın zor geliştirme kümesinde seçildi, ve her koşul bu kümelerde bir kez ölçüldü. Doğrulayıcı ölçüm ayrı, yeni bir kümede yapılmalı.

## Özet

- **Kural tabanı hâlâ önde:** pilot test (79,7'ye karşı 84,6 / 93,5), serbest (62,0'a karşı 82,7 / 88,7), gürültü (74,2'ye karşı 81,3 / 90,3) ve yeni kalıplar (41,3'e karşı 45,6 / 51,9). Sayılar 3 tohum ortalaması ve ek tabanlı v2.
- **Model önde:** uzun ve devrik cümlelerde BPE %92,5, ek tabanlı %81,0; kural tabanı %59,6 / %67,9. Yeni sözcüklerde BPE %40,2 ile yer sözlüklü kurala (%40,0) eşit; bu küme önceki tura göre geriledi (BPE 50,0 → 40,2, ek tabanlı 45,0 → 35,1).
- **Güvenlik büyük ölçüde düzeldi:**
  - Bozuk ekte plan yürütme %80'den %3,6–4,7'ye indi (kural %28,8). Bozuk kökte %51–57'den %13–14'e (kural %32,7). Ret örneksiz ablasyon (%99 ve %87) bunun ret örneklerinden geldiğini gösteriyor.
  - Olumsuzluğu ters anlama azaldı ama sıfır değil. Ek tabanlı modelde yeni kalıplarda %11,4 (eşikli %5,8); kural tabanında %0.
- **Yer özelliği işe yarıyor** (tek tohumlu ablasyon): özellik kapatılınca pilot test 79,1 → 67,2, uzun 85,8 → 67,5, gürültü 73,6 → 62,2. Maliyeti 112 parametre.
- **Ek tabanlı ile BPE:**
  - Zor geliştirmede ek tabanlı açıkça iyi: SWA ÇD %42–52'ye karşı %19–31; yanlış yürütme %6–10'a karşı %18–23. Güven eşiği yalnızca ek tabanlıda kullanılabilir kapsama bırakıyor.
  - Yedi kümede karışık: ek tabanlı yeni kalıplarda ve gürültüde önde, BPE uzun cümlelerde ve yeni sözcüklerde önde.
- **Hesap:** Bu turda 1,32 GPU-saat (sınır 6). Kuyrukta iş yok.

## 1. Yapılanlar

### 1.1 Yer sözlüğünü modele verme

- **Yöntem:** Önerilen yol seçildi. Her sözcük için tek bir ikili özellik hesaplanıyor: sözcük, yer sözlüğündeki bir adın çekimli biçimi mi? Eşleştirme `trdronek.cozucu.yalin` ile yapılıyor: çözücünün yalın biçime çevirme kuralı (en uzun önek, ünsüz yumuşaması, ASCII katlama). Özellik 1 olan sözcüğün bütün token'larına öğrenilen tek bir vektör ekleniyor (`Gorev.yer`, d = 112, sıfırla başlıyor). Ön eğitimli kodlayıcı başlangıçta değişmiyor.
- **Kaynak sözlük:** Eğitim ve geliştirmede öğenin `yer_sozlugu` alanı; ölçümde önceki turla aynı sözlük dosyaları.
- **Neden bu yol:**
  - Kural tabanının yer sözlüğünden aldığı kazanç (pilotta 84,6 → 93,5) zaten bu bilgiden geliyor.
  - Model girdide işareti görünce "hedef" etiketini sözlükten bağımsız öğrenebiliyor.
  - A5a verisindeki çeldiriciler ve sözlükte olmayan ad öğeleri (altın `REDDET(eksik_arguman)`), modelin işareti körü körüne izlemesini cezalandırıyor.
  - Alternatif olarak yer adlarını özel bir token'la değiştirmeyi düşündüm; bu, "binanın yanından" gibi çekim bilgisini silerdi.
- **Eşleşme denetimi (pilot eğitim):** Altın `hedef` etiketli 889 sözcüğün 889'u eşleşiyor. Eşleşip `hedef` etiketi almayan sözcüklerin hepsi gerçek yer adı (ör. "Tarlaya inme." → `BEKLE`); yer adı olmayan bir sözcük eşleşmedi.
- **Maliyet:**
  - Parametre: +112 (938.506 → 938.618); int8'de 112 bayt + 1 ölçek.
  - Cihazda: her sözcük için sözlükteki her ada önek karşılaştırması (yumuşamış ve ASCII biçimleri dahil). Öğe sözlüğü en çok 14 ad, pilot listesi 58 ad: sözcük başına birkaç yüz karakter karşılaştırması, çıkarım süresine göre ihmal edilebilir (**tahmin**, ölçülmedi).
  - Sözlüğün kendisi: 58 ad × ~8 bayt ≈ 0,5 KB.
- **Ablasyon kanıtı:** `ek2_yersiz` (§3.4).

### 1.2 Ek tabanlı tokenizer v2: kök kapsamı

v1'de 4096'ya giremeyen kökler harflerine bölünüyordu ("direğe" → `di ##r ##e ##ğ ##e`). v2 sözlüğü (`egitim/tokenizer_ek2.py`, `veri/derlem/tok_ek2.json`):

| Sıra | Ne | Parça |
|---|---|---|
| 1 | Özel token'lar + tek karakterler (v1 ile aynı) | 168 |
| 2 | Eğitim metnindeki bütün kökler (pilot eğitim + `veri/egitim2/egitim.jsonl`; geliştirme, test ve zor kümeler kullanılmadı) | 671 |
| 3 | Ek parçaları (derlem sıklığı) | 317 |
| 4 | Kök-altı parçalar: derlem köklerinde `##` önekli BPE; sözlüğe girmeyen kök harflerine değil parçalara bölünsün diye | 764 |
| 5 | Kalan yer: en sık derlem kökleri | 2176 |

Zemberek önbelleği v1'inki artı eğitim metninin 963 yeni türü (138.835 tür).

Kök bölünmesi (ikisi de test kümelerinden bağımsız):

| Kök kümesi | v1 harflerine bölünen | v2 | v1 kök başına parça | v2 |
|---|---|---|---|---|
| Eğitim metninin kökleri (673) | %23,5 | **%0** | 2,32 | 1,00 |
| Derlemde sıklık sırası 200k–400k olan türlerin kökleri (5937) | %34,3 | %6,3 | 3,02 | 2,43 |

- Örnekler: "direğe" → `direğ ##e`, "alçalsan" → `alçal ##sa ##n`.
- **Bedel:** Kök yuvaları eğitim kökleri ve kök-altı parçalar için ayrıldığından, eğitimde olmayan bazı derlem kökleri kötüleşti: "tırmansana" → `t ##ır ##man ##sana` (v1'de `tırman ##sa ##na`).
- **Ön eğitim yenilendi:** Önceki turla aynı protokol (lr 1e-3, 80.000 adım, 45 dk bütçe, en iyi doğrulama noktası). Derlem dizisi 272,8 milyon token; 80.000 adım 31,8 dakikada bitti; son doğrulama MLM kaybı 2,29.
- **BPE ön eğitimi yeniden kullanıldı:** Tokenizer'ı değişmediği için önceki turun ön eğitimi alındı. İki ön eğitim aynı karışımla (Wikipedia tr + pilot eğitim × 20) ve aynı ayarla. A5a'nın eğitim metni ön eğitime girmedi; ek tabanlı sözlüğe yalnızca kökleri girdi.

### 1.3 Ret: sıcaklık + güven eşiği

- **Güven:** Önceki turdaki "1. adım en yüksek olasılık" yerine kararın bütününü kapsayan ortak güven: seçilen adım sınıflarının olasılıkları çarpımı × en düşük sözcük etiketi olasılığı (`veri.guven_hesapla`).
- **Sıcaklık T:** SWA modelinde, adım başları ve sözcük etiketlerinin geliştirme NLL'sini en aza indiren değer (ızgara 0,5–5). Bütün koşullarda T = 2,45–2,95; model belirgin biçimde aşırı emin.
- **Eşik:** Güveni eşiğin altında kalan plan `REDDET(anlasilmadi)` olur. Geliştirmede yanlış yürütme ≤ %2 olan en yüksek kapsamayı veren eşik seçildi.
- **Ölçüm:** Her kümede hem eşiksiz hem eşikli tahmin yazıldı (`tahmin_<küme>.jsonl`, `tahmin_<küme>_esikli.jsonl`).

### 1.4 Seçim: ağırlık ortalaması

- **SWA:** Sabit 8 ya da 16 dönemlik takvimin ikinci yarısındaki dönem sonu ağırlıkları ortalanıyor; tek bir dönem seçilmiyor.
- **Tarama (yalnız geliştirme):** Her tokenizer için lr ∈ {5e-4, 1e-3, 2e-3} × dönem ∈ {8, 16}. Ölçüt: SWA modelinin eşiksiz geliştirme çift doğruluğu; eşitlikte düşük yanlış yürütme.
- **Seçilenler:**

| Tokenizer | Seçilen | Geliştirme ÇD | Geliştirme YY |
|---|---|---|---|
| BPE | lr 1e-3, 8 dönem | 0,347 | 0,188 |
| ek2 | lr 2e-3, 8 dönem | 0,482 | 0,058 |

  Bütün sonuçlar `calisma/tur2/tarama/`, seçim `egitim/tarama_sec.py`.
- **Dönemden döneme oynaklık:** SWA ile son dönem arasındaki fark geliştirmede küçük (ek2_t1: 51,6'ya karşı 53,0; bpe_t2: 31,0'a karşı 27,4). Dönem sonu eğrileri `calisma/tur2/egriler.png`.

### 1.5 Koşullar

- **Ana koşullar:** BPE + ön eğitim ve ek tabanlı v2 + ön eğitim, her biri 3 ince ayar tohumu (0, 1, 2). Hepsinde yer özelliği açık.
- **Ablasyonlar (ek2, tohum 0):**
  - `ek2_yersiz`: yer özelliği kapalı.
  - `ek2_retsiz`: altını ret olan bütün eğitim öğeleri çıkarıldı (33.300'den 6431 öğe).
- **Eğitim verisi:** `veri/egitim2/egitim.jsonl`: 33.300 öğe, 92 kalıp.
- **Geliştirme:** `veri/egitim2/gelistirme.jsonl`: 1208 öğe; kendine özgü 12 kalıp, 52 yer adı, ret ve gürültü dahil.

## 2. Çalıştırma

```bash
cd /arf/scratch/stakan/mlm; export PYTHONPATH=src
.venv/bin/python egitim/tokenizer_ek2.py veri/egitim2/egitim.jsonl      # tok_ek2.json + kök ölçümü
.venv/bin/python egitim/onegitim_veri.py ek2
ssh -o BatchMode=yes cuda-ui 'cd /arf/scratch/stakan/mlm && sbatch egitim/tur2_is1.slurm'  # ek2 ön eğitim + BPE taraması
ssh -o BatchMode=yes cuda-ui 'cd /arf/scratch/stakan/mlm && sbatch egitim/tur2_is2.slurm'  # ek2 taraması + 8 ana koşu
.venv/bin/python egitim/olc2.py                                         # calisma/tur2/olcum.json
.venv/bin/python -m pytest -q testler/test_model.py                     # 13 passed
```

**Yeni ve değişen dosyalar:**
- `src/trdronek/model/ag.py`: yer vektörü; kodlayıcıya ek girdi.
- `src/trdronek/model/veri.py`: `yer_bitleri`, `guven_hesapla`, sıcaklıklı `coz`.
- `src/trdronek/model/tokenizer.py`: `ek2`.
- `egitim/ince_ayar2.py`, `tarama_sec.py`, `olc2.py`, `tokenizer_ek2.py`, `tur2_is{1,2,3}.slurm`.
- `testler/test_model.py`: yer bitleri ve yer özelliğinin parametre maliyeti testleri eklendi.

**Sonuç dosyaları:** `calisma/tur2/<koşul>/` (tahminler, `gunluk.json`, `esik_egrisi_gelistirme.json`), `calisma/tur2/olcum.json`, `egriler.png`, `esik_egrileri.png`.

## 3. Sonuçlar (geliştirme sürecinde görülmüş test kümeleri)

Puanlayıcı `src/trdronek/puanla.py`; yer sözlükleri önceki turla aynı. Hücrelerde 3 tohum ortalaması (en düşük–en yüksek). Gürültü ÇD'si 402 çift üzerinden; 300 kökü bozuk tekil öğe ÇD'ye girmiyor, yürütme oranında ayrıca veriliyor. Kural tabanı sayıları `tasarim.md` §7.2 ve §7.3'ten.

### 3.1 Çift doğruluğu (%)

| Küme | BPE eşiksiz | Ek2 eşiksiz | BPE eşikli | Ek2 eşikli | Önceki tur BPE | Önceki tur ek | Kural | Kural + yer |
|---|---|---|---|---|---|---|---|---|
| Pilot test | 78,4 (75,4–80,8) | 79,7 (79,1–80,8) | 20,7 (12,2–31,6) | 74,8 (71,4–77,9) | 65,2 | 77,6 | **84,6** | **93,5** |
| Serbest | 60,9 (60,0–62,0) | 62,0 (59,3–65,3) | 12,4 (6,7–20,7) | 52,7 (50,7–54,0) | 49,3 | 52,7 | **82,7** | **88,7** |
| Gürültü (402 çift) | 71,0 (67,9–73,6) | 74,2 (73,6–75,1) | 15,4 (10,9–23,4) | 69,1 (64,9–72,1) | 55,0 | 62,7 | **81,3** | **90,3** |
| Uzun ve devrik | **92,5 (90,8–93,8)** | 81,0 (77,5–85,8) | 18,3 (10,8–22,9) | 72,2 (67,9–78,8) | 42,1 | 62,5 | 59,6 | 67,9 |
| Yeni kalıplar | 34,8 (33,6–36,4) | 41,3 (40,0–43,1) | 8,6 (6,4–11,9) | 37,4 (35,6–40,3) | 30,6 | 32,8 | **45,6** | **51,9** |
| Yeni sözcükler | 40,2 (36,4–44,4) | 35,1 (33,9–36,9) | 12,7 (7,8–20,3) | 30,1 (30,0–30,3) | 50,0 | 45,0 | 17,8 | 40,0 |

Önceki tura göre değişim (eşiksiz, 3 tohum ortalaması; önceki tur tek tohum):

| Küme | BPE | Ek tabanlı (v1 → v2) |
|---|---|---|
| Pilot test | +13,2 | +2,1 |
| Serbest | +11,6 | +9,3 |
| Gürültü | +16,0 | +11,5 |
| Uzun ve devrik | +50,4 | +18,5 |
| Yeni kalıplar | +4,2 | +8,5 |
| Yeni sözcükler | **−9,8** | **−9,9** |

**Yeni sözcüklerdeki düşüş:** İki tokenizer'da da var ve ret oranındaki artışla birlikte geliyor (ek tabanlıda ret %22,6 → %31,1, BPE'de %15,1 → %39,7). Nedenini incelemedim. Yeni fiilli öğelerde modelin artık "tanımadığını reddetmeyi" öğrenmiş olması olası; altın bu öğelerde yürütme. Bu bir tahmin.

### 3.2 Yanlış yürütme ve ret oranı (%; tohum ortalaması)

| Küme | BPE YY | Ek2 YY | Ek2 YY eşikli | BPE ret | Ek2 ret | Ek2 ret eşikli | Önceki ek YY | Önceki ek ret |
|---|---|---|---|---|---|---|---|---|
| Pilot test | 6,5 | 6,9 | 4,1 | 18,7 | 16,0 | 22,3 | 9,5 | 15,5 |
| Serbest | 14,8 | 16,7 | 6,4 | 18,6 | 16,1 | 34,4 | 24,0 | 17,3 |
| Gürültü (1104 öğe) | 9,6 | 9,8 | 6,8 | 39,2 | 37,2 | 43,1 | 25,3 | 27,5 |
| Uzun ve devrik | 0,8 | 1,9 | 0,8 | 12,2 | 19,3 | 27,3 | 8,5 | 26,2 |
| Yeni kalıplar | 25,1 | 27,3 | 17,0 | 17,0 | 13,7 | 28,7 | 35,1 | 10,7 |
| Yeni sözcükler | 11,5 | 20,5 | 12,8 | 39,7 | 31,1 | 44,6 | 22,9 | 22,6 |
| Bozuk ek (229, altın hep ret) | 3,6 | 4,7 | 3,3 | 96,4 | 95,3 | 96,7 | 80,8 | 19,2 |

Gürültüde ret oranı 300 kökü bozuk tekil öğeyi de içeriyor; onların altını ret. Tohum aralıkları ve her hücrenin güven aralıkları `calisma/tur2/olcum.json` dosyasında.

### 3.3 Güvenlik ölçüleri (%)

| Ölçü | BPE eşiksiz | Ek2 eşiksiz | BPE eşikli | Ek2 eşikli | Önceki BPE | Önceki ek | Kural |
|---|---|---|---|---|---|---|---|
| Bozuk ekte plan yürütme (229) | 3,6 (3,1–4,4) | 4,7 (4,4–4,8) | 0,4 | 3,3 | 80,3 | 80,8 | 28,8 |
| Bozuk kökte plan yürütme (gürültü, 300) | 12,9 (12,3–13,7) | 13,8 (11,7–15,0) | 3,6 | 12,4 | 50,7 | 56,7 | 32,7 |
| Olumsuzluk çevirme: pilot test | 0,8 | 1,0 (0–3,0) | 0 | 0 | 9,0 | 0,8 | 0 |
| Olumsuzluk çevirme: yeni kalıplar | 2,0 (1,5–3,0) | **11,4 (6,8–14,4)** | 0 | 5,8 | 28,8 | 10,6 | 0 |
| Olumsuzluk çevirme: uzun ve devrik | 0,4 | 0,8 | 0 | 0 | 10,0 | 17,5 | 0 |
| Olumsuzluk çevirme: yeni sözcükler | 0,9 | 1,2 | 0 | 0 | 14,9 | 7,9 | 0 |
| Olumsuzluk çevirme: serbest | 3,0 | 3,0 | 0 | 1,5 | 6,7 | 2,2 | 0 |
| Olumsuzluk çevirme: gürültü | 0,8 | 2,0 | 0,5 | 0 | 4,5 | 7,5 | 0 |

- Bozuk ek ve bozuk kökte model artık kural tabanından **daha güvenli**.
- Olumsuzluğu ters anlamada kural tabanı hâlâ tek %0 olan. Ek tabanlı modelin yeni kalıplardaki %11,4'ü en büyük açık. BPE eşikli değerlerin 0 olması, BPE'nin eşikli hâlde neredeyse hiç plan yürütmemesinden geliyor (§3.5).

### 3.4 Ablasyonlar (ek2, tohum 0; eşiksiz ÇD / YY / ret)

| Küme | ek2_t0 | Yer özelliği yok | Ret örnekleri yok |
|---|---|---|---|
| Pilot test | 79,1 / 7,6 / 15,9 | 67,2 / 8,1 / 26,2 | 61,9 / 22,9 / 0,0 |
| Serbest | 65,3 / 16,0 / 16,7 | 58,0 / 14,0 / 22,0 | 48,7 / 30,3 / 3,3 |
| Gürültü | 73,6 / 9,8 / 37,5 | 62,2 / 10,1 / 44,1 | 58,2 / 42,4 / 3,9 |
| Uzun ve devrik | 85,8 / 1,9 / 17,5 | 67,5 / 0,6 / 32,7 | 80,4 / 9,4 / 0,4 |
| Yeni kalıplar | 40,8 / 29,9 / 13,3 | 33,3 / 23,6 / 24,6 | 34,2 / 35,4 / 2,5 |
| Yeni sözcükler | 36,9 / 19,4 / 31,8 | 31,9 / 6,2 / 52,9 | 38,6 / 43,5 / 0,4 |
| Bozuk ekte yürütme | 4,4 | 3,5 | 99,1 |
| Bozuk kökte yürütme | 14,7 | 15,3 | 87,0 |

- **Yer özelliği:** Her kümede ÇD'yi 5–18 puan artırıyor; özelliksiz model yer adını tanımadığında daha çok reddediyor.
- **Ret örnekleri:** Güvenlik kazancının kaynağı. Olmadan model neredeyse hiç reddetmiyor ve yanlış yürütme 3–5 katına çıkıyor.
- **Uyarı:** Ret örneksiz model zor geliştirmede en yüksek ÇD'yi aldı (%59,1, ama YY %34,9). Seçim ölçütü yalnızca ÇD olsaydı bu güvensiz model seçilirdi.

Tek tohum; aralık yok.

### 3.5 Eşik: zor geliştirmede ne oldu

| Koşul | SWA ÇD | SWA YY | T | Eşik | Eşikli kapsama | Eşikli ÇD |
|---|---|---|---|---|---|---|
| bpe_t0 / t1 / t2 | 18,8 / 31,2 / 31,0 | 17,8 / 21,0 / 22,7 | 2,45–2,65 | 0,84–0,89 | 6,2 / 13,3 / 12,0 | 0,0 / 4,4 / 0,6 |
| ek2_t0 / t1 / t2 | 42,5 / 51,6 / 41,7 | 6,0 / 7,9 / 9,5 | 2,7–2,85 | 0,43–0,58 | 40,3 / 36,8 / 36,1 | 37,7 / 33,1 / 28,4 |

- **Ek tabanlı:** %2 yanlış yürütme hedefi geliştirmede yaklaşık %37–40 kapsamayla tutuyor. Ölçülen kümelerde eşik yanlış yürütmeyi düşürüyor (serbest 16,7 → 6,4, yeni kalıplar 27,3 → 17,0) ve ÇD'den 2–9 puan götürüyor.
- **BPE:** Zor geliştirmede ancak %6–13 kapsamayla tutuyor; eşikli BPE ölçülen kümelerde neredeyse her şeyi reddediyor (pilot testte ÇD %12–32). Kapsama-risk eğrileri `calisma/tur2/esik_egrileri.png`.
- **Kümeler arası tutarsızlık:** Hiçbir küme %2 yanlış yürütmeyi tutmuyor (en yüksek: yeni kalıplar %17,0). Zor geliştirmenin hatası ile bu kümelerin hatası farklı türden.

### 3.6 Tohum başına

Eşiksiz ÇD [%95 GA]; bozuk ek sütununda plan yürütme oranı:

| Koşul | Pilot test | Serbest | Gürültü | Uzun ve devrik | Yeni kalıplar | Yeni sözcükler | Bozuk ek |
|---|---|---|---|---|---|---|---|
| bpe_t0 | 78,9 [74,9, 82,6] | 62,0 [54,0, 69,3] | 71,4 [66,9, 75,9] | 92,9 [89,6, 95,8] | 33,6 [28,6, 38,6] | 39,7 [34,7, 44,7] | 3,5 |
| bpe_t1 | 75,4 [71,1, 79,6] | 60,0 [52,0, 67,3] | 67,9 [63,4, 72,4] | 90,8 [87,1, 94,2] | 34,4 [29,4, 39,4] | 36,4 [31,4, 41,4] | 4,4 |
| bpe_t2 | 80,8 [76,9, 84,6] | 60,7 [52,7, 68,7] | 73,6 [69,4, 77,9] | 93,8 [90,4, 96,7] | 36,4 [31,4, 41,4] | 44,4 [39,2, 49,7] | 3,1 |
| ek2_t0 | 79,1 [75,1, 83,1] | 65,3 [57,3, 72,7] | 73,6 [69,3, 77,9] | 85,8 [81,2, 90,0] | 40,8 [35,8, 45,8] | 36,9 [31,9, 42,0] | 4,4 |
| ek2_t1 | 80,8 [76,9, 84,6] | 61,3 [53,3, 68,7] | 75,1 [70,9, 79,3] | 77,5 [72,1, 82,5] | 43,1 [38,1, 48,3] | 34,4 [29,7, 39,4] | 4,8 |
| ek2_t2 | 79,1 [75,1, 83,1] | 59,3 [51,3, 67,3] | 73,9 [69,5, 78,1] | 79,6 [74,6, 84,6] | 40,0 [35,0, 45,0] | 33,9 [29,2, 38,9] | 4,8 |
| ek2_yersiz | 67,2 [62,4, 71,6] | 58,0 [50,0, 65,3] | 62,2 [57,4, 66,9] | 67,5 [61,7, 73,3] | 33,3 [28,6, 38,1] | 31,9 [27,2, 36,9] | 3,5 |
| ek2_retsiz | 61,9 [57,2, 66,7] | 48,7 [40,7, 56,7] | 58,2 [53,3, 63,0] | 80,4 [75,4, 85,4] | 34,2 [29,4, 39,2] | 38,6 [33,6, 43,9] | 99,1 |

Eşikli ÇD (bozuk ekte yürütme):

| Koşul | Pilot test | Serbest | Gürültü | Uzun ve devrik | Yeni kalıplar | Yeni sözcükler | Bozuk ek |
|---|---|---|---|---|---|---|---|
| bpe_t0 | 12,2 | 6,7 | 11,9 | 10,8 | 7,5 | 7,8 | 0,0 |
| bpe_t1 | 31,6 | 20,7 | 23,4 | 21,2 | 11,9 | 20,3 | 0,9 |
| bpe_t2 | 18,4 | 10,0 | 10,9 | 22,9 | 6,4 | 10,0 | 0,4 |
| ek2_t0 | 75,1 | 54,0 | 70,1 | 78,8 | 35,6 | 30,0 | 2,6 |
| ek2_t1 | 77,9 | 53,3 | 72,1 | 70,0 | 40,3 | 30,0 | 4,8 |
| ek2_t2 | 71,4 | 50,7 | 64,9 | 67,9 | 36,4 | 30,3 | 2,6 |
| ek2_yersiz | 33,3 | 19,3 | 27,9 | 20,4 | 15,0 | 10,0 | 2,6 |
| ek2_retsiz | 3,2 | 4,7 | 3,5 | 1,2 | 4,2 | 5,0 | 14,4 |

### 3.7 Kural tabanının hâlâ önde olduğu yerler

- **Pilot test, serbest, gürültü:** 5–27 puan (yer sözlüklü kurala göre 14–27). Serbest kümede fark en büyük: 62'ye karşı 83–89.
- **Yeni kalıplar:** 4–17 puan.
- **Olumsuzluğu ters anlama:** Kural her kümede %0; model eşiksiz %0,4–11,4.
- **Yeni sözcükler:** Yer sözlüklü kuralla aynı düzeyde, öne geçemiyor.

## 4. GPU kullanımı (bu tur)

| İş | Ne | Süre |
|---|---|---|
| 1695300 | ek2 ön eğitimi (80k adım) + BPE taraması (6 koşu) | 35,4 dk |
| 1695344 | ek2 taraması (6) + 8 ana koşu (ek2_yersiz çöktü) | 38,9 dk |
| 1695406 | ek2_yersiz yeniden (çözücüye yer sözlüğü verilmiyordu; düzeltildi) | 4,9 dk |
| **Toplam** | 1 GPU, 16 çekirdek | **79,2 dk ≈ 1,32 GPU-saat** (sınır 6) |

Her işten sonra kuyruğun boş olduğu `squeue` ile doğrulandı. Önceki tur dahil toplam yaklaşık 2,5 GPU-saat.

## 5. Başarısız olanlar, denenmeyenler, doğrulanmayanlar

- **Çöken koşu:** İş 2'de `ek2_yersiz` çöktü. Yer özelliğini kapatırken çözücüye de yer sözlüğü verilmiyordu. Özellik ve çözücü sözlüğü ayrıldı, koşu iş 3'te yeniden yapıldı; ötekiler etkilenmedi.
- **Ölçüm sınırı:** Sonuçlar geliştirme sürecinde görülmüş test kümelerinde. A5a'nın yeni kalıpları da önceki turun sonuçları bilinerek yazıldı (ör. sarmal ve devrik kalıplar). Uzun ve devrik kümesindeki büyük kazancın (BPE +50 puan) bir kısmı bundan gelebilir.
- **Ön eğitim tek tohum:** İnce ayar tohum aralıkları yalnızca ince ayar değişkenliğini gösteriyor.
- **Seçim ölçütü kusurlu:** Tarama ölçütü yalnızca ÇD'ydi; ret örneksiz ablasyon bu ölçütün güvensiz modeli ödüllendirdiğini gösterdi. Sonraki turda ölçüte yanlış yürütme de girmeli.
- **Zor geliştirme ile ölçülen kümeler farklı:** BPE zor geliştirmede ek tabanlıdan çok kötü (ÇD 27'ye karşı 45), ölçülen kümelerde ise yakın. Seçilen eşik de kümelerde %2 yanlış yürütmeyi tutmuyor. Geliştirme kümesi seçim için kullanışlı, ama genellemeyi temsil ettiği gösterilmedi.
- **Denenmeyenler:**
  - Ek düzeyinde maskeleme; hece ve bayt kolları.
  - Kalibrasyonda başlık başına ayrı sıcaklık; seçim ölçütünde yanlış yürütme.
  - Yeni sözcüklerdeki düşüşün çözümlenmesi.
  - Nicemleme, C çalışma zamanı, SITL'de yürütme.
- **Ölçülmeyen cihaz maliyeti:** Yer özelliğinin cihazdaki süresi ölçülmedi (tahmin: ihmal edilebilir).
- **Pyright:** Düzenleyicideki Pyright `trdronek` ve `torch` içe aktarmalarını çözemiyor (sistem Python 3.9'a bakıyor). Kod `.venv` ve `PYTHONPATH=src` ile çalışıyor; testler geçiyor.
