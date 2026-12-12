> English translation of [A3c-taban.md](A3c-taban.md). The Turkish original is authoritative.

# A3c report: scorer breakdowns and a rule baseline that takes its lexicon from outside

Date: 9 December 2026. Author: A2/A3c worker.

## Summary

- The breakdowns `fark_turu`, `yazim`, `zorluk`, `kaynak` and `fark_turu_denetimsiz` were added to `puanla.py`. The old JSON keys and the first part of the Markdown table did not change; the new breakdowns appear in a separate "Ek kırılımlar" [Additional breakdowns] table.
- A new baseline `taban/kural_sozluk.py` (**kural-sozluk**) was written. Its rules are the same as kural-v1. It reads place names from a lexicon file and generates the inflected forms itself. `kural.py` and `sozluk.py` did not change (sha256 below).
- On the pilot test (402 pairs), a **post-hoc, non-pre-registered** measurement: kural-sozluk pair accuracy 93.5% [91.0, 95.8], kural-v1 84.6% [81.1, 88.1]. 36 pairs are correct only for kural-sozluk, 0 pairs only for v1 (exact McNemar p ≈ 3·10⁻¹¹). Wrong execution dropped from 3.1% to 0.2%.
- Of the remaining 44 errors, 40 are `REDDET(anlasilmadi)` given because of a verb not in the verb lexicon; 2 are wrong `REDDET(teyit)`, 2 are wrong plans. Adding verbs was out of scope for this task.
- Tests: `testler/test_puanla.py` and `testler/test_taban.py`, 149 tests pass, none skipped. A1's `belge_ciftleri.jsonl` file now exists and the test on it passes as well.

## 1. Scorer breakdowns

| Key | Grouping | Note |
|---|---|---|
| `fark_turu` | The item's `fark_turu` field | Values on the pilot test: tek_ek, ek_yuklem, birim_sozcugu, kapsam, yazim |
| `yazim` | `yazim` | An item-level field. If the two members of a pair fall into different groups, that pair is not counted as a pair in any group; PA is computed only from complete pairs, ESM and the others from items |
| `zorluk` | `zorluk` (converted to string) | Item-level; the note above applies here too |
| `kaynak` | `kaynak` | — |
| `fark_turu_denetimsiz` | Control pairs in the "denetim" group, the rest by difference type | Recommendation from the A2 report: the leakage threshold should be read on `tek_ek` and the non-control subset |

Items without the field fall into the "yok" [none] group. Bootstrap is done separately in each group (pair-level, 10,000 repetitions). The new tests check the values on a hand-computed example. They also check that the old keys (`genel`, `kategori`, `guvenlik_kritik`) do not change when the extra fields are added and that there is no new row in the first part of the table.

## 2. kural-sozluk baseline

- **Rules being identical.** The `kural.py` file is loaded a second time under a separate module name, and only that copy's `yer_bul` function is replaced. The verb patterns, roles and action constructors come from v1's code. v1 also runs unchanged in the same process; a test checks this.
- **Lexicon.** One bare place name per line is read. "ev" and "nokta" are added to every lexicon, because they are not places but the words of v1's `EVE_DON` rule. v1's built-in list of ~70 names is **not used**.
- **Inflection generation (`cekimler`).** The following rules are applied:
  - major vowel harmony and minor vowel harmony;
  - t after a voiceless consonant in the -DA/-DAn suffix;
  - k→ğ (nk→ng), ç→c, p→b softening in polysyllabic words; monosyllables (park, köşk, vinç) do not soften;
  - y and n buffer consonants;
  - 3rd-person possessive and post-possessive cases (binasına, yanında);
  - plural and its cases.
  
  Loanwords taking front-vowel suffixes (terminal, santral, saat...) and compound words that do not soften (otopark, anıt) are each in a small list. I wrote the 27 forms in the tests by hand according to the grammar; I did not copy them from the module's output.
- **Fallback match.** For a form that is not generated there is a "stem prefix + case suffix" check as in v1. It was never used on the pilot test (counter 0).
- **Lexicon file.** `src/trdronek/taban/yerler_pilot.txt`, 58 names. Extracted programmatically only from the `yer_bolmesi` key of `veri/pilot/uretim_bilgisi.json`; training (40), development (6) and test (12) together. Since the task configuration's closed lexicon contains all places, I merged the three splits. I did not look at the other keys in the file (synonyms, template counts).

