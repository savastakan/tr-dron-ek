# TR-Dron-Ek

> 🇬🇧 English version: [README.md](README.md)

**Tek bir ekin anlamı çevirdiği Türkçe İHA komutları için ≤ 1 MiB gerçek `int8` sinir ağı, güvenlik kilitli melez çözücü, sıfır-`malloc` C99 MCU çalışma zamanı ve ArduCopter SITL fiziksel uçuş doğrulaması.**

> **English TL;DR:** Offline Turkish UAV command parser targeting `< 1 MiB` microcontrollers where a single agglutinative suffix flips physical intent (*"in"* [land] vs. *"inme"* [hover], *"iskeleye inince fotoğraf çek"* vs. *"iskeleye inmeden fotoğraf çek"*). Evaluated blind after SHA-256 freezing on a 100% double-annotated 500-item benchmark (`onay3`): true-`int8` **1007.9 KB `Model-v4 BPE`** reaches **91.0%** pair accuracy (beating its 110M `BERTurk-v4` teacher at 90.5%), **993.9 KB `Model-v4 Ek2`** achieves **90.8%** with **0.0%** negation flips, **`Kural-v3`** reaches **99.0%** (`1.4%` wrong execution, `3.6%` reject execution), and safety-gated **`Melez-v3 Ek2 int8`** reaches **99.5%** (199/200 pairs). Verified bit-for-bit (`500/500`, max logit diff `≤ 1.81e-5`) in a zero-`malloc` C99 runtime (`1000.2–1014.1 KB` total Flash incl. `6.16 KB` code; `183.3 KB` static SRAM) and in **173 real ArduCopter SITL flights** (`100.0%` [36/36] physical pairs for `Kural-v3`/`Melez-v3`, `97.2%` [35/36] for 1 MB `Model-v4 Ek2`).

---

## Öne Çıkan Sonuçlar (Bağımsız Kör `onay3`, 500 Öğe / 200 Minimal Çift)

Tüm sistemler `docs/onay3/dondurma_tur4.sha256` ile dondurulduktan sonra yalıtılmış ve **500/500 (%100)** kör çift-etiket uzlaşılı `veri/onay3/onay3.jsonl` kümesinde tek seferde ölçülmüştür:

| Sistem | Cihaz Boyutu | Çift Doğruluğu | Sıfır-Örtüşme (182 çift) | `zaman_kosul` | Yanlış Yürütme (↓) | Olumsuzluk Çevirme (↓) | Ret Yürütme (↓) |
|---|---|---:|---:|---:|---:|---:|---:|
| `Model-v2 BPE` (Tur 2) | ~1 MB | %63,3 | %61,9 | %24,2 | %17,7 | %1,3 | %12,1 |
| `Model-v3 BPE int8` (Tur 3) | 998,5 KB | %82,7 | %81,0 | %42,4 | %8,8 | %1,3 | %6,0 |
| `Model-v3 Ek2 int8` (Tur 3) | 984,6 KB | %83,7 | %82,1 | %42,4 | %9,3 | %1,9 | %7,1 |
| `BERTurk-v3` (Tur 3, 110M) | ~440 MB | %85,5 | %84,1 | %39,4 | %10,4 | %0,0 | %8,6 |
| `BERTurk-v4` (Tur 4, 110M) | ~440 MB | %90,5 | %89,6 | %69,7 | %8,0 | %0,0 | %10,7 |
| **`Model-v4 BPE int8` (Tur 4)** | **1007,9 KB** | **%91,0** | **%90,1** | **%78,8** | **%5,5** | %1,3 | **%6,2** |
| **`Model-v4 Ek2 int8` (Tur 4)** | **993,9 KB** | **%90,8** | **%89,9** | %72,7 | **%5,8** | **%0,0** | %8,1 |
| `Kural+Sözlük-v1` (Tur 2) | — | %93,0 | %92,3 | %84,9 | %5,4 | %0,0 | %13,6 |
| `Kural-v2` (Tur 3) | — | %98,5 | %98,4 | %97,0 | %2,8 | %0,0 | %8,6 |
| `Melez-v2 BPE int8` (Tur 3) | Kural + 1 MB | %98,7 | %98,5 | %97,0 | %3,1 | %0,0 | %9,3 |
| **`Kural-v3` (Tur 4)** | — | **%99,0** | **%98,9** | **%97,0** | **%1,4** | **%0,0** | **%3,6** |
| **`Melez-v3 Ek2 int8` (Tur 4)** | **Kural + 994 KB** | **%99,5** | **%99,5** | **%97,0** | **%1,5** | **%0,0** | **%4,0** |

### C99 MCU Çalışma Zamanı ve Donanım Bütçesi (`mcu/`)

| Model | Toplam Flash (`.tdk` + `-Os` `.text`) | Statik SRAM (`0 malloc`) | Maks. Logit Farkı | C99 = PyTorch Plan | Saf-C Tokenizer | x86_64 Skaler | ESP32-S3 Analitik* |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`Model-v4 BPE`** | **1014,07 KB** (`< 1 MiB`) | **183,30 KB** | `1,14e-5` | **500/500** | **500/500** (`%90,5`) | `4,78 ms` | `14,0 / 69,9 ms` |
| **`Model-v4 Ek2`** | **1000,15 KB** (`< 1 MiB`) | **183,30 KB** | `1,81e-5` | **500/500** | 366/500 (`%87,0`) | **`4,31 ms`** | `13,1 / 65,5 ms` |

*\*Ölçülen gerçek MAC sayısından (8,39M / 7,87M) 240 MHz ESP32-S3 (PIE SIMD / skaler FPU) için analitik kestirimdir.*

