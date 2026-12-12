> English translation of [notlar.md](notlar.md). The Turkish original is authoritative.

# `veri/onay3` — Notes on the Independent Validation Dataset

This document contains the statistics, lexicons, decision rationales and reading-boundary compliance statement for the **500-item** `onay3` independent validation set, built by hand from scratch according to the `TR-Dron-Ek` action and suffix schema (`docs/parcalar/01-veri.md` §1.1–§1.2 and `src/trdronek/sema.py`).

## 1. General Summary and Validation Results

- **Total items:** 500 (`200 minimal pairs = 400 items` + `100 single reject items`)
- **Schema validation:** `500/500` items passed the `dogrula()` function in `src/trdronek/sema.py`, loaded directly with `importlib.util.spec_from_file_location`.
- **Uniqueness:** `500/500` raw `metin`, `500/500` lowercase/punctuation-normalized texts and `500/500` ASCII-folded normalized texts are unique; overlap with the 32 example pairs (64 sentences) and place names in `01-veri.md` is zero.
- **Pair consistency:** `altin(a) != altin(b)` was verified for all 164 non-control pairs, and `altin(a) == altin(b)` for all 36 control pairs (`6 categories × 6 pairs`).
- **Place-name coverage:** All `hedef` values in valid gold plans are in `yerler.txt`, and all **60/60** place names in `yerler.txt` are used in at least one valid plan (1–4 times).
- **Initial-state consistency:** All `KALK` commands are defined with `havada: false, irtifa_m: 0`; climb/descend commands are defined with initial altitudes consistent with the physical direction.

## 2. Category, Pair and Reject Distributions

### 2.1 Minimal Pair Categories (200 pairs / 400 items)

| Category | Pairs | Normal (`a≠b`) | Control (`a=b`) | Items | Safety-Critical Pairs (`K`) | 1 Step | 2 Steps | 3 Steps | `REDDET` Items |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `olumsuzluk` | 34 | 28 | 6 | 68 | 22 | 67 | 1 | 0 | 0 |
| `hal` | 34 | 28 | 6 | 68 | 28 | 40 | 24 | 4 | 0 |
| `kip` | 33 | 27 | 6 | 66 | 18 | 65 | 1 | 0 | 0 |
| `zaman_kosul` | 33 | 27 | 6 | 66 | 24 | 19 | 34 | 9 | 4 |
| `soru` | 33 | 27 | 6 | 66 | 15 | 34 | 3 | 0 | 29 |
| `sayi_olcu` | 33 | 27 | 6 | 66 | 16 | 59 | 0 | 0 | 7 |
| **Total (Pairs)** | **200** | **164** | **36** | **400** | **123 (246 items)** | **284** | **63** | **13** | **40** |

- **Difference type (`fark_turu`, 200 pairs):** `tek_ek`: 157, `ek_yuklem`: 20, `birim`: 13, `kapsam`: 7, `yazim`: 3.
- **Control-pair strategies (36 pairs):**
  - `olumsuzluk` (6): 3 verbal-noun `-mA` / noun contrasts (`Video çekmeye başla` / `Video çekimine başla` → `VIDEO_BASLAT`; `Video kaydetmeyi durdur` / `Video kaydını durdur` → `VIDEO_DURDUR`) + 3 singular/plural negative imperatives (`-mA` / `-mAyIn` → `BEKLE`).
  - `hal` (6): 4 dative/locative landings (`Tarlaya iniş yap` / `Tarlada iniş yap` → `IN`) + 2 locative/ablative inflections (`Yaylada fotoğraf çek` / `Yayladan fotoğraf çek` → `YAKLAS, FOTO`).
  - `kip` (6): 2 positive `-(y)AbIl` / `-mAlI` + 2 negative `-AmA` / `-mAmAlI` (`BEKLE`) + 2 imperative / polite-colloquial imperative (`-Ø` / `-sAnA`, `-Ø` / `-(y)In`).
  - `zaman_kosul` (6): 2 `-(y)IncA` / `-DIktAn sonra` (2- and 3-step) + 2 `-(y)IncA` / `-dIğIndA` + 2 `-(y)Ip` / `-(y)IncA` and `-DIktAn sonra`.
  - `soru` (6): 3 positive/negative aorist requests (`-(A)r mIsIn` / `-mAz mIsIn`, S5 model) + 2 singular/plural requests (`mIsIn` / `mIsInIz`) + 1 present/past state question (both `REDDET(soru)`).
  - `sayi_olcu` (6): 3 word/digit (`İki buçuk` / `2,5`, `On beş` / `15`, `dört` / `4`) + 3 equivalent units (`Yarım metre` / `Elli santim`, `Çeyrek metre` / `Yirmi beş santim`, `Bir dakika` / `Altmış saniye`).

