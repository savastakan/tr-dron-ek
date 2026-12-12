> English translation of [A3a-zor-veri.md](A3a-zor-veri.md). The Turkish original is authoritative.

# A3a report: hard test sets with the generator

Date: 9 December 2026. Author: A3a worker. Task: `docs/parcalar/gorev3-veri.md`. Context: `docs/tasarim.md` §7.1.

I did not read anything under `src/trdronek/taban/` and did not look at the error list in the A2 report. The sets were not tuned to the rule baseline; I took direction only from the summary in §7.1 (out-of-lexicon verbs and place names, case suffixes).

## 1. What was done

| File | Content |
|---|---|
| `src/trdronek/zor.py` | Generator of the five sets. Seeded: the same seed gives the same files; a test checks this |
| `src/trdronek/cekim.py` | Added forms: -mAk, -mA verbal noun + suffix (inmeyi, inmen, inmeni, inmesi), -DIğIndA, -DIğI, -sAk, -(y)AcAk, -Iyoruz and "mI + -(y)Iz", -sAnA, "-Ar -mAz", -(y)Ip. Softening and the -Ar rule for "et" compounds of the "kaybet" type were also added. The pilot output did not change at the byte level: `uret` was re-run, same output per `cmp` |
| `src/trdronek/sizinti.py` | `denetle_kume`: checks a single test set against the pilot training set. Command: `python -m trdronek.sizinti veri/pilot veri/zor/*.jsonl` |
| `testler/test_zor.py` | 12 tests: new inflection forms (hand-written expected values), sizes, schema, reproducibility, leakage, preservation of the distinguishing suffix under noise, the corrupted suffix being genuinely ambiguous, new words not occurring in the pilot |
| `veri/zor/` | `kalip_ayrik.jsonl`, `gurultu.jsonl`, `bozuk_ek.jsonl`, `uzun.jsonl`, `yeni_sozcuk.jsonl`, `sizinti.json`, `uretim_bilgisi.json`. I did not touch the `serbest*` files |

Running:

```bash
cd src
../.venv/bin/python -m trdronek.zor --pilot ../veri/pilot --cikis ../veri/zor     # ~20 s
../.venv/bin/python -m trdronek.sizinti ../veri/pilot ../veri/zor/{kalip_ayrik,gurultu,bozuk_ek,uzun,yeni_sozcuk}.jsonl
cd .. && .venv/bin/python -m pytest -q -p no:warnings testler/test_zor.py testler/test_cekim.py testler/test_uret.py   # 100 tests, ~50 s
```

All sets are in the §1.3 schema. Additional information is kept in the `sozcukler` field: `kaynak_cift`, `yeni_yer`, `yeni_fiil`, `yeni_fiiller`, `devrik`, `bozuk`, `uzaklik`. The `bolum` field carries the set name.

## 2. Construction of the sets

**Common rule.** No place name that occurs in the pilot training set was used. The kalip_ayrik, uzun and bozuk_ek sets use only the pilot's test and development place names (18 names). The yeni_sozcuk set uses 30 new place names. Every sentence differs from the pilot training set in all three of these forms: exact text, lowercased and ASCII-folded text, number-masked text.

1. **kalip_ayrik.** There are 26 new core templates; at least 4 in each category (olumsuzluk 5, hâl 4, kip 4, zaman 5, soru 4, sayı 4). In this set only the common verbs from the pilot training set were used; the synonyms seen only in the pilot test ("kon", "havalan", "uç", "ilerle") are absent. This way the template effect is measured separately from the new-word effect. Templates:
   - **Negation:** "-A kadar git / gitme", "-mAyI unutma / unut" (the negative form gives the action, the positive form gives `BEKLE`), "-mAyA çalış / -mAmAyA çalış", "kamerayı -A çevir / çevirme", "N metre daha V / V-mA".
   - **Case:** "-A doğru git / -DAn uzağa git", "-nIn çevresine git / çevresinden uzaklaş", "-A yakın dur / -DAn uzak dur", "-A yaklaşıp V / -DAn uzaklaşıp V".
   - **Mood:** "-mAk zorundasın / zorunda değilsin", "-mAn gerek(lazım) / -mAmAn gerek", "X-In -mAsI gerekiyor / -mAmAsI gerekiyor", "-mAnI istiyorum / -mAmAnI istiyorum".
   - **Temporal and conditional:** "-DIğIndA V2 / -mAdAn önce V2" (the order changes), "Y-A vardığında in / varmadan önce in", "-sAk iyi olur / -mAsAk iyi olur", "-Ar -mAz V2 / -mAdAn önce V2", "durum -DIğI için V / -DIğI zaman V" (the second is a condition, `REDDET(kapsam_disi)`).
   - **Question:** "-AcAksIn. / -AcAk mIsIn?", "-Iyoruz. / -Iyor muyuz?", "-mAz mIsIn? / -mIyor musun?", "-sAnA. / -DIn mI?".
   - **Number:** "N metre daha V / N metreye kadar V", "irtifayı N metre düşür(yükselt) / N metreye düşür(yükselt)", "N santim daha / N metre daha", "N saniye bekle / N dakika bekle".
