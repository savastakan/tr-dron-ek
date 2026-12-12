> English translation of [A1-veri.md](A1-veri.md). The Turkish original is authoritative.

# A1 report: inflection module, template generator, pilot data

Date: 9 December 2026. Author: A1 worker. Context: `docs/tasarim.md`, `docs/parcalar/01-veri.md`.

## 1. What was done

| File | Content |
|---|---|
| `src/trdronek/cekim.py` | Inflection module. Rules: vowel harmony, consonant assimilation (d/t), consonant softening (p/ç/t/k, nk→ng), buffer consonants (y, n, s), exception lexicons. Words taking front-vowel suffixes: saat, terminal, santral, kontrol, ... Softening exceptions: otopark, anıt, vinç, ... Forms handled: noun case suffixes (nominative, dative, accusative, locative, ablative, genitive), 3rd-person possessive, numbers and ASCII folding. Verb suffixes: -mA, aorist and its negative, -Iyor, -DI, mI (+ 2nd person), -(y)Abil, -(y)AmA, -mAlI, -sIn, -(y)AlIm, -(y)IncA, -mAdAn, -DIktAn, -sA, -Ar-sA, -mA-(y)AcAk |
| `src/trdronek/sema.py` | Action set (15 actions + `REDDET`), default values and gold-plan validator. A2 can import it too; contains no templates |
| `src/trdronek/uret.py` | Template generator. First a semantic frame is chosen, the gold plan is derived from it in code, then the surface sentence is built. Seeded; output is JSON Lines in the §1.3 schema |
| `src/trdronek/belge.py` | The 32 pairs in the document, with texts and golds written by hand (does not use the generator) |
| `src/trdronek/sizinti.py` | Leakage check script |
| `src/trdronek/zemberek_denetim.py` | Passes every cleanly written word through Zemberek |
| `src/trdronek/istatistik.py` | Produces the tables and examples in this report |
| `testler/test_cekim.py` | 77 unit tests. Expected forms were written by hand; every inflected form in the 32 pairs of the document is in the tests |
| `testler/test_uret.py` | 11 tests: reproducibility, schema, pair rules, split disjointness, document pairs, the leakage script catching a deliberate leak |
| `veri/pilot/` | `egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`, `belge_ciftleri.jsonl`, `uretim_bilgisi.json` (seed, place split, test-only synonyms), `sizinti.json`, `zemberek.json` |

Installed packages (only in `.venv`): `zemberek-python 0.2.3`, its dependencies (`antlr4-python3-runtime 4.8`, `numpy 2.5.5`), `setuptools 80.10.2`. The last one is needed because `zemberek-python` requires `pkg_resources`; it was installed with `setuptools<81`.

## 2. How to run

```bash
cd /path/to/tr-dron-ek
.venv/bin/python -m pytest -q testler/test_cekim.py testler/test_uret.py   # 88 tests, ~13 s
cd src
../.venv/bin/python -m trdronek.uret --cikis ../veri/pilot --tohum 20261209 --cift 2000
../.venv/bin/python -m trdronek.belge ../veri/pilot/belge_ciftleri.jsonl
../.venv/bin/python -m trdronek.sizinti ../veri/pilot            # ~6 s
../.venv/bin/python -m trdronek.zemberek_denetim ../veri/pilot   # ~9 s
../.venv/bin/python -m trdronek.istatistik ../veri/pilot
```

**Reproducibility.** Files generated twice with the same seed came out byte-identical under `cmp`; a test also checks this. Generation completes without error with all seeds from 1 to 40.

## 3. Generation and split summary

