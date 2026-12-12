> English translation of [gorev6-model.md](gorev6-model.md). The Turkish original is authoritative.

# Task A5b: model strengthening round

Rules: `docs/parcalar/10-ortak-baglam-kod.md`; GPU job limits below. Context: `docs/tasarim.md` §7.3 and your own report `docs/raporlar/A4b-model.md`.

Paths you may write to: `src/trdronek/model/`, `egitim/`, `testler/test_model.py`, `veri/derlem/`, `calisma/` (do not delete previous runs; write new ones under `calisma/tur2/`), `docs/raporlar/A5b-model.md`.

The A5a worker is writing an expanded training set and a hard development set under `veri/egitim2/` (the format will be at the top of `docs/raporlar/A5a-veri.md`; every item has a `yer_sozlugu` field). Prepare the code side until the data arrives; if the data does not arrive, report that you are blocked.

1. **Give the place lexicon to the model.** The rule baseline knows the place lexicon; the model should know it too. Suggestion: in the input, add an extra embedding (binary feature) for words that match an inflected form of a name in the lexicon; do the matching with the logic in `cozucu` that converts to the bare (nominative) form. During training use the item's `yer_sozlugu` field; during testing use the corresponding place lexicon file. If another approach looks better, choose it and write down the rationale. Report the parameter and device cost of this feature.
2. **Suffix-based tokenizer:** fix root coverage (domain roots should not be split into their letters). Only the pre-training corpus and the training text may be used; words from the test and hard sets may not be used. If the vocabulary changes, redo the pre-training.
3. **Reject:** a confidence threshold in addition to the model's `REDDET` class. Temperature scaling and the threshold are tuned only on the new development set; the target is the highest coverage with wrong execution ≤ 2% on development. Report results both without and with the threshold.
4. **Selection:** with the new development set; to avoid picking a single lucky epoch, use a method such as epoch averaging or weight averaging, and write down what you did.
5. **Conditions:** suffix-based + pre-training and BPE + pre-training, each with 3 fine-tuning seeds (pre-training may stay single-seed). Ablation (single seed, suffix-based): without the place feature; trained without reject examples. A small hyperparameter sweep may be done using the development set only.
6. **Measurement:** the same seven sets as the previous round, the same scorer, the same place lexicons; **once** for each condition. In the `gurultu` set, the `hata_kok` items are now singleton items with reject gold; there are 402 pairs. Give the mean and range across seeds; also include a per-seed table. The rule baseline numbers are in `docs/tasarim.md` §7.2 and §7.3.
7. **Important limitation:** the results of the test and hard sets are now known; design decisions in this round were made after seeing those results. In the report, call this round's results "test sets seen during development"; the confirmatory measurement will be done on a separate, new set. In this round, do not tune by looking at the test and hard sets.

**GPU limits:** `kolyoz-cuda`, at most 1 job at a time, 16 cores and 1 GPU per job, `--time` at most 4 hours, at most 6 GPU-hours in total for this round. Run the conditions in parallel as processes sharing the same GPU in the same job. When the job finishes, verify that the queue is empty.

Also in the report: the change on each set relative to the previous round, safety measures (negation misread, execution on corrupted suffix and corrupted root), where the rule baseline is still ahead, GPU-hours used.
