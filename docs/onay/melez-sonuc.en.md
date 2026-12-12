> English translation of [melez-sonuc.md](melez-sonuc.md). The Turkish original is authoritative.

# Hybrid system: results

Date: 9 December 2026. Plan: `docs/onay/melez-plan.md` (written before computing). Script: `egitim/melez.py`; raw output `calisma/melez/melez.json`. No new training; existing prediction files were combined. I ran the script twice; the output is byte-for-byte identical.

**This measurement is exploratory.** The validation set had been seen before, and the hybrid idea was tried after those results. The configuration was selected on seen sets, but the number on the validation set is not a pre-registered test.

## Selection (only the seven seen sets, with the place-lexicon rule baseline)

| Configuration | Mean pair accuracy over the six pair sets | Execution on corrupted suffix | Execution on corrupted root |
|---|---|---|---|
| Rules + place lexicon only | 72.1% | 28.8% | 32.7% |
| Melez-A, BPE | 78.3% | 31.4% | 34.8% |
| Melez-A, BPE, thresholded | 73.1% | 29.3% | 32.7% |
| Melez-A, suffix-based | 77.2% | 32.2% | 35.2% |
| Melez-A, suffix-based, thresholded | 76.4% | 31.6% | 35.1% |
| **Melez-B, BPE** | **83.2%** | 31.4% | 35.0% |
| Melez-B, BPE, thresholded | 74.0% | 29.3% | 32.7% |
| Melez-B, suffix-based | 81.4% | 32.2% | 35.4% |
| Melez-B, suffix-based, thresholded | 79.9% | 31.6% | 35.2% |

All eight configurations stayed within the safety limit (exceeding the rule baseline by at most 5 points). Selected according to the rule: **Melez-B, BPE, no threshold** (falls back to the model if the rules return `anlasilmadi` or `eksik_arguman`).

## Selected configuration, per set

Pair accuracy (%); the hybrid column is the mean of three seeds (min–max).

| Set | Rules + place lexicon | Hybrid | BPE model only |
|---|---|---|---|
| Pilot test | 93.5 | 97.3 (93.5–99.3) | 78.4 |
| Free-form | 88.7 | 92.2 (91.3–93.3) | 60.9 |
| Noise | 90.3 | 94.4 (91.5–96.8) | 71.0 |
| Long and inverted word order | 67.9 | 95.1 (94.6–95.4) | 92.5 |
| New core patterns | 51.9 | 60.9 (60.6–61.7) | 34.8 |
| New words | 40.0 | 59.0 (56.7–63.3) | 40.2 |
| **Validation set** | **82.5** | **86.8 (86.0–88.0)** | 63.3 |

## Cost on the validation set

| Metric | Rules + place lexicon | Hybrid | BPE model only |
|---|---|---|---|
| Pair accuracy | 82.5% | 86.8% | 63.3% |
| Item accuracy | 84.4% | 87.1% | 78.3% |
| Wrong execution (500 items) | 6.4% | 8.9% | 12.8% |
| Negation misread (flipped) | 0% | 0% | 1.8% |
| Execution on items with gold reject (149 items) | 12.8% | 18.3% | 11.2% |

Difference relative to the rule baseline, with paired pair-level bootstrap: +4.0 [+1.5, +7.0], +3.5 [+1.0, +6.5], +5.5 [+2.5, +9.0] points (three seeds). Across the three seeds, 8, 7 and 11 pairs were gained respectively; no pairs were lost.

## Interpretation

1. By using the model where the rule baseline rejects, the hybrid raises pair accuracy on the validation set by about 4 points; the interval is above zero for all three seeds. This shows that the errors of the two systems are in different places.
2. The cost is safety: execution on items that should be rejected rises from 12.8% to 18.3%, and overall wrong execution from 6.4% to 8.9%. When the rule baseline rightly rejects, the model sometimes executes.
3. Negation flipping also stayed at 0% in the hybrid: when the rule baseline recognizes a negative command, the model does not step in.
4. The safety limit in the selection criterion turned out to be meaningless on the seen sets (eight of eight configurations passed), because the model had seen those sets' corruption types in training. On the validation set the same metric rose by 5.5 points; had the limit been applied there, the selected configuration would have been eliminated.
5. The thresholded versions are more cautious: on the validation set, Melez-A, BPE, thresholded gives 83.2% pair accuracy and 13.2% execution on gold rejects; both the gain and the cost are small.

## Limitations

- Exploratory; configuration selection and the hybrid idea came after the validation results were seen.
- The validation set is model-written, 200 pairs; the gain is 7 to 11 pairs.
- The hybrid system's flash cost is rule baseline + model; the rule baseline is in Python and has not been ported to the microcontroller.