- **Template** = pattern × form. A pattern is a semantic frame plus a suffix contrast; there are 29 patterns, 6 of them control patterns. A form is a prefix and suffix: address, "lütfen" [please] and similar. The form lists contain 269 entries in total.
- **Template disjointness.** Each template is in a single split. The same (prefix, suffix) falls into the same split in every pattern; this way the same sentence cannot appear in two splits when the number is masked. I added this after finding a leak (see §7).
- **Place-name disjointness.** 58 place names were divided into four groups and each group was split 70/10/20 internally. Groups: landing site or not × requiring softening or buffer consonant or not. The test split has 12 place names; 6 of them require softening or a buffer consonant.
- **Synonym disjointness.** At least one synonym of each action is seen only in test (kon, havalan, uç, geri çekil, resim çek, dur, tırman, ilerle, ...). There are two exceptions: `asagi` (alçal) and `HEDEFE_BAK` (bak). I could not find a natural test-only synonym for these; details in §7.
- **Corruption.** Training has 5% ASCII and about 5% single-letter typos. Typos are applied only to a prefix or suffix word; the stem and the distinguishing suffix are not touched. The development and test splits are clean.
- **Numbers.** Numbers are written half in words, half in digits; decimals are written with the Turkish comma.

## 4. Measured numbers

### Pairs per category (control pairs in parentheses)

| Category | egitim | gelistirme | test | Total |
|---|---|---|---|---|
| olumsuzluk | 234 (23) | 33 (3) | 67 (7) | 334 (33) |
| hal | 234 (23) | 33 (3) | 67 (7) | 334 (33) |
| kip | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| zaman_kosul | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| soru | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| sayi_olcu | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| **Total** | 1400 | 198 | 402 | 2000 |

### Unique sentences, templates, safety-critical ratio

| Split | Items | Unique sentences | Templates | Patterns | Critical pairs (all) | Critical (excluding control) |
|---|---|---|---|---|---|---|
| egitim | 2800 | 2800 | 179 | 29 | 927/1400 = 66.2% | 927/1262 = 73.5% |
| gelistirme | 396 | 396 | 29 | 29 | 128/198 = 64.6% | 128/180 = 71.1% |
| test | 804 | 804 | 53 | 29 | 267/402 = 66.4% | 267/360 = 74.2% |
| total | 4000 | 4000 | 261 | | | |

### Templates per category (train/dev/test)

- olumsuzluk: 38/5/10; critical ratio (excluding control) 62.1%
- hal: 29/5/10; critical ratio (excluding control) 100.0%
- kip: 33/5/10; critical ratio (excluding control) 70.3%
- zaman_kosul: 26/5/10; critical ratio (excluding control) 64.7%
- soru: 25/5/5; critical ratio (excluding control) 72.0%
- sayi_olcu: 28/4/8; critical ratio (excluding control) 71.0%

### Other distributions (all items)

- difficulty: {1: 452, 2: 2316, 3: 1232}
- spelling: {'temiz': 3748, 'hata': 82, 'ascii': 170}
- difference type (pair): {'tek_ek': 1546, 'kapsam': 76, 'ek_yuklem': 236, 'yazim': 33, 'birim_sozcugu': 109}
- number of steps: {0: 474, 1: 3015, 2: 511} (0 = REDDET)
- action/rejection distribution: {'BEKLE': 885, 'YAKLAS': 616, 'HAREKET': 587, 'IN': 503, 'FOTO': 465, 'UZAKLAS': 249, 'REDDET:teyit': 187, 'EVE_DON': 172, 'HEDEFE_BAK': 147, 'KALK': 125, 'REDDET:soru': 113, 'IRTIFA': 104, 'REDDET:kapsam_disi': 87, 'REDDET:eksik_arguman': 87, 'DON': 87, 'VIDEO_BASLAT': 66, 'HIZ': 14, 'VIDEO_DURDUR': 9, 'DEVAM': 8}

### 40 random examples (seed 1; 6–7 per category, from all three splits)

