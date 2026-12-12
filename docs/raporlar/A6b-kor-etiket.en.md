> English translation of [A6b-kor-etiket.md](A6b-kor-etiket.md). The Turkish original is authoritative.

# A6b report: blind re-annotation of the validation set

Date: 9 December 2026. Author: second annotator (A6b worker).

## Summary

- I read and labeled all 500 sentences in `veri/onay/onay_kor.jsonl` one by one. Output: `veri/onay/onay_etiket2.jsonl`; one `{"id", "tahmin", "emin", "not"}` per line, in the same order as the input file.
- All 500 labels passed the `dogrula` function in `src/trdronek/sema.py`. All `hedef` values are in the `veri/onay/yerler.txt` lexicon.
- **Items I was unsure about: 19 (3.8%).** They fall into six types (§3).
- Label distribution:
  - 283 action plans and 68 plans consisting only of `BEKLE`;
  - 149 rejects: `anlasilmadi` 38, `soru` 29, `eksik_arguman` 27, `teyit` 24, `kapsam_disi` 21, `celiski` 10.

## 1. Method

- Basis:
  - `docs/parcalar/01-veri.md` §1.1 and §1.2;
  - the additional decisions in the task text: if the verb root is corrupted, `anlasilmadi`; if the place name is not in the lexicon or is corrupted, `eksik_arguman`; if the distinguishing suffix is corrupted and the command is ambiguous, `anlasilmadi`; filler, form of address, punctuation, capitalization and spelling without Turkish letters do not change the gold;
  - `sema.py` for field names and defaults.
- I printed the sentences to the screen in five blocks of 100 and read them in order. I wrote each label by hand as one line (`L("ONY-…", [A("YAKLAS", hedef="…")], emin, "not")`). A small helper (`/tmp/a6b/ortak.py`) only converted these lines to JSON with `sema.adim/plan/reddet` and validated them. There is no rule or script that chooses labels.
- I did not look up pair partners by ID; I labeled each sentence on its own. I saw the initial state, but per §1.3 I did not change the label based on the state.
- **The only bulk operation other than labeling:** after finishing, I listed the `emin` flags of negative commands for non-movement actions with a scan and made them consistent (the note in §3). None of the labels changed through this scan.

## 2. Rules and readings I applied

