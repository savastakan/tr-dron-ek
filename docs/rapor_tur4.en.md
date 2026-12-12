> English translation of [rapor_tur4.md](rapor_tur4.md). The Turkish original is authoritative.

# TR-Dron-Ek Round 4 Summary Report: Compositional 1 MB Model and 99%+ Rules/Hybrid

Date: 12 December 2026. Previous reports: `docs/rapor.md` (Round 2), `docs/rapor_tur3.md` (Round 3). Pre-registration and full validation outputs: `docs/onay3/on-kayit.md`, `docs/onay3/sonuc.md`.

## Summary

In Round 3 the 1 MB neural network (`Model-v3`) had risen to `83.7–84.8%`, `Kural-v2` to `98.0%`, and `Melez-v2` to `98.3%`; however, both the 110M teacher and the 1 MB students took nearly all of their losses on multi-step **`zaman_kosul`** plans (`50–58%`), and gaps remained in the rule baseline for physical-contradiction / unknown-place rejections.

In Round 4 these diagnosed bottlenecks were targeted directly in two lanes, and after all systems were frozen (`docs/onay3/dondurma_tur4.sha256`, 31 files) they were measured on the entirely new, isolated, 100% blind-adjudicated 500-item **`onay3`** set:

1. **Lane A — 1 MB AI Model (`GorevV4`, true `int8`, `< 1 MiB`):**
   - **Blind `onay3` performance:** `Model-v2 BPE` **63.3%** → `Model-v3 BPE/Ek2 int8` **82.7% / 83.7%** → **`Model-v4 BPE/Ek2 int8` 91.0% / 90.8%** (**+8.3 / +7.1 points** over Round 3, **+27.7 points** over Round 2; 95% paired bootstrap CI > 0 for all 6 seeds). On the zero-overlap subset (461 items) **90.1% / 89.9%**.
   - **Bottleneck broken (`zaman_kosul`):** `Model-v3` **42.4%** → **`Model-v4 BPE int8` 78.8% (+36.4 points)**, **`Model-v4 Ek2 int8` 72.7% (+30.3 points)**.
   - **The 1 MB student beat the 110M teacher:** while `BERTurk-v4` (110M, ~440 MB) scored **90.5% PA / 8.0% WE / 10.7% RE** on blind `onay3`, the **1007.9 KB `Model-v4 BPE int8`** achieved **91.0% PA / 5.5% WE / 6.2% RE** and the **993.9 KB `Model-v4 Ek2 int8`** achieved **90.8% PA / 5.8% WE / 0.0% NF** (zero negation flips across all seeds!).
   - **True `int8` budget and quantization loss:** Total weights + scales + tokenizer **`993.94 KB` (Ek2)** and **`1007.86 KB` (BPE)** `< 1 MiB (1,048,576 B)`; the `fp32 → int8` loss is **0.00 points** for BPE and **0.17 points** for Ek2.
   - **9.2 KB character suffix module:** lowered `bozuk_ek` execution from `20.0% → 15.0%` (`10.0%` for BPE, `0.0%` across 3 seeds on the seen `bozuk_ek` test), raised overall `onay3` PA by `+1.8` points, and brought negation flips to zero for Ek2.

