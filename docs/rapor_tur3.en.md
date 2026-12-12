> English translation of [rapor_tur3.md](rapor_tur3.md). The Turkish original is authoritative.

# TR-Dron-Ek Round 3 Summary Report: Performance Gains on Two Tracks

Date: 12 December 2026. Previous report: `docs/rapor.md` (Round 2). Pre-registration and full validation outputs: `docs/onay2/on-kayit.md`, `docs/onay2/sonuc.md`.

## Summary

At the end of Round 2, the 1 MB AI model had stayed in the `60–63%` band on the validation set, the rule baseline had scored `82.5%`, and the ungated hybrid approach had degraded safety (`12.8% → 18.3%` reject execution). In Round 3 **both tracks were developed together**, and after all systems were frozen they were measured on the new 500-item **`onay2`** set, which nobody had seen and which has 100% blind agreement:

1. **Track A — 1 MB AI Model (`GorevV3`, true `int8`, `< 1 MiB`):**
   - `Model-v2` → `Model-v3` (true int8): **65.5% → 83.7% (BPE)** and **63.7% → 84.8% (Ek2) on `onay2`** (a gain of **+18.2 to +21.1 points**; the 95% paired confidence interval is above zero in all three seeds).
   - Also **63.3% → 87.2%** on the seen old `onay` set (+23.9 points, **0.0%** negation flip).
   - Wrong execution halved (`18.1% → 8.2%`), negation flip dropped 5–6× (`3.6% → 0.6%`; **`0.0%`** for thresholded Ek2), and executing what should be rejected dropped 2.3× (`17.0% → 7.0%`).
   - Only **5.2 points** behind the 110M-parameter BERTurk teacher ceiling (`90.0%`); the true **int8** quantization loss is **0.0 points**, and with a total device size of **984.6 KB** (Ek2) / **998.5 KB** (BPE) it is definitively **≤ 1 MiB**.

2. **Track B — Kural-v2 and Safety-Gated Melez-v2:**
   - **Kural-v2** (`onay2`): **`98.0%`** pair accuracy (v1+lexicon `95.5%`, a significant `+2.5`-point gain), **`2.0%`** wrong execution (v1 `4.4%`), **`0.0%`** negation flip, **`6.5%`** reject execution (v1 `13.7%`; **`0.0%`** on corrupted suffixes).
   - **Safety-Gated Melez-v2 (int8)** (`onay2`): **`98.3%`** pair accuracy, **`2.4%`** wrong execution, **`0.0%`** negation flip, **`7.7%`** reject execution. Compared with `Melez-v1` (`96.5% PA`, `23.7% RE`) it is both more accurate and **3.1× safer**; the safety gate prevented 5 points of dangerous execution relative to the ungated ablation (`12.7% RE`).

## Technical improvements made

| Track | Component | File | What changed |
|---|---|---|---|
| B | Kural-v2 | `src/trdronek/taban/kural_v2.py` | Verbal nouns + auxiliary predicates (`-mAk zorunda`, `-mAn gerek/lazım`, `-mAyI unutma/unut`, `-mAyA çalış/başla`, `-dIğIndA`), inverted-sentence window, extended general verb/relation lexicon, vowel-vowel corrupted-unit check, corrupted suffix/root/unknown place safety gate |
| B | Melez-v2 | `egitim/melez_v2.py` | Forbids falling back to the model on a hard safety rejection (`guvenlik_kilidi=True`); hands over to the 1 MB model with a calibrated threshold only for clean but unrecognized verbs/structures |
| A | Veri-v3 | `src/trdronek/uret3.py` | 63,000 training + 2,120 development items (128 patterns, rich natural verbs, 9,000 diverse rejection items with 5 realistic corruption families); 100% round-trip verified |
| A | Mimari-v3 | `src/trdronek/model/ag_v3.py`, `veri_v3.py` | **6 layers / 4 heads** (instead of 4 layers / 2 heads) in the same 1 MiB budget via a compressed embedding (`4096×40 → 120`), 3-step attention pooling, 8 lightweight surface linguistic cues (no verb lexicon), 952,400 parameters in total |
| A | Suffix-focused pre-training | `egitim/onegitim_v3.py` | MLM that masks word-internal/suffix tokens 2.8× more often + a 15% mix of training-domain language (validation loss Ek2 `2.29 → 1.58`) |
| A | Teacher distillation + pair loss | `egitim/ogretmen.py`, `ince_ayar_v3.py` | KL logit distillation from the BERTurk-110M teacher to all heads + minimal-pair discrimination penalty + safety-weighted loss + SWA |
| A | True int8 quantization | `src/trdronek/model/nicem.py` | Per-row symmetric int8 weights + fp16 scale packing, exact device byte accounting (`984.6–998.5 KB < 1 MiB`) and true int8 inference measurement |

## Progress summary on seen sets (Round 2 → Round 3, Pair Accuracy %)

| Set | Kural+Söz-v1 | Kural-v2 | Model-v2 BPE | Model-v3 BPE int8 | Model-v3 Ek2 int8 | BERTurk (110M) | Melez-v2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot test | 93.5 | 99.3 | 78.4 | **100.0** | 99.8 | 99.0 | 99.3 |
| Free-form | 88.7 | **98.0** | 60.9 | 78.7 | 78.0 | 86.7 | **98.0** |
| Noise | 90.3 | 95.3 | 71.0 | 95.0 | 94.9 | 92.5 | **96.1** |
| Long and inverted | 67.9 | **98.8** | 92.5 | 94.4 | 87.2 | 100.0 | **98.8** |
| New patterns | 51.9 | **88.9** | 34.8 | 62.6 | 68.5 | 82.5 | **88.9** |
| New words | 40.0 | **87.2** | 40.2 | 72.7 | 75.3 | 87.2 | **87.2** |
| Old `onay` | 82.5 | 91.0 | 63.3 | 87.2 | 84.8 | 92.5 | **92.0** |
| Execution on corrupted suffix (↓) | 28.8 | **0.0** | 3.6 | 1.9 | 1.7 | **0.0** | **0.0** |
| **New blind `onay2`** | 95.5 | **98.0** | 65.5 | **83.7** | **84.8** | 90.0 | **98.3** |

*Note: The seen sets were known during the development process; the confirmatory measurement is only the independent `onay2` set in the last row.*

## Testing and integrity
- All frozen Round 2 (`docs/onay/dondurma.sha256`) and Round 3 (`docs/onay2/dondurma_tur3.sha256`) digests were verified with `sha256sum -c`.
- The project test suite (`testler/`, old + new unit tests) passes in full.
