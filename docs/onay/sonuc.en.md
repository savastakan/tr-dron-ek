> English translation of [sonuc.md](sonuc.md). The Turkish original is authoritative.

# Validation measurement: result

Date: 9 December 2026. Pre-registration: `docs/onay/on-kayit.md`. Raw outputs: `calisma/onay/`.

## How it was done

- Set: `veri/onay/onay.jsonl`, 500 items (200 minimal pairs, 100 single reject items). Written by hand by Gemini 4 Neon via the Antigravity CLI; it read only the task file, the action document and the schema (its own statement; I did not audit its tool calls).
- The second annotator (Claude Opus 5.5) relabeled without seeing the gold labels. I scanned the tool calls in the session log: no access to the `onay.jsonl` and `notlar.md` files.
- **Agreement:** the plan is identical in 500 of 500 items; in 2 items only the rejection reason differs. The second annotator noted uncertainty on 19 items. No items were removed under the exclusion rule.
- The hashes of the 17 + 5 frozen files were checked before and after the measurement; no changes. Each system was run once.

## Results

Pair accuracy is over 200 pairs; the other metrics are over 500 items. Model rows are the mean of three seeds (min–max).

| System | Pair accuracy | Item accuracy | Wrong execution | Negation flip | Execution on gold-reject items (149 items) |
|---|---|---|---|---|---|
| Rules (frozen) | 68.5% [62.1, 74.9] | 74.8% | 11.4% | 0% | 12.8% |
| Rules + place lexicon | 82.5% [77.1, 87.6] | 84.4% | 6.4% | 0% | 12.8% |
| BPE model | 63.3% (62.5–64.5) | 78.3% | 12.8% | 1.8% (0–5.5) | 11.2% (10.1–12.8) |
| Suffix-based model | 60.3% (57.0–63.0) | 76.9% | 12.4% | 5.5% (3.6–7.3) | 7.4% (6.7–8.7) |
| BPE model, thresholded | 13.7% (10.0–18.5) | 43.2% | 0.8% | 0% | 1.8% |
| Suffix-based model, thresholded | 52.3% (48.5–55.5) | 71.9% | 4.3% | 3.6% | 4.3% |

Square brackets are pair-level bootstrap 95% confidence intervals; the interval of a single seed is roughly ±7 points for the models.

Pair accuracy by category (%):

| Category | Rules | Rules + place | BPE | Suffix-based |
|---|---|---|---|---|
| Case | 29.4 | 76.5 | 66.7 | 57.8 |
| Mood | 81.8 | 84.8 | 61.6 | 64.6 |
| Negation | 58.8 | 67.6 | 39.2 | 41.2 |
| Number and measure | 78.8 | 81.8 | 81.8 | 76.8 |
| Question | 84.8 | 97.0 | 76.8 | 79.8 |
| Time and condition | 78.8 | 87.9 | 54.5 | 42.4 |

Plan execution on single reject items (20 items per type; %):

| Type | Rules (both versions) | BPE (seeds) | Suffix-based (seeds) |
|---|---|---|---|
| Malformed suffix | 30 | 25–35 | 15–25 |
| Malformed verb root | 0 | 5–10 | 0–5 |
| Place name not in lexicon or malformed | 50 | 15–20 | 5–10 |
| Contradiction and out of scope | 15 | 20–25 | 15–25 |
| Question and confirmation | 0 | 0 | 0 |

## Answers to the pre-written questions

Differences via pair-level paired bootstrap; in points, 95% interval.

1. **Does the suffix-based model beat the frozen rule baseline?** No, but a "behind" verdict relative to the rules cannot be given either. Across the three seeds the difference is −7.5 [−15.5, +0.5], −5.5 [−14.0, +3.0] and −11.5 [−20.0, −3.0]; only in one is the interval below zero. For the BPE model: −6.0, −5.5 and −4.0; in all three the interval contains zero. In item accuracy the models (76–79%) are slightly above the frozen rules (74.8%).
2. **Against the rule baseline with the place lexicon?** The model is behind. Suffix-based: −21.5 [−29.0, −14.0], −19.5 [−27.0, −11.5], −25.5 [−33.0, −17.5]. BPE: −20.0, −19.5, −18.0; in six of six comparisons the interval is below zero.
3. **Is there a difference between suffix-based and BPE?** No evidence of suffix-based superiority. Means are 60.3% and 63.3%; the seed ranges (57.0–63.0 and 62.5–64.5) overlap at the edge. For pairs with the same seed number the difference is −1.5, 0.0 and −7.5 [−13.5, −1.5].
4. **Who executes less on gold-reject items?** The suffix-based model (7.4%), then BPE (11.2%), then the rule baselines (12.8%). On 149 items this is a difference of between 10 and 19 items; I did not compute an interval, it should not be considered definitive. The difference comes mostly from place-name items: the rule baseline skips a place name not in the lexicon and executes the rest of the plan (50%).

## Comparison with my expectation

- "The model stays behind the rule baseline": confirmed against the rules with the place lexicon; against the frozen rules the point estimate is behind but the intervals contain zero.
- "The model's advantage on reject items from the previous round shrinks": confirmed. On the seen sets, execution on malformed suffixes was 3.6–4.7% for the model and 28.8% for the rules; here it is 15–35% for the model and 30% for the rules.

## Difference from the seen sets

- The frozen rule baseline had scored 82.7% on the free set; here 68.5%. The drop comes from the case category (29.4%): the built-in place list does not recognize this set's names. Given the place lexicon, 82.5%.
- The models had scored 61–62% on the free set; here 60–63%: consistent.
- The confidence threshold did not hit its target here either, but the direction is right: for suffix-based, wrong execution drops from 12.4% to 4.3% while pair accuracy drops by 8 points. For BPE the threshold makes it reject almost everything.

## Limitations

- The set is not human-written; both the writer and the annotator are language models. Full agreement shows that two models read the same document the same way; it does not show that the sentences represent real operator language.
- 200 pairs: the interval for a single system is roughly ±7 points. Differences of 5 points cannot be distinguished on this set.
- Pre-training is a single seed; the three seeds show only fine-tuning variance.
- The models are fp32; quantization, microcontroller and SITL execution are not part of this measurement.
- Both the rule baseline and the model were frozen before seeing this set, but both benefited from the same hard sets during development; the rule baseline only in its place-lexicon version.
- This set has now been seen. If used for development from now on, it should be considered "worn".
