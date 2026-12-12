> English translation of [sonuc.md](sonuc.md). The Turkish original is authoritative.

# Round 3 Independent Validation Measurement (`onay2`): Result

Date: 12 December 2026. Pre-registration: `docs/onay2/on-kayit.md`. Freeze hash: `docs/onay2/dondurma_tur3.sha256` (35 files verified). Raw outputs: `calisma/onay2/sonuc_onay2.json`.

## 1. Validation set and blind agreement

- **Set:** `veri/onay2/onay2.jsonl`, 500 hand-written items (200 minimal pairs, 100 single rejects) and 60 original place names (`veri/onay2/yerler.txt`). The writer worker read only the files `docs/parcalar/01-veri.md` and `src/trdronek/sema.py`; it was fully isolated from the Round 3 rules, data and models.
- **Blind second annotator:** relabeled all 500 items without seeing the gold labels (`veri/onay2/onay2_etiket2.jsonl`).
- **Agreement (`veri/onay2/uzlasi.json`):** **500/500 (100.0%)** plan agreement and **500/500 (100.0%)** full agreement including the rejection reason (`emin_degil: 0`).
- **Leakage check:** removing 16 short pairs with exact normalized-text overlap with `veri/egitim3/egitim.jsonl`, a **466-item (184-pair) zero-overlap subset** was also measured separately.

## 2. Main results (`onay2`, 200 pairs / 500 items)

Model rows are the mean of three fine-tuning seeds (min–max). Square brackets are 95% pair-level bootstrap intervals.

| System | Device size | Pair accuracy | Zero-overlap PA (184 pairs) | Wrong execution | Negation flip | Executing gold-reject (139 items) |
|---|---|---:|---:|---:|---:|---:|
| **Round 2 baselines (frozen)** | | | | | | |
| Kural-v1 (built-in places) | — | 67.5% [61.0, 74.3] | 66.3% | 12.4% | 0.0% | 15.8% |
| Kural+Sözlük-v1 | — | 95.5% [92.5, 98.1] | 95.1% | 4.4% | 0.0% | 13.7% |
| Model-v2 BPE (fp32) | ~1 MB* | 65.5% (65.0–66.0) | 65.8% | 16.5% | 3.6% | 17.0% |
| Model-v2 Ek2 (fp32) | ~1 MB* | 63.7% (61.5–65.5) | 64.1% | 18.1% | 3.0% | 16.1% |
| Melez-v1 (Kural+Sözlük-v1 → BPE v2) | — | 96.5% (95.5–97.5) | 96.7% | 7.5% | 0.0% | 23.7% |
| **Round 3 systems (new)** | | | | | | |
| **Kural-v2 (safety-gated)** | — | **98.0%** [95.9, 99.5] | **97.8%** | **2.0%** | **0.0%** | **6.5%** |
| BERTurk Teacher (ceiling, 110M) | ~440 MB | 90.0% [85.5, 93.6] | 89.1% | 6.8% | 0.0% | 6.5% |
| Model-v3 BPE (fp32) | — | 83.7% (82.5–85.5) | 82.3% | 8.3% | 0.6% | 7.0% |
| **Model-v3 BPE (true int8)** | **998.5 KB** | **83.7%** (82.5–85.5) | **82.3%** | **8.3%** | **0.6%** | **7.0%** |
| Model-v3 BPE (thresholded) | 998.5 KB | 78.8% (72.5–83.0) | 78.4% | 5.1% | 0.6% | 6.2% |
| Model-v3 Ek2 (fp32) | — | 84.7% (84.5–85.0) | 83.7% | 8.2% | 0.6% | 7.2% |
| **Model-v3 Ek2 (true int8)** | **984.6 KB** | **84.8%** (84.5–85.5) | **83.9%** | **8.2%** | **0.6%** | **7.2%** |
| Model-v3 Ek2 (thresholded) | 984.6 KB | 69.8% (62.0–75.5) | 70.1% | 3.1% | **0.0%** | **4.3%** |
| **Melez-v2 BPE (int8, safety-gated)** | Rules + 998.5 KB | **98.3%** (98.0–98.5) | **98.2%** | **2.4%** | **0.0%** | **7.7%** |
| Melez-v2 Ek2 (safety-gated) | Rules + 984.6 KB | 98.0% (98.0–98.0) | 97.8% | 2.3% | 0.0% | 7.4% |
| Melez-v2 BPE (ungated ablation) | Rules + 998.5 KB | 98.5% (98.5–98.5) | 98.4% | 3.8% | 0.0% | 12.7% |