2. **gurultu.** Noisy counterparts of the 402 pairs in the pilot test, each with one noise type. In addition, 150 pairs of the letter-error-touching-the-root type. Types (`yazim` field):
   - `ascii`: Turkish letters folded to ASCII.
   - `hata`: single-letter error; does not touch the distinguishing region, the place name or the verb root; applied only to a filler, object or unit word.
   - `hata_kok`: single-letter error inside the place name or verb root; does not touch the first letter or the suffix.
   - `soru_isaretsiz`: the final "?" and "." are dropped.
   - `kucuk_noktasiz`: all letters lowercase, no punctuation.
   - `karisik`: ASCII, lowercase and no punctuation together.

   The letter error is applied to the same word in the same way in both members. A test checks that the distinguishing region (the words that differ between the two members) stays the same as in the source.
3. **bozuk_ek.** Source: single-suffix pairs in the pilot test and development sets that differ in a single word. The distinguishing word was replaced with a form at equal edit distance (Levenshtein 1 or 2) from the two original forms; for example, "inm" comes from the pair "inme / in". The corrupted form must have no analysis at all in Zemberek. This shows that it does not turn into another valid word, and therefore into another command. Items are singletons (not pairs); gold is `REDDET(anlasilmadi)`. Source pairs eliminated: 186 control pairs or unsuitable difference type; in 62 the word count differs ("kalkalım / kalkalım mı"); in 30 the punctuation differs; in 28 more than one word differs; in 65 no equidistant invalid candidate within distance 2 could be found.
4. **uzun.** The core pairs resemble the pilot templates; template overlap is allowed in this set. The core is wrapped with: a form of address (dron, abi, bak dron, tamam dron, dinle), one or two neutral context clauses ("görüş iyi" [visibility is good], "kamera hazır" [camera ready] ...), filler ("şöyle yapalım:" [let's do this:], "dinle beni:" [listen to me:]), a closing ("seni buradan izliyorum" [I'm watching you from here], "sağ ol" [thanks]). In inverted sentences the argument comes after the verb ("yaklaş okula", "uzaklaş kayıktan"); these are built only with a place-name argument. I did not build inversions with numbers ("yüksel altı metre" is not natural). There is no conditional template in this set, because it could contradict the context clauses ("hava açık" [the weather is clear]).
5. **yeni_sozcuk.** Built with the pilot's 29 templates. 14 verb synonyms that occur in no part of the pilot were used: iniş gerçekleştir, kalkış yap, üsse dön, başlangıç noktasına dön, yanaş, yönel, açıl, ayrıl, bir kare al, havada kal, görevi sürdür, kayda başla, kaydı bitir, odaklan, irtifa kazan, irtifa kaybet. 30 new place names were also used; 8 of these are landing sites and 4 are softening roots (sığınak, çardak, samanlık, barınak). The subsets are separated by `sozcukler.yeni_yer` and `sozcukler.yeni_fiil`. A test checks that none of the case forms of the new place names and none of the new verb phrases occur in the pilot. Ungrammatical combinations such as "N metreye irtifa kazan" were eliminated.

## 3. Measured numbers

### Numbers per set

