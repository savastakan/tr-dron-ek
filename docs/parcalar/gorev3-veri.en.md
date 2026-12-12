> English translation of [gorev3-veri.md](gorev3-veri.md). The Turkish original is authoritative.

# Task A3a: hard test sets with the generator

Context: `docs/tasarim.md` §7.1. The rule-based baseline scored 84.6% pair accuracy on the pilot test; most of its errors come from out-of-lexicon verbs and place names. Goal: test sets that can distinguish the learned model from the rule-based baseline. Rules as in `docs/parcalar/10-ortak-baglam-kod.md`.

Paths you may write: `src/trdronek/` (except: `taban/`, `puanla.py`), `testler/test_uret.py`, `testler/test_zor.py`, `veri/zor/` (except this file: `serbest.jsonl`), `docs/raporlar/A3a-zor-veri.md`. Do not modify the `veri/pilot/` files. Do not read under `src/trdronek/taban/`.

All of these are test sets only; there must be no sentence, number-masked sentence, place-name or (where specified) pattern overlap with the pilot training set. Each set is JSON Lines in the §1.3 schema, with pairs not split.

1. `veri/zor/kalip_ayrik.jsonl`: **new core patterns** never used in the pilot (at least 4 new patterns per category; the suffix contrast is in the same six categories, but with a different clause structure, a different predicate frame or a different suffix combination). At least 300 pairs. Do not change the 29 patterns in the pilot generator; use the new ones only in this set.
2. `veri/zor/gurultu.jsonl`: noisy counterparts of the pilot test pairs: ASCII folding, single-letter typos (without touching the distinguishing suffix; as a separate subset touching the place name and the stem, distinguished in the `yazim` field), questions without a question mark, missing capitalisation and punctuation. At least 300 pairs.
3. `veri/zor/bozuk_ek.jsonl`: items whose distinguishing suffix is corrupted, gold `REDDET(anlasilmadi)`. At least 200 items. Check that the corruption really creates ambiguity (the corrupted form does not turn into another valid command).
4. `veri/zor/uzun.jsonl`: sentences with two or three clauses, address terms and filler words; including inverted sentences where the argument comes after the verb. At least 200 pairs.
5. `veri/zor/yeni_sozcuk.jsonl`: from pilot patterns, with new verb synonyms and new place names that appear in no split of the pilot. Items with a new place name and items with a new verb must be distinguishable from the `sozcukler` field. At least 300 pairs.
6. Run the leakage script for these sets too (against pilot training). In the report: number of pairs per set, category distribution, 15 random examples from each set, examples you found doubtful.

Naturalness matters above everything: would a Turkish speaker say this sentence as a drone operator? Do not write a pattern you are unsure of. Do not put pairs with a debatable gold into the set; list them separately in the report.