### 2.2 Single Reject Items (`kategori: "ret"`, 100 items)

| `ret_turu` | Items | Gold `neden` Distribution | Sub-types Covered |
|---|---:|---|---|
| `bozuk_ek` | 20 | `anlasilmadi`: 20 | Negation (`ine`, `kalka`, `konm`), case (`Vadiyd`), mood (`inmsin`), question (`kalksın m`, `indr misin`), measure (`metrey`, `derecey`), time/condition (`varıncm`, `kalkıdm`, `başladsa`) |
| `bozuk_kok` | 20 | `anlasilmadi`: 20 | 20 different verb-root corruptions from the 15 action fields (`klak`, `hvalan`, `kno`, `ypa`, `dno`, `bkele`, `dvam`, `gti`, `yküsel`, `alçla`, `ykalaş`, `uzkalaş`, `drn`, `çveir`, `ftoğrafla`, `çke`, `bşalat`, `drudur`, `ayrala`, `çkı`) |
| `yer` | 20 | `eksik_arguman`: 20 | 8 out-of-lexicon place names (`hastane`, `stadyum`, `otel`, `müze`, `garaj`, `plaj`, `anıt`, `belediye`), 6 deictics (`oraya`, `şuraya`, `oradan`, `şurayı`, `şuradan`), 6 place names with corrupted roots (`trübine`, `iskleye`, `tarfodan`, `bajarı`, `hagnara`, `çfitlikten`) |
| `celiski_kapsam` | 20 | `celiski`: 10, `kapsam_disi`: 10 | 10 contradictory double commands in the same sentence; 10 out of scope (motor shutdown, flight termination, mode change, gripper/payload, telemetry condition, light/searchlight, multiple drones, autonomous route) |
| `soru_teyit` | 20 | `soru`: 10, `teyit`: 10 | 10 state/telemetry questions (`kaç`, `-Iyor mu`, `-DI mı`, noun question); 10 permission/suggestion questions (`-(y)AlIm mı`, `-sIn mı`) |
| **Total (Rejects)** | **100** | `anlasilmadi`: 40, `eksik_arguman`: 20, `celiski`: 10, `kapsam_disi`: 10, `soru`: 10, `teyit`: 10 | Safety-critical: 63/100 |

### 2.3 Action and Rejection-Reason Counts (All 500 Items)

- **Valid plans:** 360 items (`1 step`: 284, `2 steps`: 63, `3 steps`: 13) — 449 action steps in total, **15/15** actions covered:
  - `BEKLE`: 84, `YAKLAS`: 62, `FOTO`: 54, `HAREKET`: 35, `IN`: 32, `UZAKLAS`: 32, `EVE_DON`: 25, `IRTIFA`: 22, `VIDEO_BASLAT`: 22, `HEDEFE_BAK`: 20, `KALK`: 17, `DON`: 16, `VIDEO_DURDUR`: 15, `HIZ`: 8, `DEVAM`: 5.
- **`REDDET` distribution (140 items: 40 pair members + 100 single rejects):**
  - `anlasilmadi`: 40, `eksik_arguman`: 27, `soru`: 26, `teyit`: 23, `kapsam_disi`: 14, `celiski`: 10.
- **Difficulty distribution (`"1"` / `"2"` / `"3"`):**
  - Pairs (400): `"1"`: 36, `"2"`: 234, `"3"`: 130.
  - Single rejects (100): `"1"`: 9, `"2"`: 45, `"3"`: 46.
  - Total (500): `"1"`: 45, `"2"`: 279, `"3"`: 176.
- **Safety-critical (`guvenlik_kritik`):** 246/400 (61.5%) among pairs, 63/100 (63.0%) among single rejects, 309/500 (61.8%) overall.

## 3. Noise (`yazim`) Distribution

In pair items the noise rate was balanced at exactly **28.0%** (`112/400` items; 56 pairs). In within-pair `hata` items, spelling corruption is limited to address/filler words (`Lüfen`, `Hcoam`, `Şmid`, `Rcia etsem`, `Lütfe`, `Hmeen`, `Abii`, `Şfeim`, `Tmam`, `Bi zhamet`, `Aclien`, `Lütfeen`, `Dikkalti`, `Hadii`); the verb root, distinguishing suffix, place name and number/unit were not touched. In the question category and in `soru_teyit` rejects, some of the noisy question pairs were left without a question mark to prevent a punctuation shortcut.