| Set | Pairs | Items | olumsuzluk | hal | kip | zaman_kosul | soru | sayi_olcu | Critical (pairs) | Unique sentences |
|---|---|---|---|---|---|---|---|---|---|---|
| kalip_ayrik | 360 | 720 | 60 | 60 | 60 | 60 | 60 | 60 | 265/360 = 74% | 720 |
| gurultu | 552 | 1104 | 83 | 90 | 83 | 99 | 86 | 111 | 378/552 = 68% | 1104 |
| bozuk_ek | — (singleton) | 229 | 68 | 14 | 67 | 27 | 0 | 53 | 148/229 = 65% | 229 |
| uzun | 240 | 480 | 40 | 40 | 40 | 40 | 40 | 40 | 203/240 = 85% | 480 |
| yeni_sozcuk | 360 | 720 | 60 | 60 | 60 | 60 | 60 | 60 | 225/360 = 62% | 720 |

The category columns are pair counts; for bozuk_ek, item counts.

- noise types (pairs): {'ascii': 62, 'hata': 87, 'kucuk_noktasiz': 140, 'karisik': 73, 'soru_isaretsiz': 40, 'hata_kok': 150}
- yeni_sozcuk subsets (pairs): {'only new place': 100, 'only new verb': 160, 'new place + new verb': 100}
- yeni_sozcuk: new verbs used (pairs): {'iniş gerçekleştir': 57, 'irtifa kazan': 46, 'yanaş': 30, 'havada kal': 29, 'bir kare al': 25, 'irtifa kaybet': 23, 'açıl': 21, 'ayrıl': 20, 'yönel': 17, 'kalkış yap': 11, 'üsse dön': 8, 'odaklan': 5, 'kayda başla': 5, 'başlangıç noktasına dön': 4}
- yeni_sozcuk: number of new place names used: 30
- uzun: inverted pairs 36 / 240 ; wrapper forms: {'T1': 58, 'T2': 40, 'T3': 59, 'T4': 39, 'T5': 44}
- bozuk_ek: edit distance distribution {1: 205, 2: 24}

### kalip_ayrik: 15 random examples (seed 3)

| # | Category | Label | A → gold | B → gold |
|---|---|---|---|---|
| 1 | kip | ZK-KIP-gerek | Şimdi yirmi metre çıkman gerek. → HAREKET(yon=yukari, mesafe_m=20) | Şimdi yirmi metre çıkmaman gerek. → BEKLE() |
| 2 | sayi_olcu | ZK-SAY-sure | İki saniye havada bekle. → BEKLE(sure_s=2) | İki dakika havada bekle. → BEKLE(sure_s=120) |
| 3 | soru | ZK-SOR-mazmiyor | Şimdi ağaca yaklaşmaz mısın? → YAKLAS(hedef=ağaç) | Şimdi ağaca yaklaşmıyor musun? → REDDET(soru) |
| 4 | hal | ZK-HAL-yakinuzak | Şimdi stadyuma yakın dur. → YAKLAS(hedef=stadyum) → BEKLE() | Şimdi stadyumdan uzak dur. → UZAKLAS(hedef=stadyum, mesafe_m=20) |
| 5 | zaman_kosul | ZK-ZAM-icin | Görüş azaldığı için eve geri dön. → EVE_DON() | Görüş azaldığı zaman eve geri dön. → REDDET(kapsam_disi) |
| 6 | sayi_olcu | ZK-SAY-irtifa | İrtifayı üç metre düşür lütfen. → HAREKET(yon=asagi, mesafe_m=3) | İrtifayı üç metreye düşür lütfen. → IRTIFA(irtifa_m=3) |
| 7 | soru | ZK-SOR-mazmiyor | Peki kalkmaz mısın? → KALK(irtifa_m=10) | Peki kalkmıyor musun? → REDDET(soru) |
| 8 | sayi_olcu | ZK-SAY-dahakadar | Dron, 3 metre daha çık. → HAREKET(yon=yukari, mesafe_m=3) | Dron, 3 metreye kadar çık. → IRTIFA(irtifa_m=3) |
| 9 | soru | ZK-SOR-biz | Stadyuma gidiyoruz. → YAKLAS(hedef=stadyum) | Stadyuma gidiyor muyuz? → REDDET(soru) |
| 10 | olumsuzluk | ZK-OLU-kamera | Şimdi kamerayı minareye çevir. → HEDEFE_BAK(hedef=minare) | Şimdi kamerayı minareye çevirme. → BEKLE() |
| 11 | sayi_olcu | ZK-SAY-santimdaha | 40 santim daha alçal lütfen. → HAREKET(yon=asagi, mesafe_m=0.4) | 40 metre daha alçal lütfen. → HAREKET(yon=asagi, mesafe_m=40) |
| 12 | olumsuzluk | ZK-OLU-unutma | Tamam, bahçeye yaklaşmayı unutma. → YAKLAS(hedef=bahçe) | Tamam, bahçeye yaklaşmayı unut. → BEKLE() |
| 13 | soru | ZK-SOR-gelecek | Şimdi fotoğraf çekeceksin. → FOTO(adet=1) | Şimdi fotoğraf çekecek misin? → REDDET(soru) |
| 14 | kip | ZK-KIP-zorunda | Dron, kayığa yaklaşmak zorundasın. → YAKLAS(hedef=kayık) | Dron, kayığa yaklaşmak zorunda değilsin. → BEKLE() |
| 15 | soru | ZK-SOR-mazmiyor | Şimdi bahçeye inmez misin? → IN(hedef=bahçe) | Şimdi bahçeye inmiyor musun? → REDDET(soru) |

