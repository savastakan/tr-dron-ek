> English translation of [A3b-serbest.md](A3b-serbest.md). The Turkish original is authoritative.

# A3b: hand-written free-form test set

Date: 9 December 2026. Paths written: `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, this report. No packages installed; no GPU or Slurm used.

## What was done

- 150 minimal pairs (300 items) were written one by one by hand: 25 pairs from each of the six categories, at least 4 control pairs in each category.
- Writer: a model (Claude, worker session). `kaynak = "model_elle"`. This set is **not human-written** and does not replace the OOD-human set (§1.5).
- Golds were assigned according to the decisions in `01-veri.md` §1.1–1.3. The list of rules applied is in `serbest_notlar.md`.
- **Independence:** The reading restrictions in the task were followed. The contents of `src/trdronek/uret.py`, `src/trdronek/taban/`, `veri/pilot/` and the A1/A2 reports were not opened.
  - Read: `docs/tasarim.md` (including §7.1), `01-veri.md`, `10-ortak-baglam-kod.md`, `src/trdronek/sema.py`.
  - From `src/trdronek/belge.py` only the category and subcategory **names** were read; the purpose was for the labels to match the names in the project. This file is the 32 pairs in the document and is not on the forbidden list. Its sentences were compared only programmatically in the collision check.
  - Note: pi-lens's automatic diagnostic messages showed line numbers and individually flagged words (e.g. "FOTO", "hava") from forbidden files (`uret.py`, `veri/pilot/uretim_bilgisi.json`, `testler/test_uret.py`). I did not open these files and did not use those fragments.
- **Construction:** The sentences and golds were written one by one into a Python list. A small helper script (`/tmp/a3b/yaz.py`) dumped them into JSON Lines with the schema fields and checked the counts. The script is not a generator; there are no templates or randomness. Since I had write permission for only three files, it was not placed inside the project; the JSONL is the actual product.

## How to verify

```bash
cd /path/to/tr-dron-ek
.venv/bin/python -c "
import json,sys; sys.path.insert(0,'src'); from trdronek.sema import dogrula
O=[json.loads(l) for l in open('veri/zor/serbest.jsonl',encoding='utf-8')]
[dogrula(o['altin']) for o in O]; print(len(O),'öğe, hepsi geçerli')"
```

Output: `300 öğe, hepsi geçerli` [300 items, all valid].

All additional checks passed:
- The 300 texts are unique.
- Exact collision with the 64 sentences of the document's 32 pairs (ignoring punctuation and case) is 0. In the first version one control sentence ("Fotoğraf çek.") was identical to O5-A; it was changed.
- In control pairs the two golds are the same, in the others they differ.
- All items have all the fields in §1.3.

## Numbers

| Category | Pairs | Control | Safety-critical | Multi-step items | Rejection items |
|---|---|---|---|---|---|
| olumsuzluk | 25 | 5 | 12 | 2 | 0 |
| hal | 25 | 4 | 19 | 10 | 0 |
| kip | 25 | 4 | 9 | 1 | 0 |
| zaman_kosul | 25 | 5 | 9 | 19 | 2 |
| soru | 25 | 5 | 8 | 1 | 20 |
| sayi_olcu | 25 | 6 | 11 | 4 | 1 |
| **Total** | **150** | **29** | **68** | **37** | **23** |

- **Actions:** All 15 actions appear in at least one gold. By number of steps: BEKLE 62, HAREKET 38, YAKLAS 35, FOTO 35, IN 34, EVE_DON 19, UZAKLAS 19, VIDEO_BASLAT 16, DON 13, IRTIFA 12, HEDEFE_BAK 10, KALK 9, HIZ 6, VIDEO_DURDUR 4, DEVAM 3.
- **Rejection reasons:** soru 14, teyit 6, kapsam_disi 2, eksik_arguman 1. No `anlasilmadi` or `celiski`.
- **Plan length:** 240 single-step, 36 two-step, 1 three-step, 23 rejections.
- **Difference type (pair):** tek_ek 116, ek_yuklem 21, birim_sozcugu 7, yazim 3, kapsam 2, sayi_sozcugu 1. All non-suffix differences are in the sayi_olcu category (like N4 and N5 in the document).
- **Place names:** 33 distinct names (list in `serbest_notlar.md`). The place names of the document's example pairs (bina, kule, direk, ağaç, bahçe) were not used at all.
- **Verbs:** 36 distinct stems in the `sozcukler.fiil` field: alçal, artır, azal, azalt, açıl, bak, başla, başlat, bekle, çek, çevir, çık, çıkar, devam et, dön, dur, durdur, düşür, fotoğrafla, gel, git, havalan, in, kalk, kapat, karar, kay, kon, tırman, uç, uzaklaş, var, yaklaş, yanaş, yap, yüksel. Two of these (azal, karar) occur only in a condition or reason subordinate clause; "var" and "gel" denote movement in a temporal subordinate clause (`YAKLAS`).
  - Among those not appearing in the document pairs: havalan, kon, yanaş, açıl, tırman, kay, artır, azalt, düşür, kapat, durdur, başlat.
- **Style and starting state:**
  - spelling `temiz` 278, `gunluk` 22 items;
  - difficulty 1/2/3: 40/184/76 items;
  - pairs with inverted word order 4;
  - items containing an address or filler word ("abi", "hadi", "lütfen", "tamam", "şimdi", "bakalım", "şu" ...) 26;
  - items starting on the ground 12 (those containing KALK and their BEKLE or question counterparts), the others airborne at 15 m.

## 20 examples

| Pair | Category | Member A → gold | Member B → gold | Type |
|---|---|---|---|---|
| SRB-001 | olumsuzluk | Abi şimdilik havalan. → `KALK(10)` | Abi şimdilik havalanma. → `BEKLE` | K |
| SRB-011 | olumsuzluk | Fotoğraf çek, eve dön. → `FOTO(1), EVE_DON` | Fotoğraf çek, eve dönme. → `FOTO(1)` | K |
| SRB-012 | olumsuzluk | Köprüye yaklaşma, on metre yüksel. → `HAREKET(yukari, 10)` | Köprüye yaklaş, on metre yükselme. → `YAKLAS(köprü)` | K |
| SRB-025 | olumsuzluk | Bekleme, hemen in. → `IN` | Beklemeyin, hemen inin. → `IN` | control |
| SRB-028 | hal | Sekiz metre yaklaş fenere. → `YAKLAS(fener, 8)` | Sekiz metre uzaklaş fenerden. → `UZAKLAS(fener, 8)` | K |
| SRB-032 | hal | Çatıya kon. → `IN(çatı)` | Çatıdan havalan. → `KALK(10)` | K |
| SRB-040 | hal | Abi, otobüse beş metre yaklaşsana. → `YAKLAS(otobüs, 5)` | Abi, otobüsten beş metre uzaklaşsana. → `UZAKLAS(otobüs, 5)` | K |
| SRB-047 | hal | Çeşmenin yanına in. → `IN(çeşme)` | Çeşmenin yanında in. → `IN(çeşme)` | control |
| SRB-055 | kip | Dron hemen eve dönsün. → `EVE_DON` | Dron hemen eve dönmesin. → `BEKLE` | K |
| SRB-062 | kip | İki metre geri gidebilirsin. → `HAREKET(geri, 2)` | İki metre geri gidemezsin. → `BEKLE` | — |
| SRB-067 | kip | Dönmelisin artık eve. → `EVE_DON` | Dönmemelisin artık eve. → `BEKLE` | K |
| SRB-077 | zaman_kosul | Seraya varınca video başlat. → `YAKLAS(sera), VIDEO_BASLAT` | Seraya varmadan video başlat. → `VIDEO_BASLAT` | K |
| SRB-084 | zaman_kosul | Hava karardı, kalkış noktasına dön. → `EVE_DON` | Hava kararırsa kalkış noktasına dön. → `REDDET(kapsam_disi)` | K |
| SRB-085 | zaman_kosul | Bir fotoğraf çekip yere kon. → `FOTO(1), IN` | Bir fotoğraf çekmeden yere kon. → `IN` | — |
| SRB-100 | zaman_kosul | Fotoğraf çekmeden in. → `IN` | Fotoğraf çekmeksizin in. → `IN` | control |
| SRB-104 | soru | Dron kalkış noktasına dönsün. → `EVE_DON` | Dron kalkış noktasına dönsün mü? → `REDDET(teyit)` | K |
| SRB-107 | soru | Antenden uzaklaşsana. → `UZAKLAS(anten, 20)` | Antenden uzaklaşsak mı? → `REDDET(teyit)` | — |
| SRB-124 | soru | Kalkış noktasına dönmez misin? → `EVE_DON` | Kalkış noktasına döner misin? → `EVE_DON` | control |
| SRB-126 | sayi_olcu | Yüksel yirmi metre. → `HAREKET(yukari, 20)` | Yüksel yirmi metreye. → `IRTIFA(20)` | K |
| SRB-137 | sayi_olcu | Kırk beş derece çevir kendini. → `REDDET(eksik_arguman)` | Kırk beş dereceye çevir kendini. → `DON(45, mutlak)` | — |

## Decisions I struggled with

1. **The condition "the suffix changes but the gold stays the same" in control pairs.**
   - In negation this was only possible with person and politeness suffixes ("kalkma / kalkmayın", "dönmeyelim / dönmeyin").
   - In case, dative vs. locative ("yanına in / yanında in") and the presence of the accusative suffix ("fotoğraf çek / fotoğrafı çek") were used.
   - Of the 6 controls in the number category, 4 are suffix changes ("ileri / ileriye", "yüksekliği / yüksekliğini"), 2 are unit and spelling ("yarım metre / elli santim", "bir buçuk dakika / doksan saniye").
2. **"-mAdAn".** The "-meksizin" decision reduces the plan to a single step in every two-step "-ince / -meden" pair (13 pairs). This is a direct application of the Z1–Z3 decision in the document. An annotator unaware of the decision may diverge on these members; in the agreement measurement this subset should be reported separately.
3. **Dropping a negative clause from the plan** (rule O6). For "Fotoğraf çek, eve dönme." `FOTO, BEKLE` is also defensible. `FOTO` was assigned for consistency with O6-B in the document ("Eve dön, inme." → `EVE_DON`).
4. **Direction word in absolute rotation.** "Sola yüz dereceye dön." → `goreli=false, yon=saat_tersi`. The schema allows it, but the document does not exemplify this combination.
5. **Telemetry condition vs. reason distinction.** The pair "Pil azaldı" [the battery got low] (reason) vs. "pil azalırsa" [if the battery gets low] (condition) is the pattern of Z5. To avoid repetition, only two condition pairs were kept in the set.
6. **Left out of scope:** 14 candidates with multiple readings, such as "İzle", "uç artık", "garaja dön", "iki metreye in", "biraz yaklaş", were not put in the set. All are listed with their rationale under the "Tartışmalı" [Disputed] heading in `serbest_notlar.md`. One pair ("Seraya kadar uç / uçma") was found ambiguous after being written and was replaced with "Garaja doğru uç / uçma".
7. **Pattern repetition.** I did not copy the document's 32 pairs, but the core contrast of each category is the same. For example, "-(y)A / -DAn" + yaklaş / uzaklaş occurs in 11 pairs in the case category. The novelty is in the verb, the place name, the word order, the address and the second step; not in the contrast itself.

## Limitations and not verified

- **Not human-written.** The sentences were written by a language model. Their diversity is limited by its own distribution: inverted sentences only 4 pairs, colloquial language 22 items; no typos or ASCII folding at all. Does not represent real operator language.
- **Golds are single-annotator** (the model) and no human annotator has seen them (`dogrulama.isaretci_sayisi = 0`). The second annotator's agreement has not been measured yet.
- **Shared-bias risk:** The model that wrote this set and the model that wrote the rules in the document and will relabel the set may be from the same family. Even if agreement comes out high, it does not replace human validation.
- **Naturalness:** The naturalness of the sentences relies only on the writer's intuition. Ones I consider borderline: "Antenden uzaklaşma.", "Çeşmenin yanında in.", "Hangarın yanında kon.", "Kırk beş derece çevir kendini.". These are separately flagged in `serbest_notlar.md`.
- **No morphological check:** Not checked with Zemberek or any other analyser.
- **Split label:** The document has no value for the schema's `bolum` field; `"zor_serbest"` was used. If it is to be merged with the pilot test set, this name should be changed.
- **Safety criticality:** The `guvenlik_kritik` flag was assigned by hand according to the definition in §1.2. Since the "altitude error closer than 5 m to the ground" criterion depends on the starting altitude, all descent and landing confusions were conservatively counted as K.
