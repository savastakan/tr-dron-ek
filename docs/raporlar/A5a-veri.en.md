> English translation of [A5a-veri.md](A5a-veri.md). The Turkish original is authoritative.

# A5a report: extended training data and hard development data

Date: 9 December 2026. Written by: A5a worker. Task: `docs/parcalar/gorev6-veri.md`.

Status: **finished.** The files under `veri/egitim2/` were written. Round trip on training 33,300/33,300, on development 1,208/1,208. Overlap is 0 on every leakage criterion against the seven test sets.

## 0. Format (for the model worker)

The files are under `veri/egitim2/`:

| File | Contents |
|---|---|
| `egitim.jsonl` | Training items: pairs (two lines) and single reject items (one line) |
| `egitim_etiket.jsonl` | Word labels in the same order as `egitim.jsonl` |
| `gelistirme.jsonl` | Hard development set: its own templates, place names and synonyms; reject and noisy items included |
| `gelistirme_etiket.jsonl` | In the same order as `gelistirme.jsonl` |
| `uretim_bilgisi.json` | Seed, counts, template list, place-name lists |

**Item line.** Same as the `docs/parcalar/01-veri.md` §1.3 schema, with one added field:

- `yer_sozlugu`: the list of valid bare place names for that item. It contains the item's target names and random distractors. This list should be given to the decoder (`cozucu.coz(..., yerler=oge["yer_sozlugu"])`) and to the model's place feature.
- In "place name not in lexicon" examples, the place name in the sentence is not in this list and the gold becomes `REDDET(eksik_arguman)`.

**Pairs and single items.** The scorer (`puanla.py`) builds pairs by `cift_id`:

- Both members of a pair carry the same `cift_id` value (`uye` = `a` / `b`).
- In single reject items, `cift_id == id` and `uye == "a"`. Their `fark_turu` field gives the reject type: `bozuk_ek`, `bozuk_kok`, `bozuk_yer`, `sozlukte_yok`, `eksik_arguman`, `celiski`, `kapsam_disi`, `soru`, `teyit`.

**Other fields:**

- `yazim`: `temiz`, `ascii`, `kucuk_noktasiz`, `soru_isaretsiz`, `hata` (a letter error only in a filler word; the gold does not change), `bozuk_ek`, `bozuk_kok`, `bozuk_yer`.
- `bolum`: `egitim2` or `gelistirme2`.
- `sablon_id`: template name and form index. Pilot templates keep their pilot names such as `OLU-tek-03`; new templates carry the prefix `E2-...`, development-only templates the prefix `G2-...`.

**Label line.** Same as the A4a format (`docs/raporlar/A4a-etiket.md` §1):

```json
{"id": "...", "sozcukler": [...], "etiketler": [...], "adim_siniflari": [...]}
```

There are two additional points:

- `2:...` labels also occur in this data (the place name or number of step 2 in two-step plans).
- The `1:adet` label occurs (number of photos).

All words of reject items are labelled `O`; the step class has the form `{"eylem": "REDDET", ..., "neden": ...}`. The round trip with `cozucu.coz` is checked with each item's own `yer_sozlugu` list.

## 1. What was done, how to run it

| File | Contents |
|---|---|
| `src/trdronek/uret2.py` | Generator: 358-name place pool, synonyms, 63 new training templates, 12 development templates, single reject items, noise, `yer_sozlugu`, labels (with the A4a marking mode), on-the-fly leakage check during generation |
| `src/trdronek/egitim2_rapor.py` | Leakage check against the seven test sets and the statistics in this report (`veri/egitim2/sizinti.json`) |
| `src/trdronek/cekim.py` | Added suffixes: 2nd-person plural imperative (`-In`, `-mAyIn`), `-mAlIyIz`, the `mI-sInIz` question, `-(y)AbildIn`. Added exceptions: no softening in loanwords (market, feribot, kamyonet, bisiklet, ...), monosyllabic words that soften (yurt, burç, bent), roots taking front-vowel suffixes (katedral, lokal) |
| `src/trdronek/cozucu.py` | Reads the ASCII-folded spelling "İki" → "Iki" as a number. Backward compatible |
| `testler/test_egitim2.py` | 10 tests: digests of unchanged files, reproducibility, sizes, schema, round trip, `2:`/`adet` labels, leakage, disjointness of development, recovery of the place pool by the decoder |

```bash
cd /path/to/tr-dron-ek
.venv/bin/python -m trdronek.uret2 --kok . --cikis veri/egitim2     # ~40 s (Zemberek is loaded)
cd src && ../.venv/bin/python -m trdronek.egitim2_rapor ..           # leakage + statistics
cd .. && .venv/bin/python -m pytest -q -p no:warnings testler/test_egitim2.py   # ~46 s
```

