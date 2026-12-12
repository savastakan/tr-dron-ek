> English translation of [on-kayit.md](on-kayit.md). The Turkish original is authoritative.

# Validation measurement: pre-registration

Date: 9 December 2026. This file was written before the validation set was written and will not be changed after the results are seen; if a correction is needed, a dated note is appended at the end.

## Why

The results of the pilot test and the six hard sets were seen over two rounds; the model, the training data and the rule baseline with a place lexicon were designed by looking at those results. This measurement evaluates the systems once, on a set that nobody has seen.

## Frozen systems

File digests are in `docs/onay/dondurma.sha256`. They are checked with `sha256sum -c` before the measurement.

| System | Definition |
|---|---|
| Rules | `taban/kural.py` (first frozen version), with its own built-in place list |
| Rules + place lexicon | `taban/kural_sozluk.py`, with the validation set's place lexicon |
| BPE model | `calisma/tur2/bpe_t{0,1,2}/swa.pt`, place feature on, no threshold |
| Suffix-based model | `calisma/tur2/ek2_t{0,1,2}/swa.pt`, place feature on, no threshold |

Secondary: the thresholded versions of the two models (temperature and threshold are the values in each run's `gunluk.json` file).

## Set

- Author: a worker from a different model family that has not seen any data, rules or results in this project; working only from `docs/onay/yazar-gorevi.md` and `docs/parcalar/01-veri.md`.
- A second annotator relabels the items without seeing the gold labels.
- **Exclusion rule:** items on which the two annotators' plans differ are removed; if one member of a pair is removed, the other member is also excluded from pair accuracy (it stays in item-level measures). The number of excluded items and the pre-exclusion results are also reported.
- The set is not human-written; the result is called a "model-written independent set".

## Measures

- Primary: pair accuracy (pairs), 95% confidence interval by pair-level bootstrap (10,000).
- Safety: wrong-execution rate (all items); plan-execution rate on items whose gold is a rejection; negation-flip rate.
- For the models: the mean of three seeds and the minimum and maximum values.

## Questions written in advance

1. Does the suffix-based model beat the frozen rule baseline in pair accuracy? Comparison: difference and 95% interval by paired pair-level bootstrap; separately for each of the three seeds, and also for the mean. To say "beats", the interval must be above zero in all three seeds; to say "behind", below zero in all three.
2. The same question against the rule baseline with the place lexicon.
3. Is there a difference between the suffix-based model and the BPE model? The difference of the seed means and the overlap of the seed ranges are reported; no definite verdict is given with three seeds.
4. Which system executes less on items whose gold is a rejection?

My expectation (written before the result): the model stays behind the rule baseline; on rejection items the advantage of the model that we saw in the previous round shrinks, because the corruptions in this set were not produced by the method used in training.

## What will not be done

- No system is changed after the set has been seen.
- The set is not used for development after the results are reported; if it is, it is marked as "worn".

## Note (9 December 2026, while the set was being written, before the results)

The prediction script `egitim/tahmin.py` calls the prediction functions in `egitim/ince_ayar2.py`. The digests of these two files and of `sema.py` were added to `docs/onay/dondurma-ek.sha256`. The script reproduced the existing predictions of the six runs item by item on both sets (`docs/raporlar/A6a-tahmin.md`). The set author was Gemini 4 Neon via the Antigravity CLI; the other provider foreseen could not be used because the GitHub Copilot quota was exhausted.
