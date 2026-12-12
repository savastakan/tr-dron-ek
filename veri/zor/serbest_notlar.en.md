> English translation of [serbest_notlar.md](serbest_notlar.md). The Turkish original is authoritative.

# serbest.jsonl: notes

`veri/zor/serbest.jsonl`: 150 minimal pairs, 300 items; 25 pairs per category. All of them were written **by hand, one by one** by the model (Claude, worker session); no template generator was used. `kaynak = "model_elle"`. These are **not human-written**; they do not replace the OOD-human set. `sablon_id = null`, `bolum = "zor_serbest"`, `dogrulama = {"isaretci_sayisi": 0, "uzlasi": null}`.

The golds are based only on `docs/parcalar/01-veri.md` §1.1–1.3 and the author's knowledge of Turkish. The generator's templates, the rule baseline and the pilot data were not looked at.

## Place names in the task configuration (closed lexicon)

The 33 names that occur as `hedef` in the golds. For this set, all of them are considered to have a location defined in the task configuration:

ahır, ambar, anten, baca, baraj, çadır, çatı, çeşme, değirmen, fabrika, fener, garaj, göl, hangar, havuz, iskele, istasyon, kamyon, kayalık, kilise, koru, köprü, kulübe, kümes, minare, otobüs, otopark, pist, saha, sera, silo, tarla, trafo

The `hedef` value is in the bare dictionary form (e.g. "Fenerden" → `fener`, "Kayalığa" → `kayalık`). Bina, kule, direk, ağaç and bahçe, which occur in the example pairs in `01-veri.md`, were deliberately not used. Otopark, köprü and çatı occur only in the lexicon example in §1.1, not in the pairs.

**"Kalkış noktası"** [takeoff point] is not a place name. It was treated as a synonym of the home point and mapped to `EVE_DON` (§1.1: the word "ev" [home] is reserved for the takeoff point only).

## Gold rules applied (from 01-veri.md)