| # | Split | Template | Sentence | Gold |
|---|---|---|---|---|
| 1 | egitim | OLU-kapsam-00 | Eve dön, fotoğraf çekme. | EVE_DON() |
| 2 | test | OLU-kapsam-06 | Tamam, inme, eve dön. | EVE_DON() |
| 3 | egitim | OLU-yer-06 | Hayır, şantiyeye in. | IN(hedef=şantiye) |
| 4 | egitim | OLU-kapsam-00 | Bekle, limana yaklaşma. | BEKLE() |
| 5 | egitim | OLU-tek-00 | Kaydı başlat. | VIDEO_BASLAT() |
| 6 | gelistirme | OLU-sayi-10 | Dinle, üç metre alçalma. | BEKLE() |
| 7 | egitim | OLU-yer-04 | Dron, çiftliğe in. | IN(hedef=çiftlik) |
| 8 | gelistirme | HAL-konum-08 | Hadi köprünün yanından uzaklaş. | UZAKLAS(hedef=köprü, mesafe_m=20) |
| 9 | test | HAL-yakuz-06 | Tamam, vinçten 10 metre uzaklaş. | UZAKLAS(hedef=vinç, mesafe_m=10) |
| 10 | egitim | HAL-belayr-00 | Çiti fotoğrafla. | HEDEFE_BAK(hedef=çit) → FOTO(adet=1) |
| 11 | egitim | HAL-konum-05 | Dron, çeşmenin önünde bekle. | YAKLAS(hedef=çeşme) → BEKLE() |
| 12 | egitim | HAL-belayr-05 | Dron, sokağı fotoğrafla. | HEDEFE_BAK(hedef=sokak) → FOTO(adet=1) |
| 13 | gelistirme | HAL-konum-08 | Hadi rampanın üstünden uzaklaş. | UZAKLAS(hedef=rampa, mesafe_m=20) |
| 14 | egitim | HAL-denfoto-09 | Kayanın fotoğrafını çek hemen. | HEDEFE_BAK(hedef=kaya) → FOTO(adet=1) |
| 15 | egitim | KIP-yeter-08 | Öyleyse on metre çıkamazsın. | BEKLE() |
| 16 | egitim | KIP-gerek-02 | Şimdi kayaya iniş yapmamalısın. | BEKLE() |
| 17 | test | KIP-gerek3-01 | Tamam, hava aracı iskeleye konmalı. | IN(hedef=iskele) |
| 18 | egitim | KIP-den-02 | Şimdi kalkabilirsin. | KALK(irtifa_m=10) |
| 19 | egitim | KIP-istek3-07 | Bu arada hava aracı kalksın. | KALK(irtifa_m=10) |
| 20 | egitim | KIP-yeter-02 | Şimdi havuza yaklaşabilirsin. | YAKLAS(hedef=havuz) |
| 21 | egitim | KIP-istek3-06 | Haydi, hava aracı fotoğraf çeksin. | FOTO(adet=1) |
| 22 | test | ZAM-kosul-04 | Görüş azalırsa eve geri dön lütfen. | REDDET(kapsam_disi) |
| 23 | egitim | ZAM-se-01 | Eve geri dönsen daha iyi olur. | EVE_DON() |
| 24 | egitim | ZAM-kosul-01 | Dron, sinyal zayıflarsa in. | REDDET(kapsam_disi) |
| 25 | egitim | ZAM-den-01 | Lütfen iniş yaptıktan sonra video kaydını başlat. | IN() → VIDEO_BASLAT() |
| 26 | egitim | ZAM-den-02 | Dron, kalkınca video kaydını başlat. | KALK(irtifa_m=10) → VIDEO_BASLAT() |
| 27 | egitim | ZAM-den-06 | Bu sefer iniş yapınca fotoğraf çek. | IN() → FOTO(adet=1) |
| 28 | test | ZAM-kosul-03 | Tamam, hava kararırsa eve geri dön. | REDDET(kapsam_disi) |
| 29 | test | SOR-istek3-02 | Tamam, dron 2 metre çıksın. | HAREKET(yon=yukari, mesafe_m=2) |
| 30 | egitim | SOR-den-04 | Şimdi pazara inmez misin? | IN(hedef=pazar) |
| 31 | egitim | SOR-rica-03 | Pki ahıra yaklaşır mısın? | YAKLAS(hedef=ahır) |
| 32 | egitim | SOR-rica-03 | Pki durağa yaklaşıyor musun? | REDDET(soru) |
| 33 | egitim | SOR-istek3-00 | Hava aracı beş metre yükselsin. | HAREKET(yon=yukari, mesafe_m=5) |
| 34 | egitim | SOR-den-04 | Şimdi inmez misin? | IN() |
| 35 | test | SAY-den-06 | Tamam, on iki metre sola kay. | HAREKET(yon=sol, mesafe_m=12) |
| 36 | egitim | SAY-gm-05 | Dron, 3 metreye çık. | IRTIFA(irtifa_m=3) |
| 37 | egitim | SAY-derece-09 | Yüz seksen derece dön hemen. | REDDET(eksik_arguman) |
| 38 | gelistirme | SAY-gm-08 | Hadi on beş metreye alçal. | IRTIFA(irtifa_m=15) |
| 39 | test | SAY-birim-02 | Kırk santim alçal lütfen. | HAREKET(yon=asagi, mesafe_m=0.4) |
| 40 | egitim | SAY-birim-04 | Şimdi kırk santim sağa git. | HAREKET(yon=sag, mesafe_m=0.4) |


