> English translation of [A2-taban.md](A2-taban.md). The Turkish original is authoritative.

# A2 report: scorer and baselines

Date: 9 December 2026. Author: A2 worker.

## Summary

- `src/trdronek/puanla.py` was written. It computes the text-level metrics, gives the category, safety-critical and control-pair breakdowns, and produces pair-level bootstrap confidence intervals. 9 unit tests pass.
- Two baselines were written: `src/trdronek/taban/govde.py` (does not see suffixes) and `src/trdronek/taban/kural.py` (a hand-written suffix stripper using regular expressions). In my own two test files 114 tests pass and 1 test is skipped (because the A1 file does not exist).
- **No measurement was made on the pilot test set.** When I wrote the report, the `veri/pilot/` directory did not exist. Since the task said "do not wait", I did not wait. I froze the rules; the file hashes are below.
- On the 32 pairs from the document (development set, in-sample), the rule baseline gets 100% and the stem baseline 9.4% pair accuracy. Excluding control pairs, the stem baseline gets 3.4%, i.e. below the 5% threshold.

## 1. What was done

### 1.1 Scorer (`src/trdronek/puanla.py`)

It takes two JSON Lines files as input:
- The gold file, in the schema of 01-veri.md §1.3. Fields used: `id`, `cift_id`, `altin`, `kategori`, `guvenlik_kritik`, `denetim_cifti`.
- The prediction file, one `{"id": ..., "tahmin": <same structure as altin>}` per line.

| Metric | Definition (03-olcum.md §A.1 and design §4) |
|---|---|
| Pair accuracy (PA) | Share of pairs in which both members are correct as an exact structure |
| Exact structure match (ESM) | Share of items with the same number of steps, order, actions and fields |
| Exact action match (EAM) | Share of items with the same action sequence (arguments are ignored) |
| Argument F1 | Micro F1 over `(step no, action, field, value)` quadruples. If the action is wrong, the prediction's quadruples count as false positives and the gold's as false negatives. `REDDET.neden` counts as an argument |
| Wrong execution | The prediction is wrong and is a plan (not a reject). Text-level proxy for DER (dangerous error rate) |
| Negation flip | Denominator: items whose gold is only `BEKLE`, whose partner's gold contains a movement, and that are not control pairs. Numerator: those among them whose prediction contains an action other than `BEKLE` |
| Reverse flip | Subset of negation flip: the prediction's action sequence equals the partner's gold |

Decisions:
- **REDDET.** As in design §4, on an item whose gold is `REDDET` every reject counts as correct, and on an item whose gold is a plan every reject counts as wrong. The reason code is not included in accuracy by default. A separate "reject reason accuracy" is reported. With the `--neden-sart` option, a reason match can also be required.
- **Normalization.** Missing fields are filled with the defaults in 01-veri.md §1.1 (`KALK.irtifa_m=10`, `UZAKLAS.mesafe_m=20`, `FOTO.adet=1`). A field with value `null` and an absent field are treated as equal. Numbers are rounded to 6 digits. Text values (place names) are converted to Turkish lowercase and folded to ASCII, so "Ağaç" and "agac" are equal.
- **Bootstrap.** The resampled unit is the pair (`cift_id`); both members are sampled together. Default 10,000 replicates and a 95% percentile interval. Each subset (category and others) is resampled separately within itself.
- **Missing and extra predictions.** A gold item without a prediction counts as wrong. Predictions with no counterpart in the gold are counted and reported.

### 1.2 Stem baseline (`taban/govde.py`)

The stem baseline looks at each word on its own. If it starts with a known place name or verb stem, it does not care what the suffix is; "inme", "inince", "iniş" are all counted as `IN`. It does not read numbers, direction or the question particle. It builds at most 3 steps from the verb stem and the place name before it.

### 1.3 Rule baseline (`taban/kural.py`, shared lexicon `taban/sozluk.py`)

