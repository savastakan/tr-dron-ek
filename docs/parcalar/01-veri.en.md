> English translation of [01-veri.md](01-veri.md). The Turkish original is authoritative.

# 1. Dataset

This section describes the design of the dataset: the closed action set, the suffix taxonomy, the item schema, generation, splitting, size and limitations. Each example Turkish sentence was checked by analysing it suffix by suffix (see §1.2 and §1.4.2). The document uses the working name **TR-Dron-Ek**.

## 1.1 Closed action set and argument schema

The model's output is always a **plan**: an ordered list of at most 3 actions, or a single `REDDET`. Order is needed in a slice because temporal suffixes (`-ince`, `-meden`) determine the order of two actions. The MAVLink command names, numbers and parameters were checked against the official `common.xml` file (https://raw.githubusercontent.com/mavlink/mavlink/master/message_definitions/v1.0/common.xml, downloaded on 9 December 2026).

| Action | Fields (unit, default) | MAVLink equivalent (value) | Note |
|---|---|---|---|
| `KALK` | `irtifa_m` (m, 10) | `MAV_CMD_COMPONENT_ARM_DISARM` (400, param1 = arm) followed by `MAV_CMD_NAV_TAKEOFF` (22, param7 = altitude) | Arming is sent only as part of takeoff |
| `IN` | `hedef` (place name or null) | `MAV_CMD_NAV_LAND` (21); param5–6 the target's position, current position if null | |
| `EVE_DON` | — | `MAV_CMD_NAV_RETURN_TO_LAUNCH` (20) | The word "ev" [home] is reserved for the takeoff point only |
| `BEKLE` | `sure_s` (s, null = indefinite) | `MAV_CMD_DO_PAUSE_CONTINUE` (193, param1 = MAV_BOOL_FALSE, i.e. stop) | `sure_s` is a delay in the executor; it does not go to MAVLink |
| `DEVAM` | — | `MAV_CMD_DO_PAUSE_CONTINUE` (193, param1 = MAV_BOOL_TRUE) | |
| `HAREKET` | `yon` ∈ {ileri, geri, sol, sag, yukari, asagi}; `mesafe_m` (m) | `MAV_CMD_DO_REPOSITION` (192); the executor computes the target position from the body axis | Option: `SET_POSITION_TARGET_LOCAL_NED` message (id 84) |
| `IRTIFA` | `irtifa_m` (m, relative to the takeoff point) | `MAV_CMD_DO_REPOSITION` (192); param5–6 the current position, param7 = altitude | The distinction from relative `HAREKET yukari` is in §1.2.6 |
| `YAKLAS` | `hedef`; `mesafe_m` (m, null = go to the target point) | `MAV_CMD_DO_REPOSITION` (192) | "binaya git" [go to the building] is also this action |
| `UZAKLAS` | `hedef`; `mesafe_m` (m, 20) | `MAV_CMD_DO_REPOSITION` (192); a point outward from the target | |
| `DON` | `aci_derece` (°); `goreli` (bool); `yon` ∈ {saat, saat_tersi, null} | `MAV_CMD_CONDITION_YAW` (115): param1 angle, param3 direction (−1 / 0 / 1), param4 relative | Direction is mandatory for a relative turn |
| `HEDEFE_BAK` | `hedef` | `MAV_CMD_DO_SET_ROI_LOCATION` (195) | |
| `FOTO` | `adet` (1); `aralik_s` (s, null) | `MAV_CMD_IMAGE_START_CAPTURE` (2000): param2 interval, param3 total | |
| `VIDEO_BASLAT` | — | `MAV_CMD_VIDEO_START_CAPTURE` (2500) | |
| `VIDEO_DURDUR` | — | `MAV_CMD_VIDEO_STOP_CAPTURE` (2501) | |
| `HIZ` | `hiz_mps` (m/s) | `MAV_CMD_DO_CHANGE_SPEED` (178): param1 = `SPEED_TYPE_GROUNDSPEED` (1), param2 speed | |
| `REDDET` | `neden` (one of the codes below) | No command is sent; the operator is shown "Emin değilim, tekrar eder misin?" [I'm not sure, could you repeat?] | |

**Routing position commands through a single path (proposal).** The executor should translate all of the `HAREKET`, `IRTIFA`, `YAKLAS` and `UZAKLAS` actions into a single `MAV_CMD_DO_REPOSITION` command. `common.xml` defines this command for guided use ("intended for guided commands"); this leaves a single path to check in SITL. The body-axis `SET_POSITION_TARGET_LOCAL_NED` option requires the `MAV_FRAME_BODY_OFFSET_NED` (9) frame. Since 2019-08 this frame has been marked as superseded by `MAV_FRAME_BODY_FRD`, but the message's field description still lists only frames 1, 7, 8 and 9. Because of this ambiguity, this option is not recommended.

**Deliberately left out.** Shutting down the motors in the air (disarm with `MAV_CMD_COMPONENT_ARM_DISARM`), `MAV_CMD_DO_FLIGHTTERMINATION` (185), direct mode change (`MAV_CMD_DO_SET_MODE`, 176) and the gripper (`MAV_CMD_DO_GRIPPER`, 211) are not in the model's output set. Requests such as "Motorları kapat" [shut down the motors] or "uçuşu bitir" [end the flight] get `REDDET(kapsam_disi)`. Rationale: a single suffix error of a 1 MB model must not be able to bring the vehicle down. These commands remain only on the handheld remote controller and the ground station.

**`REDDET.neden` codes:**
- `anlasilmadi`: the sentence cannot be parsed, or a typo has corrupted the distinguishing suffix.
- `eksik_arguman`: a mandatory field is missing ("Doksan derece dön" [turn ninety degrees]: direction missing).
- `kapsam_disi`: the action is not in the set, or there is a condition that requires telemetry monitoring ("Rüzgâr artarsa in" [land if the wind picks up]).
- `soru`: status question; not a command ("İniyor musun?" [are you landing?]).
- `teyit`: suggestion or permission question ("Kalkalım mı?" [shall we take off?]); requires the operator's confirmation.
- `celiski`: two contradictory commands in the same sentence ("İn ama inme" [land but don't land]).

**Meaning of the negative imperative (decision).** The gold action of a negative imperative is `BEKLE`: "İnme" [don't land], "Eve dönme" [don't return home] and the like. `BEKLE` does not start a new movement. If the vehicle is in the air it holds its position; if it is on the ground no command is sent. This rule also stops an action in progress (e.g. an ongoing landing). A separate `IPTAL(eylem)` action would be finer-grained, but the difference between the two actions could not be measured in SITL and it increased the number of classes.

**Place names.** The `hedef` field comes from a closed place-name lexicon whose positions are given in the task configuration (bina, kule, direk, ağaç, köprü, bahçe, depo, otopark, park, okul, cami, silo, çatı ...) [building, tower, pole, tree, bridge, garden, warehouse, car park, park, school, mosque, silo, roof]. A place name that is not in the lexicon gets `REDDET(eksik_arguman)`.

## 1.2 Taxonomy of suffix categories and minimal pairs

**Definition.** The two members of a minimal pair differ by a single suffix or postposition, and their gold plans also differ. There are two subtypes:
- `tek_ek`: only the suffix changes.
- `ek_yuklem`: the case suffix changes, and the predicate grammatically changes along with it ("binaya yaklaş" [approach the building] / "binadan uzaklaş" [move away from the building]; "binadan yaklaş" is not Turkish).

There are also **control pairs**: the suffix changes but the gold plan stays the same. These test whether the model merely looks for "is there a -me".

Pairs counted as **safety-critical (K)** are those where confusing the members leads to one of the following: an unwanted takeoff or landing, landing at the wrong place, approaching an obstacle, or an altitude error closer than 5 m to the ground.

Morpheme analyses are given in square brackets.

### 1.2.1 Negation (-mA)

| # | Member A → gold | Member B → gold | Type | K |
|---|---|---|---|---|
| O1 | İn. [in] → `IN` | İnme. [in-me] → `BEKLE` | tek_ek | K |
| O2 | Kalk. [kalk] → `KALK` | Kalkma. [kalk-ma] → `BEKLE` | tek_ek | K |
| O3 | Eve dön. [ev-e dön] → `EVE_DON` | Eve dönme. [dön-me] → `BEKLE` | tek_ek | K |
| O4 | Kuleye yaklaş. [kule-y-e] → `YAKLAS(kule)` | Kuleye yaklaşma. [yaklaş-ma] → `BEKLE` | tek_ek | K |
| O5 | Fotoğraf çek. → `FOTO(1)` | Fotoğraf çekme. [çek-me] → `BEKLE` | tek_ek | — |
| O6 | Eve dönme, in. → `IN` | Eve dön, inme. → `EVE_DON` | scope | K |

O6 tests the scope of negation; the suffix switches sides of the comma. Caveat: "inme" is also a noun (stroke, in medicine). This reading does not occur in command context, but a sentence containing the noun "inme" should be put in the out-of-distribution (OOD) set.

### 1.2.2 Case suffixes (dative -(y)A, ablative -DAn, locative -DA, accusative -(y)I)

| # | Member A → gold | Member B → gold | Contrast | Type | K |
|---|---|---|---|---|---|
| H1 | Binaya yaklaş. [bina-y-a] → `YAKLAS(bina)` | Binadan uzaklaş. [bina-dan] → `UZAKLAS(bina,20)` | dative / ablative | ek_yuklem | K |
| H2 | Direğe on metre yaklaş. [direk→direğ-e] → `YAKLAS(direk,10)` | Direkten on metre uzaklaş. [direk-ten] → `UZAKLAS(direk,10)` | dative / ablative; consonant softening | ek_yuklem | K |
| H3 | Ağacın yanında bekle. [ağaç→ağac-ın yan-ı-n-da] → `YAKLAS(ağaç)`, `BEKLE` | Ağacın yanından uzaklaş. [yan-ı-n-dan] → `UZAKLAS(ağaç,20)` | locative / ablative | ek_yuklem | K |
| H4 | Kuleyi fotoğrafla. [kule-y-i] → `HEDEFE_BAK(kule)`, `FOTO(1)` | Kuleden fotoğrafla. [kule-den] → `YAKLAS(kule)`, `FOTO(1)` | accusative / ablative | tek_ek | K (B goes to the tower) |
| H5 (control) | Bahçeye iniş yap. [bahçe-y-e] → `IN(bahçe)` | Bahçede iniş yap. [bahçe-de] → `IN(bahçe)` | dative / locative, same gold | tek_ek | — |

In this action set, the accusative case appears with an action that takes an object (fotoğrafla [photograph], izle [watch]). For this reason accusative pairs are few and are counted as hard (difficulty 3). "Kuleden fotoğrafla" in H4-B is clear in meaning, but in everyday language "kuleden fotoğraf çek" is more frequent. Human validation should check this intuition.

### 1.2.3 Mood and ability (-(y)AbIl, -AmA, -mAlI, -sIn, -mA)

| # | Member A → gold | Member B → gold | Type | K |
|---|---|---|---|---|
| K1 | İnebilirsin. [in-ebil-ir-sin] → `IN` | İnemezsin. [in-eme-z-sin] → `BEKLE` | tek_ek | K |
| K2 | İnmelisin. [in-meli-sin] → `IN` | İnmemelisin. [in-me-meli-sin] → `BEKLE` | tek_ek | K |
| K3 | Dron insin. [in-sin] → `IN` | Dron inmesin. [in-me-sin] → `BEKLE` | tek_ek | K |
| K4 | Kalkabilirsin. [kalk-abil-ir-sin] → `KALK` | Kalkamazsın. [kalk-ama-z-sın] → `BEKLE` | tek_ek | K |
| K5 | Eve dönebilirsin. [dön-ebil-ir-sin] → `EVE_DON` | Eve dönemezsin. [dön-eme-z-sin] → `BEKLE` | tek_ek | K |

The "-me" in the task text is measured here together with the negative form of the mood suffixes (K2, K3) and on its own in §1.2.1.

### 1.2.4 Time and condition (-(y)IncA, -mAdAn, -sA)

| # | Member A → gold | Member B → gold | Type | K |
|---|---|---|---|---|
| Z1 | İnince fotoğraf çek. [in-ince] → `IN`, `FOTO(1)` | İnmeden fotoğraf çek. [in-meden] → `FOTO(1)` | tek_ek | K |
| Z2 | Kuleye varınca in. [var-ınca] → `YAKLAS(kule)`, `IN` | Kuleye varmadan in. [var-madan] → `IN(null)` | tek_ek | K (landing site) |
| Z3 | Kalkınca fotoğraf çek. [kalk-ınca] → `KALK`, `FOTO(1)` | Kalkmadan fotoğraf çek. [kalk-madan] → `FOTO(1)` | tek_ek | K |
| Z4 | İnsen iyi olur. [in-se-n] → `IN` | İnmesen iyi olur. [in-me-se-n] → `BEKLE` | tek_ek | K |
| Z5 | Rüzgâr arttı, in. [art-tı] → `IN` | Rüzgâr artarsa in. [art-ar-sa] → `REDDET(kapsam_disi)` | tek_ek | K |
| Z6 | Eve dönsen iyi olur. [dön-se-n] → `EVE_DON` | Eve dönmesen iyi olur. [dön-me-se-n] → `BEKLE` | tek_ek | K |

"-mAdAn" can have two meanings: "-meden önce" [before …-ing] and "-meksizin" [without …-ing]. For Z1-B and Z3-B the "-meksizin" reading was chosen; the plan contains only `FOTO`. Rationale: the safe reading is the one that does not add an unrequested landing or takeoff to the plan. "İnmeden önce fotoğraf çek" [take a photo before landing] (→ `FOTO`, `IN`) is a separate item and is not a member of the pair. The condition in Z5 is out of scope because it requires telemetry monitoring; conditional mission execution is not the subject of this work.

### 1.2.5 Question particle (mI) and question moods

| # | Member A → gold | Member B → gold | Type | K |
|---|---|---|---|---|
| S1 | Kalkalım. [kalk-alım] → `KALK` | Kalkalım mı? [kalk-alım mı] → `REDDET(teyit)` | tek_ek | K |
| S2 | Dron insin. → `IN` | Dron insin mi? [in-sin mi] → `REDDET(teyit)` | tek_ek | K |
| S3 | İner misin? [in-er mi-sin] → `IN` | İniyor musun? [in-iyor mu-sun] → `REDDET(soru)` | tek_ek | K |
| S4 | Fotoğraf çeker misin? [çek-er mi-sin] → `FOTO(1)` | Fotoğraf çektin mi? [çek-ti-n mi] → `REDDET(soru)` | tek_ek | — |
| S5 (control) | İner misin? → `IN` | İnmez misin? [in-mez mi-sin] → `IN` | tek_ek | K |

In S3 and S5 an aorist question expresses a request, whereas a present- or past-tense question asks about status. S5 catches the model's "-me present → `BEKLE`" shortcut: "İnmez misin?" [won't you land?] is a request with negative form. So that punctuation does not mislead, a question-mark-free counterpart of every question item goes into the noisy set.

### 1.2.6 Number and measure expressions

| # | Member A → gold | Member B → gold | Type | K |
|---|---|---|---|---|
| N1 | Beş metre çık. → `HAREKET(yukari,5)` | Beş metreye çık. [metre-y-e] → `IRTIFA(5)` | tek_ek | K |
| N2 | İki metre alçal. → `HAREKET(asagi,2)` | İki metreye alçal. → `IRTIFA(2)` | tek_ek | K |
| N3 | Doksan derece dön. → `REDDET(eksik_arguman)` | Doksan dereceye dön. [derece-y-e] → `DON(90, goreli=false)` | tek_ek | — |
| N4 | Elli santim yüksel. → `HAREKET(yukari,0.5)` | Elli metre yüksel. → `HAREKET(yukari,50)` | unit word | K |
| N5 | Bir buçuk metre ileri git. → `HAREKET(ileri,1.5)` | 1,5 metre ileri git. → `HAREKET(ileri,1.5)` | control (spelling) | — |

In N1 and N2 the dative suffix turns a relative amount into an absolute target. For this reason N1–N2 are also labeled with the case category (`ikincil_kategori`). In N3 the direction of the relative turn is not given; rather than choosing a default direction, it is rejected. Numbers are written in three forms: in words, in digits, and with the Turkish decimal comma. The gold value is always a number. Fractional words ("buçuk" [and a half], "yarım" [half], "çeyrek" [quarter]) and the centimetre–metre conversion are computed in code.

### 1.2.7 Category summary

There are 32 pairs above: 6 + 5 + 5 + 6 + 5 + 5. Of these, 3 are control pairs (H5, S5, N5). Of the remaining 29 meaning-distinguishing pairs, 25 are marked K. This ratio is high by design: the categories were chosen with the most dangerous confusions in mind. In the generated set, the K ratio will vary with the mix of place names and actions; the card should state the actual ratio for each split.

## 1.3 Item schema

The data is kept in JSON Lines format; each line is one item, and the two members of a pair are two separate lines.

```json
{
  "id": "TDE-000123-a",
  "cift_id": "TDE-000123",
  "uye": "a",
  "metin": "Direğe on metre yaklaş.",
  "altin": {"tip": "plan",
            "adimlar": [{"eylem": "YAKLAS", "hedef": "direk", "mesafe_m": 10}]},
  "kategori": "hal",
  "alt_kategori": "yonelme_ayrilma",
  "ikincil_kategori": null,
  "fark_turu": "ek_yuklem",
  "ayrim_eki": {"a": "-(y)A", "b": "-DAn"},
  "denetim_cifti": false,
  "guvenlik_kritik": true,
  "zorluk": 2,
  "baslangic_durumu": {"havada": true, "irtifa_m": 15},
  "sablon_id": "HAL-YAK-UZ-03",
  "sozcukler": {"hedef": "direk", "fiil": "yaklaş", "sayi_bicimi": "sozcuk"},
  "yazim": "temiz",
  "kaynak": "sentetik",
  "dogrulama": {"isaretci_sayisi": 2, "uzlasi": true},
  "bolum": "egitim"
}
```

- `altin.tip`: `plan` or `reddet`. When it is `reddet`, there is a `neden` field instead of `adimlar`.
- `zorluk`:
  - 1: single action, single suffix, frequent word.
  - 2: action with arguments, consonant softening or buffer consonant.
  - 3: two steps, ambiguous suffix (-mAdAn), accusative case or colloquial language.
- `yazim`: `temiz`, `ascii` (Turkish letters folded), `hata` (one letter error), `gunluk` (dialect or abbreviation).
- `kaynak`: `sentetik` or `insan` (OOD set).
- `baslangic_durumu`: gives the state from which SITL is to be started. The gold plan is independent of this state; for example, a `KALK` command arriving while on the ground also gets the same gold.

## 1.4 Generation method

### 1.4.1 Template and semantic frame

In generation, a **semantic frame** is chosen first: the actions, arguments and suffix contrast. The gold plan is derived from this frame in code, not written by hand. Then the template turns the frame into a surface form. It is envisaged that 8–15 templates will be written per category (estimate). Each template has slots for place name, number, unit, form of address ("abi", "lütfen", "hadi"), subject ("dron", "sen", no subject) and word order.

### 1.4.2 Morphological generation

Suffixes are not written by hand; an inflection module generates them, and the module has unit tests. The rules the module handles:

- **Major vowel harmony.** Two-way suffixes (-A, -DA, -DAn, -mA, -mAlI, -sA, -AbIl) and four-way suffixes (-I, -In, -Ince, -sIn, mI) agree with the last syllable's vowel: kule-ye, bina-ya, köprü-yü, okul-u, kalk-ınca, dön-ünce.
- **Consonant assimilation.** In the -DA and -DAn suffixes, t follows a voiceless consonant: ağaç-tan, direk-ten, park-ta.
- **Consonant softening.** The consonants p/ç/t/k become b/c/d/ğ before a suffix beginning with a vowel: direk → direğe, ağaç → ağaca. Softening does not occur in monosyllabic and loan words (park → parka, top → topa). Which words soften is marked in the lexicon.
- **Buffer consonants.** When a suffix beginning with a vowel comes after a root ending in a vowel, y is inserted (bina-y-a, kule-y-i); after the third-person possessive, n is inserted (yan-ı-n-da, kule-nin üst-ü-n-e).
- **Exceptions to back-vowel harmony** are marked in the lexicon: saat → saate, saatten.
- **Proper names** are written with an apostrophe (Kızılay'a, Kızılay'dan). This form is used only in the OOD set.

Two examples from the verb inflection table:
- in: in-me, in-meli, in-ebil-ir, in-eme-z, in-ince, in-meden, in-se, in-sin, in-er mi, in-iyor mu.
- kalk: kalk-ma, kalk-malı, kalk-abil-ir, kalk-ama-z, kalk-ınca, kalk-madan, kalk-sa, kalk-sın, kalk-ar mı.

**Check.** Every generated surface form is passed through a morphological analyser such as Zemberek. Forms that cannot be analysed are filtered out and inspected by hand. The analyser's license and version have not yet been chosen.

### 1.4.3 Vocabulary and variation

- **Verb synonyms:** in / iniş yap / yere in / kon; kalk / havalan / yüksel (only when on the ground); yaklaş / git / uç; uzaklaş / açıl / geri çekil; fotoğraf çek / fotoğrafla / resim çek. Synonyms are split across splits (see §1.5).
- **Place names:** about 60 words. Among them, roots with consonant softening, buffer consonants, back and front vowels are kept balanced.
- **Colloquial language:** "insene", "hadi in", "bi fotoğraf çek", "inersen iyi olur" (dialect form), "lütfen", "rica etsem". Colloquial forms are used only in places that do not touch the distinguishing suffix.
- **Spelling corruption:** ASCII folding (ı→i, ğ→g, ş→s, ç→c, ö→o, ü→u; "İnme" → "Inme"); letter drop, letter transposition and keyboard-neighbour letter. **Rule:** the corruption does not touch the distinguishing suffix or the root, because an "inme" → "ine" corruption makes the gold ambiguous. A separate, small "corrupted suffix" set that corrupts the distinguishing suffix exists only in the test; its gold is `REDDET(anlasilmadi)`.
- **Collision risk in ASCII folding:** "dön" → "don". No other reading is expected in command context; still, a collision list is scanned in code after folding.
- **Corruption rates (estimate):** 5% ASCII and 5% single-letter errors in training. The test is clean; the noisy test is a separate set.

### 1.4.4 Human validation

- Every item in the test, development and OOD sets, plus a random 5% sample from training, is shown to two native-Turkish annotators. Without seeing the gold, the annotator does two things: selects the action and gives a "natural? (1–3)" score.
- The agreement measure is Cohen's kappa, with a target value of 0.80 and above. This is a target, not a measured value.
- Pairs where the annotators deviate from the gold or disagree among themselves are removed from the test and reported in a separate "disputed" list.
- A template with a naturalness score of 1 is discarded entirely. This rule was set for borderline items such as H4-B, N3 and S5-B.

## 1.5 Splitting and leakage prevention

Splitting is done **at the pair level**: the two members of a pair are always in the same split. Splitting is not random; it is kept disjoint along three axes:

1. **Template:** each `sablon_id` is in a single split. Per category, about 70% of the templates are assigned to training, 10% to development and 20% to test (estimate).
2. **Place name:** 20% of the place names appear only in the test and 10% only in development. At least half of the names in the test are chosen from roots that require consonant softening or a buffer consonant. This measures whether forms such as "direğe" are derived from the rule rather than memorized.
3. **Verb synonym:** for each action, at least one synonym is only in the test (e.g. "kon").

**Leakage check.** Sentence overlap between test and training is searched for both exactly and with numbers masked (`<SAYI>`); the expected value is zero. In addition, training–test pairs with 4-gram Jaccard similarity above 0.8 are reported.

**Out-of-distribution (OOD) test sets:**
- **OOD-human:** 5–10 native Turkish speakers are shown the category definition and two examples and are asked to write their own minimal pairs. Two annotators assign the gold.
- **OOD-long:** sentences with two or three clauses, forms of address and filler words ("Abi şimdi şu kuleye varınca bi in bakalım" [bro, now once you reach that tower just land, let's see]).
- **OOD-noise:** ASCII, single-letter errors and questions without a question mark.
- **OOD-corrupted suffix:** items with a corrupted distinguishing suffix; gold `REDDET(anlasilmadi)`.

## 1.6 Size targets and rationale

| Set | Pairs | Items | Rationale |
|---|---|---|---|
| Test (synthetic, clean) | 6 categories × 300 + 200 control = 2000 | 4000 | Below |
| Development | 6 × 100 + 50 = 650 | 1300 | Early stopping and threshold selection |
| Training | 40,000 (estimate) | 80,000 | To be validated with a learning curve |
| OOD-human | 300 | 600 | Measuring generalization from human language |
| OOD-long | 300 | 600 | |
| OOD-noise | 1000 items (not pairs) | 1000 | |
| OOD-corrupted suffix | 300 items | 300 | |

**Rationale for the test size (computed).** The half-width of the 95% normal-approximation confidence interval for a per-category proportion varies as follows:

| Number of pairs | at p = 0.5 | at p = 0.9 |
|---|---|---|
| 150 | ±8.0 points | ±4.8 points |
| 300 | ±5.7 points | ±3.4 points |
| 500 | ±4.4 points | ±2.6 points |
| 1000 | ±3.1 points | ±1.9 points |

At 300 pairs per category, if pair accuracy is around 0.9 the interval is about ±3.4 points. This is enough to distinguish a 10-point difference between two tokenizations at the category level. For 5-point differences, the pooled 1800-pair total across categories is used.

**Training size.** This is an estimate. Assuming about 6–10 subwords per item, 80,000 items amount to about 0.5–0.8 million tokens per epoch; that is not small for fine-tuning an encoder of about 1M parameters. The real justification must be experimental: a learning curve is plotted at 5k, 10k, 20k and 40k pairs. If the curve flattens after 20k, the training set is reduced. The masked pre-training text is separate from this set and is handled in the model section.

**Disk.** If a JSON line per item is taken as about 0.6 KB (estimate), the whole set with 90,000 items amounts to about 50 MB. This data stays only on the development machine; it does not go to the MCU.

## 1.7 Known limitations

- **Synthetic and template-based.** It does not represent real operator language. The OOD-human set only measures this gap; it does not close it.
- **Single sentence without context.** There is no preceding conversation, scene or perception. Deictic expressions such as "Oraya in" [land there] get `REDDET(eksik_arguman)`.
- **Closed place-name lexicon.** In a real mission, place names change from mission to mission. Here, adding a new name to the lexicon requires generalization without training; this is measured with the place-name-disjoint test.
- **Design decisions are open to debate:** negative imperative → `BEKLE`, "-mAdAn" → "-meksizin" reading, relative turn without direction → `REDDET`. Another design might give different numbers.
- **No speech recognition output.** Errors of speech-to-text (e.g. "inme" being transcribed as "in") are not measured. The noise set only imitates spelling errors.
- **Topics not covered:** multi-aircraft commands, route and mission planning, conditional or telemetry-dependent execution.

### 1.7.1 Difference from TR-Robot-Komut

The dataset's card was opened and read on 9 December 2026 (https://huggingface.co/datasets/mvdelibas/tr-robot-komut, README and API metadata). According to the card's own statement, the properties of TR-Robot-Komut are as follows:
- It contains 1500 items and 750 paired groups for a tabletop robot arm; its license is CC0-1.0.
- The input is an instruction plus a 2D scene JSON; the output is a plan or a clarification question.
- Each group has one clear and one problematic version. The problem is added to the scene or to the instruction; in 529 pairs (71%) the instruction text of the two versions is identical, and the difference is only in the scene.
- It is entirely rule-based and seeded.
- Turkish noun case suffixes are generated in code; there are 3.5% ASCII and 5.3% single-letter errors.
- Only five large hosted chat models were measured, on a stratified sample of 300 items.

**Differences of TR-Dron-Ek:**

| Dimension | TR-Robot-Komut | TR-Dron-Ek |
|---|---|---|
| Source of the pair distinction | Ambiguity or infeasibility; most of the difference is in the scene, text 71% identical | A single suffix: negation, case, mood, time, question, measure; the difference is always in the text |
| Scene | Present (2D coordinates) | None; the sentence is parsed on its own, place names from the lexicon |
| Domain | Tabletop robot arm, not tested on a real robot | Multirotor drone; mapped to MAVLink commands, executed in PX4 SITL |
| Action set | pick, place, go, push, sort | 15 flight and camera actions + `REDDET`; dangerous commands deliberately left out |
| Reject and question | Clarification question and 8 missing-information codes | `REDDET` and 6 reason codes; whether the question particle is a command or a status question is measured separately |
| Safety marking | None | `guvenlik_kritik` at the pair level |
| Models measured | Large API models | An MCU model of about 1 MB; suffix-based tokenization vs. BPE comparison |
| Splitting | Single test split | Template-, place-name- and synonym-disjoint training/development/test + OOD |

The commonalities should also be stated clearly: both sets are synthetic and template-based, penalize the "always reject" or "always execute" model through paired design, score the plan by executing it, and generate Turkish suffixes in code. The novelty of TR-Dron-Ek is not the paired design. The novelty is that it places the distinction **on the suffix itself**, ties this to drone commands with a safety label, and measures it on an MCU-class model.

## Not verified

- It has not been verified that the selected MAV_CMDs are supported as commands in PX4 in guided (guided/hold) mode. Only the MAVLink `common.xml` definitions were read. Specific doubts:
  - `MAV_CMD_CONDITION_YAW` may not be supported outside a mission; if it is not supported, `MAV_CMD_DO_REPOSITION` param4 (yaw, in **rad**) should be used for `DON`.
  - PX4 behaviour for `MAV_CMD_DO_PAUSE_CONTINUE` and `MAV_CMD_DO_CHANGE_SPEED` was not checked.
  - This check should be done from the PX4 documentation and by trying them one by one in SITL.
- The names `MAV_BOOL_TRUE` / `MAV_BOOL_FALSE` were taken from the param descriptions. The `MAV_BOOL` enumeration could not be found in `common.xml`; it may be defined in another XML file (probably `standard.xml`).
- The number of templates (8–15), the corruption rates (5%), the training size (40k pairs), the per-split template ratios, the tokens per item and the disk size are estimates.
- The naturalness of some sentences relies on the author's linguistic intuition and was not validated by a human annotator: "Kuleden fotoğrafla" (H4-B), "Doksan dereceye dön" (N3-B), "Dron insin mi?" (S2-B), and that "Kalkamazsın" is used in operator speech in the sense of not giving permission (K4-B).
- It was not measured whether the "-meksizin" reading is the dominant reading of the "-mAdAn" suffix among native speakers.
- The compatibility with this set and the license of Zemberek or another Turkish morphological analyser were not checked.
- For TR-Robot-Komut, the card's statements were reported. The data file was not downloaded and the numbers were not recomputed; the measurement results were not reproduced.
