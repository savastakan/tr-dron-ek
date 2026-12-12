> English translation of [gorev2-olcum.md](gorev2-olcum.md). The Turkish original is authoritative.

# Task A2: scorer and baselines

Paths you may write to: `src/trdronek/puanla.py`, `src/trdronek/taban/`, `testler/test_puanla.py`, `testler/test_taban.py`, `docs/raporlar/A2-taban.md`.

**Paths you must not read:** the contents of `src/trdronek/uret.py`, `src/trdronek/cekim.py` and the files `veri/pilot/egitim.jsonl`, `veri/pilot/test.jsonl`, `veri/pilot/gelistirme.jsonl` (you may have a program read them for scoring, but do not look at the sentences and write rules from them). Rationale: if the rule-based parser is written by looking at the generator's templates, the measurement becomes meaningless. Base your rules only on the document `docs/parcalar/01-veri.md` and your own knowledge of Turkish. If you are forced to break this rule, state it explicitly in the report.

1. `src/trdronek/puanla.py`: takes a JSON Lines gold file and a prediction file; computes the text-level metrics in `docs/parcalar/03-olcum.md` §A.1: pair accuracy, exact structure match, exact action match, argument F1, negation flip error; breakdowns by category and safety-critical; pair-level bootstrap confidence intervals. `REDDET` scoring is as in `docs/tasarim.md` §4. Execution-based metrics are not part of this task.
2. `testler/test_puanla.py`: unit tests with small hand-computed examples.
3. `src/trdronek/taban/govde.py`: a lower-bound baseline that ignores suffixes (it looks only at the verb stem and the place name). Purpose: leakage check; its pair accuracy should be below 5%.
4. `src/trdronek/taban/kural.py`: a rule-based parser based on regular expressions and suffix analysis. Using an external analyzer is optional; you may write your own suffix stripper. If no rule matches it returns `REDDET(anlasilmadi)`.
5. First develop on `veri/pilot/belge_ciftleri.jsonl` (the 32 pairs from the document; the A1 worker will write it; if it does not exist yet, extract your own small fixture from `01-veri.md` §1.2). Then, once the A1 worker's pilot test set (`veri/pilot/test.jsonl`) is ready, run both baselines on it **once** and report the result without adjusting the rules to it. If the file does not exist yet, report this step as not done; do not wait.
6. In the report: a metric table for each baseline (with confidence intervals), the most frequent error types of the rule baseline, and an answer to this question: to what extent does the rule baseline solve the synthetic test, and what does that mean for this project's claim that "a learned model is necessary"?