## 5. Leakage check (`veri/pilot/sizinti.json`)

| Check | train–test | dev–test | train–dev |
|---|---|---|---|
| Exact sentence overlap | 0 | 0 | 0 |
| Lower-cased, punctuation-free, ASCII-folded overlap | 0 | 0 | — |
| Number-masked (`<SAYI>`) overlap | 0 | 0 | — |
| Shared template ID | 0 | 0 | 0 |
| Shared place name (field) | 0 | 0 | 0 |
| Inflected form of a place name specific to another split appearing in test (text scan) | 0 | 0 | — |
| Test-only synonym appearing in another split | 0 | 0 | — |
| Sentence pairs with character 4-gram Jaccard > 0.8 | 3 | 0 | — |
| Pairs split across splits | 0 (whole set) | | |

The 3 pairs exceeding the Jaccard threshold are the same core sentences with the prefix moved to the end or a prefix added: "Tamam, hızını saniyede <SAYI> metreye ayarla" and "Hızını saniyede <SAYI> metreye ayarla", and "İniş yapınca video kaydını başlat lütfen" and "Lütfen iniş yapınca video kaydını başlat". They do not leak the suffix distinction, but they show that template disjointness is only at the prefix and suffix level; see §7.

**Document pairs and the pilot set.** 23 sentences in `belge_ciftleri.jsonl` also appear verbatim in the generator's training split ("İnebilirsin.", "Rüzgâr arttı, in.", "Kalkalım mı?" and similar). This has two consequences:
- On 23 of these 23 sentences, the hand-written gold and the generator's gold came out identical. This is an independent consistency check between the document and the generator.
- The document pairs are not disjoint from training. It is not a problem for A2 to develop its rules with these pairs, but if a model is measured on these pairs, the result includes memorisation.

## 6. Zemberek check (`veri/pilot/zemberek.json`)

`zemberek-python 0.2.3` installed without problems (Java was not needed). The 587 unique words in all cleanly written items (pilot and document) were passed through the analyser. **The only word that could not be analysed is "dron".** It is not in the Zemberek lexicon; the word is not malformed. I did not check whether "dron" is in the TDK dictionary. I tried by hand that the analyser really rejects a malformed form: "direke" (correctly "direğe") got 0 analyses; "direğe", "inmemelisin", "kalkamazsın", "terminale", "vince" were analysed correctly.

**Limitation.** Zemberek analyses each word separately; it does not check whether the word is meaningful and natural in that sentence. For example, "antenden fotoğrafla" consists of two valid words. The naturalness check is left to the human annotator (§1.4.4).

## 7. Failures, fixes and doubtful examples

