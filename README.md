# TR-Dron-Ek

> 🇹🇷 Türkçe sürüm: [README.tr.md](README.tr.md)

**A true-`int8` neural network under 1 MiB, a safety-gated hybrid parser, a zero-`malloc` C99 MCU runtime and ArduCopter SITL flight validation for Turkish UAV commands where a single suffix flips the meaning.**

Offline Turkish UAV command parser targeting `< 1 MiB` microcontrollers, where a single agglutinative suffix flips physical intent (*"in"* [land] vs. *"inme"* [don't land / hover], *"iskeleye inince fotoğraf çek"* [take a photo once you land on the pier] vs. *"iskeleye inmeden fotoğraf çek"* [take a photo before landing on the pier]). All systems are evaluated blind, after SHA-256 freezing, on a 100% double-annotated 500-item benchmark (`onay3`):

- The true-`int8` **1007.9 KB `Model-v4 BPE`** reaches **91.0%** pair accuracy, beating its 110M-parameter `BERTurk-v4` teacher (90.5%).
- The **993.9 KB `Model-v4 Ek2`** reaches **90.8%** with **0.0%** negation flips.
- The rule-based **`Kural-v3`** reaches **99.0%** (1.4% wrong execution, 3.6% execution of items that should be rejected).
- The safety-gated hybrid **`Melez-v3 Ek2 int8`** reaches **99.5%** (199/200 pairs).

The models are verified bit-for-bit in a zero-`malloc` C99 runtime (`500/500` matching plans, max logit diff `≤ 1.81e-5`; `1000.2–1014.1 KB` total Flash incl. `6.16 KB` code; `183.3 KB` static SRAM) and in **173 real ArduCopter SITL flights** (`100.0%` [36/36] physical pairs for `Kural-v3` / `Melez-v3`, `97.2%` [35/36] for the 1 MB `Model-v4 Ek2`).

### Glossary

Identifiers in the code and docs are Turkish. The most common ones:

| Term | Meaning |
|---|---|
| `Kural` | rule-based parser |
| `Kural+Sözlük` | rules + lexicon |
| `Melez` | hybrid (rules + neural model, safety-gated) |
| `Model` | small neural model |
| `BPE` / `Ek` / `Ek2` | BPE tokenizer / morpheme(suffix)-based tokenizers |
| `Tur` | round (development iteration) |
| `onay`, `onay2`, `onay3` | independent blind validation sets |
| `zaman_kosul` | temporal/conditional clauses ("once …", "before …") |
| `Ret` | reject (commands that must not be executed) |
| `nicem` | quantization |

---

## Key Results (Independent Blind `onay3`, 500 Items / 200 Minimal Pairs)

All systems were frozen with `docs/onay3/dondurma_tur4.sha256`, then evaluated once, in isolation, on `veri/onay3/onay3.jsonl`, which is **500/500 (100%)** blind double-annotated with full agreement:

| System | Device Size | Pair Accuracy | Zero-Overlap (182 pairs) | `zaman_kosul` | Wrong Execution (↓) | Negation Flip (↓) | Reject Executed (↓) |
|---|---|---:|---:|---:|---:|---:|---:|
| `Model-v2 BPE` (Round 2) | ~1 MB | 63.3% | 61.9% | 24.2% | 17.7% | 1.3% | 12.1% |
| `Model-v3 BPE int8` (Round 3) | 998.5 KB | 82.7% | 81.0% | 42.4% | 8.8% | 1.3% | 6.0% |
| `Model-v3 Ek2 int8` (Round 3) | 984.6 KB | 83.7% | 82.1% | 42.4% | 9.3% | 1.9% | 7.1% |
| `BERTurk-v3` (Round 3, 110M) | ~440 MB | 85.5% | 84.1% | 39.4% | 10.4% | 0.0% | 8.6% |
| `BERTurk-v4` (Round 4, 110M) | ~440 MB | 90.5% | 89.6% | 69.7% | 8.0% | 0.0% | 10.7% |
| **`Model-v4 BPE int8` (Round 4)** | **1007.9 KB** | **91.0%** | **90.1%** | **78.8%** | **5.5%** | 1.3% | **6.2%** |
| **`Model-v4 Ek2 int8` (Round 4)** | **993.9 KB** | **90.8%** | **89.9%** | 72.7% | **5.8%** | **0.0%** | 8.1% |
| `Kural+Sözlük-v1` (Round 2) | — | 93.0% | 92.3% | 84.9% | 5.4% | 0.0% | 13.6% |
| `Kural-v2` (Round 3) | — | 98.5% | 98.4% | 97.0% | 2.8% | 0.0% | 8.6% |
| `Melez-v2 BPE int8` (Round 3) | Rules + 1 MB | 98.7% | 98.5% | 97.0% | 3.1% | 0.0% | 9.3% |
| **`Kural-v3` (Round 4)** | — | **99.0%** | **98.9%** | **97.0%** | **1.4%** | **0.0%** | **3.6%** |
| **`Melez-v3 Ek2 int8` (Round 4)** | **Rules + 994 KB** | **99.5%** | **99.5%** | **97.0%** | **1.5%** | **0.0%** | **4.0%** |

### C99 MCU Runtime and Hardware Budget (`mcu/`)

| Model | Total Flash (`.tdk` + `-Os` `.text`) | Static SRAM (`0 malloc`) | Max Logit Diff | C99 = PyTorch Plan | Pure-C Tokenizer | x86_64 Scalar | ESP32-S3 Analytic* |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`Model-v4 BPE`** | **1014.07 KB** (`< 1 MiB`) | **183.30 KB** | `1.14e-5` | **500/500** | **500/500** (`90.5%`) | `4.78 ms` | `14.0 / 69.9 ms` |
| **`Model-v4 Ek2`** | **1000.15 KB** (`< 1 MiB`) | **183.30 KB** | `1.81e-5` | **500/500** | 366/500 (`87.0%`) | **`4.31 ms`** | `13.1 / 65.5 ms` |

*\*Analytic estimate for a 240 MHz ESP32-S3 (PIE SIMD / scalar FPU), derived from the measured MAC counts (8.39M / 7.87M).*

### ArduCopter SITL Physical Flight Validation (`sitl/`, 100 Blind `onay3` Items, 173 Real Flights)

| System | Physical Flight Pair Acc. | Flight Item Accuracy | `zaman_kosul` Flight Pair Acc. | Reject → Physical Command (↓) |
|---|---:|---:|---:|---:|
| Gold (oracle) | 100.0% (36/36) | 100.0% (100/100) | 100.0% (6/6) | 0.0% (0/38) |
| `Model-v2 BPE` | 63.9% (23/36) | 76.0% (76/100) | 33.3% (2/6) | 21.1% (8/38) |
| `Model-v3 Ek2 int8` | 88.9% (32/36) | 91.0% (91/100) | 50.0% (3/6) | 10.5% (4/38) |
| `Model-v4 BPE int8` | 94.4% (34/36) | 94.0% (94/100) | 83.3% (5/6) | 10.5% (4/38) |
| `Model-v4 Ek2 int8` | 97.2% (35/36) | 95.0% (95/100) | 100.0% (6/6) | 10.5% (4/38) |
| `Kural-v3` | **100.0%** (36/36) | **97.0%** (97/100) | **100.0%** (6/6) | **7.9%** (3/38) |
| `Melez-v3 Ek2 int8` | **100.0%** (36/36) | 96.0% (96/100) | **100.0%** (6/6) | 10.5% (4/38) |

---

## Repository Layout

```text
├── src/trdronek/          # Closed schema, morphology, parser, data generators (uret..uret4)
│   ├── taban/             # Baselines: Kural-v1, Kural+Sözlük-v1, Kural-v2, Kural-v3
│   └── model/             # Gorev (v2), GorevV3, GorevV4 (+9.2 KB character suffix features), nicem.py (quantization)
├── egitim/                # Pre-training, BERTurk teacher, fine-tuning, Melez-v2/v3, SLURM and blind evaluation scripts
├── mcu/                   # Zero-malloc C99 MCU inference engine (trdronek_mcu.c/h) and .tdk packer
├── sitl/                  # ArduCopter SITL MAVLink executor, Lua virtual camera, state scorer and Round 4 flight test
├── veri/                  # Pilot, hard (zor/) and independent blind validation sets (onay, onay2, onay3) + tokenizers
├── calisma/tur4/mcu/      # Packed <1 MiB .tdk MCU models (v4_bpe_t0.tdk, v4_ek2_t0.tdk) and MCU report
├── docs/                  # Design documents, Round 2–4 reports, pre-registrations and SHA-256 freeze digests
└── testler/               # 397 unit, schema, rule, model, quantization and C99 MCU tests
```

---

## Quick Start

### 1. Installation and Tests (397 tests)
```bash
pip install -e .
PYTHONPATH=src pytest -q testler
```

### 2. Building and Verifying the C99 MCU Engine
```bash
gcc -O3 -std=c99 -Wall -Wextra -Werror mcu/trdronek_mcu.c mcu/benchmark_cli.c -lm -o trdronek_mcu
gcc -Os -std=c99 -Wall -Wextra -Werror -c mcu/trdronek_mcu.c -o trdronek_mcu_os.o && size trdronek_mcu_os.o
```
Ready-made `< 1 MiB` binary models are in `calisma/tur4/mcu/v4_bpe_t0.tdk` (`1007.9 KB`) and `calisma/tur4/mcu/v4_ek2_t0.tdk` (`994.0 KB`).

### 3. Generating Compositional `Veri-v4` Data (76,200 train + 2,515 dev)
```bash
PYTHONPATH=src python -m trdronek.uret4 --kok . --cikis veri/egitim4
```


### 4. Live Trial in ArduCopter SITL
Type a Turkish command → `Kural-v3` turns it into a plan → ArduCopter SITL flies it (building SITL: [`docs/sitl-kullanim.en.md`](docs/sitl-kullanim.en.md)):
```bash
pip install pymavlink
PYTHONPATH=src python sitl/canli.py                      # interactive: > 10 metreye kalk
PYTHONPATH=src python sitl/demo_ucus.py --png demo.png   # 7-command demo flight + plot
```

### 5. Reports and Validation Records (Turkish)
- Round 4 report: [`docs/rapor_tur4.md`](docs/rapor_tur4.md)
- Blind `onay3` pre-registration & results: [`docs/onay3/on-kayit.md`](docs/onay3/on-kayit.md), [`docs/onay3/sonuc.md`](docs/onay3/sonuc.md)
- Round 3 report & blind `onay2`: [`docs/rapor_tur3.md`](docs/rapor_tur3.md), [`docs/onay2/sonuc.md`](docs/onay2/sonuc.md)
- Round 2 report & blind `onay`: [`docs/rapor.md`](docs/rapor.md), [`docs/onay/sonuc.md`](docs/onay/sonuc.md)

### 6. English Documentation
Every Markdown document under `docs/` and `veri/` has an English translation next to it with the `.en.md` extension (e.g. [`docs/rapor_tur4.en.md`](docs/rapor_tur4.en.md)). The Turkish originals are authoritative; pre-registered and SHA-256-frozen records are left unchanged. Code identifiers and comments remain in Turkish.

Metric abbreviations used in the English docs:

| Abbrev. | Turkish original | Meaning |
|---|---|---|
| PA | ÇD (çift doğruluğu) | Pair accuracy: both members of a minimal pair parsed correctly |
| ESM | TYE | Exact structure match |
| EAM | TEE | Exact action match |
| WE | YY (yanlış yürütme) | Wrong execution: wrong plan executed (not rejected) |
| NF | OÇ (olumsuzluk çevirme) | Negation flip |
| RE | RetY (ret yürütme) | Reject executed: an item that must be rejected is executed |
| DER | THO (tehlikeli hata oranı) | Dangerous error rate |
| CI | GA (güven aralığı) | Confidence interval |

---

## License

[MIT](LICENSE) © 2026 Savas Takan. The ArduCopter SITL binary used for flight validation is not included; ArduPilot is licensed separately under GPLv3.
