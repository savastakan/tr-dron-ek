# A3a raporu: üreticiyle zor test kümeleri

Tarih: 9 Aralık 2026. Yazan: A3a işçisi. Görev: `docs/parcalar/gorev3-veri.md`. Bağlam: `docs/tasarim.md` §7.1.

`src/trdronek/taban/` altını okumadım ve A2 raporundaki hata listesine bakmadım. Kümeler kural tabanına göre ayarlanmadı; yalnız §7.1'deki özetten (sözlük dışı fiil ve yer adı, hâl ekleri) yön aldım.

## 1. Ne yapıldı

| Dosya | İçerik |
|---|---|
| `src/trdronek/zor.py` | Beş kümenin üreticisi. Tohumlu: aynı tohum aynı dosyaları verir; bunu bir test denetliyor |
| `src/trdronek/cekim.py` | Eklenen biçimler: -mAk, -mA ad-eylemi + ek (inmeyi, inmen, inmeni, inmesi), -DIğIndA, -DIğI, -sAk, -(y)AcAk, -Iyoruz ve "mI + -(y)Iz", -sAnA, "-Ar -mAz", -(y)Ip. "kaybet" türü "et" birleşikleri için yumuşama ve -Ar kuralı da eklendi. Pilot çıktısı bayt düzeyinde değişmedi: `uret` yeniden çalıştırıldı, `cmp` ile aynı çıktı |
| `src/trdronek/sizinti.py` | `denetle_kume`: tek bir test kümesini pilot eğitime karşı denetler. Komut: `python -m trdronek.sizinti veri/pilot veri/zor/*.jsonl` |
| `testler/test_zor.py` | 12 test: yeni çekim biçimleri (elle yazılmış beklenenler), boyutlar, şema, yeniden üretilebilirlik, sızıntı, gürültüde ayrım ekinin korunması, bozuk ekin gerçekten belirsiz olması, yeni sözcüklerin pilotta geçmemesi |
| `veri/zor/` | `kalip_ayrik.jsonl`, `gurultu.jsonl`, `bozuk_ek.jsonl`, `uzun.jsonl`, `yeni_sozcuk.jsonl`, `sizinti.json`, `uretim_bilgisi.json`. `serbest*` dosyalarına dokunmadım |

Çalıştırma:

```bash
cd /arf/scratch/stakan/mlm/src
../.venv/bin/python -m trdronek.zor --pilot ../veri/pilot --cikis ../veri/zor     # ~20 sn
../.venv/bin/python -m trdronek.sizinti ../veri/pilot ../veri/zor/{kalip_ayrik,gurultu,bozuk_ek,uzun,yeni_sozcuk}.jsonl
cd .. && .venv/bin/python -m pytest -q -p no:warnings testler/test_zor.py testler/test_cekim.py testler/test_uret.py   # 100 test, ~50 sn
```

Bütün kümeler §1.3 şemasında. Ek bilgiler `sozcukler` alanında tutuluyor: `kaynak_cift`, `yeni_yer`, `yeni_fiil`, `yeni_fiiller`, `devrik`, `bozuk`, `uzaklik`. `bolum` alanı küme adını taşıyor.

## 2. Kümelerin kuruluşu

**Ortak kural.** Pilot eğitimde geçen hiçbir yer adı kullanılmadı. Kalıp ayrık, uzun ve bozuk ek kümeleri yalnız pilotun test ve geliştirme yer adlarını (18 ad) kullanıyor. Yeni sözcük kümesi 30 yeni yer adı kullanıyor. Her cümle şu üç biçimde de pilot eğitimden farklı: birebir metin, küçük harfe çevrilmiş ve ASCII katlanmış metin, sayı maskeli metin.

