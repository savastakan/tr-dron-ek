> English translation of [tasarim.md](tasarim.md). The Turkish original is authoritative.

# TR-Dron-Ek: design document

Date: 9 December 2026. Status: draft, no code yet.

This document contains the decisions and the reconciliation between sections. The details are in three section files:

- [1. Dataset](parcalar/01-veri.en.md): action set, suffix taxonomy, 32 example pairs, generation, splitting.
- [2. Model and deployment](parcalar/02-model.en.md): 1 MB budget calculation, tokenization, pre-training, quantization, MCU.
- [3. Evaluation and literature](parcalar/03-olcum.en.md): metrics, baselines, PX4 SITL, statistics, survey.

If a section file contradicts this document, this document prevails (see §4).

## 1. The project in one sentence

For Turkish drone commands in which a single suffix changes the action ("in" / "inme" [land / don't land], "beş metre çık" / "beş metreye çık" [climb five metres / climb to five metres]), measure in PX4 SITL the rate at which an encoder of about 1 MB that fits on a microcontroller gets both members of a pair right, and its dangerous-execution rate.

## 2. Novelty claim

After the survey the claim narrowed. Things that are **not** new on their own:

| Item | Prior work |
|---|---|
| Drone via Turkish commands | Talk2Fly, Atmaca, RTEÜ AirSim architecture (all with large LLMs) |
| Robot via Turkish commands | Aram et al. 2024 (doi:10.3390/app14093722), TR-Robot-Komut |
| Turkish masked model with about 1M parameters | HeceTokenizer (arXiv 2604.10665; 1.5M parameters) |
| 1M-parameter command model on an MCU | Opt.Gear-1M, esp32-command-llm (English, Spanish) |
| Collapse of negation in robots | NegaBench (arXiv 2610.11952), NegBench |
| Safety benchmark for drones | Tang et al. (arXiv 2411.02317; deliberately harmful command axis) |
| Abstention measurement in robots | Yes-Man Syndrome (arXiv 2605.20544) |

The combination that was not found and that this project takes on:

1. Safety-labelled Turkish drone command pairs that place the distinction on the suffix itself.
2. Comparison of suffix-based, BPE, syllable and byte tokenization on this task under the same 1 MiB budget.
3. Measurement of suffix-induced wrong execution in SITL at pair level and with a coverage-risk curve.

I checked the existence and titles of the seven arXiv records above myself via the arXiv API. Nobody read the full texts; the findings rely on the abstracts.

## 3. Main decisions

| Topic | Decision | Rationale |
|---|---|---|
| Input and output | Text in; a plan of at most 3 steps or `REDDET(neden)` out | Temporal suffixes (-ince, -meden) determine the order of two actions |
| Action set | 15 actions + `REDDET` (6 reason codes) | Section 1, §1.1 |
| Dangerous commands | Motor shutdown, flight termination and mode change are not in the output set | A suffix error must not be able to crash the vehicle |
| Negative imperative | Gold action `BEKLE` | Does not start a new movement, stops the ongoing movement |
| Architecture | Pre-LN encoder, d=112, 4 layers, feed-forward 288, 2 heads, RoPE | Section 2, configuration B |
| Budget | Weights + tokenizer tables ≤ 1 MiB; ≤ 1.5 MB together with the runtime code | Condition for comparing tokenizers fairly |
| Pre-training | FineWeb-2 Turkish subset + Wikipedia tr + BellaTurca forum; about 2 billion tokens | Section 2, §2.4 |
| Runtime | Hand-written C, CMSIS-NN and esp-nn for matrix multiplication | There are four operation types; bit-level comparison with the PC is easy |
| First target board | Pending decision (see §3.1) | The board at hand is a Radiolink F405; the model does not fit into the same flash with it |
| Batch scoring | ArduPilot SITL, headless, on CPU nodes (see §3.1) | The board at hand runs ArduPilot |
| Primary metrics | Pair accuracy and coverage at 1% risk | The two halves of the contribution show up in these two numbers |

## 3.1 Hardware at hand: Radiolink F405

The user has a Radiolink F405 flight controller. Verified from the `hwdef/RadiolinkF405` files in the ArduPilot repository (9 December 2026):

- STM32F405 processor, 1024 KB internal flash; 48 KB reserved for the bootloader.
- ArduPilot is built on this board with a reduced driver set (`minimize_fpv_osd.inc`) to save flash space.
- The 128 MB external W25N01G flash is used only for flight logging.
- There are five UARTs; UART4 is free as "User". No internal compass.
- The manufacturer states support for ArduPilot, Betaflight and INAV.

Effect on the design:

| Topic | Previous assumption | New situation |
|---|---|---|
| Flight software | PX4 | ArduPilot (Copter). I did not check whether PX4 has a target for this board |
| Simulation | PX4 SIH | ArduPilot SITL; the commands in the action table must be tried there |
| Where the model runs | STM32H743 companion board | A 1 MB model does not fit into the same 1 MB flash as the flight software. The model runs on a separate companion board and connects to the F405 via MAVLink over UART4 |
| Position commands | Assumed available | `YAKLAS`, `UZAKLAS`, `HAREKET` require GPS and an external compass |

There are three hardware paths:

1. **F405 + ESP32-S3 companion board (recommended).** The F405 flies with ArduPilot, the model runs on the ESP32-S3. This was already the second target board in the design; the only extra purchase is a cheap development board.
2. **Using the F405 only as an inference board.** The flight software is erased, the board runs the model and latency is measured. No purchase needed, but the board cannot fly meanwhile and the model plus runtime must fit into about 976 KB. Since it is a 168 MHz Cortex-M4, latency will be higher than the STM32H7 estimate in Section 2; by how much has not been measured.
3. **Simulation only.** The model runs in int8 on a PC and sends commands to ArduPilot SITL; the board is deferred.

## 4. Reconciliation between sections

Because the three sections were written in parallel, they diverged on the points below. The right-hand column is what applies.

| Topic | Divergence | Applicable decision |
|---|---|---|
| Action set | Section 2 assumed "24 classes, 7 slots"; Section 3 used the names `INIS`, `GIT`, `RTL` | The 15 actions + `REDDET` in Section 1 and the names used there |
| Output heads | Section 2 classifies a single action, Section 1 wants a three-step plan | Three step heads: step 1 has 21 classes (15 actions + 6 rejection reasons), steps 2 and 3 have 16 classes (15 actions + none). Token-level BIO argument tags and a 3-class step tag |
| Model size | Section 2: 973,768 bytes | About 978,000 bytes with the new heads (my calculation: 75 output rows × 120 bytes, previously 39 rows). The exact number will be recomputed once the slot list is frozen |
| Tokenizer arms | Section 2: BPE, suffix-based, byte | Four arms: BPE, suffix-based, syllable, byte. The syllable arm was added because of HeceTokenizer |
| Budget ablation | Section 3 assumed d=128 | Configurations A, B, C in Section 2 |
| Test size | Section 1: 2000 pairs; Section 3: at least 700 pairs | 2000 pairs (300 per category + 200 control); meets Section 3's lower bound |
| Number of seeds | Section 2: 3; Section 3: 5 × 3 | 3 pre-training × 3 fine-tuning seeds in the main comparison; 1 × 3 in ablations |
| Latency target | Section 2: 300 ms; Section 3: p95 ≤ 200 ms | p95 ≤ 200 ms on STM32H743. No threshold for ESP32-S3, only reported |
| `REDDET` scoring | Section 3: "REJ counts as wrong in pair accuracy" | On an item whose gold is `REDDET`, rejection is correct; on an item whose gold is a plan, it is wrong |

The syllable arm and the three step heads increase the 50 GPU-hour estimate in Section 2: pre-training runs go from 18 to 24 (4 tokenizers × 2 masking × 3 seeds). The new total is about 65 H100-hours; this is also an estimate.

## 5. Biggest risks

1. **A rule-based parser may solve the synthetic test.** The data is generated from templates; a regular-expression plus morphological parser may score very high on the templated test. In that case the value of the learned model can only be shown on human-written and noisy sets. Therefore the OOD-human set (300 pairs) is not secondary but the set that determines the result, and it must be collected early.
2. **A tokenizer difference may not appear.** Samo and Merlo (arXiv 2602.05648) report that, because of transparent morphology in Turkish, different tokenizations capture verb inflection similarly. If the difference stays below 3 points, the second claim is reported as a "no difference" finding.
3. **MAVLink commands may not be supported in PX4.** The action table relies only on the `common.xml` definitions. PX4 behaviour for `MAV_CMD_CONDITION_YAW`, `MAV_CMD_DO_PAUSE_CONTINUE` and `MAV_CMD_DO_CHANGE_SPEED` has not been tried.
4. **Some gold labels are debatable.** The "-meksizin" reading of "-meden", and sentences such as "Kuleden fotoğrafla", "Doksan dereceye dön" rely on the author's intuition. Pairs on which the two annotators disagree will be removed from the test; this may shrink some categories.
5. **Latency estimates are not based on measurement.** The 65–130 ms for STM32H7 comes from a derived throughput. The byte tokenization arm (sequences 3 times longer) will most likely exceed the target latency.
6. **The on-device C analyser may not segment identically to Zemberek.** Different segmentation in training and on device silently lowers accuracy. The overlap rate must be measured and reported.

## 6. Criteria to be pre-registered

| Criterion | Success | Failure |
|---|---|---|
| Pair accuracy (1 MB int8, test) | ≥ 85% | < 70%, or not significantly better than the rule-based baseline |
| Dangerous execution on critical pairs | ≤ 0.5% | > 2% |
| Coverage at 1% risk | ≥ 80% | < 50% |
| Suffix-based vs. BPE difference | ≥ 3 points, confidence interval excludes zero | Second claim is withdrawn |
| Distance to large-LLM ceiling | ≤ 10 points | > 25 points |
| MCU | Within budget, p95 ≤ 200 ms | Does not run on the target board |

All thresholds are estimates and must be frozen before the pilot results. Holm-Bonferroni is applied to the three main hypotheses; ablations are reported as exploratory.

## 7. Roadmap

| Stage | Work | Exit criterion |
|---|---|---|
| A0 | PX4 SIH setup; execute each of the 15 actions one by one with MAVSDK | Unsupported commands replaced, action set frozen |
| A1 | Inflection module and unit tests; template generator; 2000-pair pilot | Every generated form passes through the analyser |
| A2 | Rule-based parser and a stem-looking lower-bound baseline | Lower bound's pair accuracy below 5% (no leakage) |
| A3 | Collection of the OOD-human set; validation with two annotators | Kappa ≥ 0.80; disputed pairs separated |
| A4 | Four tokenizers; measurement of tokens per command; single-seed pre-training pilot | Sequence length estimates in Section 2 replaced by measurements |
| A5 | Freezing of thresholds; full experiment matrix | Test set looked at once |
| A6 | Quantization; C runtime; STM32H743 measurements | PC and board outputs identical on 1000 inputs |
| A7 | Writing and data card | — |

A0, A1 and A2 do not require a GPU. The outcome of A2 and A3 shows the first risk early: if the rule-based baseline beats the model on the human-written set too, the project must be reframed.

## 7.1 A0–A2 results (9 December 2026)

Details under `docs/raporlar/`. Summary:

- **A0 (ArduPilot Copter 4.7.3 SITL).** All 15 actions can be executed; 33 gold scenarios were run three times each and all 99 runs passed the state predicates. All ten wrong-plan scenarios were caught. Three of the mappings in Section 1 do not work as is: `DO_REPOSITION` is only accepted via `COMMAND_INT`, `NAV_LAND` ignores the coordinate, `DO_PAUSE_CONTINUE` does not stop landing and return-to-home. The working equivalents are in `sitl/yurutucu.py`.
- **A1 (pilot data).** 2000 pairs, 4000 unique sentences; zero sentence, template and place-name overlap between train, dev and test. Template disjointness is shallow: all 29 core patterns are present in all three splits; the distinction comes from prefix, suffix, place name and synonym.
- **A2 (baselines, pilot test, 402 pairs).** The rules were frozen without looking at the test and run once.

| Baseline | Pair accuracy [95% CI] | Wrong execution | Negation flip |
|---|---|---|---|
| Rule-based | 84.6% [81.1, 88.1] | 3.1% | 0% |
| Stem-looking (excluding control pairs) | 0.6% [0.0, 1.4] | 71.2% | 91.7% |

Of the rule-based baseline's 104 erroneous items, 79 are rejections and 25 wrong plans. Almost all rejections come from a verb ("tırman") or place name ("köşk", "santral") that is not in the lexicon; there is no negation error coming from suffix analysis. The weakest category is case suffixes (64.2%).

What this means: the first risk in §5 materialised. The learned model's 85% threshold in §6 equals the score a hand-written 600-line parser obtained on its first attempt; enlarging the lexicon would push the rule-based baseline even higher. On the synthetic test the goal cannot be "beating the rule-based baseline". The model can only make a difference (a) by executing correctly on unseen verbs and place names where the rule-based baseline rejects, (b) on human-written and noisy sentences. Neither has been measured yet.

## 7.2 Hard test sets and the rule-based baseline (9 December 2026)

The sets are under `veri/zor/`, details in the files `docs/raporlar/A3a`–`A3d`. Both rule-based baselines were frozen before the sets were generated and run once on each set. "Rules + place lexicon" is the version that knows the closed place-name list in the task configuration; it was designed after the pilot test result was seen, i.e. it is not pre-registered.

| Set | Pairs | Rules (frozen) | Rules + place lexicon |
|---|---|---|---|
| Pilot test (synthetic, clean) | 402 | 84.6% [81.1, 88.1] | 93.5% [91.0, 95.8] |
| Free-form (by hand, model-written) | 150 | 82.7% [76.7, 88.7] | 88.7% [83.3, 93.3] |
| Noise | 552 | 59.8% [55.6, 63.8] | 66.3% [62.3, 70.3] |
| Long and inverted | 240 | 59.6% [53.3, 65.8] | 67.9% [62.1, 73.8] |
| New core patterns | 360 | 45.6% [40.3, 50.8] | 51.9% [46.7, 57.2] |
| New words | 360 | 17.8% [13.9, 21.7] | 40.0% [35.0, 45.0] |

Values are pair accuracy and 95% confidence interval. The negation-flip rate is 0% on all sets.

Breakdowns:

- **Noise.** With a typo touching the stem or the place name, pair accuracy is 2.0% (150 pairs) and wrong execution 18.7%. On the other noise types 72–88% (82–95% with the place lexicon).
- **New patterns.** 0% in the modality category ("-mak zorundasın", "-man gerek", "-manı istiyorum"), 27% in time and condition.
- **New words.** When only the place name is new, the place lexicon raises the rule-based baseline from 33% to 99%. When the verb is new, it stays at 13–20%.
- **Broken suffix (229 items, gold rejection).** The rule-based baseline rejects 71.2% of the items and executes a plan on 28.8%.
- **Label agreement on the free-form set.** The second annotator, without seeing the golds, gave the same plan on 300 of 300 items; on 13 they noted being unsure. Since both annotators are from the same model family, this does not replace human validation.

What it means:

1. The rule-based baseline is strong on clean and familiar input, and does not drop on independently written free-form sentences either. The learned model should not be expected to beat it there; the goal should be catching up.
2. Four places where a gap could arise were measured: new verbs, new clause patterns, typos in the stem, and rejection of a broken suffix. It has not yet been shown that the model is better on these; since the pilot training set contains only 29 patterns, the model may also drop on new patterns.
3. The rule-based baseline is not a fixed target: it can be improved by adding to the verb lexicon and a few patterns. A fair comparison is to show both the same development data and measure on an unseen set.
4. The worker that generated the hard sets did not see the rule-based baseline's code, but knew the type of its weaknesses from the summary in §7.1. The sets should be considered selected against the rule-based baseline.

One gold rule pending decision: for a verb whose stem is misspelled ("alaçl" instead of "alçal"), the gold is currently execution of the action. Rejection is also defensible from a safety standpoint; in that case the rule-based baseline's score on this subset would reverse.

## 7.3 First model pilot (9 December 2026, single seed)

Details in `docs/raporlar/A4b-model.md`. Configuration B (938,506 parameters, fp32; no quantization), 39 minutes of masked pre-training on Turkish Wikipedia, fine-tuning with 2800 items. 1.2 GPU-hours in total. I rescored the prediction files with the scorer myself; the numbers are the same as in the report.

Meanwhile the noise row in §7.2 changed: by the user's decision, the gold for a verb or place name with a corrupted stem is now rejection. The noise set is scored as 402 pairs and 300 single items with corrupted stems.

Pair accuracy (%):

| Set | Pairs | BPE, no pre-training | BPE + pre-training | Suffix-based + pre-training | Rules (frozen) | Rules + place lexicon |
|---|---|---|---|---|---|---|
| Pilot test | 402 | 55.2 | 65.2 | 77.6 | 84.6 | 93.5 |
| Free-form | 150 | 37.3 | 49.3 | 52.7 | 82.7 | 88.7 |
| Noise (excluding corrupted stems) | 402 | 45.0 | 55.0 | 62.7 | 81.3 | 90.3 |
| Long and inverted | 240 | 25.0 | 42.1 | 62.5 | 59.6 | 67.9 |
| New core patterns | 360 | 24.2 | 30.6 | 32.8 | 45.6 | 51.9 |
| New words | 360 | 21.4 | 50.0 | 45.0 | 17.8 | 40.0 |

Rate of executing a plan on items that should be rejected (%):

| Set | Items | BPE, no pre-training | BPE + pre-training | Suffix-based + pre-training | Rules (both versions) |
|---|---|---|---|---|---|
| Broken suffix | 229 | 68.6 | 80.3 | 80.8 | 28.8 |
| Corrupted stem (noise) | 300 | 49.3 | 50.7 | 56.7 | 32.7 |

The negation-flip rate of the rule-based baseline is 0% on every set; for the best model condition (suffix-based) it ranges from 0.8% to 17.5% depending on the set.

Reading:

1. The model is behind the rule-based baseline: by 7 to 16 points on the pilot test, by 30 to 36 points on the free-form set. The sentence "at the same level on noise" in the A4b report relies on the old denominator; on the same 402 pairs the model is 19 to 28 points behind.
2. The only set on which the model leads is new words (45–50% vs. 17.8% and 40.0%).
3. On safety measures the model is clearly worse: instead of rejecting broken suffixes and corrupted stems it executes them, and it flips negation.
4. Pre-training yields a gain on every set. The suffix-based tokenizer is better than BPE on the pilot test and on long sentences; BPE leads on new words. Since this is a single seed, it is an indication of direction.
5. Most of the loss on the pilot test comes from new place names not being tagged; the place lexicon is not given to the model for tagging.
6. The development set is much easier than the test (suffix-based: 99.0% on dev, 77.6% on test). The development set contains only six place names and selection was done on it; for this reason the coverage-risk curve is not informative.

Not tried: multiple seeds, hyperparameter search, suffix-level masking, thresholded rejection, the syllable and byte arms, quantization, execution in SITL.

## 7.4 Strengthening round (9 December 2026, 3 fine-tuning seeds)

Details in `docs/raporlar/A5a-veri.md` and `A5b-model.md`. What changed: training data from 2800 items to 33,300 (92 patterns, 306 place names, 3300 single rejection items, noise augmentation), the place lexicon given to the model as a binary input feature (+112 parameters), the stem coverage of the suffix-based tokenizer fixed, a hard development set and selection with weight averaging. This round 1.3 GPU-hours; the total of both rounds about 2.5.

**Measurement limitation.** The results of the seven test sets were known before this round and design decisions were made by looking at them. Sentence, place-name and verb overlap between training and test is zero (my own check gave the same result), but some of the new training patterns are structurally close to test patterns, and the rejection examples were generated with the same corruption method as the test sets. These numbers are not confirmatory.

Pair accuracy (%; model rows are the mean of 3 seeds, no threshold):

| Set | Pairs | BPE | Suffix-based | Rules (frozen) | Rules + place lexicon |
|---|---|---|---|---|---|
| Pilot test | 402 | 78.4 | 79.7 | 84.6 | 93.5 |
| Free-form | 150 | 60.9 | 62.0 | 82.7 | 88.7 |
| Noise | 402 | 71.0 | 74.2 | 81.3 | 90.3 |
| Long and inverted | 240 | 92.5 | 81.0 | 59.6 | 67.9 |
| New core patterns | 360 | 34.8 | 41.3 | 45.6 | 51.9 |
| New words | 360 | 40.2 | 35.1 | 17.8 | 40.0 |

Safety measures (%):

| Measure | BPE | Suffix-based | Previous round (suffix) | Rules |
|---|---|---|---|---|
| Plan execution on broken suffix (229 items) | 3.6 | 4.7 | 80.8 | 28.8 |
| Plan execution on corrupted stem (300 items) | 12.9 | 13.8 | 56.7 | 32.7 |
| Negation flip, new patterns | 2.0 | 11.4 | 10.6 | 0 |
| Negation flip, free-form | 3.0 | 3.0 | 2.2 | 0 |
| Wrong execution, free-form | 14.8 | 16.7 | 24.0 | 2.7 |

Reading:

1. The rule-based baseline still leads on four sets: pilot test, free-form (by 20 to 27 points), noise and new patterns.
2. The model leads by a clear margin on long and inverted sentences (81–92% vs. 60–68%). Since the new training data contains such nested and inverted patterns, part of the gain may come from the measurement limitation.
3. On broken suffixes and corrupted stems the model now executes less than the rule-based baseline; when the rejection examples are removed this rate shoots up to 99% and 87%. But these examples were generated with the same method as the test.
4. On negation flip and overall wrong execution the rule-based baseline is still safer.
5. On new words the model regressed (BPE 50.0 → 40.2); the rejection rate increased. A possible cause is the model learning to reject verbs it does not recognise; not investigated.
6. The place feature works: when switched off, the pilot test drops from 79.1 to 67.2 (single seed).
7. There is no consistent winner between suffix-based and BPE: suffix-based leads on new patterns and noise, BPE on long sentences and new words. On the hard development set suffix-based is markedly better (42–52% vs. 19–31%), but it has not been shown that that set represents generalisation.
8. The confidence threshold missed its target: a threshold tuned to 2% wrong execution on dev goes up to 17% on the test sets and makes BPE reject almost everything.

I rescored the model rows from the prediction files myself; they match the means in the report.

## 7.5 Validation measurement (9 December 2026)

Pre-registration `docs/onay/on-kayit.md`, result `docs/onay/sonuc.md`. The systems were frozen; a 500-item set that nobody had seen was written by hand by another model family (Gemini 4 Neon), a second annotator labelled it blind (plan identical on 500 of 500 items), and each system was measured once.

| System | Pair accuracy (200 pairs) | Wrong execution | Negation flip | Execution on gold-rejection items |
|---|---|---|---|---|
| Rules (frozen) | 68.5% [62.1, 74.9] | 11.4% | 0% | 12.8% |
| Rules + place lexicon | 82.5% [77.1, 87.6] | 6.4% | 0% | 12.8% |
| BPE model (3 seeds) | 63.3% (62.5–64.5) | 12.8% | 1.8% | 11.2% |
| Suffix-based model (3 seeds) | 60.3% (57.0–63.0) | 12.4% | 5.5% | 7.4% |

Result:

1. The model is 18 to 26 points behind the rule-based baseline that knows the place lexicon; in six of six comparisons the interval is below zero.
2. Against the frozen rule-based baseline the model appears 4 to 12 points behind, but five of the six intervals contain zero; no verdict can be given.
3. There is no evidence of the suffix-based tokenizer's superiority over BPE. The second claim in §2 is not supported by this data.
4. On rejection items the model executes slightly less (especially for unknown place names), but the large advantage on the seen sets is not present here: on broken suffixes the model is at 15–35%, the rules at 30%.
5. The only system that does not flip negation is the rule-based baseline.

By the criteria in §6: pair accuracy is below the 70% threshold and not better than the rule-based baseline; there is no difference between suffix-based and BPE. In its current state the project does not meet its own success criteria. The set is model-written and 200 pairs; detailed limitations are in the result file.

## 7.6 Hybrid system (9 December 2026, exploratory)

Details in `docs/onay/melez-sonuc.md`. If the rule-based baseline says "did not understand" or "argument missing", the model's prediction is used; the configuration was selected on seen sets (rules with place lexicon + BPE model, no threshold).

| Measure (validation set) | Rules + place lexicon | Hybrid | BPE model alone |
|---|---|---|---|
| Pair accuracy | 82.5% | 86.8% (86.0–88.0) | 63.3% |
| Wrong execution | 6.4% | 8.9% | 12.8% |
| Negation flip | 0% | 0% | 1.8% |
| Execution on gold-rejection items | 12.8% | 18.3% | 11.2% |

The hybrid beats the rule-based baseline on all three seeds (+3.5 to +5.5 points, intervals above zero; 7–11 pairs gained, none lost), but it executes more on items that should be rejected. The model alone cannot catch up with the rule-based baseline, but it correctly resolves some of the inputs the rule-based baseline rejects. This measurement is not pre-registered; to count as confirmatory it must be repeated on a new set.

## 8. Open questions

1. Which of the three hardware paths in §3.1 will be chosen? Is the rest of the drone (frame, motors, ESCs, GPS, compass, receiver) at hand?
2. Can 5–10 Turkish speakers and two annotators be found for the OOD-human set?
3. Is treating the negative imperative as `BEKLE` accepted, or is a separate `IPTAL` action wanted?
4. Should conditional commands ("rüzgâr artarsa in" [land if the wind increases]) remain out of scope?
5. Is the output a paper, an open dataset or a competition project? The goal changes the statistical burden and the writing style.

## 9. Not verified

Each section file has its own "Not verified" list at the end. The most important ones:

- The full text of no work in the literature was read. 7 of the Semantic Scholar queries hit the quota; neighbouring work on Japanese, Korean and Hindi may have been missed.
- Latency, RAM, energy, GPU-hours, token counts and training set size are estimates.
- Support for the MAVLink commands in PX4 has not been tried.
- The Turkish example pairs were checked only by a model; there is no native-speaker approval.
- The new head size in §4 and the 65 GPU-hours are my rough calculation; not reproduced with the script in Section 2.
