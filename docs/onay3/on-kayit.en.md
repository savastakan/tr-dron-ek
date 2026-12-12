> English translation of [on-kayit.md](on-kayit.md). The Turkish original is authoritative.

# Pre-Registration: Round 4 Independent Validation Measurement (`onay3`)

Date: 12 December 2026. This document was written before any system was measured on `veri/onay3/onay3.jsonl` and before any Round 4 GPU job was run.

## 1. Validation set
- File: `veri/onay3/onay3.jsonl` (500 items: 200 minimal pairs + 100 single reject items) and `veri/onay3/yerler.txt` (≥ 55 original place names).
- Isolation: Written by hand by an isolated author who read only `docs/parcalar/01-veri.md` and `src/trdronek/sema.py`; a second isolated annotator will re-label it without seeing the gold labels (`veri/onay3/uzlasi.json`).
- Leakage transparency: The full 500 items and the **zero-overlap subset**, which has no exact text overlap with `veri/egitim4/egitim.jsonl`, will be reported together.

## 2. Systems to be measured (freeze: `docs/onay3/dondurma_tur4.sha256`)

**Frozen baselines from previous rounds:**
- `Kural+Sözlük-v1` (Round 2), `Kural-v2` (Round 3)
- `Model-v2 BPE` (Round 2), `Model-v3 BPE int8` and `Model-v3 Ek2 int8` (Round 3, 3 seeds each)
- `BERTurk-v3` (Round 3 teacher, 110M)
- `Melez-v2 BPE int8` (Round 3)

**Round 4 systems (new):**
- `Kural-v3` (`src/trdronek/taban/kural_v3.py` — contradiction lock, extended unknown-place/deictic lock, `-mAsAnA`, `çıkar mısın`, `cm/s` speed, ASCII `üç`)
- `BERTurk-v4` (`calisma/tur4/ogretmen` — 110M teacher, compositional `Veri-v4`)
- `Model-v4 BPE int8` and `Model-v4 Ek2 int8` (3 seeds each, **≤ 1 MiB true int8**, with character suffix module + compositional `Veri-v4` + BERTurk-v4 distillation + multi-step pair loss)
- Round 4 ablations (`Ek2`, seed 0): `v4_ek2_karaktersiz` (character suffix module off), `v4_ek2_damitmasiz` (distillation off)
- `Melez-v3 Ek2 int8` and `Melez-v3 BPE int8` (`Kural-v3` + `Model-v4 int8`, safety-locked, with `tau` selected on seen sets)

## 3. Pre-registered questions (paired pair-level bootstrap 95% CI)
1. **Q1 (Compositional leap — 1 MB Model-v4 vs Model-v3):** Does `Model-v4 int8` significantly outperform `Model-v3 int8`, especially in the `zaman_kosul` category (target: ≥ +20 points on `zaman_kosul`, ≥ +5 points overall)?
2. **Q2 (Character suffix module + ≤ 1 MiB int8):** Is `GorevV4` strictly within ≤ 1 MiB (1,048,576 bytes), is the fp32→int8 loss ≤ 1 point, and does the character suffix module lower the `bozuk_ek` execution rate relative to `v4_ek2_karaktersiz`?
3. **Q3 (Kural-v3 vs Kural-v2):** Does `Kural-v3` lower the execution rate on items that should be rejected while preserving/increasing pair accuracy relative to `Kural-v2` (negation flip `0%`)?
4. **Q4 (Melez-v3 Safety-Locked):** Does `Melez-v3 int8` provide the best balance of highest accuracy and low reject execution?