My previous test files (`test_cekim`, `test_uret`, `test_zor`, `test_etiket`) were also re-run after the inflection and decoder changes; all 132 tests passed. The SHA-256 digests of the `veri/pilot/` and `veri/zor/` files are identical to those at the start of the task; a test checks this. The pilot generator produces byte-for-byte identical output (checked with `cmp`).

**A mis-write and its correction.** In one trial run I gave the wrong output path: `--kok ..` combined with `--cikis ../veri/egitim2` sent the path outside the project, to the `../veri/egitim2` directory. Only the five files I had written were there; I deleted them one by one and removed the empty directories. Nothing else was touched.

## 2. Words

**Place names.** Each name in the 358-name pool was passed through Zemberek in five cases (dative, ablative, accusative, locative, genitive); names with a form that could not be analysed were discarded. The following did not enter the pool:
- all names occurring in the `hedef` fields of the seven test sets (read programmatically);
- `serbest_yerler.txt` (which also contains half of the pilot training names), the pilot test and development names, the 30 names of the `yeni_sozcuk` set;
- names that would be confused with a verb or another word (bağ, yat, sal, gönder, koy, kanal and similar);
- close derivatives of forbidden names (kayalık, gölet, ormanlık, çayırlık, names close to kumsal).

| Set | Names | Softening | Vowel-final (with buffer consonant) | Taking front-vowel suffixes | Landing site |
|---|---|---|---|---|---|
| Training | 306 | 67 | 100 | 4 (hal, katedral, lokal, terminal) | 42 |
| Development | 52 | 10 | 17 | 0 | 10 |

All 306 training names occur as a target in some item; the least frequent name occurs 13 times. Roots taking front-vowel suffixes could not be balanced: there are very few such words in Turkish that can be place names, so it stayed at four. 22 of the pilot training names that do not occur in the test sets (anıt, bina, cami, depo, ...) are in the pool; this is deliberate.

**Verb synonyms.**
- Training: `IN` 4, `KALK` 3, `EVE_DON` 3, `YAKLAS` 4, `UZAKLAS` 2, `FOTO` 3, `BEKLE` 2, `DEVAM` 3, `VIDEO_BASLAT` 4, `VIDEO_DURDUR` 4, `ileri`/`geri`/`sol`/`sag` 2 each. The full list is in `uretim_bilgisi.json`.
- Development-only: alçalıp in, havaya çık, eve geri git, sokul, bir fotoğraf çek.
- Not written: the pilot's synonyms reserved for test (kon, havalan, uç, tırman, ilerle, dur, geri çekil, resim çek, ...) and the 14 verbs of the `yeni_sozcuk` set. The imperative "var" (varmak [to arrive]) was removed because it is confused with existential "var" [there is].
- Constraint: in templates built with "yükselt", "alçal" and "bak", the number of synonyms stayed low because dative agreement is required.

**Zemberek.** Of the 2,146 (training) and 335 (development) unique words in cleanly spelled items, the only ones that could not be analysed are "dron", "drona", "dronun".

## 3. Counts

### egitim: 33300 items, 15000 pairs, 3300 single rejects

| Category | Pairs |
|---|---|
| olumsuzluk | 2500 |
| hal | 2500 |
| kip | 2500 |
| zaman_kosul | 2500 |
| soru | 2500 |
| sayi_olcu | 2500 |

- Items whose gold is a reject (including pair members): {'soru': 1892, 'eksik_arguman': 1616, 'kapsam_disi': 943, 'anlasilmadi': 900, 'teyit': 780, 'celiski': 300}
- Single reject items by type: {'bozuk_ek': 500, 'sozlukte_yok': 500, 'bozuk_kok': 400, 'bozuk_yer': 400, 'kapsam_disi': 400, 'eksik_arguman': 300, 'celiski': 300, 'soru': 300, 'teyit': 200}
- Noise in pairs (per pair): temiz 12226 (81.5%), ascii 833 (5.6%), kucuk_noktasiz 779 (5.2%), soru_isaretsiz 712 (4.7%), hata 450 (3.0%)
- Without question mark: 712 of the 1441 pairs containing a question
- Number of templates: 92; pairs per template min 13, max 207
- Two-step plans: 5572 items
- `yer_sozlugu` length: mean 8.0, min 3, max 14

### gelistirme: 1208 items, 504 pairs, 200 single rejects