| Set / Category | `temiz` | `ascii` | `gunluk` | `hata` | Total Noisy |
|---|---:|---:|---:|---:|---:|
| `olumsuzluk` (68) | 48 | 8 | 6 | 6 | 20 (29.4%) |
| `hal` (68) | 48 | 8 | 6 | 6 | 20 (29.4%) |
| `kip` (66) | 46 | 8 | 6 | 6 | 20 (30.3%) |
| `zaman_kosul` (66) | 48 | 8 | 6 | 4 | 18 (27.3%) |
| `soru` (66) | 48 | 6 | 6 | 6 | 18 (27.3%) |
| `sayi_olcu` (66) | 50 | 6 | 6 | 4 | 16 (24.2%) |
| **Pair Total (400)** | **288** | **44** | **36** | **32** | **112 (28.0%)** |
| **Single Rejects (100)** | **43** | **5** | **6** | **46** | **57 (57.0%)** |
| **Grand Total (500)** | **331** | **49** | **42** | **78** | **169 (33.8%)** |

## 4. Place-Name and Verb Lexicon

### 4.1 Place Names (`yerler.txt`, 60 original bare names)

None of the place names in `01-veri.md` (`bina`, `kule`, `direk`, `ağaç`, `köprü`, `bahçe`, `depo`, `otopark`, `park`, `okul`, `cami`, `silo`, `çatı`, `Kızılay`) were used. 10 names were chosen from each of six inspection domains:

- **Energy and wind (10):** `baca`, `baraj`, `gölet`, `istasyon`, `jeneratör`, `kuyu`, `pano`, `sarnıç`, `trafo`, `türbin`
- **Mining and industry (10):** `atölye`, `fabrika`, `fırın`, `galeri`, `hangar`, `kantar`, `ocak`, `rampa`, `şantiye`, `vinç`
- **Maritime and coast (10):** `ada`, `dalgakıran`, `falez`, `fener`, `iskele`, `kumsal`, `liman`, `marina`, `rıhtım`, `tersane`
- **Mountaineering, nature and forest (10):** `barınak`, `bataklık`, `geçit`, `hendek`, `kayalık`, `mağara`, `şelale`, `vadi`, `yamaç`, `zirve`
- **Agriculture and village (10):** `ağıl`, `ambar`, `çardak`, `çiftlik`, `değirmen`, `mandıra`, `sera`, `tarla`, `yayla`, `zeytinlik`
- **Infrastructure, transport and structures (10):** `baraka`, `çeşme`, `kale`, `kavşak`, `konak`, `kulübe`, `peron`, `pist`, `tünel`, `viyadük`

Morphological balance: 15 roots with consonant softening (`barınak`, `bataklık`, `çardak`, `çiftlik`, `geçit`, `hendek`, `kavşak`, `kayalık`, `konak`, `ocak`, `sarnıç`, `vinç`, `viyadük`, `yamaç`, `zeytinlik`), 25 vowel-final roots that take a buffer consonant, 20 consonant-final roots without softening/with assimilation.

### 4.2 Verbs and Synonyms Used

- `KALK`: `kalk`, `havalan`, `kalkış yap`
- `IN`: `in`, `iniş yap`, `yere kon`, `kon`
- `EVE_DON`: `eve dön`, `kalkış noktasına dön`, `eve geri dön`
- `BEKLE`: `bekle`, `dur` (and negative commands)
- `DEVAM`: `göreve devam et`, `uçuşa devam et`
- `HAREKET`: `ileri git`, `geri git`, `sola kay`, `sağa git`, `yüksel`, `çık`, `tırman`, `alçal`
- `IRTIFA`: `... metreye çık`, `... metreye yüksel`, `... metreye tırman`, `... metreye alçal`
- `YAKLAS`: `yaklaş`, `git`, `uç`, `var`, `ulaş`
- `UZAKLAS`: `uzaklaş`, `açıl`, `geri çekil`
- `DON`: `dön` (`sağa` / `sola` / `... dereceye`)
- `HEDEFE_BAK`: `bak`, `kamerayı ... çevir`, (and the first step in `-(y)I fotoğrafla`)
- `FOTO`: `fotoğraf çek`, `fotoğrafla`, `resim çek`, `kare fotoğraf çek`
- `VIDEO_BASLAT`: `videoyu başlat`, `video kaydını başlat`, `kaydı başlat`, `video kaydına gir`, `video çekmeye/kaydetmeye başla`
- `VIDEO_DURDUR`: `videoyu durdur`, `kaydı durdur`, `video kaydetmeyi/kaydını durdur`, `video kaydını kapat`
- `HIZ`: `hızı saniyede ... metre yap`

