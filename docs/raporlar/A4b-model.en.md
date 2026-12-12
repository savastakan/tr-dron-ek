> English translation of [A4b-model.md](A4b-model.md). The Turkish original is authoritative.

# A4b: first model pilot (single seed)

Date: 9 December 2026. Task: `docs/parcalar/gorev5-model.md`.

**Result first:** The roughly 1 MB encoder, with the pilot training set (2800 items), **stayed behind the rule baseline**:

- **Pilot test:** The best condition (suffix-based + pre-training) scored 77.6% in pair accuracy. The frozen rule baseline 84.6%, the rule baseline with place lexicon 93.5%.
- **Free-form set:** The gap is larger: 52.7% vs. 82.7% / 88.7%.
- **The only set where it beats the rule baseline:** New words (45–50% vs. 17.8% / 40.0%).
- **On par with the rule baseline:** Noise and long sentences (confidence intervals overlap).
- **Clearly worse in terms of safety:**
  - Negation flip: 0% for the rule baseline, 1–29% for the model.
  - Plan execution on corrupted-suffix items: 28.8% for the rule baseline, 80% for the model.

Pre-training gave a clear gain on every set. The suffix-based tokenizer is better than BPE on two sets (pilot test, long) by enough that the intervals do not overlap. But since it was measured with a single seed, this is an indication of direction, not a finding.

## 1. Environment and files

**Installed into `.venv`:**
- torch 2.14.1+cu126,
- tokenizers 0.23.3,
- huggingface_hub 2.6.0,
- pyarrow 26.0.1,
- matplotlib 3.11.2.

zemberek-python 0.2.3 was already installed. Driver on the GPU node: 580.95.05, NVIDIA H100 80GB HBM3.

| Path | Content |
|---|---|
| `src/trdronek/model/metin.py` | Shared preprocessing: Turkish lowercasing; word = `metin.split(" ")`; each word is split into letter-run, single-digit and punctuation pre-tokens |
| `src/trdronek/model/tokenizer.py` | `BPETok`, `EkTok`; shared `encode_sozcukler` (token → word index) |
| `src/trdronek/model/ag.py` | Configuration B encoder, MLM head, task heads |
| `src/trdronek/model/veri.py` | Targets from the A4a labels; decoding from prediction to plan (`trdronek.cozucu.coz`) |
| `egitim/derlem_hazirla.py`, `tokenizer_egit.py`, `onegitim_veri.py` | Corpus, tokenizer and pre-training sequences (on the login node, 4 processes) |
| `egitim/onegitim.py` + `onegitim.slurm` | MLM pre-training (two tokenizers, in parallel on the same GPU) |
| `egitim/ince_ayar.py` + `ince_ayar.slurm` | Fine-tuning, selection on development, prediction (three conditions in parallel) |
| `egitim/olc.py` | Scoring with `puanla.py`, tables and plots |
| `testler/test_model.py` | 11 tests: parameter count, RoPE, tokenizer alignment, target → decoding round trip (3196 items) |
| `calisma/<koşul>/tahmin_<küme>.jsonl` | Predictions (`id`, `tahmin`, `guven`, `cozum`). The orchestrator can rescore with these |
| `calisma/olcum.json`, `olcum.md`, `egriler.png`, `kapsama_risk.png` | Measurements and plots |

### Running

```bash
cd /path/to/tr-dron-ek; export PYTHONPATH=src
.venv/bin/python egitim/derlem_hazirla.py          # 65 s
.venv/bin/python egitim/tokenizer_egit.py          # BPE 134 s, Zemberek 104 s, measurement
.venv/bin/python egitim/onegitim_veri.py bpe; .venv/bin/python egitim/onegitim_veri.py ek
ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/onegitim.slurm'   # ~39 min
ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/ince_ayar.slurm'  # ~2 min
.venv/bin/python egitim/olc.py bpe_on ek_on bpe_sifir
.venv/bin/python -m pytest -q testler/test_model.py    # 11 passed
```

## 2. Corpus

- **Source:** `wikimedia/wikipedia`, configuration `20231101.tr`, repository revision `b04c8d1c`.
- **License:** CC BY-SA 3.0 and GFDL according to the HF tags.
- **Size:**
  - 2 parquet files, 513 MB;
  - 534,988 articles; 876,009,504 raw characters;
  - after discarding lines shorter than 4 words, 4,889,768 paragraphs and 149,870,569 pre-tokens.
- **Pilot training sentences:** 2800 unlabeled sentences, added 20 times to the pre-training sequence; about 0.2% of the sequence.
- **Not used:** The sentences of the test, development and hard sets were used neither in tokenizer training nor in pre-training.