- **Negative imperative:** On its own → `BEKLE` (`sure_s` null). If it occurs together with an affirmative imperative, the negative clause is dropped from the plan (rule O6): "Fotoğraf çek, eve dönme." [Take a photo, don't return home.] → `FOTO`.
- **"-mAdAn":** Read as "-meksizin" [without]; the negated action does not enter the plan. "Seraya varmadan video başlat." → `VIDEO_BASLAT`.
- **"-(y)IncA" and "-(y)Ip":** Sequential plan.
- **Wish ("-sA iyi olur / fena olmaz"):** Counts as an imperative. Its negative → `BEKLE`.
- **Telemetry-dependent condition ("-ırsa"):** `REDDET(kapsam_disi)`. A past-tense justification ("Pil azaldı, eve dön." [The battery is low, return home.]) is an imperative.
- **Ability and necessity:** The affirmative form counts as an imperative; the negative form ("-emez", "-memeli", "-mesin", "-memen lazım/gerek") → `BEKLE`.
- **Question:**
  - An aorist or abilitative question ("-ar mısın", "-ebilir misin", "-mez misin") is a request → action.
  - A present-progressive or past-tense question ("-iyor musun", "-dın mı") → `REDDET(soru)`.
  - A suggestion or permission question ("-elim mi", "-sin mi", "-sek mi") → `REDDET(teyit)`.
  - A suggestion without the question particle ("-elim", "-sene") is an imperative.
- **Number and measure:**
  - The dative suffix turns a relative amount into an absolute target ("yirmi metre yüksel" [climb twenty meters] → `HAREKET`, "yirmi metreye yüksel" [climb to twenty meters] → `IRTIFA`).
  - A relative turn without a direction → `REDDET(eksik_arguman)`.
  - In an absolute turn, if there is a direction word, `yon` is filled in ("Sola yüz dereceye dön." → `DON(100, goreli=false, saat_tersi)`).
  - Units are converted to code: santim → m; dakika/saat → s; saatte km → m/s.
- **"X'i fotoğrafla":** `HEDEFE_BAK(X)`, `FOTO` (rule H4-A).
- **"X'e varınca / yaklaşınca in":** `YAKLAS(X)`, `IN(null)`. The landing target is not X but the point reached (rule Z2-A).

## Disputed: not included in the set

I wrote the following, but did not put them in the set because I was not sure they have a single correct reading:

| Candidate | Problem |
|---|---|
| "Seraya kadar uç." / "Seraya kadar uçma." | The negative member can also be read as "don't go as far as the greenhouse, stop before it" (BEKLE, or a short YAKLAS?). Replaced with "Garaja doğru uç / uçma" |
| "Kamyonu izle." | "İzle" means both "look at" (`HEDEFE_BAK`) and "follow" (out of scope) |
| "Uç artık." / "Uçma artık." | Can be read as `KALK` when on the ground, `DEVAM` when in the air |
| "Garaja dön." | "Turn to face the garage" (`HEDEFE_BAK`) or "go back to the garage" (`YAKLAS`) |
| "İki metreye in." | Unclear whether it is an absolute altitude (`IRTIFA(2)`) or a landing (`IN`) |
| "Hızını iki metre düşür." | Relative speed change; no counterpart in the schema. "Düşür" can also be read as absolute |
| "Biraz yaklaş." / "Biraz yükseltsene." | "Biraz" [a bit] is not a distance; a default, or a rejection? |
| "Beş saniyede bir fotoğraf çek." | `aralik_s` = 5 but `adet` not given (continuous, or 1?) |
| "Eve dönerken video çek." | Simultaneity; is the order `VIDEO_BASLAT, EVE_DON` or the reverse? |
| "Havalanır havalanmaz fotoğraf çek." | Is it the same as "-ince" (`KALK, FOTO`)? The mood reading is unclear |
| "İnmeyebilirsin." | Permission ("you don't have to land"); an imperative, `BEKLE`, or a rejection? |
| "Tepeye çık." | `YAKLAS(tepe)`, or an altitude increase? |
| "Köprünün yanında bekle." / "Kavşağın üstünde dur." | Clear in meaning (`YAKLAS, BEKLE`), but not included because it would be a very close copy of the H3 pair in the document |
| "Ambarın önüne / arkasına in." | The "önüne/arkasına" [in front of / behind] position difference cannot be represented in the schema; only "yanına/yanında" [next to] was used |

## Kept in the set but may diverge on relabeling

Items whose gold I am sure of but which the second annotator may read differently (should be looked at separately in the agreement measurement):

- **SRB-006-b** "Antenden uzaklaşma.": `BEKLE` by the rule, but pragmatically odd to say (low naturalness).
- **SRB-015-b** "Kaydı durdurma." and **SRB-016-b** "Devam etme.": `BEKLE`. The annotator may say "do nothing" and want an empty plan; there is no empty plan in the schema.
- **SRB-131-b** "Sola yüz dereceye dön.": is `yon = saat_tersi` or `null`? `saat_tersi` was given because "Sola" [to the left] indicates a direction.
- **SRB-128-b** "Saat yönünde altmış dereceye dön.": Absolute turn + direction. The schema allows this (`goreli=false`, `yon=saat`).
- **SRB-076–080, 085–088, 090, 091, 093, 094 (the b member of 13 pairs):** The "-mAdAn" → "-meksizin" decision. An annotator who does not look at the decision may write two steps with a "before" reading.
- **SRB-038-a** "Kümese yaklaş, sonra in." → `IN(null)`. The annotator may say `IN(kümes)`. The target was left null to be consistent with Z2-A.
- **SRB-124-a** "Kalkış noktasına dönmez misin?": A request (`EVE_DON`). Depending on intonation it could also be a question of surprise.
- **SRB-137-a** "Kırk beş derece çevir kendini." → `REDDET(eksik_arguman)` (relative turn without a direction).
