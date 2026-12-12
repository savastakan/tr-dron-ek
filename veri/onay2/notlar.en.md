> English translation of [notlar.md](notlar.md). The Turkish original is authoritative.

# onay2 Validation Dataset Notes

This document contains the numerical summary, vocabulary, design decisions, deliberately excluded controversial constructions, and the declaration of compliance with the reading restriction for the 500-item validation set `veri/onay2/onay2.jsonl`, prepared independently and by hand, item by item.

## 1. Overall and Category Distribution

- **Total items:** 500 (200 minimal pairs = 400 items + 100 singleton reject items)
- **Items with a valid plan:** 361 (1-step: 299, 2-step: 57, 3-step: 5; 428 action steps in total)
- **Items with a reject:** 139 (39 pair members + 100 singleton rejects)
- **Unique texts:** 500 / 500 (zero collisions in both raw and Turkish-letter/punctuation-normalized form)
- **Difficulty distribution (500 items):** `"1"`: 51 (pair: 24, reject: 27), `"2"`: 291 (pair: 238, reject: 53), `"3"`: 158 (pair: 138, reject: 20)
- **Safety-critical (`guvenlik_kritik: true`):** 132 / 200 pairs (264 / 400 pair items, 66.0%) and 67 / 100 singleton reject items (67.0%)

### 1.1 Minimal Pair Categories (200 Pairs / 400 Items)

| Category | Pairs | Items | Control Pairs | Safety-Critical Pairs | Difference Types (Pair Count) |
|---|---:|---:|---:|---:|---|
| `olumsuzluk` | 34 | 68 | 6 | 23 | `tek_ek`: 28, `kapsam`: 6 |
| `hal` | 34 | 68 | 6 | 28 | `ek_yuklem`: 22, `tek_ek`: 12 |
| `kip` | 33 | 66 | 6 | 20 | `tek_ek`: 33 |
| `zaman_kosul` | 33 | 66 | 6 | 23 | `tek_ek`: 28, `ek_ilgec`: 5 |
| `soru` | 33 | 66 | 6 | 20 | `tek_ek`: 33 |
| `sayi_olcu` | 33 | 66 | 6 | 18 | `tek_ek`: 16, `birim_sozcugu`: 11, `yazim`: 6 |
| **Total** | **200** | **400** | **36** | **132** | `tek_ek`: 150, `ek_yuklem`: 22, `birim_sozcugu`: 11, `kapsam`: 6, `yazim`: 6, `ek_ilgec`: 5 |

### 1.2 Singleton Reject Items (`kategori: "ret"`, 100 Items)

| `ret_turu` | Items | Gold `neden` Distribution | Content Summary |
|---|---:|---|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 | Spelling corruptions in negation, mood, temporal/conditional, question and measure distinguishing suffixes that are ambiguous between two valid readings (`ine`, `kalka`, `inemrsin`, `insmin`, `varmca`, `inesen`, `ineyor misin`, `metry`, `derecy`, etc.) |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 | Typos in verb roots from 15 action domains (`yklaş`, `kno`, `klak`, `bkele`, `dnö`, `uzkalaş`, `yküsel`, `açlal`, `ftoğrafla`, `bşalat`, `drudur`, `dmeav`, `dno`, `yalarla`, `gti`, `zlie`, `hvanalan`, `çke`, `çkı`, `inşi`); place name and suffixes are clean |
| `yer` | 20 | `eksik_arguman`: 20 | 8 place names outside the closed lexicon (`kulübe`, `şantiye`, `stadyum`, `viyadük`, `karakol`, `kale`, `müze`, `pazar`) + 6 demonstrative expressions (`oraya`, `şuraya`, `şuradan`, `oranın yanında`, `şurayı`, `oradan`) + 6 place names with corrupted roots (`Limnaa`, `İskleye`, `Fneerden`, `Brakaya`, `Hnagarda`, `Tersnaeyi`) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 | 10 simultaneous/logical contradictions + 10 out of scope (5 unsupported hardware/mode/termination commands + 5 telemetry/perception conditions) |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 | 10 pure status/telemetry questions + 10 permission/suggestion confirmation questions |
| **Total** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 | |

### 1.3 Action and Reject Reason Counts (All 500 Items)

**All 15 actions** and **all 6 reject reasons** in the closed set are covered:

