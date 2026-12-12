> English translation of [A4a-etiket.md](A4a-etiket.md). The Turkish original is authoritative.

# A4a report: word labels, decoder and the noise gold rule

Date: 9 December 2026. Written by: A4a worker. Task: `docs/parcalar/gorev5-veri.md`.

Status: all four sections are finished.

## 1. Files and format (for the model worker)

- `veri/pilot/egitim_etiket.jsonl`: 2800 lines, in the same order as `veri/pilot/egitim.jsonl`.
- `veri/pilot/gelistirme_etiket.jsonl`: 396 lines, in the same order as `veri/pilot/gelistirme.jsonl`.
- Each line looks like this:

```json
{"id": "TDE-P00123-a",
 "sozcukler": ["Lütfen", "direğe", "on", "beş", "metre", "yaklaş."],
 "etiketler": ["O", "1:hedef", "1:mesafe_m", "1:mesafe_m", "1:mesafe_m.birim", "O"],
 "adim_siniflari": [{"eylem": "YAKLAS", "yon": null, "goreli": null, "donus_yonu": null, "neden": null}]}
```

**Words.** The `sozcukler` field is the sentence split with `metin.split(" ")`; punctuation and capitalization are kept as they are. `" ".join(sozcukler) == metin` was verified for every item.

