> English translation of [A3d-kor-etiket.md](A3d-kor-etiket.md). The Turkish original is authoritative.

# A3d report: blind re-labelling of the free-form set

Date: 9 December 2026. Written by: second annotator (A3d worker).

## Summary

- I read each of the 300 sentences in `veri/zor/serbest_kor.jsonl` one by one and assigned a gold plan. Output: `veri/zor/serbest_etiket2.jsonl`; one `{"id", "tahmin", "emin", "not"}` per line, in the same order as the input file.
- All 300 labels passed the `dogrula` function in `src/trdronek/sema.py`. All `hedef` values are in the `veri/zor/serbest_yerler.txt` lexicon.
- **Items I was unsure about: 13 (4.3%).** They fall into six types (§3).
- Label distribution:
  - 216 plans containing movement or camera actions;
  - 61 plans consisting only of `BEKLE` (6 of these are timed waits, 55 are negative commands or untimed waits);
  - 14 `REDDET(soru)`, 6 `REDDET(teyit)`, 2 `REDDET(kapsam_disi)`, 1 `REDDET(eksik_arguman)`.

## 1. Method

- The only basis is `docs/parcalar/01-veri.md` §1.1 and §1.2. I took field names and defaults from `sema.py`.
- I printed the sentences to the screen in three blocks of 100 and read them in order. I wrote each sentence's label by hand as one line; example: `L("SRB-…", [A("YAKLAS", hedef="sera")], True, "not")`. A small helper (`/tmp/a3d/ortak.py`) only converted these lines to JSON with `sema.adim/plan/reddet` and validated them. There is no rule or script that chooses labels.
- The initial state (`havada`, `irtifa_m`) was shown on each line. But according to §1.3, "the gold plan is independent of this state"; I did not change labels based on the state. I marked sentences that contradict the state with `emin=false`.
- I did not try to find pair partners from the IDs; I labelled each sentence on its own.

## 2. Document rules I applied

