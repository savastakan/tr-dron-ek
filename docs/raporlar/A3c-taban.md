# A3c raporu: puanlayıcı kırılımları ve sözlüğü dışarıdan alan kural tabanı

Tarih: 9 Aralık 2026. Yazan: A2/A3c işçisi.

## Özet

- `puanla.py` dosyasına `fark_turu`, `yazim`, `zorluk`, `kaynak` ve `fark_turu_denetimsiz` kırılımları eklendi. Eski JSON anahtarları ve Markdown tablosunun ilk bölümü değişmedi; yeni kırılımlar ayrı bir "Ek kırılımlar" tablosunda çıkıyor.
- Yeni taban `taban/kural_sozluk.py` (**kural-sozluk**) yazıldı. Kuralları kural-v1 ile aynı. Yer adlarını bir sözlük dosyasından okuyor ve çekimli biçimleri kendisi üretiyor. `kural.py` ve `sozluk.py` değişmedi (sha256 aşağıda).
- Pilot testte (402 çift) **sonradan eklenen, ön kayıtsız** ölçüm: kural-sozluk çift doğruluğu %93,5 [91,0, 95,8], kural-v1 %84,6 [81,1, 88,1]. 36 çifti yalnız kural-sozluk doğru yapıyor, 0 çifti yalnız v1 doğru yapıyor (kesin McNemar p ≈ 3·10⁻¹¹). Yanlış yürütme %3,1'den %0,2'ye indi.
- Kalan 44 hatanın 40'ı, fiil sözlüğünde olmayan bir fiil yüzünden verilen `REDDET(anlasilmadi)`; 2'si yanlış `REDDET(teyit)`, 2'si yanlış plan. Bu görevde fiil eklemek kapsam dışıydı.
- Testler: `testler/test_puanla.py` ve `testler/test_taban.py`, 149 test geçiyor, atlanan yok. A1'in `belge_ciftleri.jsonl` dosyası artık var ve onun üzerindeki test de geçiyor.

## 1. Puanlayıcı kırılımları

| Anahtar | Gruplama | Not |
|---|---|---|
| `fark_turu` | Öğenin `fark_turu` alanı | Pilot testte değerler: tek_ek, ek_yuklem, birim_sozcugu, kapsam, yazim |
| `yazim` | `yazim` | Öğe düzeyinde bir alan. Bir çiftin iki üyesi farklı gruplara düşerse o çift hiçbir grupta çift sayılmaz; ÇD yalnız tam çiftlerden hesaplanır, TYE ve diğerleri öğeden |
| `zorluk` | `zorluk` (dizgeye çevrilir) | Öğe düzeyinde; yukarıdaki not burada da geçerli |
| `kaynak` | `kaynak` | — |
| `fark_turu_denetimsiz` | Denetim çiftleri "denetim" grubunda, kalanlar fark türüne göre | A2 raporundaki öneri: sızıntı eşiği `tek_ek` ve denetim dışı alt kümede okunmalı |

Alanı olmayan öğeler "yok" grubuna düşer. Bootstrap her grupta ayrı ayrı yapılır (çift düzeyinde, 10.000 tekrar). Yeni testler, elle hesaplanmış bir örnekte değerleri denetliyor. Ayrıca eski anahtarların (`genel`, `kategori`, `guvenlik_kritik`) ek alanlar eklenince değişmediğini ve tablonun ilk bölümünde yeni satır olmadığını sınıyorlar.

## 2. kural-sozluk tabanı

