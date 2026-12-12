# A1 raporu: çekim modülü, şablon üretici, pilot veri

Tarih: 9 Aralık 2026. Yazan: A1 işçisi. Bağlam: `docs/tasarim.md`, `docs/parcalar/01-veri.md`.

## 1. Ne yapıldı

| Dosya | İçerik |
|---|---|
| `src/trdronek/cekim.py` | Çekim modülü. Kurallar: ünlü uyumu, ünsüz benzeşmesi (d/t), ünsüz yumuşaması (p/ç/t/k, nk→ng), kaynaştırma (y, n, s), istisna sözlükleri. İnce ek alan sözcükler: saat, terminal, santral, kontrol, ... Yumuşama istisnaları: otopark, anıt, vinç, ... İşlediği biçimler: ad hâl ekleri (yalın, yönelme, belirtme, bulunma, ayrılma, tamlayan), 3. kişi iyelik, sayılar ve ASCII katlama. Fiil ekleri: -mA, geniş zaman ve olumsuzu, -Iyor, -DI, mI (+ 2. kişi), -(y)Abil, -(y)AmA, -mAlI, -sIn, -(y)AlIm, -(y)IncA, -mAdAn, -DIktAn, -sA, -Ar-sA, -mA-(y)AcAk |
| `src/trdronek/sema.py` | Eylem kümesi (15 eylem + `REDDET`), varsayılan değerler ve altın plan doğrulayıcı. A2 de içe aktarabilir; şablon içermez |
| `src/trdronek/uret.py` | Şablon üretici. Önce anlamsal çerçeve seçilir, altın plan ondan kodla çıkar, sonra yüzey cümlesi kurulur. Tohumlu; çıktı §1.3 şemasında JSON Lines |
| `src/trdronek/belge.py` | Belgedeki 32 çift, metinleri ve altınları elle yazılmış hâlde (üreticiyi kullanmaz) |
| `src/trdronek/sizinti.py` | Sızıntı denetim betiği |
| `src/trdronek/zemberek_denetim.py` | Temiz yazılmış her sözcüğü Zemberek'ten geçirir |
| `src/trdronek/istatistik.py` | Bu rapordaki tabloları ve örnekleri üretir |
| `testler/test_cekim.py` | 77 birim testi. Beklenen biçimler elle yazıldı; belgedeki 32 çiftteki her çekimli biçim testlerde var |
| `testler/test_uret.py` | 11 test: yeniden üretilebilirlik, şema, çift kuralları, bölme ayrıklığı, belge çiftleri, sızıntı betiğinin kasıtlı sızıntıyı yakalaması |
| `veri/pilot/` | `egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`, `belge_ciftleri.jsonl`, `uretim_bilgisi.json` (tohum, yer bölmesi, test-özel eşanlamlılar), `sizinti.json`, `zemberek.json` |

Kurulan paketler (yalnız `.venv`): `zemberek-python 0.2.3`, bağımlılıkları (`antlr4-python3-runtime 4.8`, `numpy 2.5.5`), `setuptools 80.10.2`. Sonuncusu gerekiyor, çünkü `zemberek-python` `pkg_resources` istiyor; `setuptools<81` ile kuruldu.

## 2. Nasıl çalıştırılır

```bash
cd /arf/scratch/stakan/mlm
.venv/bin/python -m pytest -q testler/test_cekim.py testler/test_uret.py   # 88 test, ~13 sn
cd src
../.venv/bin/python -m trdronek.uret --cikis ../veri/pilot --tohum 20261209 --cift 2000
../.venv/bin/python -m trdronek.belge ../veri/pilot/belge_ciftleri.jsonl
../.venv/bin/python -m trdronek.sizinti ../veri/pilot            # ~6 sn
../.venv/bin/python -m trdronek.zemberek_denetim ../veri/pilot   # ~9 sn
../.venv/bin/python -m trdronek.istatistik ../veri/pilot
```

**Yeniden üretilebilirlik.** Aynı tohumla iki kez üretilen dosyalar `cmp` ile bayt düzeyinde aynı çıktı; bunu bir test de denetliyor. 1–40 arası tohumların hepsiyle üretim hatasız tamamlanıyor.

## 3. Üretim ve bölme özeti