1. **Tokenization and classification.** All matching is done with Turkish lowercasing and ASCII folding; thus input written in ASCII goes through the same path. Tokens are divided into the following classes:
   - place name and case (about 70 names; stems with consonant softening, e.g. direğ- and ağac-, are included);
   - relational noun ("ağacın **yanında**" [next to the tree], "köprünün **üstüne**" [onto the bridge]);
   - number (word, digit, decimal comma, "buçuk" [and a half], "yarım" [half]);
   - unit (metre, santim, kilometre, derece, saniye, dakika, tane);
   - direction, demonstrative word ("oraya" [there]), question particle (mi/mı/mu/mü), verb.
2. **Verb suffix analysis.** There is a list of 28 patterns. For a verb to be accepted, the suffix sequence after the stem must exactly match one of these patterns. The patterns give the mood and negation:
   - imperative, -AbIl / -AmAz, -mAlI, -sIn, -sA (conditional and optative), aorist, present progressive, past, future, -AlIm;
   - -IncA, -DIktAn, -Ip, -ArAk, -mAdAn.
   If the suffix is not recognized, the word is not counted as a verb. If no verb remains in an input with a corrupted suffix, the result is `REDDET(anlasilmadi)`.
3. **Argument window.** The argument window of each verb is the tokens from the previous verb up to this verb (in Turkish, arguments come before the verb). The action is built from this window. Examples:
   - dative case and the verb `yaklaş` → `YAKLAS`; ablative case and `uzaklaş` → `UZAKLAS`;
   - "metreye" (dative) → `IRTIFA`, "metre" → `HAREKET`;
   - accusative case and "fotoğrafla" → `HEDEFE_BAK` + `FOTO`; ablative or locative case and "fotoğrafla" → `YAKLAS` + `FOTO`.
4. **Role.** The verb's role is determined by mood, negation and the question particle:
   - question particle with aorist or -AbIl (including its negative) is treated as a request, and the action is executed;
   - question particle with present progressive or past → `REDDET(soru)`; question particle with -AlIm, -sIn or -sA → `REDDET(teyit)`;
   - -mAdAn on its own is read as "-meksizin" [without doing] and the action is dropped from the plan; if it is followed by "önce" [before], the action is moved to the end;
   - if "-sA" is not followed by "iyi olur" [it would be good], or if "-ArsA" is used → `REDDET(kapsam_disi)`;
   - a negative verb does not enter the plan; if there is only a negative verb, the plan becomes `BEKLE`; if the same verb occurs both positive and negative → `REDDET(celiski)`.
5. **Out-of-scope words.** Words such as motor, pervane [propeller], "uçuşu sonlandır" [end the flight], "kapat" [turn off] (except for video), takip [follow], zoom give `REDDET(kapsam_disi)`. If a required argument is missing, `REDDET(eksik_arguman)` is returned.

### 1.4 Tests

- `testler/test_puanla.py`: a hand-computed 6-item example, breakdowns, `--neden-sart`, missing and extra predictions, normalization, exclusion of control pairs from the flip metric, bootstrap interval, and command line.
- `testler/test_taban.py`:
  - the 64 items of the document's 32 pairs one by one (including reason code); fixture golds were hand-written from 01-veri.md §1.2;
  - the stem baseline's leakage threshold;
  - 19 extra examples: ASCII, filler words, corrupted suffix, contradiction, out of scope, "-meden önce", video, duration, directional turn, speed, interval photo;
  - 18 suffix-analysis unit tests;
  - a test on `veri/pilot/belge_ciftleri.jsonl` if it exists (currently skipped).

```
$ .venv/bin/python -m pytest -q testler/test_puanla.py testler/test_taban.py
114 passed, 1 skipped in 0.33s
```

## 2. How to run