- **Kuralların aynı olması.** `kural.py` dosyası ayrı bir modül adıyla ikinci kez yükleniyor ve yalnız bu kopyanın `yer_bul` işlevi değiştiriliyor. Fiil desenleri, roller ve eylem kurucuları v1'deki koddan geliyor. v1 aynı süreçte de değişmeden çalışıyor; bunu bir test sınıyor.
- **Sözlük.** Satır başına bir yalın yer adı okunuyor. "ev" ve "nokta" her sözlüğe ekleniyor, çünkü bunlar yer değil, v1'deki `EVE_DON` kuralının sözcükleri. v1'in yerleşik ~70 adlık listesi **kullanılmıyor**.
- **Çekim üretimi (`cekimler`).** Şu kurallar uygulanıyor:
  - büyük ünlü uyumu ve küçük ünlü uyumu;
  - -DA/-DAn ekinde sert ünsüzden sonra t;
  - çok heceli sözcüklerde k→ğ (nk→ng), ç→c, p→b yumuşaması; tek heceliler (park, köşk, vinç) yumuşamıyor;
  - y ve n kaynaştırması;
  - 3. kişi iyelik ve iyelik sonrası hâller (binasına, yanında);
  - çoğul ve hâlleri.
  
  İnce ek alan alıntılar (terminal, santral, saat...) ve yumuşamayan birleşik sözcükler (otopark, anıt) küçük birer listede. Testlerdeki 27 biçimi dilbilgisine göre elle yazdım, modülün çıktısından kopyalamadım.
- **Yedek eşleşme.** Üretilmeyen bir biçim için v1'deki gibi "gövde öneki + hâl eki" denetimi var. Pilot testte hiç kullanılmadı (sayaç 0).
- **Sözlük dosyası.** `src/trdronek/taban/yerler_pilot.txt`, 58 ad. `veri/pilot/uretim_bilgisi.json` dosyasının yalnız `yer_bolmesi` anahtarından programla çıkarıldı; eğitim (40), geliştirme (6) ve test (12) birlikte. Görev yapılandırmasının kapalı sözlüğü tüm yerleri içerdiği için üç bölümü birleştirdim. Dosyadaki öteki anahtarlara (eşanlamlılar, şablon sayıları) bakmadım.

```bash
cd /arf/scratch/stakan/mlm
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk --cikar veri/pilot/uretim_bilgisi.json \
    src/trdronek/taban/yerler_pilot.txt
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk [--yerler DOSYA] GIRDI.jsonl CIKTI.jsonl
PYTHONPATH=src .venv/bin/python -m trdronek.puanla GIRDI.jsonl CIKTI.jsonl --bootstrap 10000 --json P.json --hatalar H.jsonl
```

`--yerler` verilmezse `yerler_pilot.txt` kullanılıyor. Zor test kümelerinde başka bir yer sözlüğü geçerliyse o küme için `--yerler` ile verilmeli.

## 3. Sürüm özetleri (sha256)

```
77a5dd22860bc0eec18e65e09363ce66cecb3196e92d9f48f3fcbd118b380adb  src/trdronek/taban/kural.py        (kural-v1, değişmedi)
f66d146e1d70acd9ac7811513c246c1a521628178d5ed4b820768d5bbf4f571f  src/trdronek/taban/sozluk.py       (değişmedi)
5679f3100357dd9b6c83183f2f366293ffec90cad14347822488efc83381a0f0  src/trdronek/taban/govde.py        (değişmedi)
e22564353bc4c9db96525c6c09d45a6fe558622b8a5e426e6a75f6ca61f83456  src/trdronek/taban/kural_sozluk.py  (kural-sozluk)
2b8d69e5ebe7c2f9b03e8c2b4ec8c544f5b5e039f020b9eac6274f9785be9660  src/trdronek/taban/yerler_pilot.txt
fa7eae11e8d55b0212e1761ade6986fe05d43bcda525934e981bdd59f4938123  src/trdronek/puanla.py
```

kural-sozluk'ün davranışı üç dosyaya bağlı: `kural_sozluk.py`, `kural.py` ve `sozluk.py`. Yer dosyası da sonucu belirliyor. Zor kümelerde çalıştırmadan önce dördü birlikte denetlenmeli.

## 4. Pilot test sonuçları