- **Şablon** = kalıp × biçim. Kalıp, anlamsal çerçeve ve ek karşıtlığıdır; 29 kalıp var, 6'sı denetim kalıbı. Biçim, önek ve sonektir: hitap, "lütfen" ve benzeri. Biçim listelerinde toplam 269 giriş var.
- **Şablon ayrıklığı.** Her şablon tek bir bölümde. Aynı (önek, sonek) her kalıpta aynı bölüme düşer; böylece sayı maskelendiğinde aynı cümle iki bölümde görünemez. Bunu bir sızıntı bulunca ekledim (bkz. §7).
- **Yer adı ayrıklığı.** 58 yer adı dört gruba ayrıldı ve her grup kendi içinde 70/10/20 bölündü. Gruplar: iniş yeri olup olmaması × yumuşama ya da kaynaştırma gerektirip gerektirmemesi. Test bölümünde 12 yer adı var; bunların 6'sı yumuşama ya da kaynaştırma gerektiriyor.
- **Eşanlamlı ayrıklığı.** Her eylemin en az bir eşanlamlısı yalnız testte görülüyor (kon, havalan, uç, geri çekil, resim çek, dur, tırman, ilerle, ...). İki istisna var: `asagi` (alçal) ve `HEDEFE_BAK` (bak). Bunlara doğal bir test-özel eşanlamlı bulamadım; ayrıntı §7'de.
- **Bozulma.** Eğitimde %5 ASCII ve yaklaşık %5 tek harf hatası var. Harf hatası yalnız önek ya da sonek sözcüğüne uygulanır; köke ve ayırıcı eke dokunulmaz. Geliştirme ve test bölümleri temiz.
- **Sayılar.** Sayılar yarı yarıya sözcükle ya da rakamla yazılır; ondalıklar Türkçe virgülle yazılır.

## 4. Ölçülen sayılar

### Kategori başına çift sayısı (denetim çifti parantezde)

| Kategori | egitim | gelistirme | test | Toplam |
|---|---|---|---|---|
| olumsuzluk | 234 (23) | 33 (3) | 67 (7) | 334 (33) |
| hal | 234 (23) | 33 (3) | 67 (7) | 334 (33) |
| kip | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| zaman_kosul | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| soru | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| sayi_olcu | 233 (23) | 33 (3) | 67 (7) | 333 (33) |
| **Toplam** | 1400 | 198 | 402 | 2000 |

### Benzersiz cümle, şablon, güvenlik-kritik oranı

| Bölüm | Öğe | Benzersiz cümle | Şablon | Kalıp | Kritik çift (tümü) | Kritik (denetim hariç) |
|---|---|---|---|---|---|---|
| egitim | 2800 | 2800 | 179 | 29 | 927/1400 = 66.2% | 927/1262 = 73.5% |
| gelistirme | 396 | 396 | 29 | 29 | 128/198 = 64.6% | 128/180 = 71.1% |
| test | 804 | 804 | 53 | 29 | 267/402 = 66.4% | 267/360 = 74.2% |
| toplam | 4000 | 4000 | 261 | | | |

### Kategori başına şablon sayısı (eğitim/geliştirme/test)

- olumsuzluk: 38/5/10; kritik oranı (denetim hariç) 62.1%
- hal: 29/5/10; kritik oranı (denetim hariç) 100.0%
- kip: 33/5/10; kritik oranı (denetim hariç) 70.3%
- zaman_kosul: 26/5/10; kritik oranı (denetim hariç) 64.7%
- soru: 25/5/5; kritik oranı (denetim hariç) 72.0%
- sayi_olcu: 28/4/8; kritik oranı (denetim hariç) 71.0%

### Diğer dağılımlar (bütün öğeler)

- zorluk: {1: 452, 2: 2316, 3: 1232}
- yazım: {'temiz': 3748, 'hata': 82, 'ascii': 170}
- fark türü (çift): {'tek_ek': 1546, 'kapsam': 76, 'ek_yuklem': 236, 'yazim': 33, 'birim_sozcugu': 109}
- adım sayısı: {0: 474, 1: 3015, 2: 511} (0 = REDDET)
- eylem/ret dağılımı: {'BEKLE': 885, 'YAKLAS': 616, 'HAREKET': 587, 'IN': 503, 'FOTO': 465, 'UZAKLAS': 249, 'REDDET:teyit': 187, 'EVE_DON': 172, 'HEDEFE_BAK': 147, 'KALK': 125, 'REDDET:soru': 113, 'IRTIFA': 104, 'REDDET:kapsam_disi': 87, 'REDDET:eksik_arguman': 87, 'DON': 87, 'VIDEO_BASLAT': 66, 'HIZ': 14, 'VIDEO_DURDUR': 9, 'DEVAM': 8}

### Rastgele 40 örnek (tohum 1; kategori başına 6–7, üç bölümden)

| # | Bölüm | Şablon | Cümle | Altın |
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


## 5. Sızıntı denetimi (`veri/pilot/sizinti.json`)