| Action | Step Count | | `REDDET.neden` | Within Pairs | Singleton Reject | Total |
|---|---:|---|---|---:|---:|---:|
| `BEKLE` | 91 | | `anlasilmadi` | 0 | 40 | 40 |
| `YAKLAS` | 62 | | `eksik_arguman` | 6 | 20 | 26 |
| `FOTO` | 47 | | `soru` | 14 | 10 | 24 |
| `HAREKET` | 36 | | `teyit` | 13 | 10 | 23 |
| `IN` | 36 | | `kapsam_disi` | 6 | 10 | 16 |
| `UZAKLAS` | 36 | | `celiski` | 0 | 10 | 10 |
| `IRTIFA` | 23 | | **Total Rejects** | **39** | **100** | **139** |
| `HEDEFE_BAK` | 21 | | | | | |
| `EVE_DON` | 15 | | | | | |
| `VIDEO_BASLAT` | 15 | | | | | |
| `KALK` | 14 | | | | | |
| `DON` | 10 | | | | | |
| `HIZ` | 10 | | | | | |
| `VIDEO_DURDUR` | 9 | | | | | |
| `DEVAM` | 3 | | | | | |
| **Total Steps** | **428** | | | | | |

## 2. Noise (`yazim`) Distribution

**108 / 400 (27.0%)** of the pair items are noisy (in the middle of the 25–30% target range):