2. **Lane B — `Kural-v3` and Safety-Locked `Melez-v3`:**
   - **`Kural-v3` (blind `onay3`):** **`99.0%`** pair accuracy (`198/200` pairs; zero-overlap `98.9%`), **`1.4%`** wrong execution (exactly half of `Kural-v2`'s `2.8%`), **`0.0%`** negation flips, **`3.6%`** execution of gold-reject items (a **58% reduction** from `Kural-v2`'s `8.6%`, a **74% reduction** from `Kural+Sözlük-v1`'s `13.6%`; unknown-place execution **`0.0%`**).
   - **`Melez-v3 Ek2 int8` (safety-locked, τ=0.55, blind `onay3`):** **`99.5%`** pair accuracy (**199/200 pairs**; `100.0%` in 5 of 6 categories, `zaman_kosul` `97.0%`), **`98.5%`** exact structure match, **`1.5%`** wrong execution, **`0.0%`** negation flips, **`4.0%`** reject execution. Compared with the unlocked ablation (`98.7% PA`, `3.1% WE`, `9.5% RE`), the safety lock both increased accuracy and cut dangerous execution by more than half.

## Technical improvements made

| Lane | Component | File | What changed |
|---|---|---|---|
| B | `Kural-v3` | `src/trdronek/taban/kural_v3.py` | Physical/action-family contradiction lock (`in+kalk`, `çift irtifa`, `başlat+durdur`), extended unknown-place/deictic safety lock (`buraya/oraya/şuraya` and out-of-lexicon dative/locative/ablative names), negative `-mAsAnA` (`beklemesene`), `çıkar mısın` stem priority (`KALK`/`HAREKET`), `cm/s` speed unit conversion, ASCII `"uc"` number/tip disambiguation |
| B | `Melez-v3` | `egitim/melez_v3.py` | Combination of the `Kural-v3` safety lock + calibrated threshold (`τ=0.55` Ek2, `τ=0.85` BPE; selected only on seen sets) with the 1 MB `Model-v4 int8` |
| A | `Veri-v4` | `src/trdronek/uret4.py` | 76,200 training + 2,515 development items (100% round-trip); 14 compositional 2–3-step `zaman_kosul` templates (**15/15 action coverage in 14,901 two-step plans**, **1,452 three-step plans**), physical contradiction and extended corrupted-suffix reject examples (16,626 rejects) |
| A | `Mimari-v4` | `src/trdronek/model/ag_v4.py`, `veri_v4.py` | On top of `GorevV3`, a word-final 6-character suffix embedding module (`48×12` + `72×120` zero-initialized projection, `+9,216` params, total `961,616` params, true int8 + tokenizer `993.9–1007.9 KB < 1 MiB`); warm start from the Round 3 6-layer pre-training |
| A | Multi-step training | `egitim/ince_ayar_v4.py`, `tur4.slurm` | `BERTurk-v4` teacher logit distillation + weighting of `2nd/3rd`-step non-none (`1.5×`) and `2:/3:` word labels (`1.5×`) + Step-1 & Step-2 minimal-pair discrimination penalty + SWA + temperature/threshold calibration |

## Round 2 → Round 3 → Round 4 progress summary

### Independent blind `onay3` (500 items / 200 pairs — confirmatory measurement)

| Stage / System | Size | PA | Zero-ovl. PA | `zaman_kosul` | WE | NF | RE |
|---|---|---:|---:|---:|---:|---:|---:|
| Round 2: `Model-v2 BPE` | ~1 MB | 63.3% | 61.9% | 24.2% | 17.7% | 1.3% | 12.1% |
| Round 3: `Model-v3 BPE int8` | 998.5 KB | 82.7% | 81.0% | 42.4% | 8.8% | 1.3% | 6.0% |
| Round 3: `Model-v3 Ek2 int8` | 984.6 KB | 83.7% | 82.1% | 42.4% | 9.3% | 1.9% | 7.1% |
| Round 3: `BERTurk-v3` (110M) | ~440 MB | 85.5% | 84.1% | 39.4% | 10.4% | 0.0% | 8.6% |
| Round 4: `BERTurk-v4` (110M) | ~440 MB | 90.5% | 89.6% | 69.7% | 8.0% | 0.0% | 10.7% |
| **Round 4: `Model-v4 BPE int8`** | **1007.9 KB** | **91.0%** | **90.1%** | **78.8%** | **5.5%** | 1.3% | **6.2%** |
| **Round 4: `Model-v4 Ek2 int8`** | **993.9 KB** | **90.8%** | **89.9%** | 72.7% | **5.8%** | **0.0%** | 8.1% |
| Round 2: `Kural+Sözlük-v1` | — | 93.0% | 92.3% | 84.9% | 5.4% | 0.0% | 13.6% |
| Round 3: `Kural-v2` | — | 98.5% | 98.4% | 97.0% | 2.8% | 0.0% | 8.6% |
| Round 3: `Melez-v2 BPE int8` | Rules + 1 MB | 98.7% | 98.5% | 97.0% | 3.1% | 0.0% | 9.3% |
| **Round 4: `Kural-v3`** | — | **99.0%** | **98.9%** | **97.0%** | **1.4%** | **0.0%** | **3.6%** |
| **Round 4: `Melez-v3 Ek2 int8`** | **Rules + 994 KB** | **99.5%** | **99.5%** | **97.0%** | **1.5%** | **0.0%** | **4.0%** |

### Round 4 summary on seen sets (Pair Accuracy %; `bozuk_ek` execution ↓)

| Set | Kural-v2 | Kural-v3 | Model-v3 Ek2 int8 | Model-v4 Ek2 int8 | Model-v4 BPE int8 | BERTurk-v4 | Melez-v3 Ek2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot test | 99.3 | 99.8 | 99.8 | **100.0** | **100.0** | **100.0** | 99.8 |
| Free-form | 98.0 | **98.0** | 78.0 | 89.3 | 89.8 | 93.3 | **98.0** |
| Noise | 95.3 | 96.0 | 94.9 | 94.1 | 94.3 | 93.8 | **96.4** |
| Long and inverted word order | 98.8 | **100.0** | 87.2 | 93.6 | 95.0 | **100.0** | **100.0** |
| New patterns (`kalip_ayrik`) | 88.9 | 88.9 | 68.5 | 77.1 | 69.8 | **93.9** | 88.9 |
| New words | 87.2 | **88.3** | 75.3 | 75.3 | 74.2 | 87.2 | **88.3** |
| Old `onay` | 91.0 | 94.0 | 84.8 | 91.5 | 93.5 | **98.0** | 94.0 |
| Previous `onay2` | 98.0 | **100.0** | 84.8 | 93.5 | 94.3 | 95.0 | **100.0** |
| Execution on corrupted suffix (↓) | **0.0** | **0.0** | 1.7 | 1.0 | **0.0** | **0.0** | **0.0** |

*Note: The sets above were known during Round 4 development; the confirmatory evaluation is only the table for the entirely unseen `onay3`.*

## Tests and integrity
- All freeze digests (`docs/onay/dondurma.sha256`, `docs/onay2/dondurma_tur3.sha256`, `docs/onay3/dondurma_tur4.sha256`) were verified with `sha256sum -c`; no file from previous rounds was modified.
- The project test suite (`testler/`, 394 unit and integrity tests) passes in full.