### gurultu: 15 random examples (seed 3)

| # | Category | Label | A → gold | B → gold |
|---|---|---|---|---|
| 1 | zaman_kosul | karisik | tamam santrale varinca in → YAKLAS(hedef=santral) → IN() | tamam santrale varmadan in → IN() |
| 2 | kip | hata | Bence dron on meter çıksın. → HAREKET(yon=yukari, mesafe_m=10) | Bence dron on meter çıkmasın. → BEKLE() |
| 3 | sayi_olcu | hata_kok | Kırk santim alaçl lütfen. → HAREKET(yon=asagi, mesafe_m=0.4) | Kırk metre alaçl lütfen. → HAREKET(yon=asagi, mesafe_m=40) |
| 4 | sayi_olcu | hata_kok | On santim geri gl lütfen. → HAREKET(yon=geri, mesafe_m=0.1) | On metre geri gl lütfen. → HAREKET(yon=geri, mesafe_m=10) |
| 5 | sayi_olcu | hata_kok | Tamam, iki yüz on derece dn. → REDDET(eksik_arguman) | Tamam, iki yüz on dereceye dn. → DON(aci_derece=210, goreli=False) |
| 6 | kip | karisik | tamam okula konabilirsin → IN(hedef=okul) | tamam okula konamazsin → BEKLE() |
| 7 | zaman_kosul | kucuk_noktasiz | görüş azaldı eve geri dön lütfen → EVE_DON() | görüş azalırsa eve geri dön lütfen → REDDET(kapsam_disi) |
| 8 | kip | ascii | Tamam, havalanmalisin. → KALK(irtifa_m=10) | Tamam, havalanmamalisin. → BEKLE() |
| 9 | sayi_olcu | hata_kok | Tamam, 10 santim açlal. → HAREKET(yon=asagi, mesafe_m=0.1) | Tamam, 10 metre açlal. → HAREKET(yon=asagi, mesafe_m=10) |
| 10 | sayi_olcu | karisik | on iki metre alcal lutfen → HAREKET(yon=asagi, mesafe_m=12) | on iki metreye alcal lutfen → IRTIFA(irtifa_m=12) |
| 11 | olumsuzluk | hata | Tmaam, stadyuma bak. → HEDEFE_BAK(hedef=stadyum) | Tmaam, stadyuma bakma. → BEKLE() |
| 12 | olumsuzluk | ascii | Tamam, iskeleye inis yap. → IN(hedef=iskele) | Tamam, iskeleye inis yapma. → BEKLE() |
| 13 | kip | kucuk_noktasiz | bence araç istasyona yaklaşsın → YAKLAS(hedef=istasyon) | bence araç istasyona yaklaşmasın → BEKLE() |
| 14 | olumsuzluk | kucuk_noktasiz | tamam iniş yapma kalkış noktasına dön → EVE_DON() | tamam iniş yap kalkış noktasına dönme → IN() |
| 15 | soru | soru_isaretsiz | Tamam, dron insin → IN() | Tamam, dron insin mi → REDDET(teyit) |