| Case | Decision |
|---|---|
| Negative command (-mA, -mAmAlI, -AmAz, -mAsIn, -mAsAn iyi olur, -mAyAlIm, -mAsAnA) | `BEKLE` |
| Negative subordinate clause + positive command ("Limana uç, hangara inme" [fly to the harbor, don't land at the hangar]) | The positive command (O6) |
| Positive and negative of the same command, or two mutually exclusive commands ("Burada sabit kal ama on metre ileri git" [stay fixed here but go ten metres forward], "hem sağa hem sola" [both right and left]) | `REDDET(celiski)` |
| -mAdAn | "-meksizin" [without doing]: the action does not enter the plan (§1.2.4) |
| Aorist or -AbIl + mi; request in negative form ("inmez misin" [won't you land]) | Executed |
| Present or past tense question; status question ("Hızın şu an kaç?" [what is your speed now?]) | `REDDET(soru)` |
| -sIn mi, -AlIm mı | `REDDET(teyit)` |
| Condition (-ArsA, -IrsA) | `REDDET(kapsam_disi)` |
| Reason clause ("Pil azaldı, …" [the battery is low, …], "Sis bastırdı, …" [fog has set in, …]) | Not counted as a condition (Z5-A) |
| "Mümkünse" [if possible], "zahmet olmazsa" [if it's no trouble] | Fixed politeness expression, not a telemetry condition |
| Actions not in the set (ending the flight, turning off the motor, follow, patrol, gripper, formation flight, mode change) | `REDDET(kapsam_disi)` |
| Demonstrative place ("oraya" [to there], "şuradan" [from over there]) | `REDDET(eksik_arguman)` (§1.7) |
| "metreye", "dereceye" | Absolute (`IRTIFA`, `DON goreli=false`) |
| Bare "metre", "derece" | Relative; for a turn without direction, `REDDET(eksik_arguman)` |
| Ablative case + photo ("Kayalıktan fotoğrafla" [photograph from the rocks]) | `YAKLAS` + `FOTO` (H4-B) |
| Accusative case + photo | `HEDEFE_BAK` + `FOTO` (H4-A) |
| Locative case + wait or stop ("Atölyede bekle" [wait at the workshop], "yanında dur" [stop next to it]) | `YAKLAS` + `BEKLE` (H3-A) |
| Locative case + landing ("Avluda iniş yap" [land in the courtyard]) | `IN(yer)` (H5) |
| "Kalkış noktası", "başlangıç noktası", "kalkış yeri" [takeoff point, starting point, takeoff place] | Home, `EVE_DON` |
| "Pistten havalan" [take off from the runway] | `KALK`; the takeoff place is not a field |
| Synonyms | yanaş, sokul = yaklaş; açıl, ayrıl = uzaklaş; tırman = yüksel; kay = lateral `HAREKET`; odaklan, doğrult, çevir = `HEDEFE_BAK`; kare, resim = fotoğraf; kaydı aç / kayda başla = `VIDEO_BASLAT`; kapat, sonlandır (video) = `VIDEO_DURDUR`; "yerden kesil" = kalk; "inişe geç" / "inişe başla" = in |
| Unit conversions | santim → m; dakika → s ("üç dakika arayla" [at three-minute intervals] → `aralik_s=180`) |

Corrupted spellings:
- **Verb root corrupted → `anlasilmadi`:** klak, gti, havalna, kno, bekel, çeivr, yüksl, alçla, fotoğrfla, durdru, dvam, ypa, çke, doğrltu, başlta, yaklşa, uzaklşa, kya, dnö, inşi (iniş).
- **Distinguishing suffix corrupted → `anlasilmadi`:** kalkm, kalksm, inm, inmsn, dönm, dönmsin, uzaklaşm, inmce, kalkmnca, kalkamsn, inemrsin, başltymusun, inymusun.
- **Unit word corrupted ("metry", "derecy") → `anlasilmadi`:** the distinction between metre/metreye and derece/dereceye is broken (N1, N3).
- **Place name corrupted or not in the lexicon → `eksik_arguman`:**
  - corrupted: hastnae, kulbüe, braja, fbarika, tüenle, isleke, paltforma, çiftilk, hagnara, stdayum;
  - not in the lexicon: müze, plaj, lunapark, bostan, kütüphane, şelale, otogar, marina.

## 3. The 19 items I was unsure about

| Type | Count | Items | Label I gave | Problem |
|---|---|---|---|---|
| Locative case + camera action | 5 | ONY-068-a ("rıhtımda iki kare çek"), ONY-065-a ("Çeşmede fotoğraf çek"), ONY-057-b ("Durakta fotoğrafla"), ONY-055-b ("İskelede fotoğrafla"), ONY-066-a ("Kampüste video başlat") | `YAKLAS` + `FOTO`/`VIDEO_BASLAT` | The document has examples of ablative (H4-B) and locative + landing (H5); there is none for locative + photo. The reading "take a photo there" requires `YAKLAS`, but like H5 it could be treated as a "control" |
| Ablative case + video | 1 | ONY-066-b ("Kampüsten video başlat") | `YAKLAS` + `VIDEO_BASLAT` | Not natural; I treated it like H4-B |
| Suffix or unit corrupted but readable | 7 | ONY-R006 ("tepeyd"), ONY-R005 ("vadiyd"), ONY-R016 ("başltymusun"), ONY-R018, ONY-R019 ("metry"), ONY-R014 ("azaldsa"), ONY-R013 ("başldsa") | The first five `anlasilmadi`, the last two `kapsam_disi` | It is unclear whether "-yd" is accusative or locative. Since "-dsa" is a condition under both readings, I gave `kapsam_disi`; `anlasilmadi` is also defensible |
| 3rd-person ability statement | 3 | ONY-097-a ("Dron havalanabilir." [the drone can take off]), ONY-076-a ("dron uc fotograf cekebilir" [the drone can take three photos]), ONY-076-b ("… cekemez" [… cannot take]) | Treated as commands: `KALK`, `FOTO(3)`, `BEKLE` | Unclear whether it is a statement or a permission |
| -mAsAnA | 1 | ONY-095-b ("kaymasana") | `BEKLE` | Colloquially "gelmesene" = gelme [don't come]; but it can be confused with the positive "-sAnA" |
| 180° without direction | 1 | ONY-178-a ("Yüz seksen derece dön." [turn one hundred eighty degrees]) | `REDDET(eksik_arguman)` | Rule N3-A requires a direction; at 180° the direction makes no physical difference |
| "Doğru ilerle" [advance toward] | 1 | ONY-037-a ("Sarnıca doğru ilerle." [advance toward the cistern]) | `YAKLAS(sarnıç)` | May not include arriving |

Note: The negatives of non-movement actions (photo, video, camera, speed; 14 items) were marked in the first pass some with `emin=true`, some with `false`. Since O5 in the document ("Fotoğraf çekme" [don't take a photo] → `BEKLE`) explicitly covers this case, I set all of them to `emin=true`; their labels did not change. Only ONY-076-b remained `false` because of the statement problem. My objection to this decision is in §4.

## 4. Cases where the rules were not sufficient

1. **Locative case + camera action.** There is no decision in the document for "X'te fotoğraf çek" [take a photo at X]; this set has 5 such items. This is the most likely point of disagreement between annotators.
2. **Negative of a non-movement action.** "Video kaydını açma" [don't start video recording], "Kamerayı fenere doğrultma" [don't point the camera at the lighthouse] and "Hızını … çıkarma" [don't raise your speed to …] get `BEKLE` per O5, and `BEKLE` also stops ongoing movement. The rule is consistent but goes beyond the meaning (I also wrote this in the A3d report).
3. **Corrupted suffix, but readable.** The task rule says "if not understandable, `anlasilmadi`". There is no decision for cases like "azaldsa" where both possible readings lead to the same gold.
4. **3rd-person statements.** "Dron havalanabilir", "dron üç fotoğraf çekemez": these are not -sIn imperatives; whether they are commands or statements is undefined in the document.
5. **Turn without direction.** For angles such as 180° where direction does not matter, rule N3-A's demand for a reject produces an unnecessary reject.
6. **Contradiction with different verbs.** Examples such as "Burada sabit kal ama on metre ileri git" and "hem sağa hem sola" were rejected based on the `celiski` definition in §1.1 ("two contradicting commands"). The only example in the document is the positive and negative of the same verb ("İn ama inme" [land but don't land]).
7. **Fixed conditional forms.** "Mümkünse", "zahmet olmazsa" carry the -sA suffix but are not telemetry conditions; the document does not make this distinction.
8. **Speed unit.** For speed there is only an m/s example; forms other than "saniyede N metre" [N metres per second] were not seen in this set.

## 5. Sentences I did not find natural

- **Artificial contradictions:**
  - "Aynı anda hangara yaklaş ve hangardan uzaklaş." (ONY-R067)
  - "Kalk ama kalkma." (ONY-R061)
  - "Yirmi metre yüksel ama hiç yükselme." (ONY-R066)
  - "Hem eve dön hem de eve dönme." (ONY-R063)
  - "Video kaydını hemen başlat ama sakın başlatma." (ONY-R065)
  - "fotograf cek ama sakin fotograf cekme" (ONY-R068)
  - "abi şimdi devam et ama devam etme ya" (ONY-R070)
  - "Hem sağa hem sola aynı anda doksan derece dön." (ONY-R069)
- **Camera or video with a locational case:** "Kampüsten video başlat." (ONY-066-b) and "Kampüste video başlat." (ONY-066-a).
- **Formulaic but artificial:** "On iki metre irtifaya kalkış yap / yapma." (ONY-014-a/b).
- **Statement rather than command:** "dron uc fotograf cekebilir / cekemez" (ONY-076-a/b) and "Dron havalanabilir." (ONY-097-a).
- **Choice of subject:** commands built with the subject "Araç …" [the vehicle …] ("Araç fabrikadan uzaklaşsın", "Araç kaydı durdursun") are understandable but not common in operator language.

## 6. Compliance with the reading prohibitions

- `veri/onay/onay.jsonl` and `veri/onay/notlar.md` were not opened.
- No system (rule baseline, model) was run on these sentences; no system file was modified.
- What I read: `docs/onay/on-kayit.md`, `veri/onay/onay_kor.jsonl`, `veri/onay/yerler.txt`, `docs/parcalar/01-veri.md`, `src/trdronek/sema.py`.
- Independence limitation: in earlier tasks I wrote the rule baseline and I also labeled the free-phrasing set. My interpretations of the document may overlap with the rule baseline; this may be a source of bias in favor of the rule baseline.

## 7. Not verified

- The labels were given in a single reading; I did not measure my self-consistency with a second pass. The only exception is the `emin` scan in §3.
- Agreement and exclusion counts were not computed (I do not see the first annotator's golds).
- The helper scripts are under `/tmp/a6b/` and are not permanent; the labels themselves are in `onay_etiket2.jsonl`.