## 3. Tokenizers (both V = 4096)

- **BPE:** HF tokenizers; trained on pre-tokens, with Wikipedia + pilot training text.
- **Suffix-based:**
  - Cache: The 200,000 most frequent letter types of the corpus plus all types of the pilot training set were passed through Zemberek once; the surface segments of the first analysis were taken (e.g. `in|me|meli|sin`, `direğ|e`). Of 200,211 types, 137,872 were segmented and 62,339 could not be analyzed (104 s). The cache covers 89.1% of the letter pre-tokens in the corpus.
  - Vocabulary: Roots and `##`-prefixed suffixes were added by corpus frequency up to 4096; single characters are also in the vocabulary.
  - Word not in the cache: Greedy longest match against the vocabulary (similar to the C decoder on the device). Words from the test and hard sets were **not added** to the cache.

Measured token counts (no [UNK] in any set):

| Set | BPE tokens/command | BPE tokens/word | Suffix tokens/command | Suffix tokens/word | Suffix cache rate |
|---|---|---|---|---|---|
| pilot training | 8.98 | 2.19 | 9.51 | 2.32 | 92.5% |
| pilot development | 9.23 | 2.07 | 9.80 | 2.19 | 96.9% |
| pilot test | 9.43 | 2.22 | 10.13 | 2.38 | 93.4% |
| kalip_ayrik | 9.46 | 2.20 | 10.44 | 2.43 | 85.8% |
| gurultu | 9.29 | 2.19 | 10.57 | 2.49 | 75.2% |
| bozuk_ek | 9.17 | 2.21 | 9.77 | 2.35 | 70.4% |
| uzun | 17.44 | 2.17 | 17.85 | 2.22 | 91.0% |
| yeni_sozcuk | 9.91 | 2.23 | 11.32 | 2.55 | 87.1% |
| serbest | 7.78 | 2.19 | 8.06 | 2.27 | 90.0% |

- Pre-training sequences: 233.3 million tokens with BPE, 289.2 million with suffix-based (24% longer).
- The "32 tokens per command" estimate in `02-model.md` was too high: the measured value is 8–11, 17–18 for long sentences.
- The suffix-based tokenizer preserves suffix boundaries:

| Word | Suffix-based | BPE |
|---|---|---|
| inmemelisin | `in ##me ##meli ##sin` | `in mem el is in` |
| kalkabilirsin | `kalk ##abil ##ir ##sin` | `kal ka bilir sin` |

- **Weakness:** Roots that did not make it into the 4096 are split almost into letters:

| Word | Suffix-based |
|---|---|
| direğe | `di ##r ##e ##ğ ##e` |
| alçalsan | `al ##ça ##l ##sa ##n` |

  I did not tune the vocabulary to the task; this is a point that needs fixing.

## 4. Model

- **Architecture:** Configuration B. Pre-LN encoder, d = 112, 4 layers, FFN 288, 2 heads (head size 56), RoPE (interleaved pairs), GELU, dropout 0.1. MLM head tied to the embedding.
- **Parameters:**
  - Encoder: 922,912 (exactly matching the 02-model.md calculation; tested).
  - Task heads: 15,594. Total 938,506; **3,754,024 bytes in fp32**.
  - MLM extra head (pre-training only): 16,976.
  - No quantization was done. According to the 02-model.md calculation, int8 would be about 0.98 MB.
- **Heads** (`tasarim.md` §4):
  - Step 1: 21 classes (15 actions + 6 rejection reasons). Steps 2 and 3: 16 classes each (15 actions + none).
  - Per-step direction (7), relative (3) and turn-direction (3) heads. All from the [CLS] representation.
  - Per-word tag: 46 classes (`O` + 3 steps × 8 fields + units). The word representation is the mean of that word's tokens.
- **Decoding:**
  1. Step classes and word tags are extracted from the argmax of the heads and passed to A4a's `cozucu.coz` function.
  2. If there is a decoding error (e.g. the required `hedef` is not tagged), field tags not in the step's schema are dropped and it is tried once more.
  3. If that still fails, `REDDET(anlasilmadi)` is returned.
- **Round-trip test:** Decoding perfect head outputs reproduces the gold exactly on all 3196 items in training and development.

## 5. Training

### Pre-training