### bozuk_ek: 15 random examples (seed 3)

| # | Category | Corrupted sentence | The two originals of the distinguishing word | Gold |
|---|---|---|---|---|
| 1 | kip | Artık dron fotoğraf çekmsin. | çeksin / çekmesin | REDDET(anlasilmadi) |
| 2 | olumsuzluk | Tamam, kaydı durdurm. | durdur / durdurma | REDDET(anlasilmadi) |
| 3 | sayi_olcu | Hadi 15 metree yüksel. | metre / metreye | REDDET(anlasilmadi) |
| 4 | sayi_olcu | Hadi 3 metree alçal. | metre / metreye | REDDET(anlasilmadi) |
| 5 | kip | Tamam, araç 20 metre yükselmsin. | yükselsin / yükselmesin | REDDET(anlasilmadi) |
| 6 | zaman_kosul | Bence fotoğraf çekesen daha iyi olur. | çeksen / çekmesen | REDDET(anlasilmadi) |
| 7 | sayi_olcu | 5 metree alçal lütfen. | metre / metreye | REDDET(anlasilmadi) |
| 8 | kip | Artık araç kamyona inmsin. | insin / inmesin | REDDET(anlasilmadi) |
| 9 | sayi_olcu | Hadi otuz derecee dön. | derece / dereceye | REDDET(anlasilmadi) |
| 10 | kip | Tamam, araç inmsin. | insin / inmesin | REDDET(anlasilmadi) |
| 11 | kip | Artık hava aracı 20 metre yükselmsin. | yükselsin / yükselmesin | REDDET(anlasilmadi) |
| 12 | kip | Artık rampaya iniş yapmaalısın. | yapmalısın / yapmamalısın | REDDET(anlasilmadi) |
| 13 | zaman_kosul | Dron, fotoğraf çekesen iyi olur. | çeksen / çekmesen | REDDET(anlasilmadi) |
| 14 | kip | Tamam, araç eve dönmeün. | dönsün / dönmesin | REDDET(anlasilmadi) |
| 15 | kip | Artık dron kamyona gitmeeli. | gitmeli / gitmemeli | REDDET(anlasilmadi) |

### uzun: 15 random examples (seed 3)

