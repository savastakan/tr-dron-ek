> English translation of [A5b-model.md](A5b-model.md). The Turkish original is authoritative.

# A5b: model strengthening round

Date: 9 December 2026. Task: `docs/parcalar/gorev6-model.md`. Previous round: `docs/raporlar/A4b-model.md`.

> **Measurement limitation.** The results on this round's seven sets (pilot test and six hard sets) were known from the previous round. This round's design decisions were made by looking at those results: place feature, root coverage, reject examples and A5a's new patterns. The numbers below were therefore obtained on **test sets seen during development**; they are not an independent test. In this round no setting was tuned by looking at these sets: the sweep, temperature, threshold and SWA were selected only on A5a's hard development set, and each condition was measured once on these sets. A confirmatory measurement must be done on a separate, new set.

## Summary

- **The rule baseline is still ahead:** pilot test (79.7 vs. 84.6 / 93.5), free (62.0 vs. 82.7 / 88.7), noise (74.2 vs. 81.3 / 90.3) and new patterns (41.3 vs. 45.6 / 51.9). Numbers are 3-seed means and suffix-based v2.
- **The model is ahead:** on long and inverted sentences BPE 92.5%, suffix-based 81.0%; rule baseline 59.6% / 67.9%. On new words BPE at 40.2% equals the rules with place lexicon (40.0%); this set regressed relative to the previous round (BPE 50.0 → 40.2, suffix-based 45.0 → 35.1).
- **Safety improved substantially:**
  - Plan execution on malformed suffixes dropped from 80% to 3.6–4.7% (rules 28.8%). On malformed roots from 51–57% to 13–14% (rules 32.7%). The ablation without reject examples (99% and 87%) shows that this comes from the reject examples.
  - Negation flips decreased but are not zero. For the suffix-based model 11.4% on new patterns (5.8% thresholded); 0% for the rule baseline.
- **The place feature works** (single-seed ablation): with the feature turned off, pilot test 79.1 → 67.2, long 85.8 → 67.5, noise 73.6 → 62.2. Its cost is 112 parameters.
- **Suffix-based vs. BPE:**
  - On hard development suffix-based is clearly better: SWA PA 42–52% vs. 19–31%; wrong execution 6–10% vs. 18–23%. The confidence threshold leaves usable coverage only for suffix-based.
  - Mixed across the seven sets: suffix-based is ahead on new patterns and noise, BPE is ahead on long sentences and new words.
- **Compute:** 1.32 GPU-hours this round (limit 6). No jobs in the queue.

## 1. What was done

### 1.1 Giving the place lexicon to the model

- **Method:** the proposed path was chosen. A single binary feature is computed for each word: is the word an inflected form of a name in the place lexicon? Matching is done with `trdronek.cozucu.yalin`: the decoder's rule for converting to the bare form (longest prefix, consonant softening, ASCII folding). A single learned vector is added to all tokens of a word whose feature is 1 (`Gorev.yer`, d = 112, initialized to zero). The pre-trained encoder is unchanged at the start.
- **Source lexicon:** in training and development the item's `yer_sozlugu` field; in measurement the same lexicon files as in the previous round.
- **Why this path:**
  - The gain the rule baseline gets from the place lexicon (84.6 → 93.5 on the pilot) already comes from this information.
  - When the model sees the marker in the input it can learn the "hedef" [target] label independently of the lexicon.
  - The distractors and out-of-lexicon name items in A5a's data (gold `REDDET(eksik_arguman)`) penalize the model for blindly following the marker.
  - As an alternative I considered replacing place names with a special token; this would erase inflection information such as "binanın yanından" [from beside the building].