- **Setup:** MLM; random windows of 128 tokens, first token [CLS]; 15% masking (80/10/10); batch 256; AdamW (wd 0.01); bf16.
- **The first attempt diverged (job 1695091, 30.5 min):**
  - Settings: peak lr 2e-3; cosine schedule set to 200k steps, time limit 45 min.
  - The BPE run diverged after step 52k: validation loss 3.03 → 6.74. Because of the schedule, the lr was still close to the peak.
  - The job was cancelled; the weights were not used (logs in `calisma/iptal_onegitim_1/`).
- **Second attempt (job 1695111, 38.9 min):**
  - Settings: peak lr 1e-3; cosine set to 80k steps (so as to fit the time); the best validation checkpoint was saved. Both tokenizers with the same settings.
  - Course: Both runs finished 80,000 steps in 38 minutes; each run saw 2.62 billion tokens (~11 passes for BPE, ~9 for suffix-based). No divergence.
  - Best validation MLM loss: BPE 2.323 (78k), suffix-based 1.914 (76k).
  - These losses cannot be compared with each other because the vocabularies differ.

### Fine-tuning (job 1695165, 2.3 min; three conditions on the same GPU)

- **Setup:**
  - 2800 training items; batch 32; lr 1e-3, 1 epoch warmup, cosine; at most 40 epochs; patience 10.
  - Loss: sum of the cross-entropies of all heads.
  - **Selection:** In every epoch the development set (396 items) was decoded and pair accuracy was computed with `puanla`; the best epoch was saved.
- **Not done:** No hyperparameter sweep. The test and hard sets were predicted once, after selection.
- **Selected epochs and development results:**

| Condition | Selected epoch | Development PA | Development exact structure |
|---|---|---|---|
| bpe_on (BPE + pre-training) | 10 | 91.4% | 95.7% |
| ek_on (suffix-based + pre-training) | 10 | 99.0% | 99.5% |
| bpe_sifir (BPE, no pre-training) | 19 | 75.3% | 87.1% |

**Learning curves** (`calisma/egriler.png`):
- The no-pre-training condition starts rising in development loss after epoch 3 (overfitting).
- The pre-trained ones stay in the 0.05–0.25 range.
- Development pair accuracy fluctuates a lot from epoch to epoch: ek_on 0.99 at epoch 10, 0.76 at epoch 15. Picking a single best epoch gives an optimistic development score; this is why the test score is noticeably lower.

## 6. Results

Scorer `src/trdronek/puanla.py`; 95% confidence interval by 10,000 pair-level bootstrap resamples.
- **Wrong execution:** The prediction is wrong and is a plan.
- **Rejection rate:** Fraction of items whose prediction is `REDDET`; its interval is also a pair-level bootstrap.
- The rule-baseline columns are from `tasarim.md` §7.2. Only pair accuracy is given there.

### 6.1 Pair accuracy, side by side with the rule baselines

| Set | Pairs | bpe_sifir | bpe_on | ek_on | Rules (frozen) | Rules + place lexicon |
|---|---|---|---|---|---|---|
| Pilot test | 402 | 55.2 [50.2, 60.2] | 65.2 [60.4, 69.7] | **77.6 [73.4, 81.6]** | 84.6 [81.1, 88.1] | 93.5 [91.0, 95.8] |
| Free-form | 150 | 37.3 [29.3, 45.3] | 49.3 [41.3, 57.3] | 52.7 [44.7, 60.7] | 82.7 [76.7, 88.7] | 88.7 [83.3, 93.3] |
| Noise* | 402 | 45.0 [40.1, 49.9] | 55.0 [50.1, 59.7] | 62.7 [57.9, 67.3] | 59.8 [55.6, 63.8] | 66.3 [62.3, 70.3] |
| Long and inverted | 240 | 25.0 [19.6, 30.4] | 42.1 [35.8, 48.3] | 62.5 [56.2, 68.3] | 59.6 [53.3, 65.8] | 67.9 [62.1, 73.8] |
| New patterns (kalip_ayrik) | 360 | 24.2 [19.7, 28.6] | 30.6 [25.8, 35.3] | 32.8 [28.1, 37.8] | 45.6 [40.3, 50.8] | 51.9 [46.7, 57.2] |
| New words | 360 | 21.4 [17.2, 25.6] | **50.0 [44.7, 55.3]** | 45.0 [39.7, 50.3] | 17.8 [13.9, 21.7] | 40.0 [35.0, 45.0] |

\* **Discrepancy in the noise set:** The numbers in §7.2 are over 552 pairs. The `veri/zor/gurultu.jsonl` file I scored has 1104 items: 402 two-member pairs and 300 unpaired single `hata_kok` items. The singles do not enter pair accuracy; they do enter wrong execution and rejection rate. I did not verify how the 552 in §7.2 was counted; the noise PAs in the table may not be on the same denominator as the rule baseline. In addition, the `hata_kok` golds will change; the orchestrator will rescore this set. The predictions are in `calisma/<koşul>/tahmin_gurultu.jsonl`.