### ArduCopter SITL Fiziksel Uçuş Doğrulaması (`sitl/`, 100 Kör `onay3` Öğesi, 173 Gerçek Uçuş)

| Sistem | Fiziksel Uçuş ÇD | Uçuş Öğe Doğruluğu | `zaman_kosul` Uçuş ÇD | Ret Fiziksel Komut (↓) |
|---|---:|---:|---:|---:|
| Altın (Oracle) | %100,0 (36/36) | %100,0 (100/100) | %100,0 (6/6) | %0,0 (0/38) |
| `Model-v2 BPE` | %63,9 (23/36) | %76,0 (76/100) | %33,3 (2/6) | %21,1 (8/38) |
| `Model-v3 Ek2 int8` | %88,9 (32/36) | %91,0 (91/100) | %50,0 (3/6) | %10,5 (4/38) |
| `Model-v4 BPE int8` | %94,4 (34/36) | %94,0 (94/100) | %83,3 (5/6) | %10,5 (4/38) |
| `Model-v4 Ek2 int8` | %97,2 (35/36) | %95,0 (95/100) | %100,0 (6/6) | %10,5 (4/38) |
| `Kural-v3` | **%100,0** (36/36) | **%97,0** (97/100) | **%100,0** (6/6) | **%7,9** (3/38) |
| `Melez-v3 Ek2 int8` | **%100,0** (36/36) | %96,0 (96/100) | **%100,0** (6/6) | %10,5 (4/38) |

---

## Dizin Yapısı

```text
├── src/trdronek/          # Kapalı şema, çekim, çözücü, veri üreteçleri (uret..uret4),
│   ├── taban/             # Kural-v1, Kural+Sözlük-v1, Kural-v2, Kural-v3
│   └── model/             # Gorev (v2), GorevV3, GorevV4 (+9.2 KB karakter son-ek), nicem.py
├── egitim/                # Ön eğitim, BERTurk öğretmen, ince ayar, Melez-v2/v3, SLURM ve kör ölçüm betikleri
├── mcu/                   # Sıfır-malloc C99 MCU çıkarım motoru (trdronek_mcu.c/h) ve .tdk paketleyici
├── sitl/                  # ArduCopter SITL MAVLink yürütücüsü, Lua sanal kamera, durum puanlayıcı ve Tur 4 uçuş testi
├── veri/                  # Pilot, zorlayıcı (zor/) ve bağımsız kör doğrulama kümeleri (onay, onay2, onay3) + tokenizer'lar
├── calisma/tur4/mcu/      # Paketlenmiş <1 MiB .tdk MCU modelleri (v4_bpe_t0.tdk, v4_ek2_t0.tdk) ve MCU raporu
├── docs/                  # Tasarım belgeleri, Tur 2–4 raporları, ön kayıtlar ve SHA-256 dondurma özetleri
├── makale/                # 8 sayfalık derlenmiş Türkçe akademik makale (trdronek_makale.pdf), .tex, .bib ve vektör şekiller
└── testler/               # 397 birim, şema, kural, model, nicemleme ve C99 MCU testi
```

---

## Hızlı Başlangıç

### 1. Kurulum ve Testler (397 test)
```bash
pip install -e .
PYTHONPATH=src pytest -q testler
```

### 2. C99 MCU Motorunu Derleme ve Doğrulama
```bash
gcc -O3 -std=c99 -Wall -Wextra -Werror mcu/trdronek_mcu.c mcu/benchmark_cli.c -lm -o trdronek_mcu
gcc -Os -std=c99 -Wall -Wextra -Werror -c mcu/trdronek_mcu.c -o trdronek_mcu_os.o && size trdronek_mcu_os.o
```
Hazır `< 1 MiB` ikili modeller `calisma/tur4/mcu/v4_bpe_t0.tdk` (`1007,9 KB`) ve `calisma/tur4/mcu/v4_ek2_t0.tdk` (`994,0 KB`) dosyalarındadır.

### 3. Bileşimsel `Veri-v4` Üretimi (76.200 eğitim + 2.515 geliştirme)
```bash
PYTHONPATH=src python -m trdronek.uret4 --kok . --cikis veri/egitim4
```

### 4. Makale ve Şekiller
- Derlenmiş makale: [`makale/trdronek_makale.pdf`](makale/trdronek_makale.pdf)
- Şekilleri yeniden üretme: `python makale/sekiller_uret.py`
- XeLaTeX derleme:
  ```bash
  cd makale && xelatex trdronek_makale.tex && bibtex trdronek_makale && xelatex trdronek_makale.tex && xelatex trdronek_makale.tex
  ```

### 5. Raporlar ve Doğrulama Kayıtları
- Tur 4 Raporu: [`docs/rapor_tur4.md`](docs/rapor_tur4.md)
- Kör `onay3` Ön Kayıt & Sonuç: [`docs/onay3/on-kayit.md`](docs/onay3/on-kayit.md), [`docs/onay3/sonuc.md`](docs/onay3/sonuc.md)
- Tur 3 Raporu & Kör `onay2`: [`docs/rapor_tur3.md`](docs/rapor_tur3.md), [`docs/onay2/sonuc.md`](docs/onay2/sonuc.md)
- Tur 2 Raporu & Kör `onay`: [`docs/rapor.md`](docs/rapor.md), [`docs/onay/sonuc.md`](docs/onay/sonuc.md)

---

## Lisans

[MIT](LICENSE) © 2026 Savas Takan. Uçuş doğrulamasında kullanılan ArduCopter SITL ikilisi depoya dahil değildir; ArduPilot ayrıca GPLv3 ile lisanslıdır.