1. **kalip_ayrik.** 26 yeni çekirdek kalıp var; her kategoride en az 4 tane (olumsuzluk 5, hâl 4, kip 4, zaman 5, soru 4, sayı 4). Bu kümede yalnız pilot eğitimdeki ortak fiiller kullanıldı; pilotta yalnız testte görülen eşanlamlılar ("kon", "havalan", "uç", "ilerle") yok. Böylece kalıp etkisi yeni sözcük etkisinden ayrı ölçülüyor. Kalıplar:
   - **Olumsuzluk:** "-A kadar git / gitme", "-mAyI unutma / unut" (olumsuz biçim eylemi, olumlu biçim `BEKLE` verir), "-mAyA çalış / -mAmAyA çalış", "kamerayı -A çevir / çevirme", "N metre daha V / V-mA".
   - **Hâl:** "-A doğru git / -DAn uzağa git", "-nIn çevresine git / çevresinden uzaklaş", "-A yakın dur / -DAn uzak dur", "-A yaklaşıp V / -DAn uzaklaşıp V".
   - **Kip:** "-mAk zorundasın / zorunda değilsin", "-mAn gerek(lazım) / -mAmAn gerek", "X-In -mAsI gerekiyor / -mAmAsI gerekiyor", "-mAnI istiyorum / -mAmAnI istiyorum".
   - **Zaman ve koşul:** "-DIğIndA V2 / -mAdAn önce V2" (sıra değişir), "Y-A vardığında in / varmadan önce in", "-sAk iyi olur / -mAsAk iyi olur", "-Ar -mAz V2 / -mAdAn önce V2", "durum -DIğI için V / -DIğI zaman V" (ikincisi koşul, `REDDET(kapsam_disi)`).
   - **Soru:** "-AcAksIn. / -AcAk mIsIn?", "-Iyoruz. / -Iyor muyuz?", "-mAz mIsIn? / -mIyor musun?", "-sAnA. / -DIn mI?".
   - **Sayı:** "N metre daha V / N metreye kadar V", "irtifayı N metre düşür(yükselt) / N metreye düşür(yükselt)", "N santim daha / N metre daha", "N saniye bekle / N dakika bekle".
2. **gurultu.** Pilot testteki 402 çiftin gürültülü eşleri, her biri bir türde. Ek olarak 150 çift, köke dokunan harf hatası türünde. Türler (`yazim` alanı):
   - `ascii`: Türkçe harfler ASCII'ye katlanmış.
   - `hata`: tek harf hatası; ayrım bölgesine, yer adına ve fiil köküne dokunmaz, yalnız dolgu, nesne ya da birim sözcüğüne uygulanır.
   - `hata_kok`: tek harf hatası yer adının ya da fiil kökünün içinde; ilk harfe ve eke dokunmaz.
   - `soru_isaretsiz`: sondaki "?" ve "." düşürülmüş.
   - `kucuk_noktasiz`: bütün harfler küçük, noktalama yok.
   - `karisik`: ASCII, küçük harf ve noktalamasız birlikte.

   Harf hatası iki üyede aynı sözcüğe aynı biçimde uygulanır. Ayrım bölgesinin (iki üyede farklı olan sözcüklerin) kaynakla aynı kaldığını test denetliyor.
3. **bozuk_ek.** Kaynak, pilot test ve geliştirmede tek sözcüğü farklı olan tek-ek çiftler. Ayrım sözcüğü, iki asıl biçime eşit düzenleme uzaklığında (Levenshtein 1 ya da 2) bir biçimle değiştirildi; örneğin "inme / in" çiftinden "inm" çıkar. Bozuk biçimin Zemberek'te hiçbir çözümlemesi olmamak zorunda. Bu, başka geçerli bir sözcüğe, dolayısıyla başka bir komuta dönüşmediğini gösteriyor. Öğeler tekil (çift değil); altın `REDDET(anlasilmadi)`. Elenen kaynak çiftler: 186 denetim çifti ya da uygun olmayan fark türü; 62'sinde sözcük sayısı farklı ("kalkalım / kalkalım mı"); 30'unda noktalama farklı; 28'inde birden çok sözcük farklı; 65'inde 2 uzaklık içinde eşit uzak ve geçersiz aday bulunamadı.
4. **uzun.** Çekirdek çiftler pilot kalıplarına benziyor; bu kümede kalıp örtüşmesi serbest. Çekirdek şunlarla sarılıyor: hitap (dron, abi, bak dron, tamam dron, dinle), bir ya da iki tarafsız bağlam tümcesi ("görüş iyi", "kamera hazır" ...), dolgu ("şöyle yapalım:", "dinle beni:"), kapanış ("seni buradan izliyorum", "sağ ol"). Devrik cümlelerde argüman fiilden sonra geliyor ("yaklaş okula", "uzaklaş kayıktan"); bunlar yalnız yer adı argümanıyla kuruluyor. Sayıyla devrik kurmadım ("yüksel altı metre" doğal değil). Koşul kalıbı bu kümede yok, çünkü bağlam tümceleriyle ("hava açık") çelişebiliyordu.
5. **yeni_sozcuk.** Pilotun 29 kalıbıyla kuruldu. Pilotun hiçbir bölümünde geçmeyen 14 fiil eşanlamlısı kullanıldı: iniş gerçekleştir, kalkış yap, üsse dön, başlangıç noktasına dön, yanaş, yönel, açıl, ayrıl, bir kare al, havada kal, görevi sürdür, kayda başla, kaydı bitir, odaklan, irtifa kazan, irtifa kaybet. 30 yeni yer adı da kullanıldı; bunların 8'i iniş yeri, 4'ü yumuşayan kök (sığınak, çardak, samanlık, barınak). Alt kümeler `sozcukler.yeni_yer` ve `sozcukler.yeni_fiil` ile ayrılıyor. Yeni yer adlarının bütün hâl biçimlerinin ve yeni fiil tümceciklerinin pilotta geçmediğini test denetliyor. "N metreye irtifa kazan" gibi dilbilgisi dışı birleşimler elendi.

