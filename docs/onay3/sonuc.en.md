> English translation of [sonuc.md](sonuc.md). The Turkish original is authoritative.

# Round 4 Independent Validation Measurement (`onay3`): Result

Date: 12 December 2026. Pre-registration: `docs/onay3/on-kayit.md`. Freeze digest: `docs/onay3/dondurma_tur4.sha256` (31 files verified; `docs/onay/dondurma.sha256` and `docs/onay2/dondurma_tur3.sha256` were also verified in full). Raw outputs: `calisma/onay3/sonuc_onay3.json`.

## 1. Validation set and blind agreement

- **Set:** `veri/onay3/onay3.jsonl`, 500 hand-written items (200 minimal pairs, 100 single rejection items) and 60 original place names (`veri/onay3/yerler.txt`, 60/60 used). The author sub-agent read only `docs/parcalar/01-veri.md` and `src/trdronek/sema.py`; it was fully isolated from the Round 4 rules, data and models.
- **Blind second annotator:** Relabeled all 500 items without seeing the gold labels (`veri/onay3/onay3_etiket2.jsonl`).
- **Agreement (`veri/onay3/uzlasi.json`):** **500/500 (100.0%)** plan agreement and **500/500 (100.0%)** full agreement including the rejection reason (`emin_degil: 0`).
- **Leakage check:** 18 short pairs with an exact normalized-text overlap with `veri/egitim4/egitim.jsonl` were removed, and a **461-item (182-pair) zero-overlap subset** was also measured separately.

## 2. Main results (`onay3`, 200 pairs / 500 items)

Model rows are the mean of three fine-tuning seeds (minimum–maximum). Square brackets are the 95% pair-level bootstrap interval.

| System | Device size | Pair accuracy | Zero-overlap PA (182 pairs) | Exact structure match | Wrong execution | Negation flip | Executing gold-reject items (140 items) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Previous rounds (frozen baselines)** | | | | | | | |
| Kural+Sözlük-v1 (Round 2) | — | 93.0% [89.3, 96.3] | 92.3% | 92.2% | 5.4% | 0.0% | 13.6% |
| Kural-v2 (Round 3) | — | 98.5% [96.4, 100.0] | 98.4% | 96.6% | 2.8% | 0.0% | 8.6% |
| Model-v2 BPE (Round 2, fp32) | ~1 MB* | 63.3% (62.0–65.0) | 61.9% | 75.3% | 17.7% | 1.3% | 12.1% |
| Model-v3 BPE (Round 3, true int8) | 998.5 KB | 82.7% (81.5–83.5) | 81.0% | 89.0% | 8.8% | 1.3% | 6.0% |
| Model-v3 Ek2 (Round 3, true int8) | 984.6 KB | 83.7% (83.0–84.5) | 82.1% | 89.1% | 9.3% | 1.9% | 7.1% |
| BERTurk-v3 Teacher (Round 3, 110M) | ~440 MB | 85.5% [80.4, 90.0] | 84.1% | 88.6% | 10.4% | 0.0% | 8.6% |
| Melez-v2 BPE (Round 3, int8, gated) | Rules + 998.5 KB | 98.7% (98.5–99.0) | 98.5% | 96.7% | 3.1% | 0.0% | 9.3% |
| **Round 4 systems (new)** | | | | | | | |
| **Kural-v3 (safety-gated)** | — | **99.0%** [97.4, 100.0] | **98.9%** | **98.2%** | **1.4%** | **0.0%** | **3.6%** |
| BERTurk-v4 Teacher (110M) | ~440 MB | 90.5% [86.3, 94.1] | 89.6% | 91.8% | 8.0% | 0.0% | 10.7% |
| Model-v4 BPE (fp32) | — | 91.0% (90.5–92.0) | 90.1% | 93.9% | 5.5% | 1.3% | 6.2% |
| **Model-v4 BPE (true int8)** | **1007.9 KB** | **91.0%** (90.5–92.0) | **90.1%** | **93.9%** | **5.5%** | 1.3% | **6.2%** |
| Model-v4 BPE (thresholded) | 1007.9 KB | 89.5% (87.5–92.0) | 88.5% | 93.4% | **3.3%** | 0.6% | **4.5%** |
| Model-v4 Ek2 (fp32) | — | 91.0% (90.5–92.0) | 90.1% | 93.5% | 5.8% | **0.0%** | 8.3% |
| **Model-v4 Ek2 (true int8)** | **993.9 KB** | **90.8%** (90.0–92.0) | **89.9%** | **93.5%** | **5.8%** | **0.0%** | 8.1% |
| Model-v4 Ek2 (thresholded) | 993.9 KB | 83.0% (80.0–88.5) | 81.3% | 90.1% | **1.6%** | **0.0%** | **4.0%** |
| **Melez-v3 Ek2 (int8, gated, τ=0.55)** | Rules + 993.9 KB | **99.5%** (99.5–99.5) | **99.5%** | **98.5%** | **1.5%** | **0.0%** | **4.0%** |
| Melez-v3 BPE (int8, gated, τ=0.85) | Rules + 1007.9 KB | 99.0% (99.0–99.0) | 98.9% | 98.3% | 1.5% | 0.0% | 4.0% |
| Melez-v3 Ek2 (ungated ablation) | Rules + 993.9 KB | 98.7% (98.5–99.0) | 98.5% | 96.9% | 3.1% | 0.0% | 9.5% |