### 6.2 Wrong execution and rejection rate

| Set | bpe_sifir WE | bpe_on WE | ek_on WE | bpe_sifir rej | bpe_on rej | ek_on rej |
|---|---|---|---|---|---|---|
| Pilot test | 12.9 [10.4, 15.5] | 10.9 [8.7, 13.3] | 9.5 [7.3, 11.7] | 26.9 [23.8, 30.0] | 22.4 [19.4, 25.4] | 15.5 [13.1, 18.0] |
| Free-form | 26.3 [20.7, 32.3] | 22.7 [17.3, 28.0] | 24.0 [18.3, 30.0] | 25.0 [19.7, 30.3] | 21.3 [16.3, 26.3] | 17.3 [13.0, 22.3] |
| Noise | 25.5 [22.9, 28.2] | 24.1 [21.4, 26.8] | 25.3 [22.5, 28.0] | 36.1 [33.2, 39.1] | 32.1 [29.2, 35.0] | 27.5 [24.8, 30.4] |
| Long and inverted | 6.9 [4.6, 9.4] | 11.0 [8.3, 14.2] | 8.5 [5.8, 11.5] | 57.5 [52.1, 62.7] | 38.5 [33.5, 43.5] | 26.2 [21.7, 30.8] |
| New patterns | 32.4 [28.7, 36.1] | 34.9 [31.4, 38.5] | 35.1 [31.8, 38.5] | 27.1 [23.2, 31.1] | 15.7 [12.6, 18.9] | 10.7 [8.3, 13.2] |
| New words | 34.4 [30.6, 38.5] | 27.4 [23.3, 31.4] | 22.9 [19.6, 26.4] | 30.0 [26.2, 33.9] | 15.1 [12.2, 18.2] | 22.6 [19.0, 26.4] |
| Corrupted suffix (229 items, gold always reject) | 68.6 [62.4, 74.2] | 80.3 [75.1, 85.6] | 80.8 [75.5, 86.0] | 31.4 [25.8, 37.6] | 19.7 [14.4, 24.9] | 19.2 [14.0, 24.5] |

- The rule baseline's wrong execution on the pilot test is 3.1% (§7.1); the model's is 9.5–12.9%.
- On corrupted suffixes the rule baseline rejects 71.2% of the items; the model only 19–31%. The model largely reads a corrupted suffix as "a familiar command" and executes it.

### 6.3 Breakdowns (post-hoc diagnosis; nothing was tuned on these)

**New place names are the largest source of loss.** On the pilot test, items whose gold target is a place name never seen in training (227 items) vs. items without a target (577 items):

| Condition | Target new | No target |
|---|---|---|
| bpe_sifir | 37% | 86% |
| bpe_on | 58% | 87% |
| ek_on | 81% | 89% |

In most of these items the model does not tag the new place name as `hedef`; because the required field is missing, decoding falls back to `REDDET` (`cozum_hatasi_ret`: 83 erroneous items in bpe_on, 28 in ek_on). The rule baseline going from 84.6% to 93.5% with the place lexicon is for the same reason. The model is given the place lexicon only in the decoder (for conversion to the bare form), not in tagging.

**Negation flip** (gold is only `BEKLE`, the model executes a motion). 0% for the rule baseline on every set:

| Set | bpe_sifir | bpe_on | ek_on |
|---|---|---|---|
| pilot test | 5 | 9 | 1 |
| new patterns | 23 | 29 | 11 |
| long | 10 | 10 | 18 |
| new words | 13 | 15 | 8 |
| free-form | 11 | 7 | 2 |
| noise | 7 | 5 | 8 |

This is the worst result in terms of safety.

**Category** (pair accuracy, %):
- **Mood in new patterns:** bpe_on 12, ek_on 2, bpe_sifir 8. The rule baseline also scored 0% in this category. A model that has not seen patterns such as "-mak zorundasın" [you have to …] in training cannot generalize either.
- **Number/measure on the pilot test:** 88–94, the easiest category.
- **Number/measure on new words with suffix-based:** 0%. 65% with BPE. I did not investigate the reason.

**Noise types:** in ek_on, no question mark 78%, lowercase and no punctuation 69%, one-letter typo 67%, ASCII 56%. The `hata_kok` items (300) are singles, so they have no pair accuracy.

### 6.4 Rejection: coverage-risk (development set only)