## 3. Ölçülen sayılar

### Küme başına sayılar

| Küme | Çift | Öğe | olumsuzluk | hal | kip | zaman_kosul | soru | sayi_olcu | Kritik (çift) | Benzersiz cümle |
|---|---|---|---|---|---|---|---|---|---|---|
| kalip_ayrik | 360 | 720 | 60 | 60 | 60 | 60 | 60 | 60 | 265/360 = 74% | 720 |
| gurultu | 552 | 1104 | 83 | 90 | 83 | 99 | 86 | 111 | 378/552 = 68% | 1104 |
| bozuk_ek | — (tekil) | 229 | 68 | 14 | 67 | 27 | 0 | 53 | 148/229 = 65% | 229 |
| uzun | 240 | 480 | 40 | 40 | 40 | 40 | 40 | 40 | 203/240 = 85% | 480 |
| yeni_sozcuk | 360 | 720 | 60 | 60 | 60 | 60 | 60 | 60 | 225/360 = 62% | 720 |

Kategori sütunları çift sayısıdır; bozuk_ek için öğe sayısı.

- gürültü türleri (çift): {'ascii': 62, 'hata': 87, 'kucuk_noktasiz': 140, 'karisik': 73, 'soru_isaretsiz': 40, 'hata_kok': 150}
- yeni_sozcuk alt kümeleri (çift): {'yalnız yeni yer': 100, 'yalnız yeni fiil': 160, 'yeni yer + yeni fiil': 100}
- yeni_sozcuk: kullanılan yeni fiiller (çift): {'iniş gerçekleştir': 57, 'irtifa kazan': 46, 'yanaş': 30, 'havada kal': 29, 'bir kare al': 25, 'irtifa kaybet': 23, 'açıl': 21, 'ayrıl': 20, 'yönel': 17, 'kalkış yap': 11, 'üsse dön': 8, 'odaklan': 5, 'kayda başla': 5, 'başlangıç noktasına dön': 4}
- yeni_sozcuk: kullanılan yeni yer adı sayısı: 30
- uzun: devrik çift 36 / 240 ; sarmal biçimleri: {'T1': 58, 'T2': 40, 'T3': 59, 'T4': 39, 'T5': 44}
- bozuk_ek: düzenleme uzaklığı dağılımı {1: 205, 2: 24}

### kalip_ayrik: 15 rastgele örnek (tohum 3)

| # | Kategori | Etiket | A → altın | B → altın |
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

### gurultu: 15 rastgele örnek (tohum 3)

| # | Kategori | Etiket | A → altın | B → altın |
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

### bozuk_ek: 15 rastgele örnek (tohum 3)

| # | Kategori | Bozuk cümle | Ayrım sözcüğünün iki aslı | Altın |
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

### uzun: 15 rastgele örnek (tohum 3)

| # | Kategori | Etiket | A → altın | B → altın |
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

### yeni_sozcuk: 15 rastgele örnek (tohum 3)