**Errors found and fixed during development:**
- 3 number-masked sentences appeared in both training and test ("Lütfen <SAYI> metre alçal"). Cause: the same prefix had been assigned to two different splits in two separate form lists. Fix: the (prefix, suffix) split is done once for all lists.
- In the first version, with limited place names, the development split could not produce unique pairs. A second control pattern was added to the case category ("Kuleyi fotoğrafla" / "Kulenin fotoğrafını çek", both with the same gold).
- The number-spelling control pattern did not set the `denetim_cifti` flag. A test caught this and it was fixed.
- Fixed while reviewing the examples:
  - "Sekiz metre çık sakın.": "sakın" [don't you dare] used with an affirmative verb; the form was removed.
  - "Kondun mu lütfen?": "lütfen" [please] added to a status question; the form was removed.
  - "Acaba kalkalım.": "acaba" [I wonder] used without a question particle; the form was removed.
  - "kon" was used without a place name; when there is no place name, "yere kon" [land on the ground] is now written.
  - Places such as vinç, çit, anten were being chosen as landing targets; now only the 18 landing sites are chosen from.

**Examples I found doubtful** (not fixed; should go to a human annotator):

| Example | Doubt |
|---|---|
| "Lütfen fotoğraf çekmeyeceksin." | "lütfen" together with a future-tense negative prohibition is odd. It occurs because the control pattern shares the same form list with the negation patterns |
| "Hayır, ambara git." / "Hayır, şantiyeye in." | The prefix "Hayır," [No,] is present in the affirmative member too. It can be considered natural in a correcting sense, but it is a distractor as a negation word |
| "Abi antenden fotoğrafla." | Generalised form of the H4-B doubt in the document: ablative case with "fotoğrafla" [photograph] is semantically strained in many places |
| "Havuza varmadan bekle." | Under the "-meksizin" reading of "-mAdAn", the gold is `BEKLE`. The natural reading may be "wait before reaching"; then the plan is ambiguous |
| "Lütfen otoparka varmadan in." | The Z2-B decision in the document; the landing site is ambiguous |
| "Yüz seksen derece dön." → `REDDET(eksik_arguman)` | At 180° the direction does not matter. This pattern rejects 180 as well; the justification for rejecting 180 is weak |
| "Bu arada dron camiye gitmeli." | The prefixes ("bu arada" [by the way], "anlaşıldı" [understood]) are only loosely connected semantically to the imperative |
| "Hadi kamyonda iniş yap." | Landing on top of a truck is in the landing-site list. Semantically borderline |
| "Tamam, durma, fotoğraf çek." | "durma" here means "carry on without stopping"; gold is `FOTO`. Correct, but hard as a negation distractor |
| "Dron, yere konmasan iyi olur." | "kon" and "yere kon" only in test. "konmak" for landing comes from bird and aircraft language; its naturalness for a drone should be checked |

**An inconsistency regarding the document.** `01-veri.md` §1.2.7 says "25 of the remaining 29 meaning-distinguishing pairs are marked K". When I count the K marks in the tables I get 26 (O1–O4, O6, H1–H4, K1–K5, Z1–Z6, S1–S3, N1, N2, N4); with control pair S5 also being marked K, the total is 27. `belge_ciftleri.jsonl` follows the marks in the tables. In the generator, however, control pairs are never counted as critical. These two rules do not agree; a decision is needed on which applies.

## 8. Not verified and known limitations

- **Template disjointness is shallow.** Test templates differ from training ones only by prefix and suffix; all 29 patterns (core structures) are present in all three splits. The real generalisation measurement is carried by place-name and synonym disjointness. A rule-based parser (risk 1) will most likely solve the synthetic test easily for this reason. If pattern-level disjointness is wanted, more patterns per category must be written.
- **The pilot test is small.** 67 pairs per category; confidence intervals at this size are wide. The 300 pairs of the full test were not generated.
- **Naturalness not checked.** Turkish naturalness was tested only by my own review and by Zemberek's word-level check; there is no native-speaker approval.
- **Scale not tried.** Unique-sentence capacity at scales larger than 2000 pairs was not measured. Splits with few place names (dev: 6 places) may approach the limit.
- **Missing test-only synonyms.** None for `asagi` (alçal) and `HEDEFE_BAK` (bak). The word "in" was not used because it also means HAREKET downward ("iki metre in" [descend two metres]).
- **Not covered.** `HIZ`, `DEVAM`, `VIDEO_DURDUR` are very under-represented (14, 8, 9 items). The `celiski` and `anlasilmadi` rejection reasons do not appear in the pilot at all; the OOD and broken-suffix sets are outside this stage.
- **Examples A2 may see.** This report contains generated sentence examples at the end of §4 and in §7; the task asks for them. If the A2 worker reads `docs/raporlar/`, it will see a few forms. The template list and pattern code were not copied under `docs/`.