```bash
cd /path/to/tr-dron-ek
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk --cikar veri/pilot/uretim_bilgisi.json \
    src/trdronek/taban/yerler_pilot.txt
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk [--yerler DOSYA] GIRDI.jsonl CIKTI.jsonl
PYTHONPATH=src .venv/bin/python -m trdronek.puanla GIRDI.jsonl CIKTI.jsonl --bootstrap 10000 --json P.json --hatalar H.jsonl
```

If `--yerler` is not given, `yerler_pilot.txt` is used. If a different place lexicon applies to the hard test sets, it must be given with `--yerler` for that set.

## 3. Version hashes (sha256)

```
77a5dd22860bc0eec18e65e09363ce66cecb3196e92d9f48f3fcbd118b380adb  src/trdronek/taban/kural.py        (kural-v1, unchanged)
f66d146e1d70acd9ac7811513c246c1a521628178d5ed4b820768d5bbf4f571f  src/trdronek/taban/sozluk.py       (unchanged)
5679f3100357dd9b6c83183f2f366293ffec90cad14347822488efc83381a0f0  src/trdronek/taban/govde.py        (unchanged)
e22564353bc4c9db96525c6c09d45a6fe558622b8a5e426e6a75f6ca61f83456  src/trdronek/taban/kural_sozluk.py  (kural-sozluk)
2b8d69e5ebe7c2f9b03e8c2b4ec8c544f5b5e039f020b9eac6274f9785be9660  src/trdronek/taban/yerler_pilot.txt
fa7eae11e8d55b0212e1761ade6986fe05d43bcda525934e981bdd59f4938123  src/trdronek/puanla.py
```

kural-sozluk's behavior depends on three files: `kural_sozluk.py`, `kural.py` and `sozluk.py`. The place file also determines the result. All four should be checked together before running on the hard sets.

## 4. Pilot test results

> **Post-hoc, non-pre-registered measurement.** kural-sozluk was designed after kural-v1's pilot test result (and its weakness in the case category) had been seen. The test sentences were not looked at, but the design decision is based on the test result. This number should therefore be read as an **upper-bound estimate** for the rule baseline, not as an independent measurement.

The kural-v1 rows are the same as the orchestrator's measurement (84.6%); they were rerun for the new breakdowns. Bootstrap 10,000 repetitions, seed 0; values in percent, square brackets 95% CI.

| Set | Pairs | kural-v1 PA | kural-sozluk PA | v1 wrong execution | sozluk wrong execution |
|---|---|---|---|---|---|
| **Overall** | 402 | 84.6 [81.1, 88.1] | **93.5 [91.0, 95.8]** | 3.1 [1.7, 4.7] | 0.2 [0.0, 0.7] |
| hal | 67 | 64.2 [52.2, 74.6] | 100.0 | 17.2 | 0.0 |
| kip | 67 | 86.6 [77.6, 94.0] | 88.1 [79.1, 95.5] | 0.0 | 0.0 |
| olumsuzluk | 67 | 89.6 [82.1, 95.5] | 94.0 [88.1, 98.5] | 0.0 | 0.0 |
| sayi_olcu | 67 | 91.0 [83.6, 97.0] | 91.0 [83.6, 97.0] | 1.5 | 1.5 |
| soru | 67 | 85.1 [76.1, 92.5] | 88.1 [80.6, 95.5] | 0.0 | 0.0 |
| zaman_kosul | 67 | 91.0 [83.6, 97.0] | 100.0 | 0.0 | 0.0 |
| kritik=True | 267 | 85.4 [81.3, 89.5] | 97.8 [95.9, 99.3] | 4.7 | 0.4 |
| fark_turu_denetimsiz=tek_ek | 277 | 85.2 [80.9, 89.2] | 92.1 [88.8, 94.9] | — | 0.0 |
| fark_turu=ek_yuklem | 46 | 63.0 [50.0, 76.1] | 100.0 | 9.8 | 0.0 |
| zorluk=3 | 114 | 78.9 [71.1, 86.0] | 97.4 [93.9, 100.0] | 10.1 | 0.0 |

