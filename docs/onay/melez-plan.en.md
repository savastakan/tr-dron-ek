> English translation of [melez-plan.md](melez-plan.md). The Turkish original is authoritative.

# Hybrid system: measurement plan

Date: 9 December 2026. Written before computation. This measurement is not part of the pre-registered validation measurement; the validation set has now been seen, so every number here is exploratory.

## Definition

The rule-based baseline runs first. If the rule-based baseline produces a plan or a rejection of the "understood but will not do it" kind (`soru`, `teyit`, `kapsam_disi`, `celiski`), that is the result. If the rule-based baseline produces a rejection of the "did not understand" kind, the model's prediction is used.

- **Melez-A:** falls back to the model only on an `anlasilmadi` rejection.
- **Melez-B:** falls back to the model on `anlasilmadi` and `eksik_arguman` rejections.

## Grid

Rule-based baseline: the version with the place lexicon (main) and the frozen version. Model: BPE and suffix-based, 3 seeds each, without and with threshold. No new training; existing prediction files are combined.

## Selection rule

The configuration is selected only on the seven previously seen sets: among the eight configurations built with the place-lexicon rule-based baseline (A/B × BPE/suffix × no threshold/threshold), out of those whose plan-execution rate on broken-suffix and corrupted-stem items does not exceed the rule-based baseline's by more than 5 points, the one with the highest mean pair accuracy over the six pair sets. The selected configuration is reported as the main result on the validation set; the full grid is also shown.

## Known weakness

In training, the model saw broken-suffix and corrupted-stem examples produced with the same method as the seen sets; therefore the safety bound in the selection criterion is optimistic on the seen sets. The rejection items in the validation set test this.
