> English translation of [gorev6-veri.md](gorev6-veri.md). The Turkish original is authoritative.

# Task A5a: extended training and development data

Rules: `docs/parcalar/10-ortak-baglam-kod.md`. Context: `docs/tasarim.md` §7.3 and `docs/raporlar/A4b-model.md` (why the model fell behind).

Paths you may write to: `src/trdronek/` (except: `taban/`, `puanla.py`, `model/`), `testler/test_egitim2.py` and your own earlier test files, `veri/egitim2/`, `docs/raporlar/A5a-veri.md`. The files under `veri/pilot/` and `veri/zor/` must remain byte-for-byte identical.

Goal: to close the model's known gaps **with training data**, without touching the test sets. Outputs under `veri/egitim2/`: `egitim.jsonl`, `gelistirme.jsonl` and the `_etiket.jsonl` files of both (A4a format; the round trip with `cozucu.coz` must be 100%).

1. **More core patterns:** at least 90 patterns in total across the six categories (including the pilot's 29). Different sentence structures, predicate frames, mood and tense constructions, inverted order, long and nested sentences.
2. **More vocabulary:** at least 300 place names in training (roots with consonant softening, buffer consonants and front-vowel suffixes balanced) and more verb synonyms per action. The goal is for the model to learn the generalization "an inflected noun in this position is the target".
3. **Reject examples:** corrupted suffix → `REDDET(anlasilmadi)`; corrupted verb root → `REDDET(anlasilmadi)`; place name not in the lexicon or misspelled → `REDDET(eksik_arguman)`; all of the reasons `celiski`, `kapsam_disi`, `soru`, `teyit`, `eksik_arguman` should be sufficiently represented. Since the place-name lexicon can change per item, put a `yer_sozlugu` field on every item (the list of bare names valid for that item: the target names plus random distractors); the "place name not in the lexicon" examples are defined through this field.
4. **Noise augmentation:** ASCII folding, lowercase and no punctuation, no question mark, a letter error in a filler word; types that do not change the gold. Report the ratios.
5. **A hard development set:** with its own patterns, place names and verb synonyms that never appear in training; including reject items and noisy items; at least 500 pairs plus 200 single reject items. The pilot development set turned out much easier than the test; this set will be used for selection and threshold tuning.
6. **Size:** at least 15,000 pairs in training plus reject items.

**Leakage ban (the most important rule).** The training set and the new development set must be disjoint from: `veri/pilot/test.jsonl` and the six test sets under `veri/zor/` (including `serbest`). Disjointness criteria: exact and normalized sentence, number-masked sentence, place name, verb synonym and core pattern. That is, do **not** put the 26 patterns of the `kalip_ayrik` set, the 14 verb synonyms and 30 place names of the `yeni_sozcuk` set, or the place names and synonyms reserved only for the test in the pilot into training or the new development set; do not write close derivatives of them either. Do not read the contents of `serbest.jsonl`. Run the leakage script against all seven test sets and put the result in the report. Since you are writing the patterns in the test sets knowingly, full independence is not possible; honestly list in the report which new patterns are structurally close to test patterns.

In the report: counts, category and reject-reason distribution, the pattern list (names only, with one example each), noise ratios, the leakage table, examples you found doubtful. As soon as the format is ready (even before the files are written), write the format at the top of the report; the model worker is waiting.