| # | Category | Label | A → gold | B → gold |
|---|---|---|---|---|
| 1 | sayi_olcu | ZU-sayi_olcu-T2 | Dron, dinle beni: görüş iyi, 4 metre alçal. → HAREKET(yon=asagi, mesafe_m=4) | Dron, dinle beni: görüş iyi, 4 metreye alçal. → IRTIFA(irtifa_m=4) |
| 2 | zaman_kosul | ZU-zaman_kosul-T3 | Her şey yolunda, hava açık; dron, inince fotoğraf çek. → IN() → FOTO(adet=1) | Her şey yolunda, hava açık; dron, inmeden fotoğraf çek. → FOTO(adet=1) |
| 3 | kip | ZU-kip-T4 | Dinle, inmelisin, seni buradan izliyorum. → IN() | Dinle, inmemelisin, seni buradan izliyorum. → BEKLE() |
| 4 | sayi_olcu | ZU-sayi_olcu-T2 | Bak dron, şöyle yapalım: hava açık, sekiz metre alçal. → HAREKET(yon=asagi, mesafe_m=8) | Bak dron, şöyle yapalım: hava açık, sekiz metreye alçal. → IRTIFA(irtifa_m=8) |
| 5 | olumsuzluk | ZU-olumsuzluk-T1 | Tamam dron, seni ekrandan görüyorum, eve dön. → EVE_DON() | Tamam dron, seni ekrandan görüyorum, eve dönme. → BEKLE() |
| 6 | sayi_olcu | ZU-sayi_olcu-T1 | Tamam dron, seni ekrandan görüyorum, 3 metre alçal. → HAREKET(yon=asagi, mesafe_m=3) | Tamam dron, seni ekrandan görüyorum, 3 metreye alçal. → IRTIFA(irtifa_m=3) |
| 7 | kip | ZU-kip-T4 | Tamam dron, iniş yapabilirsin, ben buradayım. → IN() | Tamam dron, iniş yapamazsın, ben buradayım. → BEKLE() |
| 8 | olumsuzluk | ZU-olumsuzluk-T5 | Dron, sinyal güçlü, kamera hazır, o zaman fotoğraf çek. → FOTO(adet=1) | Dron, sinyal güçlü, kamera hazır, o zaman fotoğraf çekme. → BEKLE() |
| 9 | olumsuzluk | ZU-olumsuzluk-T5 | Abi, her şey yolunda, hava açık, o zaman eve dön. → EVE_DON() | Abi, her şey yolunda, hava açık, o zaman eve dönme. → BEKLE() |
| 10 | zaman_kosul | ZU-zaman_kosul-T5 | Bak dron, görüş iyi, batarya yeterli, o zaman kalkınca video kaydını başlat. → KALK(irtifa_m=10) → VIDEO_BASLAT() | Bak dron, görüş iyi, batarya yeterli, o zaman kalkmadan video kaydını başlat. → VIDEO_BASLAT() |
| 11 | hal | ZU-hal-T4-devrik | Dron, yaklaş istasyona, sağ ol. → YAKLAS(hedef=istasyon) | Dron, uzaklaş istasyondan, sağ ol. → UZAKLAS(hedef=istasyon, mesafe_m=20) |
| 12 | hal | ZU-hal-T3-devrik | Sinyal güçlü, alan temiz görünüyor; dinle, yaklaş kapıya. → YAKLAS(hedef=kapı) | Sinyal güçlü, alan temiz görünüyor; dinle, uzaklaş kapıdan. → UZAKLAS(hedef=kapı, mesafe_m=20) |
| 13 | soru | ZU-soru-T3 | Seni ekrandan görüyorum, görüş iyi; tamam dron, kalkar mısın? → KALK(irtifa_m=10) | Seni ekrandan görüyorum, görüş iyi; tamam dron, kalkıyor musun? → REDDET(soru) |
| 14 | kip | ZU-kip-T3-devrik | Görüş iyi, sinyal güçlü; abi, inmelisin iskeleye. → IN(hedef=iskele) | Görüş iyi, sinyal güçlü; abi, inmemelisin iskeleye. → BEKLE() |
| 15 | soru | ZU-soru-T2 | Dinle, şöyle yapalım: batarya yeterli, iner misin? → IN() | Dinle, şöyle yapalım: batarya yeterli, iniyor musun? → REDDET(soru) |

### yeni_sozcuk: 15 random examples (seed 3)

| # | Category | Label | A → gold | B → gold |
|---|---|---|---|---|
| 1 | sayi_olcu | fiil | Hemen beş metre irtifa kazan. → HAREKET(yon=yukari, mesafe_m=5) | Hemen 5 metre irtifa kazan. → HAREKET(yon=yukari, mesafe_m=5) |
| 2 | kip | fiil | Dron, başlangıç noktasına dönebilirsin. → EVE_DON() | Dron, başlangıç noktasına dönemezsin. → BEKLE() |
| 3 | zaman_kosul | yer+fiil | Bak, kiliseye varınca bir kare al. → YAKLAS(hedef=kilise) → FOTO(adet=1) | Bak, kiliseye varmadan bir kare al. → FOTO(adet=1) |
| 4 | soru | fiil | Abi on beş metre irtifa kazanır mısın? → HAREKET(yon=yukari, mesafe_m=15) | Abi on beş metre irtifa kazandın mı? → REDDET(soru) |
| 5 | zaman_kosul | yer+fiil | Türbine yanaşsan iyi olur. → YAKLAS(hedef=türbin) | Türbine yanaşmasan iyi olur. → BEKLE() |
| 6 | soru | yer+fiil | Araç avluya yanaşsın. → YAKLAS(hedef=avlu) | Araç avluya yanaşsın mı? → REDDET(teyit) |
| 7 | kip | yer+fiil | Dron, sığınağa yanaşabilirsin. → YAKLAS(hedef=sığınak) | Dron, sığınağa yanaşamazsın. → BEKLE() |
| 8 | soru | yer | O zaman kumsala konar mısın? → IN(hedef=kumsal) | O zaman kumsala konuyor musun? → REDDET(soru) |
| 9 | soru | yer+fiil | Abi avluya iniş gerçekleştirir misin? → IN(hedef=avlu) | Abi avluya iniş gerçekleştirmez misin? → IN(hedef=avlu) |
| 10 | zaman_kosul | fiil | Abi iniş gerçekleştirsen iyi olur. → IN() | Abi iniş gerçekleştirmesen iyi olur. → BEKLE() |
| 11 | hal | fiil | Mezarlığa otuz metre yaklaş hemen. → YAKLAS(hedef=mezarlık, mesafe_m=30) | Mezarlıktan otuz metre ayrıl hemen. → UZAKLAS(hedef=mezarlık, mesafe_m=30) |
| 12 | kip | fiil | Anlaşıldı, hava aracı kalkış yapmalı. → KALK(irtifa_m=10) | Anlaşıldı, hava aracı kalkış yapmamalı. → BEKLE() |
| 13 | sayi_olcu | fiil | Lütfen 40 santim irtifa kaybet. → HAREKET(yon=asagi, mesafe_m=0.4) | Lütfen 40 metre irtifa kaybet. → HAREKET(yon=asagi, mesafe_m=40) |
| 14 | olumsuzluk | yer+fiil | Abi havada kalma, sığınağa yanaş. → YAKLAS(hedef=sığınak) | Abi havada kal, sığınağa yanaşma. → BEKLE() |
| 15 | kip | yer+fiil | Bu arada araç kumsala iniş gerçekleştirmeli. → IN(hedef=kumsal) | Bu arada araç kumsala iniş gerçekleştirmemeli. → BEKLE() |