| Denetim | eğitim–test | geliştirme–test | eğitim–geliştirme |
|---|---|---|---|
| Birebir cümle örtüşmesi | 0 | 0 | 0 |
| Küçük harf, noktalamasız, ASCII katlanmış örtüşme | 0 | 0 | — |
| Sayı maskeli (`<SAYI>`) örtüşme | 0 | 0 | — |
| Ortak şablon kimliği | 0 | 0 | 0 |
| Ortak yer adı (alan) | 0 | 0 | 0 |
| Testte, diğer bölüme özgü bir yer adının çekimli biçimi (metin taraması) | 0 | 0 | — |
| Test-özel eşanlamlının diğer bölümde geçmesi | 0 | 0 | — |
| Karakter 4-gram Jaccard > 0,8 olan cümle çifti | 3 | 0 | — |
| Bölümlere bölünmüş çift | 0 (bütün küme) | | |

Jaccard eşiğini aşan 3 çift, önekin sona taşındığı ya da önek eklenen aynı çekirdek cümlelerdir: "Tamam, hızını saniyede <SAYI> metreye ayarla" ile "Hızını saniyede <SAYI> metreye ayarla", ve "İniş yapınca video kaydını başlat lütfen" ile "Lütfen iniş yapınca video kaydını başlat". Ek ayrımını sızdırmıyorlar, ama gösteriyorlar ki şablon ayrıklığı yalnız önek ve sonek düzeyinde; bkz. §7.

**Belge çiftleri ve pilot küme.** `belge_ciftleri.jsonl` içindeki 23 cümle, üreticinin eğitim bölümünde de birebir geçiyor ("İnebilirsin.", "Rüzgâr arttı, in.", "Kalkalım mı?" ve benzerleri). Bu iki sonuç doğuruyor:
- Bu 23 cümlenin 23'ünde, elle yazılan altın ile üreticinin altını aynı çıktı. Belge ile üretici arasında bağımsız bir tutarlılık denetimi bu.
- Belge çiftleri eğitimden ayrık değil. A2'nin kuralları bu çiftlerle geliştirmesi sorun değil, ama bir model bu çiftlerde ölçülürse sonuç ezber içerir.

## 6. Zemberek denetimi (`veri/pilot/zemberek.json`)

`zemberek-python 0.2.3` sorunsuz kuruldu (Java gerekmedi). Temiz yazılmış bütün öğelerdeki (pilot ve belge) 587 benzersiz sözcük çözümleyiciden geçirildi. **Çözümlenemeyen tek sözcük "dron".** Zemberek sözlüğünde yok; sözcük biçim olarak yanlış değil. "dron"un TDK sözlüğünde olup olmadığını denetlemedim. Çözümleyicinin yanlış biçimi gerçekten reddettiğini elle denedim: "direke" (doğrusu "direğe") 0 çözümleme aldı; "direğe", "inmemelisin", "kalkamazsın", "terminale", "vince" doğru çözümlendi.

**Sınır.** Zemberek her sözcüğü ayrı ayrı çözümler; sözcüğün o tümcede anlamlı ve doğal olup olmadığını denetlemez. Örneğin "antenden fotoğrafla" iki geçerli sözcükten oluşur. Doğallık denetimi insan işaretçiye kalıyor (§1.4.4).

## 7. Başarısız olanlar, düzeltilenler ve kuşkulu örnekler

**Geliştirme sırasında çıkan ve düzeltilen hatalar:**
- Sayı maskeli 3 cümle eğitim ve testte birlikte çıkıyordu ("Lütfen <SAYI> metre alçal"). Neden: aynı önek iki ayrı biçim listesinde iki farklı bölüme atanmıştı. Çözüm: (önek, sonek) bölmesi bütün listeler için tek yapıldı.
- İlk sürümde sınırlı yer adıyla geliştirme bölümü benzersiz çift üretemedi. Hâl kategorisine ikinci bir denetim kalıbı eklendi ("Kuleyi fotoğrafla" / "Kulenin fotoğrafını çek", ikisinin altını aynı).
- Sayı yazımı denetim kalıbı `denetim_cifti` bayrağını koymuyordu. Bunu test yakaladı ve düzeltildi.
- Örnekleri gözden geçirirken düzeltilenler:
  - "Sekiz metre çık sakın.": olumlu fiille "sakın" kullanılmış, biçim kaldırıldı.
  - "Kondun mu lütfen?": durum sorusuna "lütfen" eklenmiş, biçim kaldırıldı.
  - "Acaba kalkalım.": soru eki olmadan "acaba" kullanılmış, biçim kaldırıldı.
  - "kon" yer adı olmadan kullanılıyordu; yer adı yoksa artık "yere kon" yazılıyor.
  - İniş hedefi olarak vinç, çit, anten gibi yerler seçiliyordu; artık yalnız 18 iniş yeri arasından seçiliyor.

**Kuşkulu bulduğum örnekler** (düzeltilmedi; insan işaretçiye gitmeli):