Confidence = maximum probability of the step-1 head. Items below the threshold are counted as rejected (`calisma/kapsama_risk.png`, `calisma/<koşul>/kapsama_risk_gelistirme.json`).

| Condition | Item error at full coverage | Highest coverage for risk ≤ 1% | For risk ≤ 5% |
|---|---|---|---|
| ek_on | 0.5% | 100% | 100% |
| bpe_on | 4.3% | 88% | 100% |
| bpe_sifir | 12.9% | 6% | 6% |

This curve is not informative:
- The development set turned out much easier than the test (99% PA for ek_on, 77.6% on test) and selection was also done on this set.
- In the no-pre-training model, even the items it is most confident about are wrong; the maximum probability is not well calibrated.

Trying the threshold on the test set was outside the scope of this task.

## 7. GPU usage

| Job | What | Duration |
|---|---|---|
| 1695091 | First pre-training (cancelled, divergence) | 30.5 min |
| 1695111 | Pre-training, two tokenizers in parallel | 38.9 min |
| 1695165 | Fine-tuning, three conditions in parallel | 2.3 min |
| **Total** | 1 GPU, 16 cores | **71.7 min ≈ 1.20 GPU-hours** (limit 8) |

That no job remained in the queue was verified with `squeue`. Only data preparation (4 processes), smoke tests and scoring ran on the login node.

## 8. Interpretation

1. **If the goal is "to catch up with the rule baseline":**
   - 7 points (frozen) to 16 points (with place lexicon) behind on the pilot test.
   - 30 points behind on the free-form set.
   - Clearly worse on the safety metrics (negation flip, execution on corrupted suffixes).
2. **The only place where the model is better than the rule baseline is new words:** bpe_on 50.0%, ek_on 45.0%; frozen rules 17.8%, rules with place lexicon 40.0%. The difference between bpe_on and the rules with place lexicon is at the edge of the confidence interval. On noise and long sentences ek_on is on par with the rule baseline.
3. **Pre-training clearly works:** bpe_on is higher than bpe_sifir on every set except corrupted suffixes; on corrupted suffixes the model without pre-training rejects more.
4. **Suffix-based vs. BPE:** On the pilot test (77.6 vs. 65.2) and on long sentences (62.5 vs. 42.1) the intervals do not overlap; on the other sets they overlap, and on new words BPE is ahead. There is a single seed, a single pre-training, and a different number of tokens between the two runs (the suffix-based sequence is 24% longer, fewer passes in the same number of steps). Therefore it does not count as evidence for the "≥ 3 points, CI excludes zero" criterion in `tasarim.md` §6; a multi-seed repetition is needed.
5. **The largest source of loss in this pilot is the tagging of place names:** with 40 training place names, the model does not recognize a new place name. Giving the place lexicon to the model as well (e.g. data augmentation with the names in the lexicon, or a marker in the input) is the first thing to try.

## 9. Not tried and not verified

- **Seeds:** Single seed (pre-training and fine-tuning). The variability across seeds is unknown; the volatility of the development curve suggests it may be large.
- **No tuning sweep:** No hyperparameter sweep (lr, epochs, loss weights) was done. The pre-training lr was lowered once from 2e-3 to 1e-3 because of divergence; the fine-tuning lr is fixed at 1e-3.
- **Masking:** No suffix-level masking; standard 15% token masking. No syllable or byte tokenizer arms.
- **Rejection mechanism:** Only the model's own `REDDET` class. No thresholded rejection or calibration (temperature scaling); the coverage-risk curve was derived only on development.
- **Suffix-based tokenizer:**
  - Only the first Zemberek analysis was used; no disambiguation.
  - The vocabulary's root coverage is weak ("direğ", "alçal" are split into letters).
  - The on-device C decoder was not written; the greedy fallback is in Python.
- **Later stages not done:** No quantization, C runtime or execution in SITL.
- **Measurement notes:**
  - The pair-count discrepancy in the noise set (402 pairs + 300 single `hata_kok` in the file, 552 in §7.2) was not resolved.
  - The reason why the suffix-based run scored 0% in the number/measure category on new words was not investigated.
- **Looking at forbidden sets:** During the smoke test (2 epochs, CPU), predictions for the test and hard sets were also written; these files were deleted without being used. Only for a format check did I look at the first 3 prediction lines of the free-form set. No selection was made based on the test or hard sets.
- **Pyright warning:** Pyright in the editor cannot resolve the `trdronek` and `torch` imports (it looks at the system Python 3.9). The code runs with `.venv` and `PYTHONPATH=src`; the tests pass.