| Category | Pairs |
|---|---|
| olumsuzluk | 84 |
| hal | 84 |
| kip | 84 |
| zaman_kosul | 84 |
| soru | 84 |
| sayi_olcu | 84 |

- Items whose gold is a reject (including pair members): {'soru': 99, 'eksik_arguman': 85, 'anlasilmadi': 60, 'celiski': 15, 'kapsam_disi': 15, 'teyit': 10}
- Single reject items by type: {'sozlukte_yok': 40, 'bozuk_ek': 30, 'bozuk_kok': 30, 'bozuk_yer': 30, 'eksik_arguman': 15, 'celiski': 15, 'kapsam_disi': 15, 'soru': 15, 'teyit': 10}
- Noise in pairs (per pair): temiz 339 (67.3%), kucuk_noktasiz 57 (11.3%), ascii 48 (9.5%), soru_isaretsiz 35 (6.9%), hata 25 (5.0%)
- Without question mark: 35 of the 61 pairs containing a question
- Number of templates: 12; pairs per template min 42, max 42
- Two-step plans: 168 items
- `yer_sozlugu` length: mean 7.9, min 3, max 13

**Noise rates.**
- In training pairs: ASCII 5.6%, lowercase + no punctuation 5.2%, no question mark 4.7% (about half of the pairs containing a question), letter error in filler 3.0%; 81.5% of pairs are clean.
- Noise is higher in development, 32.7% of pairs.
- Gold-changing noise (corrupted root, corrupted place, corrupted suffix) occurs only in single reject items.
- Lowercase + no-punctuation noise preserves the decimal comma ("2,5"). The first version also deleted the comma ("25"); the round-trip test caught it. For this reason there are no affected items in the A3a noise test set (0 items with a decimal comma in the source; counted programmatically).

