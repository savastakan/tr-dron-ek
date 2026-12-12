> English translation of [gorev3-olcum.md](gorev3-olcum.md). The Turkish original is authoritative.

# Task A3c: scorer breakdowns and a rule baseline that takes its lexicon from outside

Context: `docs/tasarim.md` §7.1. The rules are as in `docs/parcalar/10-ortak-baglam-kod.md`. The reading ban from the previous task still applies: do not write rules by looking at `src/trdronek/uret.py`, `cekim.py` or the sentences under `veri/pilot/` and `veri/zor/`.

Paths you may write to: `src/trdronek/puanla.py`, `src/trdronek/taban/`, `testler/test_puanla.py`, `testler/test_taban.py`, `docs/raporlar/A3c-taban.md`.

Note: the orchestrator added `_nan_temizle` to `puanla.py` (NaN was producing invalid JSON). It ran the frozen rule baseline once on the pilot test: pair accuracy 84.6%; the results are under `docs/raporlar/calisma/`. The `kural_hata.jsonl` in that directory contains only IDs and numbers; you may read it.

1. `puanla.py`: add the `fark_turu`, `yazim`, `zorluk` and `kaynak` breakdowns; do not break the existing output. Write their tests.
2. **Do not modify** `taban/kural.py` (the frozen version must remain as `kural-v1`). Write a new `taban/kural_sozluk.py`: it uses the same rules but takes the place-name lexicon from an external file (one bare place name per line) and resolves the inflected forms itself (vowel harmony, softening, buffer consonants). Rationale: in the design, place names are a closed lexicon coming from the task configuration; it is legitimate for the rule baseline to know this lexicon. The verb lexicon stays as in v1; adding verbs is not part of this task.
3. Extract the place-name list programmatically from the place split in `veri/pilot/uretim_bilgisi.json` (you may read the place-name lists in the file; not the sentences).
4. Run the `kural_sozluk` baseline once on the pilot test and report it side by side with `kural-v1`. This second measurement was designed after the test result was seen; mark it in the report as **added afterwards, not pre-registered**.
5. Write the version digest (sha256) of `kural_sozluk` into the report; once the hard test sets are ready, the orchestrator will run the two baselines on them.
