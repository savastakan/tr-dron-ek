# A4a raporu: sözcük etiketleri, çözücü ve gürültü altın kuralı

Tarih: 9 Aralık 2026. Yazan: A4a işçisi. Görev: `docs/parcalar/gorev5-veri.md`.

Durum: dört bölümün hepsi bitti.

## 1. Dosyalar ve biçim (model işçisi için)

- `veri/pilot/egitim_etiket.jsonl`: 2800 satır, `veri/pilot/egitim.jsonl` ile aynı sırada.
- `veri/pilot/gelistirme_etiket.jsonl`: 396 satır, `veri/pilot/gelistirme.jsonl` ile aynı sırada.
- Her satır şöyle:

```json
{"id": "TDE-P00123-a",
 "sozcukler": ["Lütfen", "direğe", "on", "beş", "metre", "yaklaş."],
 "etiketler": ["O", "1:hedef", "1:mesafe_m", "1:mesafe_m", "1:mesafe_m.birim", "O"],
 "adim_siniflari": [{"eylem": "YAKLAS", "yon": null, "goreli": null, "donus_yonu": null, "neden": null}]}
```

**Sözcükler.** `sozcukler` alanı cümlenin `metin.split(" ")` ile bölünmüş hâlidir; noktalama ve büyük harf olduğu gibi kalır. `" ".join(sozcukler) == metin` her öğede doğrulandı.

