> English translation of [gorev5-model.md](gorev5-model.md). The Turkish original is authoritative.

# Task A4b: first model pilot

The rules are as in `docs/parcalar/10-ortak-baglam-kod.md`, with these differences: in this task you may submit GPU jobs (within the limits below). Context: `docs/tasarim.md` (especially §3, §4, §7.1, §7.2) and `docs/parcalar/02-model.md`.

Paths you may write to: `src/trdronek/model/`, `egitim/` (scripts, Slurm files), `testler/test_model.py`, `veri/derlem/` (downloaded corpus and tokenizer files), `calisma/` (checkpoints, logs, prediction files), `docs/raporlar/A4b-model.md`.

**Goal:** a small, single-seed pilot. Question: can an encoder of about 1 MB approach the rule baseline with the pilot training set (2800 items), and does it behave differently on the sets where the rule baseline breaks (new verb, new pattern, noise, corrupted suffix)? This is an orientation experiment; report whatever the result is.

**Scope:**
1. Environment: install PyTorch (with CUDA) and the required packages into `.venv`. Run only small smoke tests on the login node.
2. Corpus: Turkish Wikipedia (`wikimedia/wikipedia`, `20231101.tr`) is enough; no FineWeb or BellaTurca in this pilot. Write its license and size into the report.
3. Tokenizers, both V=4096: (a) BPE; (b) suffix-based. For the suffix-based one it is enough to run the analyzer (`zemberek-python` is installed in `.venv`) once on the most frequent word types of the corpus and cache the segmentation; if it is slow, reduce the coverage and measure how much it covers. Measure the number of tokens per command and per word.
4. Model: `docs/parcalar/02-model.md` configuration B (d=112, 4 layers, feed-forward 288, 2 heads). Output heads as in `docs/tasarim.md` §4 (three step heads + word/token tagging). Write the parameter count and fp32 size. No quantization in this pilot.
5. Conditions (single seed): BPE + pre-training, suffix-based + pre-training, BPE without pre-training. Keep pre-training short (at most 1 GPU-hour per condition).
6. Fine-tuning data: `veri/pilot/egitim.jsonl` and the `veri/pilot/egitim_etiket.jsonl` written by the A4a worker (word-level labels and step classes; the format will be in `docs/raporlar/A4a-etiket.md`). For plan decoding, use the A4a worker's `src/trdronek/cozucu.py` function. If these files do not exist yet, do 1–3 first; if they do not arrive, report that you are blocked. Early stopping and selection only with `veri/pilot/gelistirme.jsonl`.
7. Measurement: with `src/trdronek/puanla.py` on `veri/pilot/test.jsonl` and the six sets under `veri/zor/` (`kalip_ayrik`, `gurultu`, `bozuk_ek`, `uzun`, `yeni_sozcuk`, `serbest`). Place-name lexicon: `src/trdronek/taban/yerler_pilot.txt` for the pilot sets, `veri/zor/yeni_sozcuk_yerler.txt` for `yeni_sozcuk`, `veri/zor/serbest_yerler.txt` for `serbest`. **Do not look at the test and hard sets to choose hyperparameters**; measure once for each condition. Do not use the sentences of these sets in training or pre-training.
8. Rejection: in this pilot only the model's own `REDDET` class; additionally, derive the coverage-risk curve over the maximum probability on the development set.

**GPU job limits:** `kolyoz-cuda` via `ssh -o BatchMode=yes cuda-ui '<command>'`; at most 1 job at a time; 16 cores, 1 GPU per job, `--time` at most 4 hours; at most 8 GPU-hours in total. `--mem-per-cpu` must not exceed 16000 MB. You may run the conditions in parallel within the same job as processes sharing the same GPU. While waiting, do not set up a loop for `squeue`; check sparingly with `sleep`. When the job is done, verify that no job remains in the queue.

**In the report:** for each condition, pair accuracy, wrong execution and rejection rate on the six sets (with confidence intervals); a side-by-side table with the rule baselines (the numbers in `docs/tasarim.md` §7.2; the `hata_kok` golds of the `gurultu` set are changing, the orchestrator will rescore that set); GPU-hours used; learning curves; what was not tried. If the model is worse than the rule baseline, write this explicitly.