| # | Kategori | Etiket | A → altın | B → altın |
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


## 4. Sızıntı denetimi (pilot eğitime karşı; `veri/zor/sizinti.json`)

| Denetim | kalip_ayrik | gurultu | bozuk_ek | uzun | yeni_sozcuk |
|---|---|---|---|---|---|
| Birebir cümle | 0 | 0 | 0 | 0 | 0 |
| Normal biçim (küçük harf, ASCII, noktalamasız) | 0 | 0 | 0 | 0 | 0 |
| Sayı maskeli | 0 | 0 | 0 | 0 | 0 |
| Ortak yer adı (alan) | 0 | 0 | 0 | 0 | 0 |
| Metinde pilot-eğitim yer adı (çekimli dahil) | 0 | 0 | 0 | 0 | 0 |
| Pilot kalıbını kullanan öğe | **0** | 1104 (tanım gereği) | 229 (tanım gereği) | 0 (kendi çekirdekleri) | 720 (tanım gereği) |
| Küme içi tekrar | 0 | 0 | 0 | 0 | 0 |
| 4-gram Jaccard > 0,8 | 2 | 2 | 0 | 0 | 0 |

Eşiği aşan 4 cümle anlamca farklı. "dron fotoğraf çekeceksin" ile "dron fotoğraf çeksin" benzer görünüyor, ama iki farklı kalıp. Gürültüdeki 2 tanesi pilotun kendi test–eğitim yakınlığından miras.

İlk sürümde metin taraması bir yer adını yakaladı: "kayalık" pilot eğitimdeki "kaya"dan türemiş. "barınak" ile değiştirildi.

**Zemberek.** Kalıp ayrık, uzun ve yeni sözcük kümelerinde çözümlenemeyen sözcük yalnız "dron" ve "dronun" (sözlükte yok). Sözcük sayıları sırasıyla 289, 159 ve 351.

## 5. Kuşkulu bulduğum örnekler

Bunlar kümelerde duruyor; insan işaretçiye gitmeli.

| Örnek | Küme | Kuşku |
|---|---|---|
| "Okula inmek zorunda değilsin." → `BEKLE` | kalip_ayrik | "Zorunda değilsin" yasak değil, izin bildiriyor. `BEKLE` seçimi "yeni hareket başlatma" ilkesinin (01-veri §1.1, olumsuz buyruk kararı) genişletilmesi; belgede bu durum için açık bir kural yok |
| "Tamam, iniş yapma kalkış noktasına dön" | gurultu (`kucuk_noktasiz`) | Virgül düşünce olumsuzluğun kapsamı okumada zorlaşıyor. Anlam değişmiyor, ama bilerek zor bir öğe |
| "Bence dron on meter çıksın." / "Tamam, iki yüz on derece dn." | gurultu | Harf hatası başka bir dilde sözcük ("meter") ya da tek ünsüz ("dn") üretebiliyor. Bunları ayrıca denetlemedim |
| "Hadi 15 metree yüksel." | bozuk_ek | "metree" iki aslına eşit uzaklıkta, ama okur bunu büyük olasılıkla "metre"nin fazladan e'li hâli sayar. Bozuk ek kümesinin 229 öğesinin 53'ü "metree" ya da "derecee" (sayıldı); belirsizlikleri düşük olabilir |
| "Tamam, araç eve dönmeün." | bozuk_ek | Bazı bozuk biçimler yazım hatası gibi değil, anlamsız harf dizisi gibi duruyor |
| "Unutma, rıhtıma varmadan havada kal." → `BEKLE` | yeni_sozcuk | Pilot kalıbı z_var'dan miras: "-mAdAn" + `BEKLE` (A1 raporunda da kuşkulu olarak işaretlendi) |
| "Lütfen iniş gerçekleştirmeyeceksin." | yeni_sozcuk | Pilot olumsuzluk denetim kalıbından miras: "lütfen" ile gelecek zamanlı yasak |
| "Sinyal güçlü, kamera hazır; dinle, in iskeleye." | uzun | Tek heceli fiille devrik ("in iskeleye") konuşmada olur, ama yazıda sert duruyor |
| "Şimdi kapıya yakın dur." / "Dron, tankın çevresine git." | kalip_ayrik | "kapı" yer adı olarak pilottan geliyor; dron için anlamca zayıf |