| Örnek | Kuşku |
|---|---|
| "Lütfen fotoğraf çekmeyeceksin." | "lütfen" ile gelecek zamanlı olumsuz yasak birlikte tuhaf. Denetim kalıbı, olumsuzluk kalıplarıyla aynı biçim listesini paylaştığı için çıkıyor |
| "Hayır, ambara git." / "Hayır, şantiyeye in." | "Hayır," öneki olumlu üyede de var. Düzeltme anlamında doğal sayılabilir, ama olumsuzluk sözcüğü olarak çeldirici |
| "Abi antenden fotoğrafla." | Belgedeki H4-B kuşkusunun genelleşmiş hâli: ayrılma hâli ile "fotoğrafla" birçok yerde anlamca zorlanıyor |
| "Havuza varmadan bekle." | "-mAdAn" için "-meksizin" okumasına göre altın `BEKLE`. Doğal okuma "varmadan önce bekle" olabilir; o zaman plan belirsiz |
| "Lütfen otoparka varmadan in." | Belgedeki Z2-B kararı; iniş yeri belirsiz |
| "Yüz seksen derece dön." → `REDDET(eksik_arguman)` | 180°'de yön fark etmez. Bu kalıp 180'i de reddediyor; 180 için reddin gerekçesi zayıf |
| "Bu arada dron camiye gitmeli." | Önekler ("bu arada", "anlaşıldı") buyrukla anlamca gevşek bağlanıyor |
| "Hadi kamyonda iniş yap." | Kamyon üstüne iniş, iniş yeri listesinde. Anlamca sınırda |
| "Tamam, durma, fotoğraf çek." | "durma" burada "durmadan devam et" demek; altın `FOTO`. Doğru ama olumsuzluk çeldiricisi olarak zor |
| "Dron, yere konmasan iyi olur." | "kon" ve "yere kon" yalnız testte. İniş için "konmak" kuş ve uçak dilinden geliyor; dron için doğallığı denetlenmeli |

**Belgeyle ilgili bir tutarsızlık.** `01-veri.md` §1.2.7, "kalan 29 anlam ayrımlı çiftin 25'i K işaretli" diyor. Tablolardaki K işaretlerini saydığımda 26 çıkıyor (O1–O4, O6, H1–H4, K1–K5, Z1–Z6, S1–S3, N1, N2, N4); denetim çifti S5 de K işaretli olunca toplam 27 ediyor. `belge_ciftleri.jsonl` tablolardaki işaretleri izliyor. Üreticide ise denetim çiftleri hiçbir zaman kritik sayılmıyor. Bu iki kural birbirini tutmuyor; hangisinin geçerli olacağına karar verilmeli.

## 8. Doğrulanmayanlar ve bilinen sınırlar

- **Şablon ayrıklığı sığ.** Test şablonları eğitimdekilerden yalnız önek ve sonekle ayrılıyor; 29 kalıbın (çekirdek yapıların) hepsi üç bölümde de var. Gerçek genelleme ölçümünü yer adı ve eşanlamlı ayrıklığı taşıyor. Kural tabanlı bir çözümleyici (risk 1) sentetik testi büyük olasılıkla bu yüzden kolay çözecek. Kalıp düzeyinde ayrıklık istenirse kategori başına daha çok kalıp yazmak gerekir.
- **Pilot test küçük.** Kategori başına 67 çift; bu boyuttaki güven aralıkları geniştir. Tam testteki 300 çift üretilmedi.
- **Doğallık denetlenmedi.** Türkçe doğallığı yalnız benim taramamla ve Zemberek'in sözcük düzeyindeki denetimiyle sınandı; anadili konuşur onayı yok.
- **Ölçek denenmedi.** 2000 çiftten büyük ölçekte benzersiz cümle kapasitesi ölçülmedi. Yer adı az olan bölümlerde (geliştirme: 6 yer) sınıra yaklaşılabilir.
- **Eksik test-özel eşanlamlılar.** `asagi` (alçal) ve `HEDEFE_BAK` (bak) için yok. "in" sözcüğü ayrıca HAREKET aşağı anlamına da geldiği için ("iki metre in") kullanılmadı.
- **Kapsanmayanlar.** `HIZ`, `DEVAM`, `VIDEO_DURDUR` çok az temsil ediliyor (14, 8, 9 öğe). `celiski` ve `anlasilmadi` ret nedenleri pilotta hiç yok; OOD ve bozuk ek kümeleri bu aşamanın dışında.
- **A2'nin görebileceği örnekler.** Bu raporda §4 sonunda ve §7'de üretilmiş cümle örnekleri var; görev bunları istiyor. A2 işçisi `docs/raporlar/` altını okursa birkaç biçimi görür. Şablon listesi ve kalıp kodu `docs/` altına kopyalanmadı.
