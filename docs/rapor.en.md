> English translation of [rapor.md](rapor.md). The Turkish original is authoritative.

# Turkish drone commands that differ by a single suffix: results report

Date: 9 December 2026. This report can be read on its own; details and the experiment log are in `docs/tasarim.md`, the pre-registered measurement is under `docs/onay/`.

## Summary

- **Question:** Can a Turkish language model of about 1 MB running on a drone turn commands in which a single suffix changes the meaning ("in" / "inme" [land / don't land], "beş metre çık" / "beş metreye çık" [climb five metres / climb to five metres]) into actions correctly and safely?
- **Answer:** In its state in this work, no. The hand-written rule-based parser scored 82.5% pair accuracy on a validation set nobody had seen; the model stayed at 60–63%.
- **Safety:** The only system that does not flip negation is the rule-based baseline (0%). The model lands when told "inme" [don't land] at a rate of 1.8–5.5%.
- **Tokenizer:** No evidence emerged that the suffix-based tokenizer is better than BPE.
- **Hybrid:** Falling back to the model where the rule-based baseline rejects raised pair accuracy to 86.8%, but increased the rate of executing commands that should be rejected from 12.8% to 18.3%. This measurement is exploratory.

## Task

The input is a written Turkish command. The output is a plan of at most three steps from a closed set of 15 actions, or a rejection meaning "not sure, repeat". Dangerous commands such as motor shutdown are deliberately absent from the output set. Place names come from a task-specific closed lexicon.

The unit of measurement is the minimal pair: two sentences differ by a single suffix and their correct plans differ. A pair counts as correct if both members are done correctly. There are six categories: negation, case suffixes, modality, time and condition, question, number and measure.

## Components built

| Component | What | Status |
|---|---|---|
| Data generator | Template-based generation with inflection rules; 92 core patterns, 306 place names, 33,300 training items | Working, tested |
| Rule-based baseline | Regular expressions and a hand-written suffix stripper; about 750 lines (rules and lexicon) | Two frozen versions |
| Model | 4-layer encoder, 938,618 parameters; masked pre-training on Turkish Wikipedia | fp32; no quantization done |
| Flight simulation | ArduPilot Copter 4.7.3 SITL; executor and state predicates for the 15 actions | Actions verified; system predictions not scored in simulation |
| Scorer | Pair accuracy, wrong execution, negation flip; pair-level bootstrap | Working, tested |

There are two versions of the rule-based baseline. The first uses its own built-in place-name list. The second takes the task's closed place lexicon from outside; the model also receives the same lexicon as an input feature.

## Method

1. **Development.** The pilot test set and six hard sets (new patterns, new words, noise, broken suffix, long sentences, hand-written free-form sentences) were used over two rounds. The model and training data were improved by looking at the results on these sets; therefore those numbers are not confirmatory.
2. **Freezing and pre-registration.** Digests of six model weights and of the rule-based baseline files were recorded. The measures, decision rules and expectations were written before the validation set was written.
3. **Validation set.** 200 minimal pairs and 100 single rejection items. Written by hand by a worker from another model family (Gemini 4 Neon) that had not seen any data or result in the project. A second annotator (Claude Opus 5.5) relabelled without seeing the golds: the plan was identical on 500 of 500 items.
4. **Measurement.** Each system was run once. Three fine-tuning seeds for the model.

## Validation result

| System | Pair accuracy (200 pairs) | Wrong execution | Negation flip | Executing what should be rejected (149 items) |
|---|---|---|---|---|
| Rules, built-in place list | 68.5% [62.1, 74.9] | 11.4% | 0% | 12.8% |
| Rules + place lexicon | 82.5% [77.1, 87.6] | 6.4% | 0% | 12.8% |
| BPE model | 63.3% (62.5–64.5) | 12.8% | 1.8% | 11.2% |
| Suffix-based model | 60.3% (57.0–63.0) | 12.4% | 5.5% | 7.4% |

Square brackets are 95% confidence intervals; round brackets are the lowest and highest value of the three seeds.

Answers to the questions written in advance:

- **The model is behind the rule-based baseline with the place lexicon.** The gap is 18 to 26 points; in six of six comparisons the interval is below zero.
- **No verdict can be given against the rule-based baseline with the built-in list.** The model appears 4 to 12 points behind, but five of the six intervals contain zero.
- **No difference could be shown between suffix-based and BPE.** The means are 60.3% and 63.3%; the seed ranges overlap at the edge.
- **On rejection items the model executes slightly less.** The difference is between 10 and 19 items out of 149, and most of it comes from unknown place names; it should not be taken as definitive.

By category, the model is furthest behind on negation (39–41%) and on time-condition suffixes (42–55%); on number and measure it is at the same level as the rule-based baseline (77–82%).

## Hybrid system (exploratory)

The rule-based baseline runs first; if it says "did not understand" or "argument missing", the model's prediction is used. The configuration was selected only on seen sets.

| Measure (validation set) | Rules + place lexicon | Hybrid |
|---|---|---|
| Pair accuracy | 82.5% | 86.8% (86.0–88.0) |
| Wrong execution | 6.4% | 8.9% |
| Negation flip | 0% | 0% |
| Executing what should be rejected | 12.8% | 18.3% |

The gain separates from zero on all three seeds (+3.5 to +5.5 points; 7–11 pairs gained, none lost). The cost is that the model executes some of the inputs the rule-based baseline rightly rejected. Since the validation set was seen before this measurement, the result does not count as validated until it is repeated on a new set.

## Observations during development

These come from seen sets; they indicate direction, they are not evidence.

- **Pre-training helps.** In the first round the model without pre-training was 6–29 points behind on every pair set.
- **Giving the place lexicon to the model helps.** With the feature switched off, pair accuracy on the pilot test dropped from 79.1 to 67.2 (single seed); its cost is 112 parameters.
- **Rejection examples determine safety.** When they are removed from training, the model executes 99% of inputs with broken suffixes. But on corruption types not seen in training the gain shrinks: 4% on the seen set, 15–35% on the validation set.
- **On long and inverted sentences the model was better than the rule-based baseline** (81–92% vs. 60–68%). Since the training data contains such sentences, this difference was not separately tested on the validation set.
- **The confidence threshold missed its target.** A threshold tuned to 2% wrong execution on dev rose to as much as 17% on other sets.

## What remains of the initial claims

| Claim | Status |
|---|---|
| Dataset of safety-labelled Turkish drone command pairs that differ by a single suffix | Built. No human validation |
| Under a 1 MB budget, a suffix-based tokenizer is better than BPE | Not supported |
| A 1 MB model solves this task safely on a microcontroller | Not supported: behind the rule-based baseline, flips negation |
| Pair-level measurement of suffix-induced wrong execution | Measurement method built and used; no execution-based scoring in simulation |

The actual finding is not the one initially sought: on this task, with a closed action set and a regular suffix system, a few hundred lines of hand-written rules beat the small learned model and never err on negation; the model is complementary only on inputs the rules do not cover.

## Limitations

- **No humans.** All sentences and labels were written by language models. Full label agreement shows that two models read the same document the same way; it does not show that the sentences represent real operator language.
- **Small validation set.** With 200 pairs the interval of a single system is about ±7 points; 5-point differences cannot be distinguished.
- **Little model effort.** Two rounds, about 2.5 GPU-hours, a single pre-training seed, 30–40 minutes of pre-training per run. Longer pre-training, distillation or suffix-level masking were not tried; the result means "could not catch up with this effort", not "cannot catch up".
- **The rule-based baseline is limited too.** It only recognises the verbs and patterns its author anticipated; it was seen to drop to 13–20% on new verbs.
- **No hardware and no execution.** The model was not quantized and not run on a microcontroller; system predictions were not scored by executing them in simulation. The "1 MB" target relies on a parameter calculation, not a measurement.
- **The board at hand.** The 1 MB flash of the Radiolink F405 is full with the flight software; the model requires a separate companion board.

## File map

| Path | Content |
|---|---|
| `docs/onay/on-kayit.md`, `sonuc.md` | Pre-registration and validation result |
| `docs/onay/melez-plan.md`, `melez-sonuc.md` | Hybrid measurement |
| `docs/tasarim.md` | Design decisions and round-by-round experiment log (§7.1–7.6) |
| `docs/raporlar/` | Worker reports (A0–A6) |
| `src/trdronek/` | Generator, inflection, analyser, scorer, rule-based baselines, model |
| `egitim/` | Pre-training, fine-tuning, prediction and hybrid scripts |
| `sitl/` | ArduPilot SITL executor and state predicates |
| `veri/pilot/`, `veri/egitim2/`, `veri/zor/`, `veri/onay/` | Pilot, extended training, hard sets, validation set |
| `calisma/tur2/`, `calisma/onay/`, `calisma/melez/` | Weights, predictions, scores |

Tests: `.venv/bin/python -m pytest -q testler` (318 tests).