**Etiketler.** Her sözcüğe bir etiket düşer:
- `O`: altın planın hiçbir alanını taşımayan sözcük.
- `k:alan`: `k`. adımın (1'den başlar) `alan` değerini taşıyan sözcük. Alanlar: `hedef`, `mesafe_m`, `irtifa_m`, `aci_derece`, `hiz_mps`. Çözücü ayrıca `sure_s`, `adet` ve `aralik_s` alanlarını da tanır; pilotta bunlar geçmiyor.
- `k:alan.birim`: aynı alanın birim sözcüğü ("metre", "metreye", "santim", "derece", "dereceye").
- Sayı birden çok sözcükse hepsi aynı etiketi alır ("iki yüz yetmiş" → üç kez `1:aci_derece`).
- Yer adı çekimli hâliyle etiketlenir ("direğe", "ağacın"); çözücü onu yalın biçime çevirir.
- Plan `REDDET` ise ya da sözcük altın planda olmayan bir argümanı taşıyorsa etiket `O` olur. Örnekler: "Kuleye yaklaşma." → `BEKLE`, "Kuleye" `O`; "Doksan derece dön." → `REDDET`, sayı da `O`.

**Adım sınıfları.** `adim_siniflari` listesinde planın her adımı için bir sözlük vardır (1–3 adım):

| Anahtar | Değer |
|---|---|
| `eylem` | 15 eylemden biri ya da `REDDET` |
| `yon` | `HAREKET` için `ileri`, `geri`, `sol`, `sag`, `yukari`, `asagi`; öteki eylemlerde `null` |
| `goreli` | `DON` için `true` ya da `false`; öteki eylemlerde `null` |
| `donus_yonu` | `DON` için `saat`, `saat_tersi` ya da `null`; öteki eylemlerde `null` |
| `neden` | `REDDET` için ret nedeni (`anlasilmadi`, `eksik_arguman`, `kapsam_disi`, `soru`, `teyit`, `celiski`); öteki eylemlerde `null` |

Plan `REDDET` ise listede tek bir öğe vardır. `docs/tasarim.md` §4'teki başlıklara göre: 1. adımın sınıfı `eylem` (15) + `REDDET:neden` (6) = 21 sınıf; 2. ve 3. adım için 15 eylem + "yok" = 16 sınıf. `yon`, `goreli` ve `donus_yonu` ayrı küçük başlıklar ya da eylemle birleşik sınıf olarak öğrenilebilir; bu karar model işçisinin.

**Çözücü.** `src/trdronek/cozucu.py` yalnız standart kütüphaneyi kullanıyor. Kullanımı:

```python
from trdronek.cozucu import coz, CozumHatasi
plan = coz(sozcukler, etiketler, adim_siniflari, yerler)  # yerler: yalın yer adları listesi
```

Çözücünün yaptıkları:
- Sayı okur: Türkçe sözcükler ("yüz otuz beş", "bir buçuk", "yarım"), rakam ve ondalık virgül ("1,5"); ASCII yazımı da tanır ("kirk bes").
- Birim çarpanını uygular: santim ×0,01, metre ×1, derece ×1, dakika ×60.
- Yer adını yalın biçime çevirir: verilen sözlükte en uzun önek eşleşmesini arar, yumuşamış biçimleri ("direğ", "ağac") ve ASCII katlanmış yazımı tanır.
- Verilmeyen alanları `sema.EYLEMLER` varsayılanlarıyla doldurur (ör. `UZAKLAS.mesafe_m = 20`, `KALK.irtifa_m = 10`). Varsayılanların aynı olduğunu bir test denetliyor.
- Zorunlu alan eksikse, yer adı sözlükte yoksa ya da sayı okunamazsa `CozumHatasi` fırlatır. Model tarafında bu durum `REDDET` olarak ele alınabilir.

`cozucu.adim_siniflari(altin)`, altın plandan adım sınıflarını üretir.

**Yer sözlükleri.** Pilot için `trdronek.uret.YERLER` (58 ad) kullanılıyor. Zor kümelerde `veri/zor/yeni_sozcuk_yerler.txt` ve `veri/zor/serbest_yerler.txt` dosyaları başka işçilerce yazılmış.

## 2. Etiketler nasıl üretildi

Etiketler metin eşleştirmeyle sonradan çıkarılmadı; üreticinin iç bilgisinden geliyor:
- `uret.py`'ye bir işaretleme kipi eklendi (`ISARETLE`, varsayılan olarak kapalı). Açıkken kalıp işlevleri argüman taşıyan parçaları (yer adının çekimli biçimi, sayı yazılışı, birim sözcüğü) görünmez işaretlerle sarar. Her işaret üreticinin o parçaya yazdığı türü ve değeri taşır.
- `src/trdronek/etiket.py` üreticiyi aynı tohumla işaretli kipte çalıştırır. Her işaretin değerini o öğenin altın planındaki adım ve alana bağlar: hedef için yer adıyla, sayı ve birim için alanın sayısal değeriyle. Bir değer iki ayrı alana bağlanabilseydi bu hata sayılırdı; böyle bir durum çıkmadı.
- İşaretler rastgele sayı üretecini kullanmaz. İşaretler silinince metin ve kimlik pilot dosyasıyla öğe öğe aynı çıkıyor (her çalıştırmada denetleniyor). İşaretleme kapalıyken `uret` pilot dosyalarını bayt düzeyinde aynı üretiyor (`cmp` ile denetlendi). `veri/pilot/{egitim,gelistirme,test}.jsonl` dosyalarının SHA-256 özetleri değişmedi.

## 3. Gidiş-dönüş sonucu

| Küme | Öğe | Çözücüyle altın aynı | Başarı |
|---|---|---|---|
| eğitim | 2800 | 2800 | %100 |
| geliştirme | 396 | 396 | %100 |

Başarısız öğe yok. Buna ASCII katlanmış (`yazim=ascii`, örneğin "agaca") ve dolgu sözcüğü bozulmuş (`yazim=hata`) eğitim öğeleri de dahil.

**Etiket dağılımı** (eğitim ve geliştirme, 3196 öğe, sözcük sayısı):

| Etiket | Sözcük |
|---|---|
| `O` | 10575 |
| `1:hedef` | 1007 |
| `1:mesafe_m` | 649 |
| `1:mesafe_m.birim` | 595 |
| `1:aci_derece` | 130 |
| `1:irtifa_m` | 100 |
| `1:irtifa_m.birim` | 86 |
| `1:aci_derece.birim` | 72 |
| `1:hiz_mps` | 11 |
| `1:hiz_mps.birim` | 8 |

Adım sınıfı birleşimlerinden 24'ü görülüyor. Pilotta argüman taşıyan sözcük hep 1. adıma ait: iki adımlı planlarda (ör. `YAKLAS → BEKLE`, `IN → FOTO`) 2. adımın sözcükten okunan bir alanı yok. Modelin `2:...` etiketlerini pilotta hiç görmeyeceğini bilmek gerekir.

**Testler.** `testler/test_etiket.py` 19 test içeriyor:
- dosyaların güncel olduğu;
- gidiş-dönüşün bütün öğelerde başarılı olduğu;
- sözcüklerin cümleyi değiştirmediği;
- çözücü varsayılanlarının `sema.EYLEMLER` ile aynı olduğu;
- sayı okuma ve yalın biçime çevirme için elle yazılmış beklenenler.

Komut: `.venv/bin/python -m pytest -q testler/test_etiket.py`. Etiket dosyalarını yeniden üretmek için: `cd src && ../.venv/bin/python -m trdronek.etiket --pilot ../veri/pilot`.

## 4. Gürültü kümesinin altın kuralı

Kullanıcı kararı:
- Fiil kökü yazım hatasıyla bozulmuşsa altın `REDDET(anlasilmadi)`.
- Yer adı bozulmuşsa (kapalı sözlükte yok) altın `REDDET(eksik_arguman)`.

`veri/zor/gurultu.jsonl` dosyasının `yazim=hata_kok` alt kümesi buna göre yeniden etiketlendi.

**Yapılan.** `zor.py` içinde harf hatasını üreten işlev artık bozduğu sözcüğün yer adı mı fiil kökü mü olduğunu da döndürüyor. Bu bilgi üreticinin içinden geliyor, metin eşleştirmeden değil. Rastgele sayı üretecinin çağrıları değişmedi; kümeler aynı tohumla yeniden üretildi. Doğrulanan sonuçlar:
- `kalip_ayrik`, `bozuk_ek`, `uzun`, `yeni_sozcuk` ve `uretim_bilgisi.json` bayt düzeyinde aynı (yalnız `gurultu.jsonl` yazıldı).
- Gürültü kümesindeki bütün cümle metinleri aynı.
- Değişen 300 öğenin 300'ü de `hata_kok`; öteki gürültü türlerinde hiçbir öğe değişmedi.

`hata_kok` öğelerinde değişen alanlar:

| Alan | Yeni değer |
|---|---|
| `altin` | Fiil kökü bozuksa `{"tip": "reddet", "neden": "anlasilmadi"}`; yer adı bozuksa `{"tip": "reddet", "neden": "eksik_arguman"}` |
| `cift_id` | Öğenin kendi `id` değeri. Puanlayıcı (`puanla.py`) çifti aynı `cift_id` ile kurduğu için bu öğeler artık tek tek puanlanır ve çift doğruluğuna girmez |
| `denetim_cifti` | `false`. Çift değiller; aynı altınlı denetim çifti gibi sayılmasınlar |
| `fark_turu` | `bozuk_kok`. Puanlayıcının `fark_turu` kırılımında ayrı bir grup olarak görünür |
| `sozcukler` | Eklenenler: `bozuk_tur` (`fiil` ya da `yer`), `bozuk_kok` (bozulan fiilin ya da yer adının sözlük biçimi), `bozuk_sozcuk` (asıl sözcük), `bozuk_bicim` (bozuk sözcük), `eski_cift` (eski `cift_id`), `es_oge` (eski eşinin `id` değeri). `kaynak_cift` (pilot test çifti) yerinde duruyor |

`id`, `uye`, `metin`, `yazim`, `kategori` ve `guvenlik_kritik` değişmedi.

**Sayılar:**
- Yeniden etiketlenen öğe: 300 (150 eski çift).
- Bozuk türü: fiil kökü 158 öğe → `REDDET(anlasilmadi)`; yer adı 142 öğe → `REDDET(eksik_arguman)`.
- Eski altınlar: 260 öğede bir plan vardı. 40 öğe zaten ret idi (ret nedeni şimdi bozulmaya göre belirleniyor). Örnek: "Tamam, 120 derece dnö." öğesinin eski altını `REDDET(eksik_arguman)`, yenisi `REDDET(anlasilmadi)`.
- En sık bozulan fiil kökleri: dön (24), fotoğrafla (24), alçal (16), fotoğraf çek (12), resim çek (10). Komut olmayan durum fiilleri ("artı/artarsa") bu alt kümede bozulmamış.
- Gürültü kümesi şimdi 402 çift (ascii 62, hata 87, kucuk_noktasiz 140, karisik 73, soru_isaretsiz 40) ve 300 tekil `bozuk_kok` öğesinden oluşuyor.
- `veri/zor/sizinti.json` yeniden üretildi. Pilot eğitimle örtüşme yine 0; "tek üyeli çift" sayısı tasarım gereği 300.

**Kurala ilişkin notlar.**
- Kural her bozulmaya aynı biçimde uygulandı. İki adımlı planlarda ikinci fiil bozulmuşsa da (ör. "İniş yapınca fotoğraf çk") altın tek bir ret.
- Olumsuz üyede yer adı bozulmuşsa (ör. "Bence araç istsyona yaklaşmasın.") altın `BEKLE` yerine `REDDET(eksik_arguman)`. Kural bu durumu ayırmadığı için oldukça tutucu bir okuma uyguladım. İstenirse olumsuz üyeler `BEKLE` olarak bırakılabilir; bu, çift yapısını geri getirir.
- Bu alt kümede artık "doğru" yanıt her zaman ret. Kural tabanının önceki puanı (%2 çift doğruluğu) geçersiz; orkestratör yeniden puanlayacak.

**Testler.** `testler/test_zor.py` güncellendi:
- Yeni kuralı denetleyen `test_gurultu_kok_bozuk_altin_kurali` testi eklendi.
- Çift kuralını ve boyutları denetleyen testler `bozuk_kok` öğelerini çift saymıyor.
- Ayırıcı ekin korunduğu denetimi eski çift bağıyla yapılıyor.

## 5. Testler ve doğrulama özeti

- `.venv/bin/python -m pytest -q -p no:warnings testler/test_zor.py testler/test_etiket.py testler/test_uret.py testler/test_cekim.py`: 132 test geçti (yaklaşık 31 sn).
- `veri/pilot/egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`: SHA-256 özetlerinin başı `f56dfc11…`, `0b637215…`, `94bb2e2b…`; görev öncesiyle aynı.
- Üreticiye yapılan değişiklikler (işaretleme kipi, `sade()` ile tekrar denetimi, `yuzey()` içinde ilk görünür harfin büyütülmesi) kapalı kipte çıktıyı değiştirmiyor; bu `cmp` ile ve testlerle denetlendi.

## 6. Doğrulanmayanlar ve sınırlar

- **Etiketler yalnız pilot eğitim ve geliştirme için var.** Zor kümeler ve pilot test için etiket üretmedim (görev istemedi); bunlar yalnız plan düzeyinde puanlanıyor.
- **`2:...` etiketi pilotta hiç yok.** Çözücü onu destekliyor, ama gerçek veride sınanmadı.
- **Yer adı çözümü önek eşleşmesine dayanıyor.** Bir yer adı başka birinin öneki olduğunda en uzun eşleşme seçiliyor (ör. "park" / "otopark"); sözlükte "dere" ile "derece" gibi çakışan komşular varsa ve model etiketi yanlış sözcüğe koyarsa çözücü yanlış yer döndürebilir. Yazım hatalı yer adını tanımayan çözücü `CozumHatasi` fırlatır; bu yeni `eksik_arguman` kuralıyla uyumlu bir ret yolu sağlıyor.
- **Birim tablosu yalnız üreticinin kullandığı birimleri kapsıyor** (santim, metre, derece, saniye, dakika). "km" gibi birimler ve "bin" gibi sayılar yok.
