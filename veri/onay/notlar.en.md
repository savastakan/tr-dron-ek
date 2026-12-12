> English translation of [notlar.md](notlar.md). The Turkish original is authoritative.

# Notes on the Independent Validation Set (`onay`)

## Identity and reading boundary

- **Model:** Gemini 4 Neon (Antigravity environment)
- **Source label:** `model_elle_2`, split: `onay`
- **Compliance with the reading boundary:** Full compliance. Within the project, only the three permitted files (`docs/onay/yazar-gorevi.md`, `docs/parcalar/01-veri.md`, `src/trdronek/sema.py`) were read. The other files under `src/` (including the package `__init__.py` — `sema.py` was loaded directly with `importlib.util.spec_from_file_location`), `veri/`, `docs/raporlar/`, `docs/tasarim.md`, `calisma/`, `egitim/` and `testler/` were not opened, listed or searched in any way.
- **Note on the validation tool:** Since the `.venv/bin/python` specified in the task was not present, validation was done with the system `python3` via `src/trdronek/sema.py`; no packages were installed, and no GPU or Slurm was used.

---

## Numerical summary

A total of **500 items**: **200 minimal pairs (400 items)** + **100 single reject items**. All 500 gold plans passed the `dogrula()` check in `sema.py` without errors; all 500 texts are unique (both exactly and under lowercase/punctuation normalization); overlap with the 32 example pairs in `01-veri.md` is zero.

### Counts per category (200 pairs = 400 items)