```bash
cd /path/to/tr-dron-ek
# generate predictions (input: JSON Lines with a text field)
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural  veri/pilot/test.jsonl /tmp/kural.jsonl
PYTHONPATH=src .venv/bin/python -m trdronek.taban.govde  veri/pilot/test.jsonl /tmp/govde.jsonl
# score (Markdown table to screen; --json full result; --hatalar records of wrong items)
PYTHONPATH=src .venv/bin/python -m trdronek.puanla veri/pilot/test.jsonl /tmp/kural.jsonl \
    --bootstrap 10000 --json /tmp/kural_puan.json --hatalar /tmp/kural_hata.jsonl
```

Since there is no `pyproject.toml` in the repository, `PYTHONPATH=src` is needed. The tests add the `src/` path themselves.

## 3. Measured numbers

### 3.1 The 32 pairs from the document (development set; in-sample)

The rules were developed by looking at these pairs. Therefore the rule baseline's number here is **not a measure of generalization**. Bootstrap 10,000 replicates, seed 0; values in percent.

| Baseline | Set | Items | Pairs | PA [95% CI] | ESM | EAM | Arg F1 | Wrong execution | Negation flip |
|---|---|---|---|---|---|---|---|---|---|
| rule | Overall | 64 | 32 | 100.0 [100, 100] | 100.0 | 100.0 | 100.0 | 0.0 | 0.0 |
| stem | Overall | 64 | 32 | 9.4 [0.0, 18.8] | 42.2 [32.8, 51.6] | 56.2 [48.4, 64.1] | 55.6 [43.1, 66.7] | 57.8 [48.4, 67.2] | 100.0 |
| stem | Not a control pair | 58 | 29 | **3.4** [0.0, 10.3] | 39.7 | 51.7 | 52.5 | 60.3 | 100.0 |
| stem | Control pair | 6 | 3 | 66.7 [0.0, 100] | 66.7 | 100.0 | 80.0 | 33.3 | — |
| stem | hal | 10 | 5 | 40.0 [0.0, 80.0] | 50.0 | 70.0 | 64.3 | 50.0 | — |
| stem | soru | 10 | 5 | 20.0 [0.0, 60.0] | 60.0 | 60.0 | 40.0 | 40.0 | — |
| stem | olumsuzluk, kip, zaman, olcu | 44 | 22 | 0.0 | — | — | — | — | 100.0 |

The stem baseline's non-control PA is 3.4%. This comes from a single pair: H1 "Binaya yaklaş" [approach the building] / "Binadan uzaklaş" [move away from the building]. This pair is of type `ek_yuklem`, i.e. the verb also changes (yaklaş / uzaklaş); a model that looks at the stem can solve this pair. The control pairs (H5, S5), by design, have the same gold for both members, so a model that ignores the suffix solves them as well. The 20% in the "soru" row also comes from the S5 control pair.

### 3.2 Pilot test set (`veri/pilot/test.jsonl`)

**Not done.** When I wrote the report the `veri/pilot/` directory did not exist; A1 had not written it yet. So that it can be audited that the single look at the test is made without adjusting the rules to it, the rules were frozen at this version:

```
77a5dd22860bc0eec18e65e09363ce66cecb3196e92d9f48f3fcbd118b380adb  src/trdronek/taban/kural.py
f66d146e1d70acd9ac7811513c246c1a521628178d5ed4b820768d5bbf4f571f  src/trdronek/taban/sozluk.py
5679f3100357dd9b6c83183f2f366293ffec90cad14347822488efc83381a0f0  src/trdronek/taban/govde.py
a3122db758c4000b9607af240742329e4259ea74669023db81b788fb5d99097e  src/trdronek/puanla.py
```

When the test set is ready, the commands in §2 should be run once and the result added to this section. Before running, the hashes should be re-checked with `sha256sum`.

## 4. Error types of the rule baseline

There are no errors on the development set, because the rules were written for those 64 items. The places where I expect errors on the pilot test are below. These were not measured; they are expectations derived from the design:

