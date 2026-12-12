> English translation of [gorev2-veri.md](gorev2-veri.md). The Turkish original is authoritative.

# Task A1: inflection module, template generator, pilot data

Paths you may write to: `src/trdronek/` (except these files: `src/trdronek/taban/`, `src/trdronek/puanla.py`), `testler/test_cekim.py`, `testler/test_uret.py`, `veri/pilot/`, `docs/raporlar/A1-veri.md`.

1. `src/trdronek/cekim.py`: an inflection module implementing the rules in `docs/parcalar/01-veri.md` §1.4.2 (vowel harmony, consonant assimilation, consonant softening, buffer consonants, exception lexicon). Nominal case suffixes and the verb suffixes that appear in the document.
2. `testler/test_cekim.py`: unit tests for each rule. Write the expected forms by hand; do not copy them from the module's output. Every inflected form occurring in the document's 32 pairs must be in the tests.
3. `src/trdronek/uret.py`: a template generator that produces the gold plan and the surface sentence from a semantic frame; writes JSON Lines with the JSON schema in §1.3. It must be seeded and reproducible.
4. Pilot set: 2000 pairs (4000 items), balanced across the six categories, including control pairs. With the split rules in §1.5: `veri/pilot/egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`. Also put the document's 32 pairs with their hand-written gold labels as `veri/pilot/belge_ciftleri.jsonl` (from the document, not from the generator).
5. Leakage check script: exact and number-masked sentence overlap between training and test, template and place-name disjointness. Write the results into the report.
6. In the report: number of pairs per category, number of unique sentences, number of templates, safety-critical ratio, 40 random examples from the generated sentences (at least 5 per category) and examples you find grammatically doubtful.

Checking with a morphological analyzer (Zemberek) is optional at this stage: if it runs easily (Java 11 is available) use it; if it is troublesome skip it and note this in the report.

Important: the A2 worker will write the rule-based parser without seeing your templates. Do not copy your templates under `docs/`.