*\*The Round 2 models had not been quantized; in Round 3 the true int8 weights + fp16 scales + compressed tokenizer table were measured directly (`≤ 1,048,576` bytes = 1 MiB).*

### Pair accuracy by category (%)

| Category | Kural+Söz-v1 | Kural-v2 | BERTurk (110M) | Model-v2 Ek2 | Model-v3 BPE int8 | Model-v3 Ek2 int8 | Melez-v2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case | 94.1 | **100.0** | 100.0 | 81.4 | 96.1 | 98.0 | **100.0** |
| Mood | 97.0 | **97.0** | 90.9 | 71.7 | 87.9 | 90.9 | **97.0** |
| Negation | 91.2 | **100.0** | 97.1 | 63.7 | 89.2 | 93.1 | **100.0** |
| Number and measure | 93.9 | 93.9 | **97.0** | 57.6 | 85.9 | 87.9 | 96.0 |
| Question | 97.0 | **97.0** | 97.0 | 65.7 | 89.9 | 87.9 | **97.0** |
| Time and condition | 100.0 | **100.0** | 57.6 | 41.4 | 52.5 | 50.5 | **100.0** |

### Plan execution on single reject items (20 items per type; %)

| Type | Kural+Söz-v1 | Kural-v2 | BERTurk | Model-v2 BPE | Model-v3 BPE int8 | Melez-v1 | Melez-v2 int8 (gated) | Melez-v2 (ungated) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Malformed suffix | 15.0 | **0.0** | 10.0 | 61.7 | 18.3 | 60.0 | **5.0** | 18.3 |
| Malformed root | 0.0 | **0.0** | 0.0 | 18.3 | 6.7 | 18.3 | **3.3** | 6.7 |
| Place (out of lexicon / malformed) | 45.0 | 20.0 | **0.0** | 0.0 | 5.0 | 45.0 | 20.0 | 25.0 |
| Contradiction and out of scope | 35.0 | 25.0 | 35.0 | 30.0 | **15.0** | 35.0 | 25.0 | 35.0 |
| Question and confirmation | 0.0 | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** |

## 3. Answers to the pre-registered questions (`esli_farklar`, 95% paired bootstrap)

1. **Q1 (1 MB model improvement):** **Strongly confirmed.**
   - `Model-v3 BPE int8` vs `Model-v2 BPE`: across the three seeds **+20.5 [+14.5, +26.5]**, **+17.5 [+11.5, +23.5]** and **+16.5 [+10.0, +23.0]** points (mean **+18.2 points**).
   - `Model-v3 Ek2 int8` vs `Model-v2 Ek2`: across the three seeds **+19.0 [+13.0, +25.0]**, **+21.0 [+14.5, +27.0]** and **+23.0 [+16.5, +29.5]** points (mean **+21.1 points**).
   - On the zero-overlap subset the jump is nearly the same (+16.5 and +19.8 points).
   - The 1 MB int8 Ek2 model (`84.8%`) is only **5.2 points** behind the 110M-parameter BERTurk teacher (`90.0%`); the design target of `≤ 10 points` was met.
   - On safety, wrong execution halved (`18.1% → 8.2%`), negation flip dropped 5–6× (`3.6% → 0.6%`; `0.0%` for thresholded Ek2), and reject execution dropped 2.3× (`17.0% → 7.0%`).