**Method for single reject items:**
- `bozuk_ek`: A3a's `bozuk_ek` method. The distinguishing word is replaced with a form equidistant from the two original forms that Zemberek cannot analyse.
- `bozuk_kok` and `bozuk_yer`: A3a's `hata_kok` method; a single-letter error inside the root. The corrupted place name must not resolve from the item's own lexicon, and the corrupted verb must not be analysable by Zemberek.
- `sozlukte_yok`: an ordinary template sentence; the target name is removed from the `yer_sozlugu` list and the gold becomes `REDDET(eksik_arguman)`.
- `eksik_arguman`: deictic or quantity-less commands ("Oraya git." [Go there.], "Yüksel." [Climb.]).
- `celiski`: "X ama X-mA" [X but don't X] or "hem X hem Y" [both X and Y] (opposite actions).
- `kapsam_disi`: actions not in the set ("Motorları kapat." [Turn off the motors.]) or conditions ("Batarya biterse in." [Land if the battery runs out.]).
- `soru` and `teyit`: state questions and "-AlIm mı / -sIn mi / -mAlI mıyız".

When the reject golds inside pairs are also counted, all six rejection reasons are represented; the least frequent is `celiski` (300 in training).

## 4. Template list

Training contains 92 templates: 29 from the pilot, 57 new and 6 wrapped. Adding the 12 development templates gives 104 in total. `E2-...` names are training templates, `G2-...` names are development templates. Wrapped templates wrap the pilot core with new address and context sentences. The number of pairs per template ranges from 13 to 207. The template with the fewest pairs is `E2-SOR-nereye` (13): its capacity is low because the B member ("Nereye iniyorsun?" [Where are you landing?]) depends only on the verb. When a template is exhausted, another template from the same category is generated in its place.

| Template | Category | Pairs | Example (A / B) |
|---|---|---|---|
| E2-HAL-aradan | hal | 179 | Şimdi şemsiyeden rögara ulaş. / Şimdi rögardan şemsiyeye ulaş. |
| E2-HAL-dada | hal | 178 | Levhada fotoğraf al lütfen. / Levhadan fotoğraf al lütfen. |
| E2-HAL-devrik | hal | 178 | Şimdi yakınlaş kaldırıma. / Şimdi mesafe al kaldırımdan. |
| E2-HAL-hiza | hal | 178 | Hemen radarın hizasına gel. / Hemen radarın hizasından uzaklaş. |
| E2-HAL-inbekle | hal | 179 | Dron, fidanlığa in. / Dron, fidanlıkta bekle. |
| E2-HAL-izle | hal | 178 | Tamam, çalılığı izle. / Tamam, çalılığa yaklaş. |
| E2-HAL-sarmal | hal | 178 | Bana bak dron, karargâha yakınlaş, teşekkürler. / Bana bak dron, karargâhtan uzaklaş, teşekkürler. |
| E2-HAL-ustune | hal | 178 | Haydi pazarın üstüne in. / Haydi pazarın üstünde hareketsiz bekle. |
| E2-HAL-yakin | hal | 179 | Haydi fidanligin yakinina in. / Haydi fidanligin yakinindan uzaklas. |
| E2-KIP-abilir3 | kip | 139 | Hava aracı fidanlığa inebilir. / Hava aracı fidanlığa inemez. |
| E2-KIP-acak3 | kip | 139 | Araç foto çekecek. / Araç foto çekmeyecek. |
| E2-KIP-dahaiyi | kip | 139 | Dron, parka iniş yapman daha iyi. / Dron, parka iniş yapmaman daha iyi. |
| E2-KIP-devrik | kip | 138 | Şimdi gidebilirsin viyadüğe. / Şimdi gidemezsin viyadüğe. |
| E2-KIP-emir | kip | 139 | Dikkat, heliporta iniş emri verildi. / Dikkat, heliporta iniş emri iptal edildi. |
| E2-KIP-izin | kip | 139 | Dron, parkura inmene izin veriyorum. / Dron, parkura inmene izin vermiyorum. |
| E2-KIP-izin3 | kip | 139 | Artık dronun uçuşa başlamasına izin ver. / Artık dronun uçuşa başlamasına izin verme. |
| E2-KIP-meliyiz | kip | 139 | Artık kalkmalıyız. / Artık kalkmamalıyız. |
| E2-KIP-sarmal | kip | 138 | Operatör konuşuyor: ışık yeterli ve rota açık; yere inmelisin. / Operatör konuşuyor: ışık yeterli ve rota açık; yere inmemelisin. |
| E2-KIP-sart | kip | 139 | Bence kampa inmen şart. / Bence kampa inmen yasak. |
| E2-KIP-serbest | kip | 139 | Bence otluğa iniş serbest. / Bence otluğa iniş yasak. |
| E2-KIP-siniz | kip | 139 | Simdi foto cekebilirsiniz. / Simdi foto cekemezsiniz. |
| E2-KIP-uygun | kip | 139 | Artık beş metre yükselmen uygun olur. / Artık beş metre yükselmen uygun olmaz. |
| E2-OLU-alim | olumsuzluk | 156 | Artık maneje inelim. / Artık maneje inmeyelim. |
| E2-OLU-ama | olumsuzluk | 156 | Madene bak ama video çekme lütfen. / Madene bakma ama video çek lütfen. |
| E2-OLU-asla | olumsuzluk | 156 | Şimdi kampüse hemen iniş yap. / Şimdi kampüse asla iniş yapma. |
| E2-OLU-birak | olumsuzluk | 156 | Haydi pasaja yaklaşmaya başla. / Haydi pasaja yaklaşmayı bırak. |
| E2-OLU-degil | olumsuzluk | 156 | Mesireye değil, platoya in. / Platoya değil, mesireye in. |
| E2-OLU-devrik | olumsuzluk | 156 | haydi yaklaş terasa / haydi yaklaşma terasa |
| E2-OLU-ikiyer | olumsuzluk | 156 | Dron, harabeye yaklaşma, panayıra yaklaş. / Dron, harabeye yaklaş, panayıra yaklaşma. |
| E2-OLU-sarmal | olumsuzluk | 156 | Bana bak dron, 15 metre çık, teşekkürler. / Bana bak dron, 15 metre çıkma, teşekkürler. |
| E2-OLU-siz | olumsuzluk | 156 | Haydi yirmi metre cikin. / Haydi yirmi metre cikmayin. |
| E2-OLU-veama | olumsuzluk | 156 | Dron, iniş yap ve fotoğraf çek. / Dron, iniş yap ama fotoğraf çekme. |
| E2-OLU-yerine | olumsuzluk | 156 | Haydi hareketsiz beklemek yerine in. / Haydi inmek yerine hareketsiz bekle. |
| E2-SAY-burun | sayi_olcu | 181 | Lütfen burnunu yüz seksen dereceye çevir. / Lütfen burnunu yüz seksen derece çevir. |
| E2-SAY-fotoadet | sayi_olcu | 129 | Alti fotograf cek. / 6 fotograf cek. |
| E2-SAY-hareketdon | sayi_olcu | 174 | lütfen beş metre yüksel sonra sağa yüz otuz beş derece dön / lütfen sağa yüz otuz beş derece dön sonra beş metre yüksel |
| E2-SAY-hareketfoto | sayi_olcu | 173 | 8 metre çık ve videoyu başlat lütfen. / 8 metreye çık ve videoyu başlat lütfen. |
| E2-SAY-hiz | sayi_olcu | 159 | Hızını saniyede 4 metreye çıkar lütfen. / Hızını saniyede 4 metreye düşür lütfen. |
| E2-SAY-ikihareket | sayi_olcu | 185 | Dron, üç metre ileri git, sonra 10 metre alçal. / Dron, 10 metre alçal, sonra üç metre ileri git. |
| E2-SAY-saatyonu | sayi_olcu | 159 | Hemen saat yönünde altmış derece dön. / Hemen saat yönünün tersine altmış derece dön. |
| E2-SAY-sagasola | sayi_olcu | 161 | Tamam, sağa altmış derece dön. / Tamam, sola altmış derece dön. |
| E2-SAY-sarmal | sayi_olcu | 183 | Operatör konuşuyor: ışık yeterli ve hedef görünür durumda; 90 derece dön. / Operatör konuşuyor: ışık yeterli ve hedef görünür durumda; 90 dereceye dön. |
| E2-SAY-yukariasagi | sayi_olcu | 189 | Lütfen üç metre yukarı git. / Lütfen üç metre aşağı git. |
| E2-SAY-yukseklik | sayi_olcu | 91 | haydi dört metre yüksekliğe çık / haydi dört metre yüksel |
| E2-SOR-abildin | soru | 165 | Korta iniş yapabilir misin / Korta iniş yapabildin mi |
| E2-SOR-denetim | soru | 161 | Peki tepeciğe inebilirsin / Peki tepeciğe inebilir misin |
| E2-SOR-devrik | soru | 168 | Şimdi iniş yapar mısın adacığa? / Şimdi iniş yapıyor musun adacığa? |
| E2-SOR-di3 | soru | 172 | Artık hava aracı inişe geçsin. / Artık hava aracı inişe geçti mi? |
| E2-SOR-iyor3 | soru | 168 | Şimdi hava aracı eve dönsün / Şimdi hava aracı eve dönüyor mu |
| E2-SOR-kac | soru | 166 | Peki beş metre çık. / Peki beş metre mi çıktın? |
| E2-SOR-malimiyiz | soru | 163 | Şimdi otlağa inmeliyiz. / Şimdi otlağa inmeli miyiz? |
| E2-SOR-nereye | soru | 13 | Peki zirveye iniş yap. / Peki nereye iniş yapıyorsun? |
| E2-SOR-odak | soru | 162 | Peki merdivene git / Peki merdivene mi gidiyorsun |
| E2-SOR-sarmal | soru | 163 | Dikkat dron: pil dolu, kalkar mısın? / Dikkat dron: pil dolu, kalkıyor musun? |
| E2-SOR-siniz | soru | 165 | Dron, eve geri döner misiniz / Dron, eve geri dönüyor musunuz |
| E2-ZAM-ardindan | zaman_kosul | 200 | Şimdi çamlığa bak, ardından foto çek. / Şimdi foto çek, ardından çamlığa bak. |
| E2-ZAM-devrik | zaman_kosul | 207 | foto çek uçuşa başlayınca lütfen / foto çek uçuşa başlamadan lütfen |
| E2-ZAM-ipmeden | zaman_kosul | 203 | Hemen inip kaydı başlat. / Hemen inmeden kaydı başlat. |
| E2-ZAM-iyor | zaman_kosul | 123 | Dron, rüzgâr sertleşiyor, in. / Dron, rüzgâr sertleşirse in. |
| E2-ZAM-mazsa | zaman_kosul | 147 | Dron, batarya dayanmadı, eve dön. / Dron, batarya dayanmazsa eve dön. |
| E2-ZAM-oncesonra | zaman_kosul | 206 | Hydi önce uçuşa başla, sonra fotoğraf çek. / Hydi önce fotoğraf çek, sonra uçuşa başla. |
| E2-ZAM-onceyer | zaman_kosul | 201 | şimdi önce vanaya yaklaş sonra fotoğraf al / şimdi önce fotoğraf al sonra vanaya yaklaş |
| E2-ZAM-sarmal | zaman_kosul | 203 | Merkezden drona: ışık yeterli ve rüzgâr sakin; rüzgâr arttı, eve dön. / Merkezden drona: ışık yeterli ve rüzgâr sakin; rüzgâr artarsa eve dön. |
| HAL-belayr | hal | 179 | Hemen vadiyi fotoğrafla. / Hemen vadiden fotoğrafla. |
| HAL-den | hal | 179 | Hemen kıyıya iniş yap. / Hemen kıyıda iniş yap. |
| HAL-denfoto | hal | 179 | Lütfen kuleyi fotoğrafla. / Lütfen kulenin fotoğrafını çek. |
| HAL-konum | hal | 179 | Lütfen yemliğin yanında bekle. / Lütfen yemliğin yanından uzaklaş. |
| HAL-yakuz | hal | 179 | Hadi kaydırağa yirmi metre yaklaş. / Hadi kaydıraktan yirmi metre mesafe al. |
| KIP-den | kip | 139 | Bu durumda velodroma iniş yapabilirsin. / Bu durumda velodroma iniş yapmalısın. |
| KIP-gerek | kip | 139 | Bence merdivene yakınlaşmalısın. / Bence merdivene yakınlaşmamalısın. |
| KIP-gerek3 | kip | 139 | bu arada araç inişe geçmeli / bu arada araç inişe geçmemeli |
| KIP-istek3 | kip | 139 | Bu durumda araç havaya kalksın. / Bu durumda araç havaya kalkmasın. |
| KIP-yeter | kip | 139 | Evet, bende yaklaşabilirsin. / Evet, bende yaklaşamazsın. |
| OLU-den | olumsuzluk | 156 | dron iniş yapma / dron iniş yapmayacaksın |
| OLU-kapsam | olumsuzluk | 157 | Lütfen eve geri dönme, hareketsiz bekle. / Lütfen eve geri dön, hareketsiz bekleme. |
| OLU-sayi | olumsuzluk | 157 | Hemen 2 metre yüksel. / Hemen 2 metre yükselme. |
| OLU-tek | olumsuzluk | 157 | Abi eve git. / Abi eve gitme. |
| OLU-yer | olumsuzluk | 157 | Hayır, hisardan mesafe al. / Hayır, hisardan mesafe alma. |
| SAY-birim | sayi_olcu | 180 | Lütfen 90 santim yüksel. / Lütfen 90 metre yüksel. |
| SAY-den | sayi_olcu | 180 | Hemen bir buçuk metre yüksel. / Hemen 1,5 metre yüksel. |
| SAY-derece | sayi_olcu | 179 | Dron, kırk beş derece dön. / Dron, kırk beş dereceye dön. |
| SAY-gm | sayi_olcu | 177 | On iki metre çık hemen. / On iki metreye çık hemen. |
| SOR-den | soru | 167 | Şimdi vadiye iniş yapar mısın / Şimdi vadiye iniş yapmaz mısın |
| SOR-gecmis | soru | 167 | Tamam, enstitüye yaklaşır mısın / Tamam, enstitüye yaklaştın mı |
| SOR-istek3 | soru | 167 | Tamam, araç yurda ulaşsın. / Tamam, araç yurda ulaşsın mı? |
| SOR-rica | soru | 167 | Havaya kalkar mısın? / Havaya kalkıyor musun? |
| SOR-teyit | soru | 166 | Şimdi meraya iniş yapalım. / Şimdi meraya iniş yapalım mı? |
| ZAM-den | zaman_kosul | 196 | Tamam, kalkınca video kaydını başlat. / Tamam, kalktıktan sonra video kaydını başlat. |
| ZAM-ince | zaman_kosul | 204 | Tamam, havaya kalkınca foto çek. / Tamam, havaya kalkmadan foto çek. |
| ZAM-kosul | zaman_kosul | 200 | tamam batarya azaldı in / tamam batarya azalırsa in |
| ZAM-se | zaman_kosul | 206 | Bostana iniş yapsan fena olmaz. / Bostana iniş yapmasan fena olmaz. |
| ZAM-var | zaman_kosul | 204 | Lütfen kışlaya varınca in. / Lütfen kışlaya varmadan in. |
| G2-HAL-arka | hal | 42 | Şmidi belediyenin arkasına git. / Şmidi belediyenin arkasından uzaklaş. |
| G2-HAL-karsi | hal | 42 | kafesin karşısına geç / kafesin karşısından uzaklaş |
| G2-KIP-mumkun | kip | 42 | Artık foto çekmen mümkün. / Artık foto çekmen mümkün değil. |
| G2-KIP-uygungoruldu | kip | 42 | Artık hava aracının kalkması uygun görüldü. / Artık hava aracının kalkması uygun görülmedi. |
| G2-OLU-henuz | olumsuzluk | 42 | şimdi artık yere in / şimdi henüz yere inme |
| G2-OLU-neolursa | olumsuzluk | 42 | Ne olursa olsun 2 metre yuksel lutfen. / Ne olursa olsun 2 metre yukselme lutfen. |
| G2-SAY-ileriye | sayi_olcu | 42 | Tamam, 14 metre ileriye git. / Tamam, 14 metre geriye git. |
| G2-SAY-sagdan | sayi_olcu | 42 | Haydi on derece sağdan dön. / Haydi on derece soldan dön. |
| G2-SOR-dene | soru | 42 | Peki eve geri gitmeyi dener misin / Peki eve geri gitmeyi denedin mi |
| G2-SOR-goruyor | soru | 42 | Peki yalağı gözetle / Peki yalağı görüyor musun |
| G2-ZAM-akabinde | zaman_kosul | 42 | Lütfen üzümlüğe sokul, akabinde video kaydını başlat. / Lütfen video kaydını başlat, akabinde üzümlüğe sokul. |
| G2-ZAM-ilk | zaman_kosul | 42 | Dron, ilk olarak havaya çık, ikinci olarak kaydı başlat. / Dron, ilk olarak kaydı başlat, ikinci olarak havaya çık. |

## 5. Leakage table (`veri/egitim2/sizinti.json`)

Against each of the seven test sets (pilot test, kalip_ayrik, gurultu, bozuk_ek, uzun, yeni_sozcuk, serbest):

| Criterion | Training | Development |
|---|---|---|
| Exact sentence | 0 (in all 7 sets) | 0 |
| Normalized sentence (lowercase, ASCII, no punctuation) | 0 | 0 |
| Number-masked sentence | 0 | 0 |
| Shared target place name (field) | 0 | 0 |
| Inflected form of a test place name in the text (all cases + possessive) | 0 | 0 |
| Test place name in the `yer_sozlugu` list | 0 | 0 |
| Inflected form of a forbidden verb synonym (32 verbs, in clean items) | 0 | 0 |
| `kalip_ayrik` template | 0 | 0 |
| Pilot template | 29 (deliberate) | 0 |

Between training and development: sentence, normalized and masked overlap 0; shared target names 0; shared templates 0. Development-only verbs do not occur in training.

Notes:
- These checks are also performed during generation: a candidate that collides with a sentence in the test sets (exact, normalized or masked) is rejected and regenerated. So the value 0 is partly by construction.
- In the first measurement the verb "uç" [fly] matched 442 items. Reason: "üç" [three] (number) becomes "uc" when folded to ASCII and looks the same as "uç". The verb check is now done without folding, with Turkish lowercasing and only on clean items. Forbidden verbs were not searched for in ASCII items; since they come from the same lexicon, they carry no additional risk.
- `serbest.jsonl` was read only programmatically; I did not look at its sentences. Since this set's verb synonyms are unknown, only sentence and place-name disjointness could be measured against it.

## 6. New templates structurally close to test templates

Since I know the templates of the test sets, there is no full independence. The following new templates share the same structure or the same suffix contrast with a test template:

| New template | Test template it is close to | Shared structure |
|---|---|---|
| E2-HAL-hiza, E2-HAL-yakin, G2-HAL-karsi, G2-HAL-arka | ZK-HAL-cevre (kalip_ayrik); pilot HAL-konum | "X-In <konum>-(n)A / -(n)DAn" (possessive + case); only the location noun differs. **Closest group** |
| E2-OLU-birak | ZK-OLU-unutma, ZK-OLU-calis | verbal noun (-mA) + case + predicate |
| E2-KIP-dahaiyi, E2-KIP-sart, E2-KIP-uygun, G2-KIP-mumkun | ZK-KIP-gerek | "-mA-n + predicate"; dahaiyi uses the same suffix contrast (-mA-n / -mA-mA-n) |
| E2-KIP-izin, E2-KIP-izin3, G2-KIP-uygungoruldu | ZK-KIP-istiyorum, ZK-KIP-gerekiyor | verbal noun + possessive (+ case) + predicate |
| E2-KIP-acak3 | ZK-SOR-gelecek; pilot OLU-den | -(y)AcAk / -mA-(y)AcAk |
| E2-KIP-meliyiz, E2-SOR-malimiyiz | pilot KIP-gerek | -mAlI, different person suffix |
| E2-ZAM-iyor, E2-ZAM-mazsa | pilot ZAM-kosul; ZK-ZAM-icin | fact ↔ condition contrast (`REDDET(kapsam_disi)`) |
| E2-ZAM-ipmeden, E2-ZAM-devrik | pilot ZAM-ince; ZK-HAL-ip | -(y)Ip, -(y)IncA / -mAdAn |
| E2-ZAM-oncesonra, -onceyer, -ardindan; G2-ZAM-ilk, -akabinde | ZK-ZAM-digi, ZK-ZAM-armaz | change of step order |
| E2-SOR-abildin, -siniz, -di3, -iyor3 | pilot SOR-rica, -gecmis, -istek3 | request ↔ state question; different person or mood suffix |
| E2-OLU-ikiyer, -ama, -veama, -yerine, -degil | pilot OLU-kapsam | scope of negation |
| E2-OLU-alim | pilot SOR-teyit | -(y)AlIm |
| E2-SAY-yukseklik, E2-SAY-hareketfoto | pilot SAY-gm; ZK-SAY-dahakadar, ZK-SAY-irtifa | relative ↔ absolute altitude |
| E2-SAY-burun | pilot SAY-derece | absolute angle ↔ relative angle missing direction |
| E2-*-sarmal (6) | the T1–T5 wrappers of the uzun set | address + context sentence + core; the words differ |
| E2-*-devrik (5) | the inverted subset of the uzun set | "yaklaş kuleye" order |
| `bozuk_ek`, `bozuk_kok`, `bozuk_yer` singles | zor/bozuk_ek; gurultu `hata_kok` | **same generation method** (same functions): equidistant corrupted suffix, single-letter error in the root |

New contrasts with no counterpart in the test sets:
- swapping the target with değil [not], dative–ablative swap (E2-HAL-aradan);
- 2nd-person plural imperative other than -sAnA, permission, allowed/forbidden, order given/cancelled;
- right/left and clockwise direction (`donus_yonu`);
- order of two movements or of a movement and a turn (`2:mesafe_m`, `2:aci_derece`);
- number of photos;
- focus question ("X-e mi gidiyorsun?" [is it X you are going to?]), "nereye ...?" [where ...?].

Since the method for reject items is the same as that of the test sets, the model's success on the `bozuk_ek` and `hata_kok` sets should be read as "seen corruption type".

## 7. Examples I found doubtful

| Example | Doubt |
|---|---|
| "Dön." / "Orada bekle." / "Yüksel." → `REDDET(eksik_arguman)` | In everyday language "Dön." [Turn.] may mean "geri dön" [go back] (`EVE_DON`); "Orada bekle." [Wait there.] could count as `BEKLE`; "Yüksel." [Climb.] could be executed with a default amount. The rejection follows from the rule of rejecting what is not certain, but it is debatable |
| "Lütfen bayıra iniş yapın." (`E2-OLU-siz`) | Addressing a drone with the 2nd-person plural ("siz") is formal; natural but rare |
| "Hemen foto çek, iniş yapınca." (`E2-ZAM-devrik`) | An inverted temporal clause occurs in speech, but looks harsh in writing |
| "Şimdi otluğa iniş serbest." / "Dron, kıyıya iniş emri verildi." | Resembles air-traffic language; it is not usual for an operator to talk to a drone like this |
| "Tamam, hava aracı fotoğraf çekemez." → `BEKLE` | Whether "-AmAz" here expresses prohibition or inability; it follows rule K1 in the pilot |
| "Lütfen 2 metre geri git, sonra altı metre yüksel." | Natural; but the B member of the two-movement template is the same sentence with only the order changed. The model must learn the order |
| "Kamerayı söküp at." (development, `kapsam_disi`) | Strange as an out-of-scope action; not something an operator would say |
| "Şimdi manje iniş yapma." → `REDDET(eksik_arguman)` | A corrupted place name in the negative member also gets a reject (the conservative reading in A4a) |
| "Dron, bayıra bak ama fotoğraf alma." (`sozlukte_yok`) | Rejected because of a name not in the lexicon. The same sentence with the name in the lexicon would be `HEDEFE_BAK`; this is deliberate, the model must learn to consult the lexicon |
| E2-SOR-nereye: "Nereye iniyorsun?" | The B member has no name; 13 pairs in training |

## 8. Not verified and limitations

- **Naturalness.** The sentences were not read by a native speaker. I read them by sampling (two pairs per template, two items per reject type); Zemberek checks only at the word level.
- **The difficulty of the development set was not measured.** It has its own templates, names and synonyms, but I did not see whether the model drops here as it does on the test. Some of the reject templates ("hem X hem Y", "X ama X-mA") have the same structure as in training, only the words differ.
- **`2:` labels** come only from two-step sequence templates; there are no three-step plans.
- **Roots taking front-vowel suffixes (`ince ek alan`)** are limited to four; they could not be balanced.
- **The development `yer_sozlugu` distractors** are chosen from development names; training names never occur in the development lexicons.
