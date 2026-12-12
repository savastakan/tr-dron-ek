> English translation of [02-model.md](02-model.md). The Turkish original is authoritative.

# 2. Model and deployment

This section describes the structure, tokenization, pre-training, task heads, quantization and microcontroller port of an approximately 1 MB int8 Turkish masked encoder. All numbers were computed in Python (`~/miniconda3/envs/seal/bin/python`) with the formulas below. Estimates are marked **(estimate)**. The section ends with a single recommended configuration (§2.8).

## 2.1 Definition of the budget

- **Hard limit:** the model file in Flash (weights, scales, biases, LayerNorm parameters) ≤ 1,000,000 bytes. Tokenizer tables come on top of this; the total must not exceed 1 MiB (1,048,576 bytes). This leaves about 48 KB for the tokenizer. Tokenizer tables also count toward the budget, because that is the condition for a fair comparison between suffix-based and BPE (§2.3).
- **Unit of measurement:** as the Opt.Gear-1M card suggests, the theoretical parameter count is not enough; the `.rodata` size in the final ELF file is measured (see §2.6).
- **Counting rule (int8):** matrix weight 1 byte; for each output row an fp32 scale (4 B) and an int32 bias (4 B); LayerNorm γ/β fp32; embedding table int8 with an fp32 scale per row.
- **Task heads** were accounted for: 24 action classes (including reject) and 15 BIO argument labels (7 slots × 2 + O). The MLM output layer shares its weights with the embedding; since it is used only in pre-training it does not enter the deployment size, but it is shown in a separate column.
- **Architecture:** BERT-style encoder applying LayerNorm before the sublayer (pre-LN); position information is given by RoPE. If a learned absolute position table is chosen instead, it adds 64 positions × d ≈ 6–9 thousand parameters and does not change the results.

Formulas (including biases):
- embedding = V·d (V·e + e·d for factorized embedding)
- per layer = 4d² + 4d (attention) + 2·d·f + f + d (feed-forward) + 4d (two LNs)
- heads = 24(d+1) + 15(d+1)
- MAC/inference ≈ S·L·(4d² + 2df) + 2·L·S²·d + head

## 2.2 Concrete configurations

Five configurations were computed. All are below the 1,000,000-byte limit (S = length of a typical command in tokens, **estimate**: 32 for subword, 96 for byte).