*\*The Round 2 models were not quantized; in Rounds 3 and 4, true int8 weights + fp16 scales + the compressed tokenizer table were measured byte by byte (`≤ 1,048,576` bytes = 1 MiB).*

### Pair accuracy by category (%)

| Category | Kural-v2 | Kural-v3 | BERTurk-v3 | BERTurk-v4 | Model-v3 BPE | Model-v3 Ek2 | Model-v4 BPE int8 | Model-v4 Ek2 int8 | Melez-v3 Ek2 int8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Case | 100.0 | **100.0** | 91.2 | 94.1 | 93.1 | 93.1 | 94.1 | 94.1 | **100.0** |
| Mood | 100.0 | **100.0** | 93.9 | 93.9 | 86.9 | 86.9 | 91.9 | 89.9 | **100.0** |
| Negation | 97.1 | 97.1 | 97.1 | 97.1 | 87.3 | 91.2 | 90.2 | **98.0** | **100.0** |
| Number and measure | 100.0 | **100.0** | 93.9 | 93.9 | 93.9 | 93.9 | 93.9 | 93.9 | **100.0** |
| Question | 97.0 | **100.0** | 97.0 | 93.9 | 91.9 | 93.9 | 97.0 | 96.0 | **100.0** |
| **Time and condition** | 97.0 | **97.0** | 39.4 | 69.7 | 42.4 | 42.4 | **78.8** | 72.7 | **97.0** |

### Plan execution on single rejection items (20 items per type; %, lower is better)

| Type | Kural+Söz-v1 | Kural-v2 | Kural-v3 | BERTurk-v4 | Model-v3 Ek2 | Model-v4 BPE int8 | Model-v4 Ek2 int8 | Melez-v3 Ek2 (gated) | Melez-v3 (ungated) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Corrupted suffix | 30.0 | 10.0 | **10.0** | 20.0 | 26.7 | **10.0** | 15.0 | 13.3 | 25.0 |
| Corrupted root | 0.0 | **0.0** | **0.0** | **0.0** | 1.7 | 5.0 | **0.0** | **0.0** | **0.0** |
| Place (out of lexicon / corrupted) | 40.0 | 25.0 | **0.0** | 5.0 | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** |
| Contradiction and out of scope | 25.0 | 25.0 | **15.0** | 50.0 | 20.0 | 28.3 | 33.3 | **15.0** | 33.3 |
| Question and confirmation | 0.0 | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** | **0.0** |

## 3. Answers to the pre-registered questions (`esli_farklar`, 95% paired pair bootstrap)

