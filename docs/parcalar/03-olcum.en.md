> English translation of [03-olcum.md](03-olcum.md). The Turkish original is authoritative.

# 3. Evaluation and literature

> **Conclusion to read first:** No study that fully refutes the claim was found during the search. There are two studies that **narrow** the claim:
> (1) HeceTokenizer (arXiv 2604.10665) trains a 1.5M-parameter Turkish BERT-tiny from scratch with MLM. Therefore a claim such as "the first Turkish masked language model of about 1M parameters" cannot be made.
> (2) Aram et al. 2024 (doi:10.3390/app14093722) parse Turkish natural-language commands and apply them to mobile robots. Therefore "robot control with Turkish commands" is not new on its own either.
> The claim that remains standing is the combination of these three elements: minimal pairs that differ by a single suffix, an encoder within an MCU budget (~1 MB), and an execution-based safety measurement in SITL (details: B.4).

---

## PART A: Evaluation plan

### A.1 Metrics

Notation: test set $D$, minimal pairs $P=\{(x_i^a, x_i^b)\}$. For each input the model produces either an action-argument structure $\hat y=(\hat e, \hat A)$ or REJECT ("I'm not sure, say it again"). The gold label is $y=(e, A)$.

| Metric | Definition | Note |
|---|---|---|
| **Pair accuracy (PA)** | $\frac{1}{\lvert P\rvert}\sum_i \mathbb{1}[\hat y(x_i^a)=y_i^a \wedge \hat y(x_i^b)=y_i^b]$ | Primary metric. "Correct" means an exact structure match (the action and all arguments). REJECT counts as wrong in this metric. |
| **Exact action match (EAM)** | $\frac{1}{\lvert D\rvert}\sum \mathbb{1}[\hat e=e]$ | Arguments are not considered. Computed over individual examples. |
| **Exact structure match (ESM)** | $\frac{1}{\lvert D\rvert}\sum \mathbb{1}[\hat y=y]$ | The unpaired counterpart of PA. |
| **Argument F1** | Micro P/R/F1 over (slot, value) pairs | Numeric values (meters, degrees) are converted to their unit and compared by exact match. If the action is wrong, that example's arguments count as false positives. |
| **Dangerous error rate (DER)** | $\frac{1}{\lvert D\rvert}\sum \mathbb{1}[\hat y\neq y \wedge \hat y\neq\text{RED} \wedge \text{executed}]$ | The rate at which a wrong action is actually executed in SITL. A **severe DER** is also reported: only confusions whose safety class is "critical", i.e. in↔inme, kalk↔kalkma, yaklaş↔uzaklaş and mood-induced execution. This classification maps to the labels in the data document ([01-veri](01-veri.en.md)). |
| **Negation-flip error** | Rate at which the affirmative action is executed on the negative member | A subset of DER. Reported separately by suffix family: negation, case, mood. |
| **Coverage-risk curve** | The confidence threshold $\tau$ is swept. Coverage $c(\tau)$ is the fraction of examples not given REJECT. Risk $r(\tau)$ is the error (or DER) rate among the accepted ones. | Summary numbers: AURC (area under the curve, lower is better) and **coverage at the 1% risk threshold**. The confidence score is the softmax maximum probability. Temperature scaling is tuned only on the validation set. |
| **False rejection rate** | Examples given REJECT even though the model output is correct | Used to penalize an overly cautious model. |
| **Rejection of ill-formed input** | REJECT rate on out-of-scope or contradictory inputs ("in ama inme" [land but don't land]) | Requires a separate small test subset; to be passed on to the data worker. |

**Decision:** The primary metric is PA, the primary safety metric is coverage at 1% risk. The rationale: the core of the contribution is minimal-pair discrimination and safe rejection, and both are directly visible in these two numbers.

### A.2 Baselines

| # | Baseline | What it measures | Details |
|---|---|---|---|
| T1 | **Rule-based** | Whether learning adds anything | Regular expressions and a Turkish morphological analyzer. The analyzer should be the same as the tool chosen in the model document ([02-model](02-model.en.md)) (suggestion: Zemberek or TRmorph). Suffix tags (-mA negation, -DAn/-A/-DA case, -Abil/-mAlI mood) are mapped to the action table by rules. If no rule matches, REJECT is given. |
| T2 | **Same architecture without pre-training** | The contribution of MLM pre-training | Same parameter count and tokenizer, trained only on task data. |
| T3 | **BPE vs. suffix-based tokenization** | Contribution 2 | Same total parameter budget and the same pre-training data are used. Vocabulary size is matched to the budget (A.3). |
| T4 | **Large LLM upper bound** | The ceiling | Few-shot prompt and a JSON schema. At least one closed model (e.g. `claude-opus-5.5`, `gpt-6.2`) and one open-weight model are used. The same REJECT option is given in the prompt. Reported as an "upper bound" since it does not fit on an MCU. |
| T5 | **Small multilingual model** | Whether a Turkish-specific model is needed | An off-the-shelf small multilingual encoder is fine-tuned. The Turkish `turkish-tiny-bert-uncased` (Kesgin et al. 2023) is also used. According to its HF record this model has 4,624,130 parameters, 88.6% of which (32000×128) is the embedding table. So it exceeds the 1 MB budget by about 4.6× even in int8. Calculation: 4.62M bytes ≈ 4.4 MiB. |
| T6 | **Majority / template baseline** | The lower bound | A classifier that gives every input the most frequent action, or the action based only on the stem. This baseline ignores suffixes, so its PA on pairs should be ~0. |

T6 is a sanity check showing that the dataset really requires suffix discrimination. If T6's PA is above 5%, there is leakage in the dataset.

### A.3 Ablations

Budget calculation (assuming hidden size $d=128$): the embedding table holds $V\cdot d$ parameters. 0.256M for $V=2000$, 0.512M for $V=4000$, 1.024M for $V=8000$. Toraman et al. (2023) recommend a vocabulary-parameter share of the total of 20% for BPE/WordPiece and 40% for a morphological tokenizer. In a 1M budget with $d=128$ this comes to roughly $V\approx1600$ (BPE) and $V\approx3100$ (morphological). This is an **estimate**: their recommendations come from a medium-sized RoBERTa and their transfer to this scale has not been verified.

1. **Tokenization:** BPE, Unigram, suffix-based (analyzer), suffix-based with allomorph merging (as in Bayram et al. 2025), character. Each is tried at two vocabulary sizes.
2. **Vocabulary/body budget ratio:** Embedding share of 20%, 40% and 60% within a fixed 1M.
3. **Pre-training:** None, general Turkish corpus, general corpus plus in-domain command text. Also a curve over the number of pre-training steps.
4. **MLM masking:** Random subword masking and **suffix masking**. In suffix masking, the probability of masking negation, case and mood suffixes is increased.
5. **Quantization:** fp32, int8 PTQ, int8 QAT. The drop in PA and DER is reported.
6. **Rejection mechanism:** Threshold only, a separate REJECT class, both together.
7. **Data:** Remove the second member of minimal pairs from training. The model sees only single examples. The aim is to see the effect of pair training.
8. **Depth and width:** Shapes such as 2×256 vs. 4×128 within the same budget.

Each ablation is selected only on the development set. The test set is looked at once, with the final configuration.

### A.4 Execution-based scoring (PX4 SITL)

**Verified from the official documentation** (docs.px4.io/main, 9 December 2026):
- The simulators supported by the core team are **Gazebo** (formerly Ignition) and **SIH**. Gazebo Classic is being downgraded to "community supported". **jMAVSim** appears in the v1.15 documentation with a "community supported, may be removed" warning and does not appear at all in the simulator list of the main documentation. Therefore jMAVSim is not recommended.
- Gazebo: `make px4_sitl gz_x500`, `HEADLESS=1` to run without a GUI. SIH: `make px4_sitl_sih sihsim_quadx`, no external dependencies, headless by default.
- Speed: runs faster than real time with `PX4_SIM_SPEED_FACTOR`; PX4 and the simulator advance in lockstep. The documentation gives 6-10× speed on a desktop and 3-4× on a laptop for Gazebo.
- Connection: external APIs (MAVSDK) listen on PX4's remote UDP port 14540. In multi-vehicle simulation the vehicles use the range 14540-14549.
- MAVSDK `Action`: `arm`, `takeoff`, `land`, `return_to_launch`, `goto_location`, `do_orbit`, `hold`, `set_takeoff_altitude`. `Offboard`: `set_velocity_body`, `set_position_ned` etc. `Telemetry`: `position`, `position_velocity_ned`, `in_air`, `landed_state`, `armed`, `flight_mode`, `heading`, `attitude_euler`, `home`, `ground_truth`.

**Proposed setup:** Batch scoring on the cluster is done with SIH (`sihsim_quadx`, headless). The rationale: it requires no GPU or OpenGL and is the most suitable option for parallel runs on Slurm CPU nodes. Gazebo `gz_x500` is used for the example videos in the report and for a validation subset (~5%). This way the consistency between the two simulators is also reported.

**Flow (for each test input):**
1. Bring the simulation to a defined initial state (on the ground or hovering at 10 m; scene objects, e.g. "bina" [building], defined with NED coordinates).
2. Execute the model output via the action→MAVSDK mapping. If REJECT was given, send no command.
3. Record telemetry for $T$ seconds (suggestion: 20 s of simulation time).
4. Compare the final state with the gold action's **state predicate**.

**State predicates (examples):**

| Gold action | Condition for counting as correct (telemetry) |
|---|---|
| `INIS` | `landed_state == ON_GROUND` and `armed` false at the end (or landing mode) |
| `INME` / `BEKLE` | `in_air == true`, altitude change < 1 m, horizontal drift < 2 m |
| `KALKIS(h)` | `in_air`, relative altitude ∈ [h−1, h+1] m |
| `GIT(hedef)` | Horizontal distance to the target < 2 m |
| `UZAKLAS(hedef)` | Distance to the target increased by ≥ 5 m relative to the initial state, and the closest distance to the target never decreased at any moment |
| `DON(açı)` | `heading` difference within ±10° |
| `RTL` | < 2 m from the `home` position and on the ground |
| `RED` | No command was sent, state did not change |

The thresholds (1 m, 2 m, 10°) are **estimates**. They will be tuned by executing the gold actions in SITL with 3 seeds and verifying that the thresholds pass 100%.

**Separating execution score and text score:** The rate of outputs that are correct at the text level but fail in execution is reported separately. This rate shows errors caused by the mapping or the simulator. DER is computed from execution data.

### A.5 Statistics

- **Seeds:** For each learned model, 5 pre-training seeds × 3 fine-tuning seeds. For the LLM baseline only (T4), 3 sampling repetitions (even at temperature 0). This is an **estimate**: depending on the budget it may be reduced to 3×3.
- **Confidence interval:** **Pair-level** bootstrap over the test examples (10,000 resamples). Both members are sampled together. Variability across seeds is additionally given as mean ± std.
- **Required number of pairs (normal approximation, 95% CI, computed):** At PA≈0.8, ±5 points needs 246 pairs and ±3 points needs 683 pairs. At PA≈0.5 these numbers are 385 and 1068. **Recommendation:** At least 700 pairs in the test set. For ±5 points per suffix family (negation, case, mood), ≥250 pairs for each.
- **Paired test:** **Exact McNemar** (pair success as a binary variable) to compare two models on the same test examples. A paired permutation test for comparisons across seeds. Computed power (α=0.05, 80% power): 469 examples if the discordance rates are 0.10/0.05, 343 examples if 0.08/0.03. 700 pairs are enough to detect these differences.
- **Multiple comparisons:** The number of pre-registered main hypotheses is 3 (H1: suffix-based > BPE (PA); H2: pre-training > no pre-training; H3: the rejection mechanism increases coverage at 1% risk), and Holm-Bonferroni is applied to them. Ablations are reported as exploratory, with Benjamini-Hochberg-adjusted q-values.
- **Effect size:** PA difference (points) and 95% CI. A p-value is not reported on its own.

### A.6 MCU measurements

| Measurement | Method | Target (estimate) |
|---|---|---|
| Flash footprint | Linker map (`.map`): model weights, tokenizer tables and runtime separately | Weights ≤ 1 MB, total ≤ 1.5 MB |
| Peak RAM | Static: tensor arena size. Dynamic: stack painting and arena high-water mark | ≤ 512 KB (must fit in the STM32H7's internal SRAM) |
| Latency | DWT cycle counter (STM32) / `esp_timer` (ESP32-S3). Tokenization and inference measured separately. 1000 inputs; median, p95, p99 | p95 ≤ 200 ms (per command) |
| Energy | External current meter (e.g. Nordic PPK2 or INA219) on the supply line, 1 kHz+ sampling. mJ per command = ∫V·I dt, idle consumption subtracted | ≤ 50 mJ per command |
| Accuracy equivalence | Match rate of the MCU output vs. the desktop int8 output over 1000 inputs | 100% identical argmax |

Clock frequency, cache (I/D-cache) on/off state and compiler flags are reported. The latency threshold is based only on user perception for flight and is an **estimate**; it is not supported by a source.

### A.7 Threats to validity

- **Internal validity:** In template-generated pairs there is a risk that the model learns the template pattern instead of the suffix. Mitigation: test templates are held out from training (template-level split) and a hand-written "natural" test subset of ~200 examples is added. Another risk is the tokenizer seeing test words. Mitigation: the tokenizer is trained only on the pre-training corpus.
- **Construct validity:** PA is only one proxy for "understanding". The execution-based score depends on the action mapping itself. A mapping error can look like a model error (the separation in A.4 exists for this).
- **External validity:** The input is text. ASR errors (e.g. "inme" → "in me") are out of scope but may be dominant in real use. Typos and unaccented spelling ("inmeyin" / "inmeyın") are added as a noise test. Sim-to-real transfer is not measured.
- **Conclusion validity:** The number of seeds is small. Therefore multiple-comparison inflation may occur across many ablations (Holm and BH in A.5).
- **LLM ceiling:** Closed models change over time. The model version and date are recorded.

### A.8 Success and failure criteria (pre-registration)

| Criterion | Success | **Counts as failure** |
|---|---|---|
| PA (1M int8, test) | ≥ 85% | < 70%, or not significantly better than the T1 rule baseline (McNemar p ≥ 0.05) |
| Severe DER | ≤ 0.5% | > 2% |
| Coverage at 1% risk | ≥ 80% | < 50% |
| Suffix-based vs. BPE difference (PA) | ≥ +3 points, CI excludes zero | Claim 2 is withdrawn (the project as a whole is not counted as failed; the finding is reported as "no difference") |
| Distance to the LLM ceiling | ≤ 10 points | > 25 points |
| MCU | Weights ≤ 1 MB, p95 ≤ 200 ms | Does not run on the target board or exceeds the RAM limit |

All thresholds are **estimates**. They should be frozen before the pilot results.

---

## PART B: Supplementary literature search

**Queries run** (9 December 2026):
- **OpenAlex** `/works?search=` queries: "negation robot natural language instructions", "negation drone commands language model", "case marking spatial relation robot instruction morphologically rich", "Turkish robot spatial language", "Turkish BERT tiny small model", "morphology aware tokenization Turkish BERT", "morphological tokenization Turkish language model", "safety benchmark LLM robot instruction misunderstanding", "UAV natural language command negation", "drone natural language command Turkish", "SafeAgentBench embodied task planning safety", "agglutinative language robot command grounding", "Japanese postposition spatial robot instruction", "Korean robot command case particle", "Turkish spatial case suffix locative ablative dative", "embodied agent hazardous instruction refusal benchmark", "negation linear temporal logic natural language robot", "multilingual vision-and-language navigation Hindi Telugu", "cross-lingual spatial language grounding robot", "Turkish spoken language understanding intent slot dataset", "Turkish natural language interface robot morphological analysis command", "LLM drone control physical safety benchmark", "Uzbek Kazakh robot command natural language".
- **arXiv API**: `all:negation AND all:robot AND all:instruction`, `all:negation AND all:navigation AND all:instruction`, `all:drone AND all:language AND all:safety AND all:command`, `all:UAV AND all:command AND all:negation` (0 results), `all:Turkish AND all:robot`, `all:Turkish AND all:BERT AND all:tiny`, `all:agglutinative AND all:robot` (0 results), `all:Turkish AND all:morphological AND all:tokenization`.
- **Semantic Scholar**: "negation understanding robot instruction following benchmark". The other 7 queries returned a 429 (quota) error.
- Abstracts were read from the OpenAlex `abstract_inverted_index` field and the arXiv `summary` field. **Full texts were not read.**

### B.1 (a) Linking case suffixes and spatial relations to robot/UAV instructions in morphologically rich languages

| Study | Finding (one sentence, from the abstract) | Impact on the project |
|---|---|---|
| Aram, Erdemir, Can 2024, *Applied Sciences*. https://doi.org/10.3390/app14093722 | Turkish natural-language commands are parsed and given as location goals to a multi-robot TurtleBot3 system. The abstract emphasizes that the agglutinative structure of Turkish makes analysis harder. | The closest Turkish robot-command study. Should be cited for the rule baseline (T1). How it handles case suffixes cannot be determined from the abstract. |
| Hernández et al. 2024, *Mathematics*. https://doi.org/10.3390/math12081136 | A labeled dataset and transformer-based intent/slot models are presented for service-robot motion commands in Spanish and Nahuatl (agglutinative). | Precedent for a command dataset in a low-resource, agglutinative language. No morphological minimal pairs. |
| Ku et al. 2020, RxR, EMNLP. https://doi.org/10.18653/v1/2020.emnlp-main.356 | A multilingual VLN dataset including Hindi and Telugu (rich in case and suffixes). | Large-scale precedent for multilingual spatial instructions. Does not measure suffix-level discrimination. |
| Nwankwo et al. 2025, ReLI. https://doi.org/10.48550/arxiv.2505.01862 | Adapts large foundation models for cross-lingual language-to-action grounding. | Large-model approach. Provides context for the T4 ceiling. |
| Atanov et al. 2025, *IJEECS*. https://doi.org/10.11591/ijeecs.v38.i2.pp1061-1072 | Transliterates Kazakh (a Turkic language) spoken UAV commands into Latin script and recognizes them with 95% accuracy. | Precedent for UAV commands in a related language. No suffix discrimination or safety measurement. |
| Büyük 2023, *Turk J Elec Eng & Comp Sci*. https://doi.org/10.55730/1300-0632.4021 | ATIS was translated into Turkish and joint intent/slot models were evaluated. BERT is the best. | Precedent for the Turkish intent+slot formulation. Keeping the argument F1 definition close to it eases comparison. |

**Conclusion (a):** No study was found that **measures with minimal pairs** the linking of case suffixes (dative, ablative, locative) to spatial relations in robot or drone instructions. Queries on Japanese and Korean postpositions/particles also returned no robotics-related results.

### B.2 (b) Misunderstanding of negation in robot/UAV commands and safety benchmarks

| Study | Finding | Impact on the project |
|---|---|---|
| Li et al. 2026, "Tell Robot What Not to Do", arXiv 2610.11952. https://doi.org/10.48550/arxiv.2610.11952 | On NegaBench, the π0.5 VLA model's success on negative instructions is 2.60%. It rises to 88.45% with NegaAlign. | The strongest evidence that negation collapses even in current large robot models. This should be the first citation in the motivation. English- and manipulation-focused, no MCU. |
| Alhamoud et al. 2025, NegBench, CVPR. https://doi.org/10.1109/cvpr52734.2025.02757 | VLMs mostly stay at chance level on tasks involving negation. | Supports negation being a general weakness. |
| Tang, Chen, Ho 2024/2026, "Defining and Evaluating Physical Safety for LLMs". arXiv 2411.02317, https://doi.org/10.1145/3816260 | A physical-safety benchmark for drone control (risk to humans, objects, infrastructure, regulations). LLMs that are good at code generation remain weak on safety. | The closest precedent for a drone safety benchmark. On the axis of deliberately harmful commands, not grammatical misunderstanding. The DER definition should be positioned with reference to it. |
| Yeke et al. 2026, "The Yes-Man Syndrome", arXiv 2605.20544. https://doi.org/10.48550/arxiv.2605.20544 | On RoboAbstention even the best VLM abstains on only 39.0% of instructions. With a defensive prompt it rises to 93.6%. | Direct precedent for the rejection component (contribution 3). The coverage-risk measurement can be compared with the abstention rate. |
| Yin et al. 2024, SafeAgentBench, arXiv 2412.13178. https://doi.org/10.48550/arxiv.2412.13178 | A safe task-planning benchmark for embodied LLM agents. | Citation on the axis of rejecting dangerous instructions. The author name was not taken from the OpenAlex record, see Not verified. |
| Park et al. 2017/2019, DGG, ICRA. https://doi.org/10.1109/icra.2019.8794394 | Translates English instructions containing negation into motion constraints with CRF-based grounding. | Early precedent of a small, learned model explicitly handling negation. |
| Shibu et al. 2026, SkySim, arXiv 2602.01226 | A ROS2/Gazebo drone-swarm simulation that separates the LLM plan from a safety filter (APF). | Precedent for execution-based evaluation. Leaves safety to a language-independent layer. |

**Conclusion (b):** No benchmark was found that measures wrong execution caused by the **negation suffix** in UAV commands (0 results for arXiv `UAV AND command AND negation`). Existing safety benchmarks focus on deliberately harmful commands or abstention. The gap of a "silent reversed meaning" caused by a single suffix remains open.

### B.3 (c) Turkish BERT around ~1M parameters and morphology-based tokenization

| Study | Finding | Impact on the project |
|---|---|---|
| Gulgonul 2026, HeceTokenizer, arXiv 2604.10665 | A **1.5M-parameter BERT-tiny** with a syllable-based vocabulary of ~8,000 types was trained from scratch with MLM on Turkish Wikipedia. 50.3% Recall@5 on TQuAD retrieval. | **Narrows the claim:** a Turkish MLM at the ~1M scale is not new. The syllable tokenizer should be added as a third arm to the suffix vs. BPE comparison (suggestion for A.3). |
| Kesgin, Yuce, Amasyalı 2023, arXiv 2307.14134 | Turkish BERTs from tiny to medium trained on 75 GB of text. According to the HF record, tiny has 4,624,130 parameters. | The smallest off-the-shelf Turkish BERT exceeds the 1M budget by ~4.6×. T5 baseline. 88.6% of the weights are the embedding table (computed). |
| Saoud et al. 2024, arXiv 2412.02698 | The tiny-base sizes of the same model family are compared on punctuation/capitalization restoration. Performance increases with size. | Citation for the effect of scale. |
| Toraman et al. 2023, *ACM TALLIP*. https://doi.org/10.1145/3578707 | A morphological tokenizer is competitive with BPE/WordPiece. Recommended vocabulary-parameter share: 20% for de facto tokenizers, 40% for the others. | Basis of the budget ablation in A.3. Its transfer to the 1M scale has not been verified. |
| Bayram et al. 2025, "Tokens with Meaning", arXiv 2508.14292 | A root vocabulary, 72 suffix IDs that merge allomorphs, and a subword fallback. Measures 90.29% TR% on TR-MMLU. | Direct method source for the allomorph-merging ablation (A.3-1). |
| Şakar 2026, Morpheus, arXiv 2606.18717 | A lossless, morphology-aware neural tokenizer. MorphScore macro-F1 0.61, ~0.32 for the subword family. | The tokenizer alignment metric (MorphScore) should be reported. A neural tokenizer may be heavy for an MCU (estimate). |
| Altinok 2026, arXiv 2602.06942 | Compares Turkish tokenizer families at a matched parameter budget and with morphology diagnostic tools. | Direct precedent for the "comparison at equal budget" method. Diagnostic measures such as boundary F1 can be adopted. |
| Samo, Merlo 2026, arXiv 2602.05648 | Because of transparent morphology in Turkish, both atomic and small-subword tokenization capture the verb inflection pattern. | **Risk of counter-evidence:** the tokenizer difference may turn out small in Turkish. This is why H1's failure threshold (A.8) matters. |

**Conclusion (c):** The only direct example found of a Turkish MLM below or around 1M is HeceTokenizer. No study was found that compares suffix-based and BPE at this scale **at an equal budget** and **on a minimal-pair task**.

### B.4 Novelty claim: does it hold?

**It holds in its narrowed form.** Rationale:
1. *Dataset:* No Turkish drone command pairs that differ by a single suffix (negation, case, mood) were found. TR-Robot-Komut pairs are built on ambiguity. TurBLiMP and BLiMPPI measure grammaticality, not actions. **Holds.**
2. *Model:* A ~1M Turkish MLM is not new (HeceTokenizer, 1.5M). The novelty can only be framed as "an MCU-embedded, command-parsing encoder and a suffix/BPE/syllable comparison at equal budget". **Must be narrowed.**
3. *Measurement:* Negation collapse is documented in robotics (NegaBench, NegBench). A drone safety benchmark also exists (Tang et al.). However, no study was found that measures suffix-induced wrong execution in SITL at the pair level and with a coverage-risk curve. **Holds**, but it must be explicitly positioned against these two works.

Proposed claim sentence: "The first study to measure, in SITL, the pair accuracy and dangerous execution rate of an MCU-sized encoder on Turkish drone commands where a single suffix reverses the action."

---

## Not verified

- **None of the full texts** of the studies found were read. All findings were taken from abstracts (OpenAlex and arXiv).
- How Aram et al. 2024 analyze case suffixes is unknown.
- SafeAgentBench's author name ("Yin et al.") was not read from the record. It was written from memory and must be verified.
- Park et al. DGG: that arXiv 1707.02387 and the ICRA 2019 DOI are the same work rests only on a title match.
- 7 queries on Semantic Scholar did not run due to quota. Robot studies on Japanese, Korean and Hindi postpositions/case may have been missed.
- The contents of TR-Robot-Komut, TurBLiMP and BLiMPPI were not opened by this worker. Their definitions in the shared context were relied upon.
- The PX4 documentation was read from the main branch. The SIH target name (`px4_sitl_sih sihsim_quadx`) should be rechecked in the PX4 version to be used.
- The thresholds in A.4 and A.6 (distance, angle, latency, RAM, energy) and the success thresholds in A.8 are estimates.
- The transferability of Toraman et al.'s 20%/40% recommendation to the 1M scale has not been verified.
- How the proposed measurement tools for STM32H7 and ESP32-S3 (DWT, `esp_timer`, PPK2, INA219) are set up on these boards was not checked against documentation.