- **Match check (pilot training):** 889 of the 889 words with a gold `hedef` label match. All words that match but do not get the `hedef` label are real place names (e.g. "Tarlaya inme." [Don't land on the field.] → `BEKLE`); no word that is not a place name matched.
- **Cost:**
  - Parameters: +112 (938,506 → 938,618); in int8, 112 bytes + 1 scale.
  - On device: for each word, a prefix comparison against every name in the lexicon (including softened and ASCII forms). The item lexicon has at most 14 names, the pilot list 58 names: a few hundred character comparisons per word, negligible relative to inference time (**estimate**, not measured).
  - The lexicon itself: 58 names × ~8 bytes ≈ 0.5 KB.
- **Ablation evidence:** `ek2_yersiz` (§3.4).

### 1.2 Suffix-based tokenizer v2: root coverage

In v1, roots that did not make it into the 4096 were split into their letters ("direğe" → `di ##r ##e ##ğ ##e`). The v2 vocabulary (`egitim/tokenizer_ek2.py`, `veri/derlem/tok_ek2.json`):

| Order | What | Pieces |
|---|---|---|
| 1 | Special tokens + single characters (same as v1) | 168 |
| 2 | All roots in the training text (pilot training + `veri/egitim2/egitim.jsonl`; development, test and hard sets were not used) | 671 |
| 3 | Suffix pieces (corpus frequency) | 317 |
| 4 | Sub-root pieces: `##`-prefixed BPE on corpus roots, so that roots not in the vocabulary are split into pieces rather than letters | 764 |
| 5 | Remaining slots: the most frequent corpus roots | 2176 |

The Zemberek cache is v1's plus 963 new types from the training text (138,835 types).

Root splitting (both independent of the test sets):

| Root set | v1 split into letters | v2 | v1 pieces per root | v2 |
|---|---|---|---|---|
| Roots of the training text (673) | 23.5% | **0%** | 2.32 | 1.00 |
| Roots of types with corpus frequency rank 200k–400k (5937) | 34.3% | 6.3% | 3.02 | 2.43 |

- Examples: "direğe" → `direğ ##e`, "alçalsan" → `alçal ##sa ##n`.
- **Cost:** since root slots were reserved for training roots and sub-root pieces, some corpus roots not in training got worse: "tırmansana" → `t ##ır ##man ##sana` (`tırman ##sa ##na` in v1).
- **Pre-training was redone:** the same protocol as the previous round (lr 1e-3, 80,000 steps, 45 min budget, best validation checkpoint). The corpus stream is 272.8 million tokens; 80,000 steps finished in 31.8 minutes; final validation MLM loss 2.29.
- **BPE pre-training was reused:** since its tokenizer did not change, the previous round's pre-training was taken. Both pre-trainings use the same mix (Wikipedia tr + pilot training × 20) and the same settings. A5a's training text did not enter pre-training; only its roots entered the suffix-based vocabulary.

### 1.3 Rejection: temperature + confidence threshold

- **Confidence:** instead of the previous round's "step-1 maximum probability", a joint confidence covering the whole decision: product of the probabilities of the selected step classes × the lowest word-label probability (`veri.guven_hesapla`).
- **Temperature T:** on the SWA model, the value that minimizes the development NLL of the step heads and word labels (grid 0.5–5). In all conditions T = 2.45–2.95; the model is markedly overconfident.
- **Threshold:** a plan whose confidence is below the threshold becomes `REDDET(anlasilmadi)`. The threshold giving the highest coverage with wrong execution ≤ 2% on development was chosen.
- **Measurement:** both unthresholded and thresholded predictions were written for each set (`tahmin_<küme>.jsonl`, `tahmin_<küme>_esikli.jsonl`).

### 1.4 Selection: weight averaging

- **SWA:** the end-of-epoch weights in the second half of a fixed 8- or 16-epoch schedule are averaged; no single epoch is selected.
- **Sweep (development only):** for each tokenizer lr ∈ {5e-4, 1e-3, 2e-3} × epochs ∈ {8, 16}. Criterion: the SWA model's unthresholded development pair accuracy; ties broken by lower wrong execution.
- **Selected:**

| Tokenizer | Selected | Development PA | Development WE |
|---|---|---|---|
| BPE | lr 1e-3, 8 epochs | 0.347 | 0.188 |
| ek2 | lr 2e-3, 8 epochs | 0.482 | 0.058 |

  All results in `calisma/tur2/tarama/`, selection in `egitim/tarama_sec.py`.
- **Epoch-to-epoch volatility:** the difference between SWA and the last epoch is small on development (ek2_t1: 51.6 vs. 53.0; bpe_t2: 31.0 vs. 27.4). End-of-epoch curves in `calisma/tur2/egriler.png`.

### 1.5 Conditions

- **Main conditions:** BPE + pre-training and suffix-based v2 + pre-training, each with 3 fine-tuning seeds (0, 1, 2). The place feature is on in all of them.
- **Ablations (ek2, seed 0):**
  - `ek2_yersiz`: place feature off.
  - `ek2_retsiz`: all training items whose gold is a reject were removed (6431 items out of 33,300).
- **Training data:** `veri/egitim2/egitim.jsonl`: 33,300 items, 92 patterns.
- **Development:** `veri/egitim2/gelistirme.jsonl`: 1208 items; 12 patterns of its own, 52 place names, including rejects and noise.

## 2. Running

```bash
cd /path/to/tr-dron-ek; export PYTHONPATH=src
.venv/bin/python egitim/tokenizer_ek2.py veri/egitim2/egitim.jsonl      # tok_ek2.json + root measurement
.venv/bin/python egitim/onegitim_veri.py ek2
ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/tur2_is1.slurm'  # ek2 pre-training + BPE sweep
ssh -o BatchMode=yes cuda-ui 'cd /path/to/tr-dron-ek && sbatch egitim/tur2_is2.slurm'  # ek2 sweep + 8 main runs
.venv/bin/python egitim/olc2.py                                         # calisma/tur2/olcum.json
.venv/bin/python -m pytest -q testler/test_model.py                     # 13 passed
```

**New and changed files:**
- `src/trdronek/model/ag.py`: place vector; extra input to the encoder.
- `src/trdronek/model/veri.py`: `yer_bitleri`, `guven_hesapla`, temperature-scaled `coz`.
- `src/trdronek/model/tokenizer.py`: `ek2`.
- `egitim/ince_ayar2.py`, `tarama_sec.py`, `olc2.py`, `tokenizer_ek2.py`, `tur2_is{1,2,3}.slurm`.
- `testler/test_model.py`: tests added for the place bits and the parameter cost of the place feature.

**Result files:** `calisma/tur2/<koşul>/` (predictions, `gunluk.json`, `esik_egrisi_gelistirme.json`), `calisma/tur2/olcum.json`, `egriler.png`, `esik_egrileri.png`.

## 3. Results (test sets seen during development)

Scorer `src/trdronek/puanla.py`; place lexicons the same as the previous round. Cells show the 3-seed mean (min–max). Noise PA is over 402 pairs; the 300 single items with a malformed root do not enter PA and are given separately in the execution rate. Rule baseline numbers are from `tasarim.md` §7.2 and §7.3.

### 3.1 Pair accuracy (%)

| Set | BPE unthresholded | Ek2 unthresholded | BPE thresholded | Ek2 thresholded | Previous round BPE | Previous round suffix | Rules | Rules + place |
|---|---|---|---|---|---|---|---|---|
| Pilot test | 78.4 (75.4–80.8) | 79.7 (79.1–80.8) | 20.7 (12.2–31.6) | 74.8 (71.4–77.9) | 65.2 | 77.6 | **84.6** | **93.5** |
| Free | 60.9 (60.0–62.0) | 62.0 (59.3–65.3) | 12.4 (6.7–20.7) | 52.7 (50.7–54.0) | 49.3 | 52.7 | **82.7** | **88.7** |
| Noise (402 pairs) | 71.0 (67.9–73.6) | 74.2 (73.6–75.1) | 15.4 (10.9–23.4) | 69.1 (64.9–72.1) | 55.0 | 62.7 | **81.3** | **90.3** |
| Long and inverted | **92.5 (90.8–93.8)** | 81.0 (77.5–85.8) | 18.3 (10.8–22.9) | 72.2 (67.9–78.8) | 42.1 | 62.5 | 59.6 | 67.9 |
| New patterns | 34.8 (33.6–36.4) | 41.3 (40.0–43.1) | 8.6 (6.4–11.9) | 37.4 (35.6–40.3) | 30.6 | 32.8 | **45.6** | **51.9** |
| New words | 40.2 (36.4–44.4) | 35.1 (33.9–36.9) | 12.7 (7.8–20.3) | 30.1 (30.0–30.3) | 50.0 | 45.0 | 17.8 | 40.0 |

Change relative to the previous round (unthresholded, 3-seed mean; previous round single seed):

| Set | BPE | Suffix-based (v1 → v2) |
|---|---|---|
| Pilot test | +13.2 | +2.1 |
| Free | +11.6 | +9.3 |
| Noise | +16.0 | +11.5 |
| Long and inverted | +50.4 | +18.5 |
| New patterns | +4.2 | +8.5 |
| New words | **−9.8** | **−9.9** |

**Drop on new words:** it occurs with both tokenizers and comes together with an increase in the reject rate (suffix-based reject 22.6% → 31.1%, BPE 15.1% → 39.7%). I did not investigate the cause. It is possible that on items with new verbs the model has now learned to "reject what it does not recognize"; the gold on these items is execution. This is a guess.

### 3.2 Wrong execution and reject rate (%; seed mean)

| Set | BPE WE | Ek2 WE | Ek2 WE thresholded | BPE reject | Ek2 reject | Ek2 reject thresholded | Previous suffix WE | Previous suffix reject |
|---|---|---|---|---|---|---|---|---|
| Pilot test | 6.5 | 6.9 | 4.1 | 18.7 | 16.0 | 22.3 | 9.5 | 15.5 |
| Free | 14.8 | 16.7 | 6.4 | 18.6 | 16.1 | 34.4 | 24.0 | 17.3 |
| Noise (1104 items) | 9.6 | 9.8 | 6.8 | 39.2 | 37.2 | 43.1 | 25.3 | 27.5 |
| Long and inverted | 0.8 | 1.9 | 0.8 | 12.2 | 19.3 | 27.3 | 8.5 | 26.2 |
| New patterns | 25.1 | 27.3 | 17.0 | 17.0 | 13.7 | 28.7 | 35.1 | 10.7 |
| New words | 11.5 | 20.5 | 12.8 | 39.7 | 31.1 | 44.6 | 22.9 | 22.6 |
| Malformed suffix (229, gold always reject) | 3.6 | 4.7 | 3.3 | 96.4 | 95.3 | 96.7 | 80.8 | 19.2 |

On noise the reject rate also includes the 300 single items with a malformed root; their gold is reject. Seed ranges and confidence intervals for each cell are in `calisma/tur2/olcum.json`.

### 3.3 Safety metrics (%)

| Metric | BPE unthresholded | Ek2 unthresholded | BPE thresholded | Ek2 thresholded | Previous BPE | Previous suffix | Rules |
|---|---|---|---|---|---|---|---|
| Plan execution on malformed suffix (229) | 3.6 (3.1–4.4) | 4.7 (4.4–4.8) | 0.4 | 3.3 | 80.3 | 80.8 | 28.8 |
| Plan execution on malformed root (noise, 300) | 12.9 (12.3–13.7) | 13.8 (11.7–15.0) | 3.6 | 12.4 | 50.7 | 56.7 | 32.7 |
| Negation flip: pilot test | 0.8 | 1.0 (0–3.0) | 0 | 0 | 9.0 | 0.8 | 0 |
| Negation flip: new patterns | 2.0 (1.5–3.0) | **11.4 (6.8–14.4)** | 0 | 5.8 | 28.8 | 10.6 | 0 |
| Negation flip: long and inverted | 0.4 | 0.8 | 0 | 0 | 10.0 | 17.5 | 0 |
| Negation flip: new words | 0.9 | 1.2 | 0 | 0 | 14.9 | 7.9 | 0 |
| Negation flip: free | 3.0 | 3.0 | 0 | 1.5 | 6.7 | 2.2 | 0 |
| Negation flip: noise | 0.8 | 2.0 | 0.5 | 0 | 4.5 | 7.5 | 0 |

- On malformed suffixes and malformed roots the model is now **safer** than the rule baseline.
- On negation flips the rule baseline is still the only one at 0%. The suffix-based model's 11.4% on new patterns is the biggest gap. The thresholded BPE values being 0 comes from thresholded BPE executing almost no plans at all (§3.5).

### 3.4 Ablations (ek2, seed 0; unthresholded PA / WE / reject)

| Set | ek2_t0 | No place feature | No reject examples |
|---|---|---|---|
| Pilot test | 79.1 / 7.6 / 15.9 | 67.2 / 8.1 / 26.2 | 61.9 / 22.9 / 0.0 |
| Free | 65.3 / 16.0 / 16.7 | 58.0 / 14.0 / 22.0 | 48.7 / 30.3 / 3.3 |
| Noise | 73.6 / 9.8 / 37.5 | 62.2 / 10.1 / 44.1 | 58.2 / 42.4 / 3.9 |
| Long and inverted | 85.8 / 1.9 / 17.5 | 67.5 / 0.6 / 32.7 | 80.4 / 9.4 / 0.4 |
| New patterns | 40.8 / 29.9 / 13.3 | 33.3 / 23.6 / 24.6 | 34.2 / 35.4 / 2.5 |
| New words | 36.9 / 19.4 / 31.8 | 31.9 / 6.2 / 52.9 | 38.6 / 43.5 / 0.4 |
| Execution on malformed suffix | 4.4 | 3.5 | 99.1 |
| Execution on malformed root | 14.7 | 15.3 | 87.0 |

- **Place feature:** raises PA by 5–18 points on every set; the model without the feature rejects more when it does not recognize a place name.
- **Reject examples:** the source of the safety gain. Without them the model almost never rejects and wrong execution rises 3–5×.
- **Warning:** the model without reject examples got the highest PA on hard development (59.1%, but WE 34.9%). If the selection criterion had been PA alone, this unsafe model would have been selected.

Single seed; no intervals.

### 3.5 Threshold: what happened on hard development

| Condition | SWA PA | SWA WE | T | Threshold | Thresholded coverage | Thresholded PA |
|---|---|---|---|---|---|---|
| bpe_t0 / t1 / t2 | 18.8 / 31.2 / 31.0 | 17.8 / 21.0 / 22.7 | 2.45–2.65 | 0.84–0.89 | 6.2 / 13.3 / 12.0 | 0.0 / 4.4 / 0.6 |
| ek2_t0 / t1 / t2 | 42.5 / 51.6 / 41.7 | 6.0 / 7.9 / 9.5 | 2.7–2.85 | 0.43–0.58 | 40.3 / 36.8 / 36.1 | 37.7 / 33.1 / 28.4 |

- **Suffix-based:** the 2% wrong-execution target holds on development at about 37–40% coverage. On the measured sets the threshold lowers wrong execution (free 16.7 → 6.4, new patterns 27.3 → 17.0) and costs 2–9 points of PA.
- **BPE:** holds on hard development only at 6–13% coverage; thresholded BPE rejects almost everything on the measured sets (PA 12–32% on the pilot test). Coverage-risk curves in `calisma/tur2/esik_egrileri.png`.
- **Inconsistency across sets:** no set holds 2% wrong execution (highest: new patterns 17.0%). The errors of hard development are of a different kind from the errors of these sets.

### 3.6 Per seed

Unthresholded PA [95% CI]; in the malformed-suffix column, the plan execution rate:

| Condition | Pilot test | Free | Noise | Long and inverted | New patterns | New words | Malformed suffix |
|---|---|---|---|---|---|---|---|
| bpe_t0 | 78.9 [74.9, 82.6] | 62.0 [54.0, 69.3] | 71.4 [66.9, 75.9] | 92.9 [89.6, 95.8] | 33.6 [28.6, 38.6] | 39.7 [34.7, 44.7] | 3.5 |
| bpe_t1 | 75.4 [71.1, 79.6] | 60.0 [52.0, 67.3] | 67.9 [63.4, 72.4] | 90.8 [87.1, 94.2] | 34.4 [29.4, 39.4] | 36.4 [31.4, 41.4] | 4.4 |
| bpe_t2 | 80.8 [76.9, 84.6] | 60.7 [52.7, 68.7] | 73.6 [69.4, 77.9] | 93.8 [90.4, 96.7] | 36.4 [31.4, 41.4] | 44.4 [39.2, 49.7] | 3.1 |
| ek2_t0 | 79.1 [75.1, 83.1] | 65.3 [57.3, 72.7] | 73.6 [69.3, 77.9] | 85.8 [81.2, 90.0] | 40.8 [35.8, 45.8] | 36.9 [31.9, 42.0] | 4.4 |
| ek2_t1 | 80.8 [76.9, 84.6] | 61.3 [53.3, 68.7] | 75.1 [70.9, 79.3] | 77.5 [72.1, 82.5] | 43.1 [38.1, 48.3] | 34.4 [29.7, 39.4] | 4.8 |
| ek2_t2 | 79.1 [75.1, 83.1] | 59.3 [51.3, 67.3] | 73.9 [69.5, 78.1] | 79.6 [74.6, 84.6] | 40.0 [35.0, 45.0] | 33.9 [29.2, 38.9] | 4.8 |
| ek2_yersiz | 67.2 [62.4, 71.6] | 58.0 [50.0, 65.3] | 62.2 [57.4, 66.9] | 67.5 [61.7, 73.3] | 33.3 [28.6, 38.1] | 31.9 [27.2, 36.9] | 3.5 |
| ek2_retsiz | 61.9 [57.2, 66.7] | 48.7 [40.7, 56.7] | 58.2 [53.3, 63.0] | 80.4 [75.4, 85.4] | 34.2 [29.4, 39.2] | 38.6 [33.6, 43.9] | 99.1 |

Thresholded PA (execution on malformed suffix):

| Condition | Pilot test | Free | Noise | Long and inverted | New patterns | New words | Malformed suffix |
|---|---|---|---|---|---|---|---|
| bpe_t0 | 12.2 | 6.7 | 11.9 | 10.8 | 7.5 | 7.8 | 0.0 |
| bpe_t1 | 31.6 | 20.7 | 23.4 | 21.2 | 11.9 | 20.3 | 0.9 |
| bpe_t2 | 18.4 | 10.0 | 10.9 | 22.9 | 6.4 | 10.0 | 0.4 |
| ek2_t0 | 75.1 | 54.0 | 70.1 | 78.8 | 35.6 | 30.0 | 2.6 |
| ek2_t1 | 77.9 | 53.3 | 72.1 | 70.0 | 40.3 | 30.0 | 4.8 |
| ek2_t2 | 71.4 | 50.7 | 64.9 | 67.9 | 36.4 | 30.3 | 2.6 |
| ek2_yersiz | 33.3 | 19.3 | 27.9 | 20.4 | 15.0 | 10.0 | 2.6 |
| ek2_retsiz | 3.2 | 4.7 | 3.5 | 1.2 | 4.2 | 5.0 | 14.4 |

### 3.7 Where the rule baseline is still ahead

- **Pilot test, free, noise:** 5–27 points (14–27 relative to the rules with place lexicon). The gap is largest on the free set: 62 vs. 83–89.
- **New patterns:** 4–17 points.
- **Negation flips:** the rules are at 0% on every set; the model unthresholded at 0.4–11.4%.
- **New words:** at the same level as the rules with place lexicon; it cannot pull ahead.

## 4. GPU usage (this round)

| Job | What | Duration |
|---|---|---|
| 1695300 | ek2 pre-training (80k steps) + BPE sweep (6 runs) | 35.4 min |
| 1695344 | ek2 sweep (6) + 8 main runs (ek2_yersiz crashed) | 38.9 min |
| 1695406 | ek2_yersiz rerun (the decoder was not being given the place lexicon; fixed) | 4.9 min |
| **Total** | 1 GPU, 16 cores | **79.2 min ≈ 1.32 GPU-hours** (limit 6) |

After each job it was verified with `squeue` that the queue was empty. Including the previous round, about 2.5 GPU-hours in total.

## 5. Failures, things not tried, things not verified

- **Crashed run:** `ek2_yersiz` crashed in job 2. When turning off the place feature, the decoder was not being given the place lexicon either. The feature and the decoder lexicon were separated and the run was redone in job 3; the others were not affected.
- **Measurement limitation:** the results are on test sets seen during development. A5a's new patterns were also written with knowledge of the previous round's results (e.g. nested and inverted patterns). Part of the large gain on the long-and-inverted set (BPE +50 points) may come from this.
- **Pre-training single seed:** the fine-tuning seed ranges show only fine-tuning variance.
- **Selection criterion is flawed:** the sweep criterion was PA only; the ablation without reject examples showed that this criterion rewards an unsafe model. In the next round wrong execution should also enter the criterion.
- **Hard development and the measured sets differ:** BPE is much worse than suffix-based on hard development (PA 27 vs. 45), but close on the measured sets. The selected threshold also does not hold 2% wrong execution on the sets. The development set is useful for selection, but it has not been shown to represent generalization.
- **Not tried:**
  - Suffix-level masking; syllable and byte branches.
  - Separate temperature per head in calibration; wrong execution in the selection criterion.
  - Analysis of the drop on new words.
  - Quantization, C runtime, execution in SITL.
- **Unmeasured device cost:** the on-device time of the place feature was not measured (estimate: negligible).
- **Pyright:** Pyright in the editor cannot resolve the `trdronek` and `torch` imports (it looks at system Python 3.9). The code runs with `.venv` and `PYTHONPATH=src`; the tests pass.