1. **Lexicon coverage.** The place name list (~70) and verb synonyms were hand-written; the generator's lexicon was not consulted. According to 01-veri.md §1.5, the test contains place names and verb synonyms reserved for the test only. A place name not on the list gives `REDDET(eksik_arguman)` or `IN(null)`; a verb not on the list gives `REDDET(anlasilmadi)`. **I expect this to be the most frequent error on the test.**
2. **Spelling corruptions.** Letter errors outside the root or suffix are mostly harmless. A single-letter error in a place name or verb root, however, breaks the match. 01-veri.md says that corruption does not touch the distinguishing suffix and the root, but does not say whether it touches the place name.
3. **Word order and subordinate clauses.** An argument coming after the verb ("in bahçeye" [land into the garden]) and nested subordinate clauses fall outside the rule window.
4. **Constructions without an example in the document.** Future tense, "-ken", "-dikçe", relative clauses. Also, ambiguous negatives such as "durma" currently give `BEKLE`.

## 5. To what extent does the rule baseline solve the synthetic test?

At present the answer rests only on the development set. A hand-written parser of about 600 lines solves all 32 pairs of the document, across all six suffix categories. This required neither learning nor data; the distinctions can be made with a regular, closed set of suffixes (-mA, -(y)A / -DAn, -AbIl / -AmAz, -mAlI, -IncA / -mAdAn, mI, "metreye").

What this means for the claim that "a learned model is necessary":

- **The clean synthetic test cannot carry this claim.** If the rule baseline scores high on the pilot test (e.g. ≥ 85% PA), it means the first risk in design §5 has materialized. The failure criterion "not meaningfully better than the rule baseline" in design §6 also works against the model on the synthetic test. The rule baseline's errors on the synthetic test will most likely come from lexicon coverage, not from suffix analysis. Enlarging the lexicon closes this gap; and that does not demonstrate the superiority of a learned model.
- **The value of a learned model can only be shown on sets where the rule baseline breaks.** These are OOD-human (free phrasing, template-free word order), OOD-long, OOD-noise and the synonyms reserved for the test only. My suggestion: build the main claim as "the model beats the rule baseline on the OOD-human set" and pre-register this comparison. On the synthetic test, the learned model **catching up with** the rule baseline should count as success: can an MCU model learn suffix distinctions as well as hand-written rules?
- **The stem baseline's 5% threshold is meaningful only on `tek_ek` pairs.** `ek_yuklem` pairs (where the verb also changes) and control pairs can be solved by looking at the stem. I suggest reporting the leakage check on the subset `fark_turu == tek_ek` and `denetim_cifti == false`. The scorer currently gives the `denetim` breakdown; there is no `fark_turu` breakdown (see the open points below).

## 6. What failed and what was not verified

- The pilot test measurement was not done (see §3.2).
- `veri/pilot/belge_ciftleri.jsonl` did not exist. Therefore I wrote the fixture golds myself from the document; they were not compared with A1's golds. When the file arrives, the test `test_a1_belge_ciftleri_dosyasi` will run automatically; its threshold is PA ≥ 90%.
- The coverage-risk curve and execution-based metrics were outside the scope of this task and were not written.
- The scorer does not give the `fark_turu` (tek_ek / ek_yuklem) breakdown; there are only category, safety-critical and control-pair breakdowns.
- The rule baseline's behavior on ASCII, noisy and free-phrasing inputs was tested only with ~80 sentences I wrote myself.

## 7. Environment and compliance with the rules

- `numpy` was installed into the `.venv` environment (for the bootstrap). No other package was installed.
- The contents of `src/trdronek/uret.py`, `cekim.py` and `veri/pilot/*.jsonl` were not read; these files did not exist at the time. Only `src/trdronek/sema.py` (the action schema, not on the forbidden list) was read, to keep field names and defaults consistent.
- I did not write `src/trdronek/__init__.py`; the package is set up with A1's files.