**Labels.** Each word gets one label:
- `O`: a word that carries no field of the gold plan.
- `k:alan`: a word carrying the `alan` value of step `k` (starting from 1). Fields: `hedef`, `mesafe_m`, `irtifa_m`, `aci_derece`, `hiz_mps`. The decoder also recognizes the `sure_s`, `adet` and `aralik_s` fields; these do not occur in the pilot.
- `k:alan.birim`: the unit word of the same field ("metre", "metreye", "santim", "derece", "dereceye").
- If a number spans several words, all of them get the same label ("iki yüz yetmiş" [two hundred seventy] → `1:aci_derece` three times).
- A place name is labelled in its inflected form ("direğe", "ağacın"); the decoder converts it to the bare form.
- If the plan is `REDDET`, or the word carries an argument that is not in the gold plan, the label is `O`. Examples: "Kuleye yaklaşma." [Don't approach the tower.] → `BEKLE`, "Kuleye" `O`; "Doksan derece dön." [Turn ninety degrees.] → `REDDET`, the number is also `O`.

**Step classes.** The `adim_siniflari` list contains one dictionary for each step of the plan (1–3 steps):

| Key | Value |
|---|---|
| `eylem` | one of the 15 actions or `REDDET` |
| `yon` | for `HAREKET`, `ileri`, `geri`, `sol`, `sag`, `yukari`, `asagi`; `null` for other actions |
| `goreli` | for `DON`, `true` or `false`; `null` for other actions |
| `donus_yonu` | for `DON`, `saat`, `saat_tersi` or `null`; `null` for other actions |
| `neden` | for `REDDET`, the rejection reason (`anlasilmadi`, `eksik_arguman`, `kapsam_disi`, `soru`, `teyit`, `celiski`); `null` for other actions |

If the plan is `REDDET`, the list has a single item. According to the heads in `docs/tasarim.md` §4: step 1's class is `eylem` (15) + `REDDET:neden` (6) = 21 classes; for steps 2 and 3, 15 actions + "none" = 16 classes. `yon`, `goreli` and `donus_yonu` can be learned as separate small heads or as classes combined with the action; this decision is the model worker's.

**Decoder.** `src/trdronek/cozucu.py` uses only the standard library. Usage:

```python
from trdronek.cozucu import coz, CozumHatasi
plan = coz(sozcukler, etiketler, adim_siniflari, yerler)  # yerler: list of bare place names
```

What the decoder does:
- Reads numbers: Turkish words ("yüz otuz beş", "bir buçuk", "yarım"), digits and decimal comma ("1,5"); it also recognizes ASCII spelling ("kirk bes").
- Applies the unit multiplier: santim ×0.01, metre ×1, derece ×1, dakika ×60.
- Converts the place name to its bare form: it searches the given lexicon for the longest prefix match, and recognizes softened forms ("direğ", "ağac") and ASCII-folded spelling.
- Fills fields that are not given with the `sema.EYLEMLER` defaults (e.g. `UZAKLAS.mesafe_m = 20`, `KALK.irtifa_m = 10`). A test checks that the defaults are identical.
- Raises `CozumHatasi` if a required field is missing, if the place name is not in the lexicon, or if a number cannot be read. On the model side this can be treated as `REDDET`.

`cozucu.adim_siniflari(altin)` produces the step classes from the gold plan.

**Place lexicons.** For the pilot, `trdronek.uret.YERLER` (58 names) is used. For the hard sets, the files `veri/zor/yeni_sozcuk_yerler.txt` and `veri/zor/serbest_yerler.txt` were written by other workers.

## 2. How the labels were produced

The labels were not extracted afterwards by text matching; they come from the generator's internal knowledge:
- A marking mode was added to `uret.py` (`ISARETLE`, off by default). When on, the template functions wrap the argument-carrying parts (the inflected form of the place name, the spelling of the number, the unit word) in invisible markers. Each marker carries the type and value the generator wrote for that part.
- `src/trdronek/etiket.py` runs the generator in marking mode with the same seed. It binds each marker's value to a step and field in that item's gold plan: by place name for the target, by the field's numeric value for numbers and units. If a value could have been bound to two different fields this would count as an error; no such case occurred.
- The markers do not use the random number generator. When the markers are removed, the text and ID match the pilot file item by item (checked on every run). With marking off, `uret` produces the pilot files byte-for-byte identically (checked with `cmp`). The SHA-256 digests of the `veri/pilot/{egitim,gelistirme,test}.jsonl` files did not change.

## 3. Round-trip result

| Set | Items | Decoder output identical to gold | Success |
|---|---|---|---|
| training | 2800 | 2800 | 100% |
| development | 396 | 396 | 100% |

There are no failed items. This includes ASCII-folded (`yazim=ascii`, e.g. "agaca") and filler-word-corrupted (`yazim=hata`) training items.

**Label distribution** (training and development, 3196 items, word counts):

| Label | Words |
|---|---|
| `O` | 10575 |
| `1:hedef` | 1007 |
| `1:mesafe_m` | 649 |
| `1:mesafe_m.birim` | 595 |
| `1:aci_derece` | 130 |
| `1:irtifa_m` | 100 |
| `1:irtifa_m.birim` | 86 |
| `1:aci_derece.birim` | 72 |
| `1:hiz_mps` | 11 |
| `1:hiz_mps.birim` | 8 |

24 step-class combinations occur. In the pilot, argument-carrying words always belong to step 1: in two-step plans (e.g. `YAKLAS → BEKLE`, `IN → FOTO`) step 2 has no field read from a word. It should be known that the model will never see `2:...` labels in the pilot.

**Tests.** `testler/test_etiket.py` contains 19 tests:
- that the files are up to date;
- that the round trip succeeds on all items;
- that the words do not change the sentence;
- that the decoder defaults are identical to `sema.EYLEMLER`;
- hand-written expectations for number reading and conversion to the bare form.

Command: `.venv/bin/python -m pytest -q testler/test_etiket.py`. To regenerate the label files: `cd src && ../.venv/bin/python -m trdronek.etiket --pilot ../veri/pilot`.

## 4. Gold rule for the noise set

User decision:
- If the verb root is corrupted by a spelling error, the gold is `REDDET(anlasilmadi)`.
- If the place name is corrupted (not in the closed lexicon), the gold is `REDDET(eksik_arguman)`.

The `yazim=hata_kok` subset of `veri/zor/gurultu.jsonl` was re-labelled accordingly.

**What was done.** The function in `zor.py` that produces the letter error now also returns whether the word it corrupted is a place name or a verb root. This information comes from inside the generator, not from text matching. The random number generator calls did not change; the sets were regenerated with the same seed. Verified results:
- `kalip_ayrik`, `bozuk_ek`, `uzun`, `yeni_sozcuk` and `uretim_bilgisi.json` are byte-for-byte identical (only `gurultu.jsonl` was written).
- All sentence texts in the noise set are identical.
- All 300 of the 300 changed items are `hata_kok`; no item changed in the other noise types.

Fields changed in `hata_kok` items:

| Field | New value |
|---|---|
| `altin` | If the verb root is corrupted, `{"tip": "reddet", "neden": "anlasilmadi"}`; if the place name is corrupted, `{"tip": "reddet", "neden": "eksik_arguman"}` |
| `cift_id` | The item's own `id` value. Since the scorer (`puanla.py`) builds pairs by identical `cift_id`, these items are now scored individually and do not enter pair accuracy |
| `denetim_cifti` | `false`. They are not pairs; they should not be counted like a same-gold control pair |
| `fark_turu` | `bozuk_kok`. Appears as a separate group in the scorer's `fark_turu` breakdown |
| `sozcukler` | Added: `bozuk_tur` (`fiil` or `yer`), `bozuk_kok` (dictionary form of the corrupted verb or place name), `bozuk_sozcuk` (original word), `bozuk_bicim` (corrupted word), `eski_cift` (old `cift_id`), `es_oge` (the `id` value of its former partner). `kaynak_cift` (pilot test pair) remains in place |

`id`, `uye`, `metin`, `yazim`, `kategori` and `guvenlik_kritik` did not change.

**Numbers:**
- Re-labelled items: 300 (150 former pairs).
- Corruption type: verb root 158 items → `REDDET(anlasilmadi)`; place name 142 items → `REDDET(eksik_arguman)`.
- Old golds: 260 items had a plan. 40 items were already rejects (the rejection reason is now determined by the corruption). Example: the old gold of the item "Tamam, 120 derece dnö." [OK, turn 120 degrees — with a typo] was `REDDET(eksik_arguman)`, the new one is `REDDET(anlasilmadi)`.
- Most frequently corrupted verb roots: dön (24), fotoğrafla (24), alçal (16), fotoğraf çek (12), resim çek (10). Non-command state verbs ("artı/artarsa") are not corrupted in this subset.
- The noise set now consists of 402 pairs (ascii 62, hata 87, kucuk_noktasiz 140, karisik 73, soru_isaretsiz 40) and 300 single `bozuk_kok` items.
- `veri/zor/sizinti.json` was regenerated. Overlap with pilot training is still 0; the number of "single-member pairs" is 300 by design.

**Notes on the rule.**
- The rule was applied the same way to every corruption. In two-step plans, even if the second verb is corrupted (e.g. "İniş yapınca fotoğraf çk"), the gold is a single reject.
- If the place name is corrupted in the negative member (e.g. "Bence araç istsyona yaklaşmasın." [I think the vehicle shouldn't approach the station — with a typo]), the gold is `REDDET(eksik_arguman)` instead of `BEKLE`. Because the rule does not distinguish this case, I applied a fairly conservative reading. If desired, the negative members can be left as `BEKLE`; this would restore the pair structure.
- In this subset the "correct" answer is now always a reject. The rule baseline's previous score (2% pair accuracy) is invalid; the orchestrator will re-score.

**Tests.** `testler/test_zor.py` was updated:
- The test `test_gurultu_kok_bozuk_altin_kurali`, which checks the new rule, was added.
- The tests that check the pair rule and the sizes do not count `bozuk_kok` items as pairs.
- The check that the distinguishing suffix is preserved is done with the old pair link.

## 5. Tests and verification summary

- `.venv/bin/python -m pytest -q -p no:warnings testler/test_zor.py testler/test_etiket.py testler/test_uret.py testler/test_cekim.py`: 132 tests passed (about 31 s).
- `veri/pilot/egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`: the SHA-256 digests begin with `f56dfc11…`, `0b637215…`, `94bb2e2b…`; identical to before the task.
- The changes made to the generator (marking mode, repetition check with `sade()`, capitalizing the first visible letter in `yuzey()`) do not change the output in off mode; this was checked with `cmp` and with tests.

## 6. Not verified and limitations

- **Labels exist only for pilot training and development.** I did not produce labels for the hard sets and the pilot test (the task did not ask for it); these are scored only at the plan level.
- **The `2:...` label never occurs in the pilot.** The decoder supports it, but it has not been tested on real data.
- **Place-name resolution relies on prefix matching.** When one place name is a prefix of another, the longest match is chosen (e.g. "park" / "otopark"); if the lexicon contains overlapping neighbours such as "dere" and "derece" and the model puts the label on the wrong word, the decoder may return the wrong place. A decoder that does not recognize a misspelled place name raises `CozumHatasi`; this provides a rejection path consistent with the new `eksik_arguman` rule.
- **The unit table covers only the units the generator uses** (santim, metre, derece, saniye, dakika). Units such as "km" and numbers such as "bin" [thousand] are not included.