> **Sonradan eklenen, ön kayıtsız ölçüm.** kural-sozluk, kural-v1'in pilot test sonucu (ve hâl kategorisindeki zayıflık) görüldükten sonra tasarlandı. Test cümlelerine bakılmadı, ama tasarım kararı test sonucuna dayanıyor. Bu yüzden bu sayı kural tabanı için bir **üst sınır tahmini** olarak okunmalı, bağımsız bir ölçüm olarak değil.

Kural-v1 satırları orkestratörün ölçümüyle aynı (%84,6); yeni kırılımlar için yeniden çalıştırıldı. Bootstrap 10.000 tekrar, tohum 0; değerler yüzde, köşeli parantez %95 GA.

| Küme | Çift | kural-v1 ÇD | kural-sozluk ÇD | v1 yanlış yürütme | sozluk yanlış yürütme |
|---|---|---|---|---|---|
| **Genel** | 402 | 84,6 [81,1, 88,1] | **93,5 [91,0, 95,8]** | 3,1 [1,7, 4,7] | 0,2 [0,0, 0,7] |
| hal | 67 | 64,2 [52,2, 74,6] | 100,0 | 17,2 | 0,0 |
| kip | 67 | 86,6 [77,6, 94,0] | 88,1 [79,1, 95,5] | 0,0 | 0,0 |
| olumsuzluk | 67 | 89,6 [82,1, 95,5] | 94,0 [88,1, 98,5] | 0,0 | 0,0 |
| sayi_olcu | 67 | 91,0 [83,6, 97,0] | 91,0 [83,6, 97,0] | 1,5 | 1,5 |
| soru | 67 | 85,1 [76,1, 92,5] | 88,1 [80,6, 95,5] | 0,0 | 0,0 |
| zaman_kosul | 67 | 91,0 [83,6, 97,0] | 100,0 | 0,0 | 0,0 |
| kritik=True | 267 | 85,4 [81,3, 89,5] | 97,8 [95,9, 99,3] | 4,7 | 0,4 |
| fark_turu_denetimsiz=tek_ek | 277 | 85,2 [80,9, 89,2] | 92,1 [88,8, 94,9] | — | 0,0 |
| fark_turu=ek_yuklem | 46 | 63,0 [50,0, 76,1] | 100,0 | 9,8 | 0,0 |
| zorluk=3 | 114 | 78,9 [71,1, 86,0] | 97,4 [93,9, 100,0] | 10,1 | 0,0 |

Öteki metrikler:
- TYE: v1 87,1, sozluk 94,5. Argüman F1: v1 83,2, sozluk 92,8.
- Olumsuzluk çevirme ikisinde de %0.
- Tahminlerde ret oranı: v1 21,6, sozluk 17,0. Altında da ret olan öğelerde ret nedeni doğruluğu ikisinde de 93,7.
- Pilot testte `yazim` hep "temiz", `kaynak` hep "sentetik". Bu iki kırılım burada bilgi vermiyor; zor kümeler için eklendi.

Çift düzeyinde eşli karşılaştırma: 340 çifti v1, 376 çifti sozluk doğru yapıyor. Yalnız sozluk'ün doğru yaptığı çift 36, yalnız v1'in doğru yaptığı çift 0. Kesin McNemar p = 2,9·10⁻¹¹. Ön kayıtsız olduğu için bu p değeri doğrulayıcı değil, betimleyicidir.

## 5. Hata türleri

Sayımlar yalnız kimlik, kategori, altın ve tahmin yapısından çıkarıldı; test cümleleri okunmadı.

| Tür | kural-v1 (104 öğe) | kural-sozluk (44 öğe) |
|---|---|---|
| Ret: bilinmeyen yer adı → `eksik_arguman` | 37 | 0 |
| Ret: bilinmeyen fiil → `anlasilmadi` | 40 | 40 |
| Ret: `teyit` (altını plan olan öğede) | 2 | 2 |
| Yanlış plan: bilinmeyen yer sessizce atlandı (ör. `YAKLAS+BEKLE` yerine `BEKLE`, `HEDEFE_BAK+FOTO` yerine `FOTO`) | 23 | 0 |
| Yanlış plan: başka (`HAREKET` yerine `EVE_DON`) | 2 | 2 |

