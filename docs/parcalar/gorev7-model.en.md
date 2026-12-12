> English translation of [gorev7-model.md](gorev7-model.md). The Turkish original is authoritative.

# Task A6a: prediction script for the frozen models

Rules: `docs/parcalar/10-ortak-baglam-kod.md`. Context: `docs/onay/on-kayit.md`.

Paths you may write: `egitim/tahmin.py`, `testler/test_tahmin.py`, `docs/raporlar/A6a-tahmin.md`. **Do not modify any other file**: `src/trdronek/model/`, the tokenizer files and the weights under `calisma/tur2/` are frozen (digests in `docs/onay/dondurma.sha256`). Do not read under `veri/onay/`; that set is being written right now.

1. `egitim/tahmin.py`: takes a run directory (`calisma/tur2/<koşul>`), an input file (JSON Lines, `id` and `metin`) and a place-lexicon file; writes unthresholded and thresholded prediction files (format identical to the previous `tahmin_<küme>.jsonl`). Temperature and threshold are read from the run's `gunluk.json` file. Must run on CPU; do not submit GPU jobs.
2. Verification: for each of the six main runs, run the script on `veri/zor/serbest.jsonl` and `veri/pilot/test.jsonl` and show that the `tahmin` fields of the output are identical item by item to the existing files (unthresholded and thresholded). If there are differences (e.g. because of numerical differences between CPU and GPU), report in how many items and why; do not fix it by changing the weights or the model code.
3. When done, put the output of `sha256sum -c docs/onay/dondurma.sha256` in the report.
