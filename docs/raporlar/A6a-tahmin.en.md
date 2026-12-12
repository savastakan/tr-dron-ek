> English translation of [A6a-tahmin.md](A6a-tahmin.md). The Turkish original is authoritative.

# A6a: prediction script for the frozen models

Date: 9 December 2026. Task: `docs/parcalar/gorev7-model.md`. Context: `docs/onay/on-kayit.md`.

**Result:** for each of the six main runs, on the free and pilot test sets, `egitim/tahmin.py` produces unthresholded and thresholded predictions **item-for-item identical** to the recorded GPU outputs (0 differing items in 12 of 12 comparisons). The hashes of the 17 frozen files did not change.

Only these files were written: `egitim/tahmin.py`, `testler/test_tahmin.py`, this report. `veri/onay/` was not read; model code, tokenizers and weights were not changed. No GPU job was submitted.

## 1. Script

```bash
cd /path/to/tr-dron-ek
PYTHONPATH=src .venv/bin/python egitim/tahmin.py --kosu calisma/tur2/ek2_t0 \
    --girdi <girdi.jsonl> --yer <yer_sozlugu.txt> --cikti <dizin> [--ad <küme adı>] [--is-parcacigi 4]
```

- **Input:** JSON Lines, each line with at least `id` and `metin`. If a line is missing them it raises an error with the line number.
- **Place lexicon:** one bare name per line; lines starting with `#` are skipped. Reading is done with `veri.yerler_oku`, the same as in the previous round.
- **Output:** `<dizin>/tahmin_<ad>.jsonl` (unthresholded) and `<dizin>/tahmin_<ad>_esikli.jsonl`. Each line is `{"id", "tahmin", "guven", "cozum"}`; the format is the same as the earlier `tahmin_<küme>.jsonl` files.
- **Read from the run** (`gunluk.json`): tokenizer type (`ayar.tur`), place feature (`ayar.yer`), temperature (`sicaklik`) and threshold (`esik`). Weights: `<kosu>/swa.pt`, loaded onto the CPU with `weights_only=True`.
- **The prediction path was not copied:** the functions `cikti_al`, `coz_hepsi` and `esikle` in `egitim/ince_ayar2.py` are called directly. Encoding, place feature, temperature-scaled confidence, decoder and thresholding go through the same path as prediction during training. `ince_ayar2.py` was not changed; its current hash is `7b93cd1e…`. If it changes in the future, `tahmin.py` is affected too.
- **CPU threads:** default 4 (`--is-parcacigi`); `tahmin_et` limits them with `torch.set_num_threads` on each call.

| Run | Type | Place feature | T | Threshold |
|---|---|---|---|---|
| bpe_t0 | bpe | on | 2.65 | 0.837645 |
| bpe_t1 | bpe | on | 2.55 | 0.837139 |
| bpe_t2 | bpe | on | 2.45 | 0.890552 |
| ek2_t0 | ek2 | on | 2.80 | 0.429991 |
| ek2_t1 | ek2 | on | 2.85 | 0.427656 |
| ek2_t2 | ek2 | on | 2.70 | 0.582710 |

## 2. Validation: CPU prediction vs. recorded GPU prediction

Compared: the `tahmin` field, item by item. The id order was also checked. The recorded files had been written in job 1695344 (H100, fp32 without using bf16).

| Run | Set | Items | Unthresholded differing | Thresholded differing |
|---|---|---|---|---|
| bpe_t0 | serbest | 300 | 0 | 0 |
| bpe_t0 | pilot_test | 804 | 0 | 0 |
| bpe_t1 | serbest | 300 | 0 | 0 |
| bpe_t1 | pilot_test | 804 | 0 | 0 |
| bpe_t2 | serbest | 300 | 0 | 0 |
| bpe_t2 | pilot_test | 804 | 0 | 0 |
| ek2_t0 | serbest | 300 | 0 | 0 |
| ek2_t0 | pilot_test | 804 | 0 | 0 |
| ek2_t1 | serbest | 300 | 0 | 0 |
| ek2_t1 | pilot_test | 804 | 0 | 0 |
| ek2_t2 | serbest | 300 | 0 | 0 |
| ek2_t2 | pilot_test | 804 | 0 | 0 |

**Numerical difference:**
- The largest difference between CPU and GPU in the `guven` field is 2.0·10⁻⁶. This is at the same level as rounding the recorded value to 6 digits; there is no difference that would change a plan.
- Across the 12 comparisons there are 4 items whose confidence is closer than 10⁻⁴ to the run's threshold. For these items the thresholded decision could, in principle, flip on other hardware; here it did not.

**Tests** (`testler/test_tahmin.py`, 14 tests):
- 12 run × set comparisons;
- check of the freeze hashes;
- command line: output format and error on a missing `metin` field.

```
$ .venv/bin/python -m pytest -q -p no:warnings testler/test_tahmin.py
..............                                                           [100%]
14 passed in 16.24s
```

Six runs × two sets take about 19 s in total with 4 threads.

## 3. Freeze check

```
$ sha256sum -c docs/onay/dondurma.sha256
src/trdronek/taban/kural.py: OK
src/trdronek/taban/sozluk.py: OK
src/trdronek/taban/kural_sozluk.py: OK
src/trdronek/puanla.py: OK
src/trdronek/cozucu.py: OK
src/trdronek/model/ag.py: OK
src/trdronek/model/veri.py: OK
src/trdronek/model/tokenizer.py: OK
src/trdronek/model/metin.py: OK
veri/derlem/tok_bpe.json: OK
veri/derlem/tok_ek2.json: OK
calisma/tur2/bpe_t0/swa.pt: OK
calisma/tur2/bpe_t1/swa.pt: OK
calisma/tur2/bpe_t2/swa.pt: OK
calisma/tur2/ek2_t0/swa.pt: OK
calisma/tur2/ek2_t1/swa.pt: OK
calisma/tur2/ek2_t2/swa.pt: OK
```

## 4. Notes and unverified items

- **Rule violation:** on the first run of the tests there was no thread limit. PyTorch opened the default 112 threads on the login node (about 7.7 CPU-minutes in 23 seconds). This went against the spirit of the "at most 4 processes" rule. The limit was put inside `tahmin_et` and the tests were rerun with 4 threads.
- **Freeze scope:** `ince_ayar2.py` is not on the freeze list. Since the prediction path depends on it, it would be useful to check before the measurement that it has not changed either (hash above).
- **Pyright warning:** Pyright in the editor cannot resolve the `import tahmin` line in `testler/test_tahmin.py`. The path is added at runtime via `sys.path`; the tests pass.
- **Not verified on other hardware:** identity was not tried on another CPU type or a different PyTorch version (here 2.14.1+cu126). The 4 items very close to the threshold could come out differently there.
