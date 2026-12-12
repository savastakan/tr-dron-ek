> English translation of [on-kayit.md](on-kayit.md). The Turkish original is authoritative.

# Pre-registration: Round 3 Independent Validation Measurement (`onay2`)

Date: 12 December 2026. This document was written before any system was measured on `veri/onay2/onay2.jsonl` and before the Round 3 GPU jobs finished.

## 1. Validation set
- Files: `veri/onay2/onay2.jsonl` (500 items: 200 minimal pairs + 100 single rejections) and `veri/onay2/yerler.txt` (60 new place names).
- Production: Written by hand by an isolated worker that read only `docs/parcalar/01-veri.md` and `src/trdronek/sema.py` in the project; started before Round 3's new rules, data and models were written.
- Blind validation: A second isolated worker relabels all 500 items without seeing the gold labels (`onay2_etiket2.jsonl`). Plan agreement will be reported in `uzlasi.json`.
- Leakage transparency: Both the full 500 items and a **zero-overlap subset**, from which single short commands with text overlap with `veri/egitim3/egitim.jsonl` are removed, will be reported separately.

## 2. Systems to be measured (each once, after freezing)

**Frozen Round 2 baselines:**
1. `Kural-v1` (`src/trdronek/taban/kural.py`, built-in place list)
2. `Kural+Sözlük-v1` (`src/trdronek/taban/kural_sozluk.py`)
3. `Model-v2 BPE` and `Model-v2 Ek2` (`calisma/tur2/{bpe,ek2}_t{0,1,2}`, 3 seeds)
4. `Melez-v1` (`Kural+Sözlük-v1` → `Model-v2 BPE`, no threshold)

**Round 3 systems (freeze digests to be recorded in `docs/onay2/dondurma_tur3.sha256`):**
5. `Kural-v2` (`src/trdronek/taban/kural_v2.py` — extended grammar + hard safety lock)
6. `BERTurk Öğretmen` (110M, `calisma/tur3/ogretmen` — large-encoder ceiling)
7. `Model-v3 BPE` and `Model-v3 Ek2` (1 MB `GorevV3`, 3 seeds — **fp32**, **thresholded** and **true int8**)
8. Round 3 ablations (BPE, seed 0): `damıtmasız`, `yalnız yer ipucu`, `çift/güvenlik cezasız` [no distillation; place cue only; no pair/safety penalty]
9. `Melez-v2 (Güvenlik Kilitli)`: `Kural-v2` + `Model-v3` (with a single `tau` threshold selected on seen sets; both fp32 and true int8) + the `Melez-v2 (Kilitsiz)` ablation

## 3. Pre-registered questions and decision rules

Paired pair-level bootstrap (95% confidence interval, `bootstrap=1000`):

1. **S1 (Track A — 1 MB model improvement):** Does `Model-v3` (≤ 1 MiB, true int8) significantly beat `Model-v2` (`60–63%` band)? (Decision: paired difference interval above zero on all three seeds, target ≥ +10 points.)
2. **S2 (Track A — int8 loss and the 1 MiB limit):** Are `Model-v3`'s true-int8 quantized weights + tokenizer table strictly within `≤ 1,048,576` bytes (1 MiB), and is the fp32→int8 accuracy loss ≤ 1.5 points?
3. **S3 (Track A — suffix-based vs BPE):** With the new 6-layer architecture and suffix-focused pre-training, did a consistent difference of ≥ 3 points emerge between `Model-v3 Ek2` and `Model-v3 BPE`?
4. **S4 (Track B — Kural-v2):** Does `Kural-v2` beat `Kural+Sözlük-v1` in pair accuracy while keeping negation flips at `0%` and lowering the execution rate on items that should be rejected?
5. **S5 (Track B — Safety-Locked Melez-v2):** Does `Melez-v2 (Güvenlik Kilitli)` add pair accuracy on top of `Kural-v2` while keeping the safety cost seen in `Melez-v1` (increase in rejection execution) under control (rejection-execution increase ≤ +2 points, negation flip `0%`)?
6. **S6 (Ablations):** Which of distillation, surface cues and the pair/safety penalty alone provides the largest gain?

## 4. Expectations (written in advance)
- `Kural-v2` clearly beats `Kural+Sözlük-v1` both in accuracy and in rejecting broken/unknown inputs.
- `Model-v3` (distillation + 6 layers + Veri-v3 + pair penalty) makes a large (+12–20 points) jump in pair accuracy over `Model-v2` and clearly lowers negation flips; however, on its own it may still remain slightly behind `Kural-v2`.
- `Melez-v2 (Güvenlik Kilitli)` gives the highest overall pair accuracy, with `0%` negation flips and low rejection execution.
