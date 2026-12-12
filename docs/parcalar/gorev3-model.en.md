> English translation of [gorev3-model.md](gorev3-model.md). The Turkish original is authoritative.

# Task A3b: hand-written free-form test set

Context: `docs/tasarim.md` §7.1. Rules as in `docs/parcalar/10-ortak-baglam-kod.md`.

Paths you may write to: `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`.

**Paths you must not read:** `src/trdronek/uret.py`, `src/trdronek/taban/`, `veri/pilot/` (their contents), `docs/raporlar/A1-veri.md`, `docs/raporlar/A2-taban.md`. Rationale: this set must be independent both of the generator's templates and of the rule baseline's rules. Your only basis is `docs/parcalar/01-veri.md` (action set, gold rules, category definitions) and your own knowledge of Turkish. You may read the file `src/trdronek/sema.py` and validate your golds with it.

1. From sentences that a drone operator could really say, write **by hand, one by one, without using a generator** 150 minimal pairs (300 items): 25 pairs from each of the six categories. Each category should have at least 4 control pairs (suffix changes, gold stays the same).
2. Diversity target: different word orders (including inverted sentences), colloquial language, indirect requests, forms of address, filler words, verbs and place names that do not appear in the document's examples, two-step plans. Do not copy or slightly modify the 32 pairs in the document.
3. Assign the gold according to the decisions in `01-veri.md` §1.1 and §1.2 (negative imperative → `BEKLE`, "-meden" → "-meksizin" reading, directionless relative turn → reject, etc.). For the assumption that place names come from a closed lexicon: list all the place names you use in `serbest_notlar.md` (they are considered defined in the task configuration).
4. Item schema §1.3; the `kaynak` field should be `"model_elle"` (these are **not** human-written; name them as such in the report and the notes). `sablon_id` null.
5. Do not put into the set pairs whose gold you are not sure of; list them in `serbest_notlar.md` under a "tartışmalı" [disputed] heading with their rationale.
6. When finished, pass every gold plan through the `sema.py` validator. In the report: count per category, number of verbs and place names used, 20 examples, the decisions you struggled with.

A second worker will relabel this set without seeing the golds; agreement will be measured. Take care that the sentences have a single correct reading.