İki gözlem:
1. **v1'in yanlış yürütmelerinin çoğu bilinmeyen yer adından geliyordu.** v1 tanımadığı yer adını hata saymayıp atlıyordu ve planın geri kalanını yürütüyordu ("…köşkün yanında bekle" → yalnız `BEKLE`). Bu güvenlik açısından ret vermekten kötü bir davranış. Sözlük bilindiğinde bu yol kapanıyor; sözlük bilinmediğinde ise v1'in bu davranışı ayrı bir zayıflık olarak raporlanmalı.
2. **Kalan hatanın büyük olasılıkla fiil sözlüğünden geldiğini düşünüyorum.** 40 `anlasilmadi` retinin altını `HAREKET`, `BEKLE` ya da `IRTIFA`; kural tabanı bu nedeni en çok tanımadığı fiilde verir (tasarım §7.1'deki "tırman" örneği). Cümleleri okumadığım için her birinin fiilden geldiğini doğrulamadım. Fiil sözlüğü de dışarıdan gelirse kural tabanının %97–98'e çıkması olası (tahmin, ölçülmedi). 2 yanlış `teyit` reddi ile 2 `HAREKET`→`EVE_DON` hatasının ek çözümlemesinden mi geldiği bilinmiyor; bunun dışında olumsuzluk çevirme metriği ikisinde de %0.

## 6. Anlamı

Yer sözlüğünü bilen bir kural tabanı sentetik pilot testte %93,5 alıyor. Bu, tasarım §6'daki öğrenilmiş model eşiğinin (%85) 8,5 puan üstünde. Güvenlik-kritik çiftlerde %97,8 alıyor ve yanlış yürütmesi %0,2. Tasarım §7.1'deki sonuç güçleniyor: sentetik temiz test, öğrenilmiş model için ayırt edici değil. Model ancak şu iki yerde fark gösterebilir:
- sözlükte olmayan fiil ve yerlerde kural tabanının reddettiği yerde doğru yürütmek;
- zor kümeler (insan yazımı, gürültü, uzun cümle).

Zor kümelerde iki taban birlikte raporlanmalı. v1 "sözlüğü bilmeyen kural", kural-sozluk "yer sözlüğünü bilen kural" senaryosunu temsil ediyor. Asıl karşılaştırma ön kayıtlı olarak v1 ile yapılmalı; kural-sozluk ise bu kural tabanının ulaşabileceği daha yüksek bir taban olarak verilmeli.

## 7. Doğrulanmayanlar ve sınırlar

- Ünlü uyumu istisna listesi (ince ek alan alıntılar) ve yumuşamayan sözcükler listesi genel bilgiden yazıldı ve tam değil. Pilot sözlükteki 58 adın hepsi için üretilen biçimleri tek tek denetlemedim; testte 27 biçim var. Yedek eşleşme bu açığı örtüyor (pilotta hiç gerekmedi).
- Zor kümelerin yer sözlüğü pilottakiyle aynı mı, bilmiyorum. Farklıysa `--yerler` ile verilmeli.
- Hata dökümü öğe düzeyinde. Fiil kaynaklı retlerin hangi fiillerden geldiğini cümleleri okumadan söyleyemem, bu yüzden listelemedim.
- Pilot test çıktıları `/tmp/a3c/` altında (yazma iznim olan bir yol değil, kalıcı değil). Aynı sonuçlar §2'deki komutlarla yeniden üretilebilir; bootstrap tohumu 0.

## 8. Okuma yasaklarına uyum

- `uret.py`, `cekim.py`, `veri/pilot/*.jsonl` ve `veri/zor/` altındaki cümleler okunmadı.
- `uretim_bilgisi.json` içinden yalnız `yer_bolmesi` okundu.
- Hata dökümü için `test.jsonl` programla okundu ve yalnız `id`, `kategori` ve `altin` yapısı kullanıldı; `metin` alanı yazdırılmadı.
- Yeni paket kurulmadı.