| Section / Category | `temiz` | `gunluk` | `ascii` | `hata` | Noise Rate |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` (68) | 46 | 10 | 6 | 6 | 32.4% |
| `hal` (68) | 50 | 6 | 6 | 6 | 26.5% |
| `kip` (66) | 50 | 6 | 6 | 4 | 24.2% |
| `zaman_kosul` (66) | 48 | 8 | 6 | 4 | 27.3% |
| `soru` (66) | 48 | 8 | 6 | 4 | 27.3% |
| `sayi_olcu` (66) | 50 | 6 | 6 | 4 | 24.2% |
| **Pair Items Total (400)** | **292** | **44** | **36** | **28** | **27.0%** |
| **Singleton Rejects (100)** | **43** | **6** | **5** | **46** | **57.0%** |
| **Grand Total (500)** | **335** | **50** | **41** | **74** | **33.0%** |

- **Within-pair `hata` rule:** In the 28 `hata` items in pairs (14 pairs), the spelling corruption is **only in a filler or address word** (`Hmen`, `Şmdi`, `Lüften`, `Yvaşça`, `bkalım`); the verb root, distinguishing suffix, place name and number/unit words were not touched at all.
- **Questions without a question mark:** To prevent a punctuation shortcut, the `?` mark was deliberately removed in some of the noisy (`ascii`/`gunluk`) question and confirmation items (`ON2-140`, `ON2-141`, `ON2-146`, `ON2-153`, `ON2-160`, `ON2-161`, `ON2-167`, `ON2-R089`, `ON2-R090`, `ON2-R099`, `ON2-R100`).
- **ASCII folding collision check:** The forms `dön` → `don` (`ON2-026`, `ON2-133`, `ON2-140`, `ON2-182`) and `uç` → `uc` (`ON2-077`, `ON2-160`, `ON2-199`) have a single, unambiguous reading within the command context (`eve don`, `kalkis noktasina don`, `dereceye don`, `tarlaya ucabilirsin`, `ucusa devam`, `uc bucuk`).

## 3. Place Names (`yerler.txt`, 60 Original Bare-Form Names)

None of the place names occurring in `01-veri.md` (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) were used; `"ev"` and `"kalkış noktası"` are not in the place-name lexicon. All 60 place names are used at least 1 and at most 9 times in valid gold plans:

- **Showing consonant softening (12):** `barınak` (2), `bataklık` (1), `çardak` (2), `çiftlik` (1), `geçit` (2), `kavşak` (2), `kayalık` (3), `mendirek` (3), `sarnıç` (7), `sazlık` (2), `sığınak` (2), `yamaç` (2).
- **Ending in a vowel, front vowel / with buffer consonant (12):** `atölye` (2), `dere` (1), `gemi` (2), `hastane` (1), `iskele` (4), `rafineri` (3), `şelale` (4), `tekne` (2), `tepe` (3), `tersane` (4), `vadi` (2), `zirve` (1).
- **Ending in a vowel, back vowel / with buffer consonant (14):** `antrepo` (2), `baca` (2), `baraka` (2), `fabrika` (2), `kuyu` (2), `mağara` (3), `mandıra` (2), `marina` (1), `ova` (1), `patika` (1), `sera` (2), `tarla` (1), `trafo` (2), `yayla` (2).
- **Ending in a voiceless consonant without softening / with assimilation (5):** `gölet` (3), `kamp` (2), `köşk` (2), `pist` (5), `tesis` (1).
- **Ending in a voiced consonant, and back-vowel exception (17):** `ahır` (2), `ambar` (1), `baraj` (9), `çadır` (2), `dalgakıran` (2), `değirmen` (2), `enkaz` (1), `fener` (3), `hangar` (2), `kanyon` (6), `liman` (6), `meydan` (2), `orman` (2), `plaj` (4), `rıhtım` (2), `santral` (2 — back-vowel exception: *santrale / santralden*), `tünel` (2).

## 4. Verb and Expression Vocabulary Used

- **`KALK`:** `yerden kalk`, `kalk`, `havalan` (also with altitude: `on beş metreye havalan`, `yirmi metreye havalan`, `on metreye kalk`).
- **`IN`:** `in`, `iniş yap`, `kon`.
- **`EVE_DON`:** `eve dön`, `kalkış noktasına dön` (inverted order: `dön eve artık`).
- **`BEKLE`:** `bekle` (`yanında bekle`, `önünde bekle`, `başında bekle`, with duration `beş/on saniye bekle`, `bir/iki dakika bekle`, `bir buçuk saniye/dakika bekle`), all negative commands.
- **`DEVAM`:** `uçuşa devam et`.
- **`HAREKET`:** `ileri/geri/sağa/sola git`, `sola kay`, `yukarı çık`, `çık`, `yüksel`, `alçal` (always with relative distance/unit).
- **`IRTIFA`:** `... metreye çık`, `... metreye yüksel`, `... metreye alçal`.
- **`YAKLAS`:** `yaklaş`, `git`, `uç`, `var-` (`varınca`, `varıp`) and positioning in locative/ablative contexts (`... yanında bekle`, `...dan/da fotoğraf çek`, `...dan fotoğrafla`).
- **`UZAKLAS`:** `uzaklaş`, `açıl`, `geri çekil`.
- **`DON`:** `saat yönünde ... derece dön`, `saat yönünün tersine ... derece dön`, `... dereceye dön`.
- **`HEDEFE_BAK`:** `izle`, `bak`, `...i fotoğrafla` (object in the accusative case).
- **`FOTO`:** `fotoğraf çek`, `fotoğrafla`, `... saniye/dakika arayla ... fotoğraf çek`.
- **`VIDEO_BASLAT`:** `video kaydını başlat`, `kaydı başlat`, `video çekmeye başla`, `video çekimine başla`.
- **`VIDEO_DURDUR`:** `videoyu durdur`, `video kaydını durdur`, `video çekmeyi durdur`, `video çekimini durdur`.
- **`HIZ`:** `hızı saniyede ... metreye ayarla`, `hızı saniyede ... metreye çıkar`, `hızı saniyede ... santime/metreye ayarla`, `hızı saniyede ... metre yap`, `hızını saniyede ... metre yap`.

## 5. Difficult Decisions

1. **Design of the `olumsuzluk` control pairs:** To test specifically the `"-me/-ma present → BEKLE"` shortcut, two separate control mechanisms were used together: (a) positive commands containing the verbal-noun `-mA` suffix (`Video çekmeye başla` / `Video çekimine başla` → `VIDEO_BASLAT`, `Video çekmeyi durdur` / `Video çekimini durdur` → `VIDEO_DURDUR`) and (b) mapping 2nd person singular/plural and optative negatives to the same `BEKLE` gold (`yaklaşma` / `yaklaşmayın`, `inme` / `inmeyin`, `uzaklaşma` / `uzaklaşmayalım`). In addition, 6 `-Ar mIsIn` / `-mAz mIsIn` control pairs were added in the `soru` category.
2. **Step order in `zaman_kosul` and the `-mAdAn` distinction:** Per the rule in `01-veri.md` §1.2.4, the bare `-mAdAn` suffix was read as `"-meksizin"` [without doing] and only the second action was taken (`Piste varmadan in` → `[IN(null)]`). In the 5 pairs that definitively change the order of two actions, the explicit postposition contrast `-mAdAn önce` / `-DIktAn sonra` (`fark_turu: "ek_ilgec"`) was used to remove the ambiguity completely (`Kalkmadan önce iki fotoğraf çek` → `[FOTO(2), KALK]` vs `Kalktıktan sonra iki fotoğraf çek` → `[KALK, FOTO(2)]`).
3. **Checking real ambiguity in `bozuk_ek` items:** It was noticed that forms in the first draft such as `inmsin`, `uzaklaşmsın`, `inmsan` could be read merely as vowel dropping and drift to the `BEKLE` label, and that the form `azaldısa` could be read colloquially as `azaldıysa` (`kapsam_disi`). In addition, having seen that `-AsIn` forms (`inesin`, `çıkasın`) risk colliding with the archaic optative mood, these were replaced with forms such as `insmin`, `uzaklaşsmın`, `çıkamrsın`, `inesen`, `yaklaşmca` that are both invalid and sit exactly halfway between two readings.
4. **Physical consistency of initial altitude:** During the check, it was found that in items `ON2-168`, `ON2-173`, `ON2-176` and `ON2-R018` the target altitude for climbing/ascending was below the initial altitude, and the initial altitudes were lowered below the target altitude (2–3 m).

## 6. Constructions Found Controversial and Not Included

To preserve high agreement with the blind second annotator, the following constructions were not included in the dataset:

- **Bare `"Yüksel."` (without distance):** Although `01-veri.md` §1.4.3 mentions `yüksel` as a synonym of `KALK` when on the ground, in a single context-free clause it would remain ambiguous between `KALK` and `HAREKET(yukari, ?)` (`eksik_arguman`), so it was used only with an explicit distance/altitude.
- **`"Videoyu durdurma."` / `"Bekleme."`:** Although these would be `BEKLE` under the negative-command rule, they were not included because they risk conflicting with the reading "continue recording / `DEVAM`" among native speakers (`VIDEO_BASLAT` was negated instead; when `DEVAM` is negated, `BEKLE` is clear and uncontroversial).
- **`"İnebilir misin?"` (`-(y)AbIlIr mIsIn`):** Since annotators could split on whether it is a polite request or an ability/status question (`soru`), polite requests were limited to the established `-Ar mIsIn` / `-mAz mIsIn` forms in `01-veri.md` §1.2.5.
- **`"Buraya in."`:** Not included because it is ambiguous between a demonstrative expression (`eksik_arguman`) and landing at the current position (`IN(null)`); for demonstrative rejects only distal demonstratives (`oraya`, `şuraya`, `şuradan`, `oradan`, `oranın`, `şurayı`) were used.
- **The `"km/sa"` speed unit and the verbs `"görüntüle"` / `"çekim yap"`:** Since the `km/sa` conversion is not defined in `01-veri.md` §1.2.6, only `m/s` and `cm/s` were used for speeds; `"görüntüle"` and `"çekim yap"` were not included because they are ambiguous between photo and video.
- **Homonymous place names (`koy`, `sırt`, `bağ`) and polysemous directives (`yönel`, place name with `çıkmak`):** These words were excluded to avoid ambiguities such as `"koyu fotoğrafla"` (adjective collision) or `"kuleye yönel"` (`HEDEFE_BAK` / `YAKLAS` collision).

## 7. Declaration of Compliance with the Reading Restriction and Validation

- Throughout this work, **only** the files `docs/parcalar/01-veri.md` and `src/trdronek/sema.py` were read within the project. No other project file was opened, listed or searched.
- For schema validation, `src/trdronek/sema.py` was loaded directly using `importlib.util.spec_from_file_location` with the system `python3`; `import trdronek` was not used.
- Only the files `veri/onay2/onay2.jsonl`, `veri/onay2/yerler.txt` and `veri/onay2/notlar.md` were created.
- The final validation script passed all of the following checks with zero errors: exactly 500 items (200 pairs + 100 singleton rejects), 500/500 `sema.dogrula()` successes, 500/500 unique raw and normalized texts, `a.altin != b.altin` in 164 contrast pairs, `a.altin == b.altin` in 36 control pairs, all valid `hedef` names present in `yerler.txt`, all 60 place names in `yerler.txt` used in at least one valid plan, and zero overlap with the `01-veri.md` examples.