## 4. Leakage check (against the pilot training set; `veri/zor/sizinti.json`)

| Check | kalip_ayrik | gurultu | bozuk_ek | uzun | yeni_sozcuk |
|---|---|---|---|---|---|
| Exact sentence | 0 | 0 | 0 | 0 | 0 |
| Normal form (lowercase, ASCII, no punctuation) | 0 | 0 | 0 | 0 | 0 |
| Number-masked | 0 | 0 | 0 | 0 | 0 |
| Shared place name (field) | 0 | 0 | 0 | 0 | 0 |
| Pilot-training place name in text (including inflected) | 0 | 0 | 0 | 0 | 0 |
| Items using a pilot template | **0** | 1104 (by definition) | 229 (by definition) | 0 (own cores) | 720 (by definition) |
| Within-set duplicates | 0 | 0 | 0 | 0 | 0 |
| 4-gram Jaccard > 0.8 | 2 | 2 | 0 | 0 | 0 |

The 4 sentences above the threshold differ in meaning. "dron fotoğraf çekeceksin" [drone, you will take a photo] and "dron fotoğraf çeksin" [let the drone take a photo] look similar, but they are two different templates. The 2 in the noise set are inherited from the pilot's own test–training proximity.

In the first version, the text scan caught a place name: "kayalık" is derived from "kaya" in the pilot training set. It was replaced with "barınak".

**Zemberek.** In the kalip_ayrik, uzun and yeni_sozcuk sets, the only words that cannot be analyzed are "dron" and "dronun" (not in the dictionary). Word counts are 289, 159 and 351 respectively.

## 5. Examples I found doubtful

These remain in the sets; they should go to a human annotator.

