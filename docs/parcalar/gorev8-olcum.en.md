> English translation of [gorev8-olcum.md](gorev8-olcum.md). The Turkish original is authoritative.

# Task A6b: blind re-annotation of the validation set

Rules: `docs/parcalar/10-ortak-baglam-kod.md`. Context: `docs/onay/on-kayit.md`.

Paths you may write to: `veri/onay/onay_etiket2.jsonl`, `docs/raporlar/A6b-kor-etiket.md`.

**Paths you must not read:** `veri/onay/onay.jsonl`, `veri/onay/notlar.md` (the first annotator's gold labels and notes). Do not run any system (rule baseline, model) on these sentences and do not modify any system file: the systems are frozen.

1. Assign a gold plan to each of the 500 sentences in `veri/onay/onay_kor.jsonl` (fields: `id`, `metin`, `baslangic_durumu`; order shuffled). Basis: `docs/parcalar/01-veri.md` §1.1 and §1.2, plus two decisions made later: if the verb root is corrupted by a typo, `REDDET(anlasilmadi)`; if the place name is not in the closed lexicon or is misspelled, `REDDET(eksik_arguman)`. If the distinguishing suffix is corrupted and it is unclear which command is meant, `REDDET(anlasilmadi)`. Errors in filler words, in the form of address, in punctuation and capitalization, and spelling without Turkish letters do not change the gold.
2. Place names come from the closed lexicon: `veri/onay/yerler.txt`. "Ev" [home] and "kalkış noktası" [takeoff point] are not place names.
3. Output: one `{"id", "tahmin": <gold structure>, "emin": true|false, "not": "..."}` per line. Pass every label through the `sema.py` validator. Label each sentence individually, by reading it; no bulk labeling by rule or script.
4. In the report: items you were unsure about and their types, cases where the rules were not sufficient, sentences you did not find natural.