| Configuration | V | d | L | f | Number of heads | Embedding | Layers | Task heads | Total params (deployment) | Embedding share | int8 bytes | int4 g32 bytes | MLM extra (training only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A wide vocabulary | 6144 | 96 | 3 | 384 | 2 | 589,824 | 335,520 | 3,783 | 929,319 | 63% | 976,344 | 522,741 | 15,648 |
| B balanced | 4096 | 112 | 4 | 288 | 2 | 458,752 | 463,936 | 4,407 | 927,319 | 49% | 973,768 | 521,616 | 16,976 |
| C deep-narrow | 2048 | 128 | 5 | 256 | 2 | 262,144 | 662,400 | 5,031 | 929,831 | 28% | 978,104 | 523,029 | 18,816 |
| D byte | 260 | 144 | 5 | 320 | 3 | 37,440 | 883,600 | 5,655 | 926,983 | 4% | 974,200 | 521,427 | 21,428 |
| E factorized embedding (e=48) | 8000 | 128 | 4 | 256 | 2 | 390,144 | 529,920 | 5,031 | 925,351 | 42% | 990,136 | 520,509 | 24,768 |

Computed activation memory and workload. The RAM columns cover concurrent buffers: residual stream, LN output, q/k/v, attention scores of heads processed sequentially, and the FFN intermediate layer.

| Configuration | MAC / inference | Activation RAM (fp32) | Activation RAM (int8) |
|---|---|---|---|
| A | 11,255,040 | 118,784 B | 29,696 B |
| B | 15,654,016 | 116,736 B | 29,184 B |
| C | 25,324,032 | 139,392 B | 34,848 B |
| D | 97,531,776 | 509,952 B | 127,488 B |
| E | 18,086,912 | 122,880 B | 30,720 B |

Commentary:
- **Embedding share.** Toraman et al. (2022, arXiv:2204.08832, abstract read) recommend, for Turkish, an embedding share of the total parameters of 20% for BPE/WordPiece and 40% for morphological and word-level tokenizers. At the 1M scale these ratios shrink V a lot (20% → V≈1500 at d=128). Therefore B (49%) and C (28%) should be tried as the two extremes. These ratios were found on medium-sized models; whether they carry over to 1M is an assumption to be tested separately.
- **D (byte).** The embedding cost is almost zero and the budget goes to depth. But since the sequence is about 3× longer, the MAC load is about 6× that of B and it has the highest RAM.
- **E (factorized embedding, ALBERT-style).** Carries a large vocabulary cheaply, but inserts an e×d projection and embedding capacity drops at e=48.

## 2.3 Tokenization

### Options

| Option | Tool and license (verified) | Vocabulary size | Embedding cost (d=112, int8) | Effect on sequence length |
|---|---|---|---|---|
| BPE / Unigram | SentencePiece (Apache-2.0), HF tokenizers (Apache-2.0) | 2k–8k | 4096 → 459 KB + 16 KB scales | Baseline; in Turkish it often does not split at the suffix boundary **(estimate)** |
| WordPiece | HF tokenizers (Apache-2.0) | 2k–8k | Same as BPE | Close to BPE |
| Suffix-based, rule-based analyzer | Zemberek-NLP 0.21.0 (Apache-2.0; Java; last commit December 2026); TRmorph (MIT; foma/xfst; last commit 2018) | root + suffix inventory, fixed at 4096 | Same as BPE (if V is equalized) | ~2–3 pieces per word **(estimate)** |
| Suffix-based, unsupervised | Morfessor 2.0 (BSD-2-Clause; PyPI 2.0.6; last commit 2020) | adjustable | same | Close to morphemes but segments may be inconsistent |
| Character / byte | none (UTF-8 bytes + special tokens) | 260 | 37 KB | ~3× longer (configuration D) |

### On-device execution constraint

Neither Zemberek (Java) nor TRmorph can run on a microcontroller. TRmorph's README says "2.3 MB. 53564 states" for the full analyzer automaton; that is more than twice the budget. I therefore propose building the suffix-based tokenizer in two stages:

1. **Training side (offline):** the corpus is passed through Zemberek's analysis and disambiguation stages. Roots and surface suffixes are extracted (e.g. "binadan" → `bina` + `##dan`, "inme" → `in` + `##me`, "inebilirsin" → `in` + `##ebil` + `##ir` + `##sin`). The most frequent roots and suffixes form the V=4096 vocabulary. Pieces not in the vocabulary fall back to subword or byte.
2. **On device:** a small decoder written in C runs: longest root match, then a finite suffix-sequence table (vowel-harmony and consonant-assimilation allomorphs are kept as separate tokens), then byte fallback. The root list and suffix table are about 30–45 KB **(estimate)**, i.e. they fit in the 48 KB tokenizer share. How closely the on-device decoder matches Zemberek's segmentation should be measured and reported on in-domain commands. The target is 98% or higher; this is a target, not a measured value.

**Allomorph or abstract suffix?** My recommendation is to keep surface allomorphs (`##dan` and `##den` as separate tokens). Rationale: the on-device decoder cannot do contextual disambiguation, whereas the surface form can be extracted deterministically. Abstract suffix labels (Abl, Neg, Able) are used only in training, for masking decisions (§2.4).

### Fair comparison

The main comparison is set up as follows: BPE and the suffix-based tokenizer are given **the same V (4096)** and **the same architecture (B)**. This makes the parameter count and int8 bytes exactly the same. The only difference is the segmentation. The flash size of the tokenizer tables is measured separately and added to the total budget.

In the secondary comparison **total flash bytes are kept equal** (model + tokenizer ≤ 1 MiB). The byte model D spends the bytes it saves on the vocabulary on depth.

For each condition the following are reported: tokens per word (fertility), on-device latency, and pair accuracy (both members being correct together). Each configuration is trained with 3 seeds; differences are given together with between-seed variability.

## 2.4 Masked pre-training

### Corpus candidates (verified from the HF Hub API and data cards)

| Corpus | License | Size (per source) | Note |
|---|---|---|---|
| FineWeb-2 `tur_Latn` (HuggingFaceFW/fineweb-2) | ODC-By 1.0 + Common Crawl terms of use | 41,933,799,420 words, 95,129,129 documents, 125.53 GB on disk | Deduplicated, language-filtered; main source |
| Wikipedia tr, 20231101 (wikimedia/wikipedia) | Tags: CC BY-SA 3.0, GFDL | 534,988 articles, 997,254,242 bytes | Clean, encyclopedic, poor in verb moods |
| BellaTurca (turkish-nlp-suite) | CC BY-SA 4.0 | Table: 105,157,983 examples, 30.89 billion words, 246.5 GB | Subsets: AkademikDerlem, ÖzenliDerlem, ForumSohbetleri (close to spoken language), temiz-OSCAR, temiz-mC4 [clean OSCAR, clean mC4]. The card says 245 GB in one place and 265 GB in the summary |
| CulturaX (uonlp/CulturaX) | Access-gated, card could not be read | — | Will not be used (see Not verified) |

A few billion tokens are enough for 1M parameters. Recommendation: a random subset of about 1 billion words from FineWeb-2 `tur_Latn`, all of Wikipedia tr, and 200 million words from BellaTurca ForumSohbetleri. The last one is included to increase imperative mood and second-person singular forms.

### In-domain mix

1. **Stage 1 (general MLM):** about 2 billion tokens; 95% general corpus, 5% synthetic command text.
2. **Stage 2 (domain adaptation):** about 200 million tokens; 50% general, 50% synthetic commands and drone/flight narration.

The synthetic text comes from the data section's template generator. **The templates and word combinations of the test pairs are excluded from pre-training**; otherwise the measurement is open to leakage.

### Masking strategy

- **Baseline:** 15% of tokens are masked (80/10/10 rule), with whole-word masking.
- **Suffix-level masking (proposed contribution):** half of the masks are allocated to suffix tokens, especially negation (-me/-ma), case (-dan/-a/-da), abilitative (-ebil) and necessitative (-meli) suffixes. Which token corresponds to which morpheme is known from the offline Zemberek labels. The same is applied to the BPE model: BPE pieces are aligned to Zemberek's morpheme boundaries and the piece containing the boundary is masked. This equalizes the masking target of the two tokenizers.
- **Ablation:** (i) baseline only, (ii) baseline + suffix masking. This comparison separates whether the contribution comes from masking or from the tokenizer.

### Distillation

- **Teacher:** dbmdz/bert-base-turkish-cased (BERTurk; MIT; 111,243,010 parameters). A smaller candidate, ytu-ce-cosmos/turkish-tiny-bert-uncased (MIT; 4,624,130 parameters; d=128, L=2, V=32000), also exists, but it is already close to the 1M scale and most of its parameters are embedding.
- **Recommendation:** **task-level distillation** only. The teacher is fine-tuned on the command data; the student imitates the action and argument logits with a KL loss. Since the vocabularies differ, MLM logit distillation cannot be applied. Hidden-state distillation also requires word-level pooling and is not worth its complexity.

## 2.5 Fine-tuning heads

- **Action classification:** [CLS] output (or mean pooling) → linear layer → 24-class softmax. One of the classes is an explicit `ANLAŞILAMADI` class and is trained with negative examples. esp32-command-llm teaches rejection the same way, with negative examples.
- **Argument extraction:** token-level BIO tagging; the slots are direction, distance, unit, altitude, speed, angle and target. The values of numbers come not from the model but from a deterministic parser in C ("on beş metre" → 15). Digits are tokenized individually; esp32-command-llm also tokenizes numbers digit by digit. This parser also performs a validity check for the resulting action (altitude limit, geofence). In the worst case a model error results in a "reject" outcome.
- **Confidence estimation for rejection:**
  1. The maximum softmax probability is calibrated with temperature scaling on the development set.
  2. The threshold τ is chosen as the smallest value satisfying "wrong execution ≤ 1%" on the development set.
  3. The minimum of the BIO probabilities of the argument slots also enters the threshold: if the action is clear but an argument is uncertain, it is still rejected.
  4. The coverage–risk curve is reported.

  These take only a few hundred operations on the MCU. Ensembles and MC-dropout were left out because they multiply inference cost.
- **Loss:** action CE + BIO CE + (if any) distillation KL. Pairs differing by a single suffix are put in the same mini-batch. An additional pair-consistency loss is tried only as an ablation.

## 2.6 Quantization

| Method | What is done | When |
|---|---|---|
| PTQ int8 | Weights per-channel symmetric int8; activations per-tensor int8, with a calibration set of ~500 commands | First deployment |
| QAT int8 | Fake quantization in the last 1–2 epochs of fine-tuning (PyTorch FX/eager) | If PTQ drops pair accuracy by more than 1 point |
| Mixed | Matrix multiplications int8; LayerNorm, softmax and GELU fp32. STM32H7 and ESP32-S3 have a hardware FPU; for d≤144 these operations are cheap **(estimate)** | Default |
| W4 (int4 weights, g=32) | 4 bits per weight + fp16 scale per group (~4.5 bits) | Secondary experiment |

- **int4 experiment:** according to the int4 column in the table, the same architectures take ~0.52 MB. So a model of about 1.8M parameters can fit in 1 MB. Opt.Gear-1M also uses W4A32 in deployment (q4 weights, q16 embedding/LM head). The operator table in the CMSIS-NN README lists "int4 weights + int8 activations" for Fully Connected and Conv, but not for Batch Matmul. Fixed-weight layers can move to int4; the Q·Kᵀ product in the attention scores should stay int8.
- **Recommended experiment order:** PTQ int8 first. If the loss is large, QAT int8. Then "1.8M parameters W4 in the same 1 MB" is compared with "1M parameters int8".
- **Embedding table:** int8 with a per-row scale. At V=4096 the scales take 16 KB; with fp16 scales this drops to 8 KB.

## 2.7 MCU deployment

### Target hardware (from manufacturer pages)
- **STM32H743:** Cortex-M7, 480 MHz, up to 2 MB flash, 1 MB SRAM, 16+16 KB L1 cache.
- **ESP32-S3:** dual-core Xtensa LX7, 240 MHz, 512 KB SRAM, 384 KB ROM, external octal flash/PSRAM, vector (PIE) instructions for neural networks.

The model runs not on the drone's flight controller (PX4) but on a companion MCU connected to it via MAVLink.

### Reference points (pages opened and read)
- **Opt.Gear-1M:**
  - Hardware and software: STM32H747I-DISCO, Cortex-M7 400 MHz; W4A32; embedded C runtime.
  - Measured speed: **20 tokens/s, 50 ms/token**.
  - Measured memory: `.text/.rodata` 1,596,400 B (including runtime code, 4-bit weights, 16-bit embedding and LM head); total static RAM 449,032 B.
  - Model: d=128, 5 layers, V=2048 byte-level BPE, embeddings not tied.
  - My derivation **(estimate)**: ~0.74M MAC per token × 20 tokens/s ≈ **15 MMAC/s**. This is the effective speed of matrix-vector (autoregressive) execution.
- **esp32-command-llm:**
  - Model and hardware: 580K parameters (`base`: dim 96, 5 layers, 6/3 heads, hidden 256), fp32, ESP32-S3-WROOM-1-N16R8 (16 MB flash, 8 MB PSRAM); the model is mapped into PSRAM.
  - Size: `base` is 2.2 MB in fp32; `data/en/model.bin` in the repository is 2,332,828 B.
  - **No on-device measured latency is published.** Although the firmware prints ms and tokens/s on every response, there are no numbers in the README.
  - Measured accuracy: 98.9% (Eng.) and 99.1% (Spa.) on in-template validation; 30/31 (Eng.) and 31/31 (Spa.) on a hand-written 31-command test.
  - The DaveBben/esp32-llm port it builds on: **19.13 tokens/s** with the 260K stories260K (240 MHz, two cores, ESP-DSP). My derivation **(estimate)**: ≈ **5 MMAC/s** fp32.

### Latency estimate (all estimates; not to be published without on-device measurement)

The encoder processes the whole command in a single forward pass. Since the output is not generated token by token, weights are reused across S tokens; therefore the matrix-vector speeds above are pessimistic lower bounds. The ranges are assumptions: 0.25–0.5 MAC/cycle for CMSIS-NN int8 on STM32H7 (480 MHz), 50–200 MMAC/s for esp-nn int8 on ESP32-S3, with weights read from flash or PSRAM through cache.

| Configuration | Pessimistic (15 MMAC/s, from Opt.Gear) | STM32H7 (120–240 MMAC/s) | ESP32-S3 (50–200 MMAC/s) | ESP32-S3 pessimistic (5 MMAC/s) |
|---|---|---|---|---|
| A | 750 ms | 47–94 ms | 56–225 ms | 2.3 s |
| B | 1044 ms | 65–130 ms | 78–313 ms | 3.1 s |
| C | 1688 ms | 106–211 ms | 127–506 ms | 5.1 s |
| D byte | 6502 ms | 406–813 ms | 488–1951 ms | 19.5 s |
| E | 1206 ms | 75–151 ms | 90–362 ms | 3.6 s |

Compared with voice-command latency, under 300 ms is sufficient **(estimate)**. B gets below this limit comfortably on STM32H7, but on ESP32-S3 only in the optimistic range.

### Flash and RAM
- **STM32H743:** ~0.98 MB model + ≤48 KB tokenizer + firmware. Fits in 2 MB flash. Activation RAM for B is 29 KB (int8) or 117 KB (fp32), far below the 1 MB SRAM.
- **ESP32-S3:** 1 MB of weights does not fit in 512 KB SRAM. The weights are either read from external flash via MMU/cache or copied to PSRAM at boot. Both create a bandwidth bottleneck; this is why the range given for ESP32-S3 is wide.

### Runtime options

| Option | License (GitHub API) | Pro | Con |
|---|---|---|---|
| TFLite Micro + CMSIS-NN / esp-tflite-micro + esp-nn | Apache-2.0 (all) | Ready toolchain, int8 kernels, Batch Matmul int8 in CMSIS-NN | LayerNorm decomposes into multiple ops; interpreter and arena add overhead; int4 support not verified |
| ESP-DL | MIT | ESP32-S3-specific quantization tools | Espressif only |
| Hand-written C + CMSIS-NN / esp-nn kernel calls | — | Opt.Gear-1M and esp32-command-llm do the same; static memory, predictable latency, a single source runs on both MCUs and on the PC | We must ensure bit compatibility ourselves |

**Recommendation:** a hand-written C runtime, with CMSIS-NN (STM32) and esp-nn (ESP32-S3) kernels for matrix multiplications. Rationale: there are only 4 operation types (matrix multiplication, LN, softmax, GELU/ReLU), and bit-level comparison with the reference output on the PC is easy this way. esp32-command-llm's warning also matters: if the interleaved and half forms of RoPE are mixed up, the model is correct on the PC and produces garbage on the board. TFLite Micro is used only for cross-validation.

## 2.8 Compute resources (single H100)

- **Pre-training FLOPs:** ≈ 6·N·D. For configuration B including the MLM head, N = 944,295.
  - 2 billion tokens: 1.17·10¹⁶ FLOPs. 0.16 hours at 20 TFLOP/s effective, 0.65 hours at 5 TFLOP/s. The effective speed was assumed low because d=112 matrices cannot saturate the GPU **(estimate)**.
  - 5 billion tokens: 0.41–1.62 hours.
- **Realistic bottleneck:** data loading and tokenization. Passing 1 billion words through Zemberek is CPU work and its duration was not measured. With parallel jobs on the `orfoz` partition it is expected to take hours, not days **(estimate)**.
- **Experiment matrix:**
  - Pre-training: 3 tokenizers (BPE, suffix-based, byte) × 2 masking × 3 seeds = 18 runs, ≤2 hours per run → ≤36 GPU-hours.
  - Fine-tuning, QAT and distillation: minutes each; total ~10 GPU-hours **(estimate)**.
  - Fine-tuning the BERTurk teacher: ~1 GPU-hour **(estimate)**.
- **Total:** ≈ 50 H100-hours **(estimate)**. Fits in 2–3 days with 16-core single-GPU jobs on `kolyoz-cuda`. Small models can be run in parallel as multiple processes sharing the same GPU.

## 2.9 Recommended configuration

| Item | Choice |
|---|---|
| Architecture | B balanced: pre-LN encoder, d=112, L=4, f=288, 2 heads (head size 56), RoPE (interleaved), GELU (LUT or tanh approximation) |
| Tokenizer | Suffix-based, V=4096: root + surface-suffix vocabulary derived from Zemberek; on device, longest root + suffix table + byte fallback in C. Comparison: SentencePiece BPE with the same V and architecture |
| Parameters / size | 927,319 parameters; 973,768 B with int8; tokenizer ≤48 KB; total ≤1 MiB |
| Pre-training | FineWeb-2 tr (~1 billion words) + Wikipedia tr + BellaTurca ForumSohbetleri; 2 billion tokens, suffix-level masking; then 200 million tokens at 50% in-domain |
| Task | Action (24 classes, including reject) + BIO arguments; temperature-scaled confidence threshold; task-level distillation from BERTurk |
| Quantization | PTQ int8 (per-channel) + QAT if needed; LN/softmax fp32; W4 as secondary experiment |
| Target | First STM32H743 + hand-written C + CMSIS-NN (estimated 65–130 ms); then ESP32-S3 + esp-nn |
| Compute | ≈50 H100-hours (estimate) |

## Not verified

- Tokens per command (S=32 subword, S=96 byte) and fertility values are estimates; they were not measured with any tokenizer.
- The effective MAC/s ranges (120–240 for STM32H7, 50–200 MMAC/s for ESP32-S3) are assumptions. I did not read a published measurement for CMSIS-NN and esp-nn. The 15 and 5 MMAC/s values are rough figures I derived from the tokens/s measurements of Opt.Gear and stories260K; the full parameter breakdown of the two models was not read (for stories260K only the "260K" in the README).
- The on-device latency of esp32-command-llm is not published; the comparison relies on the DaveBben port's 19.13 tokens/s.
- TFLite Micro's int4 weight support, GELU and LayerNorm operations, and esp-nn's suitability for transformers were not checked.
- Zemberek's processing speed and the agreement rate of the on-device C decoder with Zemberek are unknown.
- Whether Toraman et al.'s 20%/40% embedding-share recommendation carries over to the 1M scale is unknown; I read only the paper's abstract.
- CulturaX's license (data card closed), the individual licenses of the BellaTurca subsets and the size inconsistency on its card (245/246.5/265 GB) were not resolved.
- The effective TFLOP/s of the 1M model on an H100 (5–20) and the 50 GPU-hour total are estimates.
- That the tokenizer tables will fit in 30–45 KB and the 300 ms usability limit are estimates.