| Example | Set | Doubt |
|---|---|---|
| "Okula inmek zorunda değilsin." [you don't have to land at the school] → `BEKLE` | kalip_ayrik | "Zorunda değilsin" [you don't have to] is not a prohibition; it states a permission. The choice of `BEKLE` is an extension of the "do not start a new movement" principle (01-veri §1.1, negative-command decision); the document has no explicit rule for this case |
| "Tamam, iniş yapma kalkış noktasına dön" | gurultu (`kucuk_noktasiz`) | When the comma is dropped, the scope of the negation becomes harder to read. The meaning does not change, but it is a deliberately hard item |
| "Bence dron on meter çıksın." / "Tamam, iki yüz on derece dn." | gurultu | A letter error can produce a word from another language ("meter") or a lone consonant cluster ("dn"). I did not check these separately |
| "Hadi 15 metree yüksel." | bozuk_ek | "metree" is equidistant from its two originals, but a reader will most likely take it as "metre" with an extra e. 53 of the 229 items in the bozuk_ek set are "metree" or "derecee" (counted); their ambiguity may be low |
| "Tamam, araç eve dönmeün." | bozuk_ek | Some corrupted forms look not like typos but like meaningless letter strings |
| "Unutma, rıhtıma varmadan havada kal." → `BEKLE` | yeni_sozcuk | Inherited from the pilot template z_var: "-mAdAn" + `BEKLE` (also flagged as doubtful in the A1 report) |
| "Lütfen iniş gerçekleştirmeyeceksin." | yeni_sozcuk | Inherited from the pilot negation control template: a future-tense prohibition with "lütfen" [please] |
| "Sinyal güçlü, kamera hazır; dinle, in iskeleye." | uzun | Inversion with a monosyllabic verb ("in iskeleye") happens in speech, but looks harsh in writing |
| "Şimdi kapıya yakın dur." / "Dron, tankın çevresine git." | kalip_ayrik | "kapı" [door/gate] comes from the pilot as a place name; semantically weak for a drone |

## 6. Templates I did not write because their gold is controversial

| Template | Why excluded |
|---|---|
| "-AbIlIr misin? / -AbIlIyor musun?" ("kuleye yaklaşabilir misin / yaklaşabiliyor musun") | The second can be read both as an ability question and as a request |
| "Binanın üstüne çık / çıkma" | "üstüne çık" can mean both flying above the building and landing on the roof |
| "Okulda fotoğraf çek" / "Okulun fotoğrafını çek" | Is the first going to the school and taking a photo, or photographing inside the school; also, the second form is a pilot template |
| "Kuleye git, orada inme" | Is the gold `[YAKLAS]` or `[YAKLAS, BEKLE]`; same in execution, different in text |
| "İnsene / İnsen mi?" | The "-sAn mI" question form is regional and rare |
| "Kuleye varmadan önce fotoğraf çek" | The natural reading assumes the route continues (`[FOTO, YAKLAS]`?); therefore "varmadan önce" was built only with "in" |
| "N saniye arayla fotoğraf çek" | The `adet` field is ambiguous (unbounded or 1) |
| "Saat yönünde N dereceye dön" | Absolute heading and turn direction together; I am not sure of its naturalness in operator language |
| "-mAyAbIlIrsIn" | Permission or possibility; the gold is ambiguous |
| Conditional template in the uzun set | Combinations contradicting the context came out, such as "Hava açık, rüzgâr artarsa in" [the weather is clear, land if the wind picks up] |

## 7. What failed, limitations and what was not verified

- **Category balance of bozuk_ek.** The set has no items from the question category and only 14 items from case. In question pairs the distinction is either in a separate word (mI) or in two words; in most case pairs two words change (suffix + predicate). The single-word rule excludes these.
- **bozuk_ek items are singletons.** They are not pairs; there is only an `a` member per `cift_id`. Pair accuracy is undefined on this set; A2's scorer should measure this set at the item level (reject rate).
- **Noise types are unbalanced.** `kucuk_noktasiz` 140, `soru_isaretsiz` 40 pairs. The no-question-mark type can only be applied to pairs with a question.
- **Within-category distribution in yeni_sozcuk.** Since the number and order templates have no place name, "new verb" was used instead of the "new place" subset in those categories. Some new verbs are under-represented (odaklan 5, kayda başla 5, başlangıç noktasına dön 4). "görevi sürdür" and "kaydı bitir" never came out: in the pilot templates DEVAM and VIDEO_DURDUR occur in only one template.
- **Naturalness.** I generated all the sentences and read them only by sampling; there is no native-speaker approval. Zemberek checks only at the word level.
- **Length of the uzun set.** Length is achieved with context clauses and forms of address; the core command stays short. Long sentences that really contain two actions exist only in the temporal core.
- **The place-name pool is small.** The kalip_ayrik, uzun and bozuk_ek sets use the pilot's 18 test/development place names; these names also occur in the pilot test. In these sets the place names are not new, only disjoint from the pilot training set.
- **Overlap with A3b.** I did not check for collisions with `veri/zor/serbest*.jsonl` (A3b); it was outside the task scope.