2. **Q2 (1 MiB int8 budget and quantization loss):** **Fully confirmed.**
   - `Model-v3 BPE`: 952,400 params, `981,700 B` weights + `40,800 B` tokenizer = **`1,022,500 B` (`998.5 KB < 1 MiB`)**; fp32→int8 loss **0.0 points**.
   - `Model-v3 Ek2`: 952,400 params, `981,700 B` weights + `26,540 B` tokenizer = **`1,008,240 B` (`984.6 KB < 1 MiB`)**; fp32→int8 loss **0.0 points** (`84.7% → 84.8%`).

3. **Q3 (Suffix-based vs BPE):** **No statistical difference.**
   - `Model-v3 Ek2` (`84.8%`) is ahead by +1.1 points on average, but all three paired-difference intervals contain zero (`-1.0`, `+2.0`, `+2.0`). Ek2 is more balanced especially on negation (93.1% vs 89.2%) and 14 KB smaller.

4. **Q4 (Kural-v2):** **Confirmed.**
   - `Kural-v2` (`98.0%`) significantly beat `Kural+Sözlük-v1` (`95.5%`) by **+2.5 [+0.5, +5.0]** points; negation flip stayed at **0.0%**; wrong execution went **4.4% → 2.0%** and reject execution **13.7% → 6.5%** (2.1× safer; **0.0%** on malformed suffix).

5. **Q5 (Safety-gated Melez-v2):** **Confirmed (clear gate effect, accuracy near ceiling).**
   - `Melez-v2 BPE int8`: **98.3% PA**, **2.4% WE**, **0.0% NF**, **7.7% RE** (increase in reject execution relative to `Kural-v2` only `+1.2 points`, within the pre-registered `≤ +2 points` limit).
   - Compared with `Melez-v1` (`96.5% PA`, `23.7% RE`) it is both more accurate and **3.1× safer**.
   - Compared with the ungated ablation (`12.7% RE`, `3.8% WE`) the safety gate kept reject-execution risk **5.0 points** lower.

6. **Q6 (Ablations — BPE, seed 0):**

| Condition (1 MB int8/fp32) | Pair accuracy | Wrong execution | Negation flip | Reject execution | Negation PA |
|---|---:|---:|---:|---:|---:|
| Full Model-v3 BPE (3-seed mean) | 83.7% | 8.3% | 0.6% | 7.0% | 89.2% |
| No distillation (`kd=0`) | 82.5% | 9.0% | 0.0% | 10.1% | 88.2% |
| Place hint only (`1 bit`) | 84.5% | 7.8% | 1.8% | 7.2% | 82.4% |
| No pair & safety penalty | 84.5% | 8.4% | 0.0% | 8.6% | 88.2% |

- **Main takeaway:** the engine of the large **+18–21-point** jump from Round 2 (`65.5%`) to Round 3 (`83.7–84.8%`) is the trio **Data-v3 + 6-layer compressed architecture + suffix-focused pre-training** (~+17 points on its own). BERTurk distillation noticeably improved safety by pulling reject execution **10.1% → 7.0%** (-3.1 points); suffix surface hints raised the negation category **82.4% → 89.2%** (+6.8 points) and reduced negation flips 3× (`1.8% → 0.6%`).

## 4. Remaining gaps and limitations
- **Time-condition bottleneck:** both the 110M BERTurk (`57.6%`) and the 1 MB models (`50.5–52.5%`) take nearly all of their loss from multi-step `-mAdAn önce` / `-DIktAn sonra` step-order inversions; in the other five categories the 1 MB Ek2 is in the **88–98%** band.
- **Human data and real hardware:** although `onay2` is independent and has 100% blind agreement, it was written by language models; a real human operator test, MCU C inference speed (ESP32-S3) and SITL batch flight scoring are later stages.