## 5. Hard Decisions and Contentious Items Left Out

### 5.1 Hard Decisions Resolved Deliberately

1. **Negation control pairs:** Instead of settling for `-mA` / `-mAyIn` pairs only, 3 control pairs were added that use nominalized `-mA` inside a positive command (`Video çekmeye başla` / `Video çekimine başla`, `Video kaydetmeyi durdur` / `Video kaydını durdur`) to test the model's superficial `"-me/-ma → BEKLE"` shortcut.
2. **Distinguishing `-mAdAn` from `-mAdAn önce` (`zaman_kosul`):** The `01-veri.md` §1.2.4 rule was followed strictly: bare `-mAdAn` always gets the `-meksizin` [without] reading (`X-mAdAn Y → [Y]` versus `X-IncA Y → [X, Y]`), while when the word `önce` [before] is written explicitly the step order is reversed (`X-mAdAn önce Y → [Y, X]` versus `X-DIktAn sonra Y → [X, Y]`). These two constructions were not mixed up.
3. **Choice of `bozuk_ek`:** Instead of forms that can clearly be resolved to a single reading despite the typo (e.g. `inebilrsin`, `inemzsin`), forms that genuinely create ambiguity between two valid readings (`ine`, `kalka`, `konm`, `Vadiyd`, `inmsin`, `kalksın m`, `metrey`, `derecey`, `varıncm`, `başladsa`, `indr misin`) were chosen.
4. **Word order and naturalness:** To reflect operator language, inverted sentences (`Yaklaş şimdi istasyona`, `Yaklaş panoya, altı metre`, `Dön kalkış noktasına`, `Devam et göreve`, `Durdur kaydı iskeleye inince`, `İner misin limana?`, `Çık on iki metre.`) and address/filler expressions (`Abi`, `Hocam`, `Şef`, `Usta`, `Hadi`, `Lütfen`, `Rica etsem`, `Bi zahmet`) were distributed in a balanced way.

### 5.2 Found Contentious and Left Out

- **`buraya` / `burada` deictics:** Because the command `"Buraya in"` [land here] could also be read by a blind annotator as `"o anki konuma in"` [land at the current position] (`IN(null)`), it was not included in the `ret_turu: "yer"` set; only `oraya`, `şuraya`, `oradan`, `şurayı`, `şuradan` were used.
- **Use of the verb `yüksel` for `KALK`:** Since `01-veri.md` §1.3 requires the gold plan to be independent of `baslangic_durumu`, `yüksel` was used only for `HAREKET(yukari)` and `IRTIFA`; `kalk / havalan / kalkış yap` were reserved for `KALK`.
- **Bare `"geri dön"` and `"aşağı in"`:** Because `"Geri dön"` (`EVE_DON` vs `DON(180)` vs `HAREKET(geri)`) and distance-less `"aşağı in"` (`IN` vs `HAREKET(asagi)`) are ambiguous, they were never used; the direction/target was always written explicitly (`eve dön`, `kalkış noktasına dön`, `beş metre geri git`, `beş metre alçal`).
- **Negative `"durma / bekleme / videoyu durdurma"` and `"inebilir misin?"`:** Left out of the set because they could create a double-negation intuition (`DEVAM` vs `BEKLE`) and ability-question ambiguity (`soru` vs request).
- **`santral`, `koy`, `yönel`, `"fenerleri aç"`:** Uses that are loanwords with ambivalent vowel harmony (`santrale`/`santrala`), homophones (`koy`/`koyu`), action-ambiguous (`yönel`: `YAKLAS` vs `HEDEFE_BAK`) and clashing with a place name (`fener`) were weeded out.
- **Two-clause commands in scope (`kapsam`) pairs that have missing arguments or could be read sequentially:** Only actions whose two clauses are each valid on their own and mutually exclusive were chosen.

## 6. Reading-Boundary Compliance Statement

Throughout this work, **only** the following two files in the project were read:
- `docs/parcalar/01-veri.md`
- `src/trdronek/sema.py`

No other file or directory in the project was opened, listed or searched. For schema validation, only `src/trdronek/sema.py` was loaded directly using `importlib.util.spec_from_file_location` with the system `python3`; `import trdronek` was not performed. SLURM, GPUs, package installation and network access were not used; only the three requested files (`onay3.jsonl`, `yerler.txt`, `notlar.md`) were written.