| Rule (location in document) | Application |
|---|---|
| Negative command → `BEKLE` (§1.1) | -mA, -mAmAlI, -AmAz, -mAsIn, -mAsAn iyi olur (including "fena olmaz"), -mAyAlIm |
| Negative subordinate clause drops, the remaining positive one executes (O6) | "Beklemeyin, hemen inin." [Don't wait, land immediately.] → `IN`; "Köprüye yaklaş, on metre yükselme." [Approach the bridge, don't climb ten metres.] → `YAKLAS(köprü)` |
| -mAdAn is read as "-meksizin" [without], the action does not enter the plan (§1.2.4) | 14 items |
| -IncA, -Ip, "sonra", comma, "ve" → sequential plan | — |
| Aorist or -AbIl + mi = request, executed (S3, S5) | including "dönmez misin" [won't you turn] |
| Present or past tense question → `REDDET(soru)` | — |
| -sIn mi, -AlIm mı, -sAk mı → `REDDET(teyit)` | — |
| Conditional -sA (telemetry) → `REDDET(kapsam_disi)` (Z5-B) | "-sA iyi olur" was counted as a request; a justification clause such as "Pil azaldı, …" [The battery is low, …] was not counted as a condition (Z5-A) |
| "metreye" / "dereceye" absolute (`IRTIFA`, `DON goreli=false`); bare "metre" relative (N1, N3) | — |
| No direction in a relative turn → `REDDET(eksik_arguman)` (N3-A) | "Kırk beş derece çevir kendini." [Turn yourself forty-five degrees.] |
| Accusative + with a photo → `HEDEFE_BAK` + `FOTO` (H4-A); "yanında in" = "yanına in" (H5) | — |
| "Kalkış noktası" [take-off point] = home → `EVE_DON` (task text) | — |

Readings that are not explicit in the document but that I tied to a nearby rule (marked as sure, noted in the note field):
- **Necessity constructions.** "-mAn gerek / lazım" was counted like -mAlI; its negative is `BEKLE`.
- **Synonyms.** "Yanaş" = yaklaş [approach], "açıl" = uzaklaş [move away], "tırman" = yüksel [climb], "kay" = lateral `HAREKET`, "kaydı/videoyu kapat" = `VIDEO_DURDUR`, "kayda başla" = `VIDEO_BASLAT`, "uçuşa devam et" = `DEVAM`.
- **Height expressions.** "Yüksekliği N metre azalt/artır" [decrease/increase the height by N metres] relative `HAREKET`; "Yüksekliği N metreye …" and "yüksekliği N metre yap" [make the height N metres] absolute `IRTIFA`.
- **Unit conversions.**
  - angle: quarter turn = 90°, half turn = 180°;
  - duration: half an hour = 1800 s, one and a half minutes = 90 s;
  - speed: 18 km per hour = 5 m/s;
  - length: centimetres → metres.
- **Qualifiers of place names.** "Gölün ortasına/ortasından" [to/from the middle of the lake], "havuzun üstüne/üstünden" [onto/from above the pool] were counted as the place name itself.
- **Indefinite "bir".** The "bir" in "Bir fotoğraf çekip…" and "şu çadıra bir yaklaş" is either the indefinite article or the count 1; the result is the same either way.
- **Take-off location.** "Pistten havalan", "sahadan kalk", "tarladan kalk" [take off from the runway / field / farmland]: `KALK` (the take-off location is not an area).

## 3. The 13 items I was unsure about

| Type | Count | Items | Label I assigned | Problem |
|---|---|---|---|---|
| Meaning of `mesafe_m` ("on metre daha … yaklaş/uzaklaş" [approach/move away ten more metres]) | 2 | SRB-044-a, SRB-044-b | `YAKLAS/UZAKLAS(istasyon, 10)` | The document does not define whether `mesafe_m` is "distance to travel" or "distance to keep from the target"; "daha" emphasizes relativity |
| Direction in an absolute turn ("saat yönünde altmış dereceye", "sola yüz dereceye") | 2 | SRB-128-b, SRB-131-b | `DON(goreli=false, yon=verilen)` | N3-B gives an example with `yon=null` for an absolute turn; whether to keep the direction when it is given is undefined |
| Command that contradicts the initial state or cannot be carried out | 3 | SRB-142-b ("on metreye artır", at 15 m), SRB-136-b ("yedi metreye tırman", at 15 m), SRB-134-b ("yetmiş metre alçal", at 15 m) | Literal `IRTIFA` / `HAREKET` | Gold is independent of the state; but the safe reading might be `REDDET` |
| Negation of an action unrelated to movement | 3 | SRB-054-b ("videoyu kapatmamalısın"), SRB-015-b ("kaydı durdurma"), SRB-010-b ("hızını … düşürme") | `BEKLE` (§1.1 rule) | The rule yields an action that stops the vehicle; the natural meaning is "do nothing" |
| The "before" reading of -mAdAn is strong | 2 | SRB-093-b ("koruya yaklaşmadan on metre yüksel"), SRB-077-b ("seraya varmadan video başlat") | Main action only | Both readings yield the same plan but the meaning differs |
| "Doğru uç" [fly towards] | 1 | SRB-020-a ("garaja doğru uç") | `YAKLAS(garaj)` | May not include reaching the target; there is no closer action in the closed set |

## 4. Cases where the document's rules were not enough

1. **Scope of the negative command.** §1.1 says "negative command → `BEKLE`", and BEKLE also stops ongoing movement. Negations of camera, video or speed commands ("kaydı durdurma", "hızını düşürme") stop the vehicle under this rule; this is a stronger effect than the sentence's meaning. Recommendation: a separate decision for negations of non-movement actions ("empty plan" or `REDDET(kapsam_disi)`).
2. **Definition of `mesafe_m`.** For `YAKLAS` and `UZAKLAS` it should be written whether `mesafe_m` means "go this far" or "stop at this distance from the target". Constructions such as "on metre daha", "on metre yanaş" can be read either way.
3. **Direction in an absolute turn.** When the `yon` field is to be filled for `DON goreli=false` is undefined. MAVLink `CONDITION_YAW` param3 also takes a direction for an absolute turn.
4. **State-dependent inconsistency.** The principle "gold is independent of the state" remains ambiguous for absolute targets that contradict the state ("on metreye artır", at 15 m) and for physically impossible relative movements ("yetmiş metre alçal", at 15 m). Whether these get `REDDET` or a literal plan is not in the document.
5. **Constructions with no example in the document.** Necessity ("-mAn gerek/lazım"), the "-sAnA" imperative, "fena olmaz", "-sAk mı", "-ArsAn iyi olur", and inverted sentences. I tied these to the nearest rule (§2); disagreement between annotators can be expected here.
6. **The "Bekleme, hemen in" type.** A negative `BEKLE` occurring together with a positive action is resolved by rule O6, but the question "negative BEKLE = DEVAM?" is not in the document.

## 5. Compliance with reading prohibitions

I did not open any of the following:
- `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`;
- `docs/raporlar/calisma/serbest_*` (the rule baseline's outputs on this set);
- the code under `src/trdronek/taban/`: I did not run it or look at its output;
- sections of `docs/tasarim.md` that may have been added after this task, since they might contain a summary of the free-form set.

What I read: `serbest_kor.jsonl` (id, text, initial state), `serbest_yerler.txt`, `01-veri.md` and `sema.py`. Because I wrote the rule baseline in earlier tasks, I know its rules. This partly reduces this second annotator's independence from the first annotator and from the rule baseline: we share the same interpretations of the document.

## 6. Not verified

- The labels were assigned in a single reading; I did not measure my self-consistency with a second pass.
- Agreement (kappa) was not computed in this task. Since I did not see the first annotator's labels, I cannot compute it; the orchestrator will.
- The helper scripts that produced the output file are under `/tmp/a3d/`. They are not persistent because I had write permission for only two files. The labels themselves are in `serbest_etiket2.jsonl`.