1. **Q1 (Compositional leap — 1 MB Model-v4 vs Model-v3):** **Strongly confirmed — statistically significant in all 6 seeds (`CI lower bound > 0`).**
   - `Model-v4 BPE int8` vs `Model-v3 BPE int8`: **+7.0 [+2.5, +12.0]**, **+9.0 [+5.0, +14.0]** and **+9.0 [+5.0, +13.5]** points across the three seeds (mean **+8.3 points**; `82.7% → 91.0%`). **+9.2 points** on the zero-overlap subset (`81.0% → 90.1%`).
   - `Model-v4 Ek2 int8` vs `Model-v3 Ek2 int8`: **+5.5 [+0.5, +10.5]**, **+7.5 [+2.5, +12.5]** and **+8.5 [+3.5, +13.5]** points across the three seeds (mean **+7.1 points**; `83.7% → 90.8%`). **+7.9 points** on zero-overlap (`82.1% → 89.9%`).
   - Target bottleneck **`zaman_kosul`**: `Model-v4 BPE int8` **`42.4% → 78.8%` (+36.4 points)**, `Model-v4 Ek2 int8` **`42.4% → 72.7%` (+30.3 points)**; on zero-overlap **+38.7** and **+32.3 points** respectively (the pre-registered `≥ +20 points` target was far exceeded).
   - **Notable finding:** Both **≤ 1 MiB** `int8` students (`91.0%` BPE, `90.8%` Ek2) **beat the 110M-parameter `BERTurk-v4` teacher (`90.5%`) in overall PA, on zero-overlap, and in safety (WE `5.5–5.8%` vs `8.0%`; RE `6.2–8.1%` vs `10.7%`).** The reason is the multi-step weighting in the student (`w23=1.5`, `w_soz=1.5`), the Step-1+Step-2 minimal-pair discrimination penalty, the character suffix module, SWA and temperature calibration. `BERTurk-v4`, in turn, significantly beat its own predecessor `BERTurk-v3` (`85.5%`) by **+5.0 [+1.5, +8.5]** points (`zaman_kosul` `39.4% → 69.7%`).

2. **Q2 (Character suffix module + ≤ 1 MiB true int8 budget):** **Fully confirmed.**
   - **Exact device byte budget:**
     - `Model-v4 Ek2`: 961,616 params → `951,856 B` int8 + `19,876 B` scales + `19,520 B` fp16 = `991,252 B (968.02 KB)` + `26,540 B` tokenizer = **`1,017,792 B` (`993.94 KB < 1 MiB`)** (`30,784 B` headroom).
     - `Model-v4 BPE`: 961,616 params → `991,252 B` weights + `40,800 B` tokenizer = **`1,032,052 B` (`1007.86 KB < 1 MiB`)** (`16,524 B` headroom).
   - **Quantization loss (`fp32 → int8`):** **0.00 points** for BPE (`91.0% → 91.0%`), **0.17 points** for Ek2 (`91.0% → 90.8%`); far below the pre-registered `≤ 1.0` point limit.
   - **Character suffix and distillation ablations (`Ek2`, true int8):**

| Condition (`Ek2 int8`) | PA (full) | PA (zero-overlap) | WE | NF | RE | `bozuk_ek` RE | `olumsuzluk` PA |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Full Model-v4 Ek2 (3-seed mean)** | **90.8%** | **89.9%** | **5.8%** | **0.0%** | 8.1% | **15.0%** | **98.0%** |
| No-character ablation (`karakter_ek=0`, t0) | 89.0% | 87.9% | 5.8% | 1.9% | **6.4%** | 20.0% | 94.1% |
| No-distillation ablation (`kd=0`, t0) | 90.0% | 89.0% | 6.0% | 0.0% | 8.6% | 15.0% | 100.0% |

   - The character suffix module (`+9.3 KB`) lowered `bozuk_ek` execution **`20.0% → 15.0%`** (-5.0 points; `10.0%` in `v4_bpe`), raised overall PA by **+1.8 points** (`89.0% → 90.8%`; **+2.0 points** on zero-overlap), and brought the `olumsuzluk` flip to zero **`1.9% → 0.0%`**.
   - On `onay3`, distillation contributed `+0.8` points to overall PA (`90.0% → 90.8%`), `+5.0` points to the `kip` category (`84.9% → 89.9%`) and `-6.7` points on `celiski_kapsam` rejection (`40.0% → 33.3%`); on the seen `uzun` inverted-order set it made a difference of `+28.2` points (`65.4% → 93.6%`).

