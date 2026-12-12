> English translation of [gorev4-olcum.md](gorev4-olcum.md). The Turkish original is authoritative.

# Task A3d: blind relabeling of the free-form set

Paths you may write to: `veri/zor/serbest_etiket2.jsonl`, `docs/raporlar/A3d-kor-etiket.md`.

**Paths you must not read:** `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`. These contain the first annotator's golds; if you see them, the measurement becomes invalid. Also do not run the rule-baseline code (`src/trdronek/taban/`) and look at its output: assign the labels with your own reading.

1. Assign a gold plan to each of the 300 sentences in `veri/zor/serbest_kor.jsonl` (fields: `id`, `metin`, `baslangic_durumu`), relying only on the rules in `docs/parcalar/01-veri.md` §1.1 and §1.2. The order is shuffled; do not try to find the pair partners from the IDs, label each sentence on its own.
2. Place names are from a closed lexicon: `veri/zor/serbest_yerler.txt`. "Kalkış noktası" [takeoff point] is not a place name; it is the home point.
3. Output: one line each of `{"id": ..., "tahmin": <altin structure in §1.3>, "emin": true|false, "not": "..."}`. For items you are not sure of, write `emin=false` and a short rationale; still give a single label.
4. Pass each label through the `src/trdronek/sema.py` validator.
5. Label one by one, by reading; do not write rules or scripts for bulk labeling. In the report: the number and types of items you were not sure of, cases where the document's rules were not sufficient.