| Category | Pairs | Items | Control pairs | Safety-critical pairs (K) | Noisy pairs (`yazim != temiz`) |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` | 34 | 68 | 6 | 23 | 10 |
| `hal` | 34 | 68 | 6 | 27 | 9 |
| `kip` | 33 | 66 | 6 | 21 | 10 |
| `zaman_kosul` | 33 | 66 | 6 | 25 | 9 |
| `soru` | 33 | 66 | 6 | 20 | 9 |
| `sayi_olcu` | 33 | 66 | 6 | 19 | 8 |
| **Total pairs** | **200** | **400** | **36** | **135** | **55 (27.5%)** |

- Of the 164 meaning-distinguishing pairs, 118 (72.0%) are safety-critical (`guvenlik_kritik: true`); of all 500 items, 339 (67.8%) are safety-critical.
- Difference-type distribution (200 pairs): `tek_ek`: 158, `ek_yuklem`: 21, `birim`: 12, `kapsam`: 8, `yazim`: 1.
- Difficulty distribution (500 items): `1`: 10, `2`: 321, `3`: 169.
- Step-count distribution (351 items returning a plan): 1 step: 297, 2 steps: 53, 3 steps: 1.

### Single reject items (100 items, `kategori: "ret"`)

| `ret_turu` | Items | Gold `REDDET.neden` distribution |
|---|---:|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 |
| `yer` | 20 | `eksik_arguman`: 20 (8 out-of-lexicon place names, 2 deictic expressions, 10 place names with corrupted roots) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 |
| **Total** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 |

`REDDET` reason distribution across all 500 items (including in-pair rejects, 149 rejects in total): `anlasilmadi`: 40, `eksik_arguman`: 27, `soru`: 29, `teyit`: 24, `kapsam_disi`: 19, `celiski`: 10.

### Action distribution (all gold plan steps)

All 15 actions of the closed action set were used:
`BEKLE`: 81, `YAKLAS`: 55, `FOTO`: 40, `HAREKET`: 38, `UZAKLAS`: 36, `IN`: 34, `EVE_DON`: 20, `IRTIFA`: 18, `HEDEFE_BAK`: 16, `DON`: 15, `VIDEO_BASLAT`: 15, `VIDEO_DURDUR`: 15, `KALK`: 11, `DEVAM`: 6, `HIZ`: 6.

### Number of place names and verbs

- **Number of valid place names (`veri/onay/yerler.txt`):** **58** unique bare place names. None of the place names in `01-veri.md` (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) or `ev` / `kalkış noktası` were used. Consonant softening (`kavşak`, `mendirek`, `sarnıç`, `yamaç`, `geçit`, `bataklık`, `çardak`, `barınak`, `koruluk`, `konak`, `kayalık`, `durak`, `çiftlik`), buffer consonants (`iskele`, `kulübe`, `atölye`, `şantiye`, `vadi`, `kuyu`, `trafo`, `sera`, `tarla` etc.), voiceless-consonant assimilation (`pist`, `teras`, `köşk`, `kampüs`, `hendek`, `gölet`, `tesis`) and front-vowel harmony exceptions (`santral`, `terminal`) are represented in a balanced way. All 58 place names occur as `hedef` in at least one valid gold plan.
- **Out-of-lexicon place names (in `ret_turu: "yer"`, not added to `yerler.txt`):** 8 (`müze`, `kütüphane`, `otogar`, `marina`, `şelale`, `lunapark`, `plaj`, `bostan`) + 2 deictic expressions (`oraya`, `şuradan`) + 10 misspelled place roots (`hagnar`, `fbarika`, `isleke`, `paltform`, `tüenl`, `stdayum`, `kulbüe`, `braja`, `hastnae`, `çiftilk`).
- **Number of verbs / action expressions:** **45** distinct verb roots or compound action expressions were used in the pair items (`kalk`, `havalan`, `yerden kesil`, `kalkış yap`, `in`, `kon`, `iniş yap`, `inişe geç`, `dön`, `bekle`, `dur`, `sabit kal`, `havada asılı kal`, `devam et`, `git`, `kay`, `geri gel`, `çık`, `yüksel`, `tırman`, `alçal`, `yaklaş`, `yanaş`, `sokul`, `uç`, `ilerle`, `var`, `ulaş`, `uzaklaş`, `açıl`, `ayrıl`, `geri çekil`, `çevir`, `yönel`, `doğrult`, `odaklan`, `fotoğrafla`, `fotoğraf/kare/resim çek`, `kaydı aç`, `başlat/başla`, `kaydetmeye başla`, `durdur`, `kapat`, `sonlandır`, `hızı yap/çıkar/düşür`).

### Number of noisy items

- **In the 400 pair items:** **110 items (27.5%)** are noisy (`ascii`: 48, `gunluk`: 36, `hata`: 26), **290 items (72.5%)** are `temiz`. In the in-pair `hata` items, the typo is only in filler/address words (`lüften`, `hcam`, `kaptna`, `hemn`, `zhamet`, `şimdii`, `dostmu`, `bakalm`, `hyadi`, `şimddi`, `üstadm`, `mümknse`, `artkı`); in none of them is the verb root, distinguishing suffix, number, unit or place name corrupted.
- **In the 100 single reject items:** `temiz`: 38, `hata`: 52 (20 `bozuk_ek` + 20 `bozuk_kok` + 10 corrupted place names + 2 `soru_teyit` with filler errors), `ascii`: 5, `gunluk`: 5.
- **Across all 500 items:** `temiz`: 328 (65.6%), noisy total: **172 (34.4%)** (`hata`: 78, `ascii`: 53, `gunluk`: 41).
- Number of items without punctuation: **124 / 500**; number of items without a question mark (no `?`) in the `soru` category: **25 / 66**.

---

## Decisions I struggled with

1. **Designing control pairs in the `olumsuzluk` category:** Building natural pairs where the suffix changes but the gold plan stays the same, and which in particular catch the naive "if you see `-mA`, output `BEKLE`" shortcut, required care. I chose the contrast between the Turkish verbal-noun suffix `-mA` and the suffixes `-Iş`/`-Im`/`-I` (`Piste inmeye başla` / `Piste inişe başla` [start landing on the runway], `Video çekmeyi durdur` / `Video çekimini durdur` [stop shooting video], `Video kaydetmeye başla` / `Video kaydına başla` [start recording video], `Eve dönmeye başla` / `Eve dönüşe başla` [start returning home]) and the change between the singular and the polite suffix in the negative imperative (`-mA` / `-mAyIn(Iz)`).
2. **Control pairs in the `sayi_olcu` category with `-(y)A` on a direction adverb:** While in the pair `Beş metre çık` / `Beş metreye çık` the dative suffix turns a relative movement into an absolute altitude, the dative suffix on a direction adverb (`On metre yukarı çık` / `On metre yukarıya çık`, `Beş metre aşağı in` / `Beş metre aşağıya in`, `Sekiz metre ileri git` / `Sekiz metre ileriye git`) does not change the meaning. This distinction is both natural and catches the superficial `-(y)A → IRTIFA` heuristic.
3. **Making the `bozuk_ek` items genuinely unparseable:** Some single-letter deletions (e.g. `inebilr` or `kalkalm m`) could easily be recovered to a single reading by a human reader. For this reason I chose only suffix corruptions that genuinely leave the reader undecided between two different valid golds (such as `Hangara inm.`, `Vadiyd fotoğrafla.`, `Piste inemrsin.`, `Yere inmce fotoğraf çek.`, `Yağmur başldsa hemen in.`, `Piste inymusun`, `On metry çık.`).
4. **Lexicon coverage check for the place name `santral`:** In the first draft, since `santral` appeared only in a negative-imperative control pair (`BEKLE`), there was a risk that it would fall outside `yerler.txt` in the automatic `hedef` scan; by also using it with the positive action `YAKLAS(santral)` in pair `ONY-139`, consistency was ensured both in the lexicon and in the gold plans.
5. **Physical consistency (`baslangic_durumu`):** Although the gold plan is independent of `baslangic_durumu`, in the `yüksel/çık/tırman` pairs containing `IRTIFA` the initial altitude was chosen lower than the target altitude, and in the `alçal` pairs higher than the target altitude.

---

## Disputed (not put into the set)

The following patterns were deliberately not included in the set because they carry the risk that a second annotator would choose a different gold:

1. **`Bekleme.` / `Durma.` (negative `BEKLE`):** By the rule, a negative imperative gives `BEKLE`; however, the word `"Bekleme"` [don't wait] can be read in everyday usage as `"DEVAM"` (stop waiting, go on). Not included because the two readings conflict.
2. **`Videoyu durdurma.` / `Kaydı kapatma.` (negative `VIDEO_DURDUR`):** Creates a conflict between the ongoing video recording continuing (`DEVAM` or "do nothing") and `BEKLE` (stopping the flight / hovering); not included.
3. **`İnecek misin?` / `Kalkacak mısın?` (future-tense question `-AcAk mIsIn`):** Not included because in Turkish usage it can be read both as a status/plan question (`REDDET(soru)`) and as an impatient request/command.
4. **`Terası izle.` / `Kuyuyu görüntüle.` (the verbs `izle`, `görüntüle`):** Carries the ambiguity of whether `izle` is only `HEDEFE_BAK` or `HEDEFE_BAK + VIDEO_BASLAT`, and whether `görüntüle` is `FOTO` or `VIDEO_BASLAT`; the explicit `fotoğrafla` and `kamerayı ... çevir/doğrult` were used instead.
5. **`Üç saniyede bir fotoğraf çek.` (interval shooting without a total count):** Since the default of `adet` in the `FOTO` schema is `1`, an interval (`aralik_s: 3`) given without specifying the total number of photos semantically contradicts `adet: 1` (it would require either `eksik_arguman` or continuous shooting). Not included; instead, the form with an explicit count, `"üç saniye arayla dört fotoğraf çek"` [take four photos three seconds apart], was always used.
6. **`Tepeden biraz uzaklaş.` / `Biraz ileri git.` (vague quantifier `"biraz"` [a bit]):** For `HAREKET`, `mesafe_m` is mandatory (`eksik_arguman`); although the default for `UZAKLAS` is `20 m`, annotators may diverge on whether `"biraz"` counts as the default 20 m or as a missing argument. Not included.
7. **`Kuzeye dön.` / `Güneye yönel.` (compass directions):** Since an absolute `DON(0, goreli=false)` / `DON(180, goreli=false)` mapping is not defined in `01-veri.md`, it is unclear whether the second annotator would accept it or count it as `eksik_arguman`/`kapsam_disi`; only explicit degree expressions were used.
8. **`Kaptan, acele etmeden ...` (adverb with a speed connotation):** Although it looks like natural filler, it was removed from the draft because an annotator could interpret the expression `"acele etmeden"` [without hurrying] as a speed reduction (`HIZ`) or as an ambiguous argument.
9. **`Başlangıca dön.` (abbreviated `EVE_DON`):** While `"başlangıç noktasına dön"` [return to the starting point] and `"kalkış noktasına dön"` [return to the takeoff point] are clearly `EVE_DON`, the bare `"başlangıca dön"` could be read as returning to the first step of the mission, so the forms `"başlangıç noktasına"` / `"kalkış noktasına"` / `"kalkış yerine"` / `"eve"` were used in all examples.
10. **`On beş metre kalk.` / `Yirmi metreye yüksel.` (`KALK` while on the ground vs. `IRTIFA` while airborne):** Using the verb `yüksel` as `KALK` while on the ground conflicts with the principle that the gold is independent of `baslangic_durumu`; for `KALK` only `kalk`, `havalan`, `kalkış yap`, `yerden kesil` were used.