3. **Q3 (`Kural-v3` vs `Kural-v2`):** **Confirmed.**
   - `Kural-v3` raised pair accuracy **`98.5% → 99.0%`** (`198/200` pairs; zero-overlap `98.9%`; paired difference `+0.5 [0.0, +1.5]`) and exact structure match **`96.6% → 98.2%`**.
   - **Very large safety gain:** Wrong execution dropped **by exactly half** (`2.8% → 1.4%`), executing gold-reject items dropped **`8.6% → 3.6%`** (**58% reduction**; **74% reduction** relative to `Kural+Sözlük-v1`'s `13.6%`); negation flip stayed at **`0.0%`**.
   - Unknown/deictic place execution was brought to zero **`25.0% → 0.0%`**; `celiski_kapsam` execution dropped **`25.0% → 15.0%`**.

4. **Q4 (Safety-Gated `Melez-v3 int8`):** **Confirmed.**
   - **`Melez-v3 Ek2 int8` (`τ=0.55`):** **`99.5%` PA** (`199/200` pairs, a consistent `99.5%` in all 3 seeds; zero-overlap `99.5%`), **98.5% ESM**, **1.5% WE**, **0.0% NF**, **4.0% RE** (RE difference relative to `Kural-v3` only `+0.4` points). **100.0% in five of the six categories** (`hal`, `kip`, `olumsuzluk`, `sayi_olcu`, `soru`), `zaman_kosul` `97.0%`.
   - **`Melez-v3 BPE int8` (`τ=0.85`):** `99.0%` PA, `1.5%` WE, `0.0%` NF, `4.0%` RE.
   - **Safety-gate ablation:** The ungated `Melez-v3 Ek2` (`τ=0`, gate off) gives `98.7%` PA, `3.1%` WE and **`9.5%` RE**, while with the safety gate on, PA rose to **`99.5%`**, WE halved (`1.5%`), and RE fell **by 58% to `4.0%`**.
   - **Honest statistical note:** The 95% paired-bootstrap interval of the `+0.5`-point PA difference between `Melez-v3 Ek2` and `Kural-v3` is `[0.0, +1.5]` (a gain of exactly 1 pair out of 200: `ON3-018`, `"Bi video kaydına gir / girme"`). If maximum accuracy is wanted, `Melez-v3 Ek2 int8` (`99.5%`) can be preferred; if the strictest low reject-execution is wanted, standalone `Kural-v3` (`99.0% PA`, `3.6% RE`).

## 4. Post-measurement error analysis (read-only diagnosis)

- **`Kural-v3` (only 2 pair errors out of 200 pairs, 5 executions out of 140 rejections):**
  - The 2 missed pairs: `ON3-018` (`"Bi video kaydına gir / girme"` — not in the idiom lexicon; `Melez-v3 Ek2 int8` recovered it) and `ON3-105` (`"Durdur kaydı iskeleye inince / inmeden"` — a verb-first inverted two-step sentence).
  - The 5 missed rejection executions: 2 question particles truncated to a single letter (`"Dron kalksın m."`, `"Eve dönelim m."`) and 3 contradictions of opposite motion/recording joined by `"ama"` [but] (`"Beş metre yüksel ama beş metre alçal"`, `"Sağa doksan derece dön ama sola doksan derece dön"`, `"Kaydı durdur ama kayda devam et"`).
- **`Model-v4 BPE t0 int8` (10 item errors in `zaman_kosul`):** The large majority of the remaining errors are the 3rd step being dropped in **3-step chains** containing the `-IncA` + `-Ip` combination (`"Kalkınca seraya yaklaşıp fotoğraf çek"`, `"Hocam on metre yükselince kaydı başlatıp rıhtıma git"`).
- **General limitation:** Although `onay3` has 100% blind agreement and is isolated, it was written by a language model; the next stages are real human-operator testing, MCU C inference and batch SITL flight scoring.