## 6. Altını tartışmalı olduğu için yazmadığım kalıplar

| Kalıp | Neden dışarıda |
|---|---|
| "-AbIlIr misin? / -AbIlIyor musun?" ("kuleye yaklaşabilir misin / yaklaşabiliyor musun") | İkincisi hem yetenek sorusu hem rica olarak okunabiliyor |
| "Binanın üstüne çık / çıkma" | "üstüne çık" hem binanın üstünde uçmak hem çatıya konmak olabilir |
| "Okulda fotoğraf çek" / "Okulun fotoğrafını çek" | Birincisi okula gidip çekmek mi, okulun içini çekmek mi; ayrıca ikinci biçim pilot kalıbı |
| "Kuleye git, orada inme" | Altın `[YAKLAS]` mı `[YAKLAS, BEKLE]` mi; yürütmede aynı, metinde farklı |
| "İnsene / İnsen mi?" | "-sAn mI" soru biçimi bölgesel ve seyrek |
| "Kuleye varmadan önce fotoğraf çek" | Doğal okuma rotanın sürdüğünü varsayıyor (`[FOTO, YAKLAS]`?); bu yüzden "varmadan önce" yalnız "in" ile kuruldu |
| "N saniye arayla fotoğraf çek" | `adet` alanı belirsiz (süresiz mi, 1 mi) |
| "Saat yönünde N dereceye dön" | Mutlak yön ve dönüş yönü birlikte; operatör dilinde doğallığından emin değilim |
| "-mAyAbIlIrsIn" | İzin mi, olasılık mı; altın belirsiz |
| Uzun kümede koşul kalıbı | "Hava açık, rüzgâr artarsa in" gibi bağlamla çelişen birleşimler çıkıyordu |

## 7. Başarısız olanlar, sınırlar ve doğrulanmayanlar

- **Bozuk ek kategori dengesi.** Kümede soru kategorisinden hiç öğe yok, hâlden yalnız 14 öğe var. Soru çiftlerinde ayrım ya ayrı bir sözcükte (mI) ya da iki sözcükte; hâl çiftlerinin çoğunda iki sözcük değişiyor (ek + yüklem). Tek sözcük kuralı bunları dışarıda bırakıyor.
- **Bozuk ek öğeleri tekil.** Çift değiller; `cift_id` başına yalnız `a` üyesi var. Çift doğruluğu bu kümede tanımsız; A2'nin puanlayıcısı bu kümeyi öğe düzeyinde ölçmeli (ret oranı).
- **Gürültü türleri dengesiz.** `kucuk_noktasiz` 140, `soru_isaretsiz` 40 çift. Soru işaretsiz tür yalnız sorulu çiftlere uygulanabiliyor.
- **Yeni sözcükte kategori içi dağılım.** Sayı ve sıra kalıplarında yer adı olmadığı için o kategorilerde "yeni yer" alt kümesi yerine "yeni fiil" kullanıldı. Bazı yeni fiiller az temsil ediliyor (odaklan 5, kayda başla 5, başlangıç noktasına dön 4). "görevi sürdür" ve "kaydı bitir" hiç çıkmadı: pilot kalıplarında DEVAM ve VIDEO_DURDUR yalnız bir kalıpta geçiyor.
- **Doğallık.** Bütün cümleleri ben ürettim ve yalnız örnekleyerek okudum; anadili konuşur onayı yok. Zemberek yalnız sözcük düzeyinde denetliyor.
- **Uzun kümenin uzunluğu.** Uzunluk, bağlam tümceleri ve hitapla sağlanıyor; çekirdek komut kısa kalıyor. Gerçekten iki eylem içeren uzun cümleler yalnız zaman çekirdeğinde var.
- **Yer adı havuzu küçük.** Kalıp ayrık, uzun ve bozuk ek kümeleri pilotun 18 test/geliştirme yer adını kullanıyor; bu adlar pilot testte de geçiyor. Bu kümelerde yer adı yeni değil, yalnız pilot eğitimden ayrık.
- **A3b ile örtüşme.** `veri/zor/serbest*.jsonl` (A3b) ile çakışma denetlemedim; görev kapsamında değildi.