Other metrics:
- ESM: v1 87.1, sozluk 94.5. Argument F1: v1 83.2, sozluk 92.8.
- Negation flip is 0% for both.
- Reject rate in predictions: v1 21.6, sozluk 17.0. Reject-reason accuracy on items whose gold is also a reject is 93.7 for both.
- On the pilot test `yazim` is always "temiz" [clean] and `kaynak` always "sentetik" [synthetic]. These two breakdowns are uninformative here; they were added for the hard sets.

Pair-level paired comparison: v1 gets 340 pairs right, sozluk 376. Pairs that only sozluk gets right: 36; pairs that only v1 gets right: 0. Exact McNemar p = 2.9·10⁻¹¹. Since it is not pre-registered, this p value is descriptive, not confirmatory.

## 5. Error types

The counts were derived only from the id, category, gold and prediction structure; the test sentences were not read.

| Type | kural-v1 (104 items) | kural-sozluk (44 items) |
|---|---|---|
| Reject: unknown place name → `eksik_arguman` | 37 | 0 |
| Reject: unknown verb → `anlasilmadi` | 40 | 40 |
| Reject: `teyit` (on an item whose gold is a plan) | 2 | 2 |
| Wrong plan: unknown place silently skipped (e.g. `BEKLE` instead of `YAKLAS+BEKLE`, `FOTO` instead of `HEDEFE_BAK+FOTO`) | 23 | 0 |
| Wrong plan: other (`EVE_DON` instead of `HAREKET`) | 2 | 2 |

Two observations:
1. **Most of v1's wrong executions came from unknown place names.** v1 did not treat a place name it did not recognize as an error; it skipped it and executed the rest of the plan ("…köşkün yanında bekle" [wait next to the pavilion] → only `BEKLE`). From a safety standpoint this is worse behavior than rejecting. When the lexicon is known this path is closed; when it is not known, this behavior of v1 should be reported as a separate weakness.
2. **I think the remaining errors most likely come from the verb lexicon.** The gold of the 40 `anlasilmadi` rejects is `HAREKET`, `BEKLE` or `IRTIFA`; the rule baseline gives this reason mostly for a verb it does not recognize (the "tırman" [climb] example in design §7.1). Since I did not read the sentences, I did not verify that each of them comes from the verb. If the verb lexicon also comes from outside, the rule baseline could plausibly rise to 97–98% (estimate, not measured). Whether the 2 wrong `teyit` rejects and the 2 `HAREKET`→`EVE_DON` errors come from suffix analysis is unknown; apart from that, the negation flip metric is 0% for both.

## 6. What it means

A rule baseline that knows the place lexicon scores 93.5% on the synthetic pilot test. That is 8.5 points above the learned-model threshold in design §6 (85%). On safety-critical pairs it scores 97.8% and its wrong execution is 0.2%. The conclusion in design §7.1 is strengthened: the clean synthetic test is not discriminative for the learned model. The model can show a difference only in these two places:
- executing correctly where the rule baseline rejects, on verbs and places not in the lexicon;
- the hard sets (human-written, noise, long sentences).

On the hard sets the two baselines should be reported together. v1 represents the "rules that do not know the lexicon" scenario, kural-sozluk the "rules that know the place lexicon" scenario. The main comparison should be made against v1, as pre-registered; kural-sozluk should be given as a higher baseline that this rule baseline can reach.

## 7. Not verified and limitations

- The vowel-harmony exception list (loanwords taking front-vowel suffixes) and the non-softening word list were written from general knowledge and are not complete. I did not individually check the forms generated for all 58 names in the pilot lexicon; the test has 27 forms. The fallback match covers this gap (never needed in the pilot).
- I do not know whether the place lexicon of the hard sets is the same as the pilot's. If different, it must be given with `--yerler`.
- The error breakdown is item-level. I cannot say which verbs the verb-caused rejects come from without reading the sentences, so I did not list them.
- The pilot test outputs are under `/tmp/a3c/` (not a path I have write permission for, not persistent). The same results can be reproduced with the commands in §2; bootstrap seed 0.

## 8. Compliance with reading prohibitions

- The sentences in `uret.py`, `cekim.py`, `veri/pilot/*.jsonl` and under `veri/zor/` were not read.
- Only `yer_bolmesi` was read from `uretim_bilgisi.json`.
- For the error breakdown `test.jsonl` was read programmatically and only the `id`, `kategori` and `altin` structure were used; the `metin` field was not printed.
- No new packages were installed.
