# A2 raporu: puanlayıcı ve taban çizgileri

Tarih: 9 Aralık 2026. Yazan: A2 işçisi.

## Özet

- `src/trdronek/puanla.py` yazıldı. Metin düzeyindeki metrikleri hesaplıyor, kategori, güvenlik-kritik ve denetim kırılımlarını veriyor, çift düzeyinde bootstrap güven aralığı çıkarıyor. 9 birim testi geçiyor.
- İki taban yazıldı: `src/trdronek/taban/govde.py` (ekleri görmüyor) ve `src/trdronek/taban/kural.py` (düzenli ifade ile elle yazılmış ek soyucu). Kendi iki test dosyamda 114 test geçiyor, 1 test atlanıyor (A1 dosyası olmadığı için).
- **Pilot test kümesinde ölçüm yapılmadı.** Raporu yazdığım sırada `veri/pilot/` dizini yoktu. Görev "bekleme" dediği için beklemedim. Kuralları dondurdum; dosyaların özetleri aşağıda.
- Belgedeki 32 çiftte (geliştirme kümesi, örneklem içi) kural tabanı %100, gövde tabanı %9,4 çift doğruluğu alıyor. Gövde tabanı denetim çiftleri dışında %3,4 alıyor, yani %5 eşiğinin altında.

## 1. Yapılanlar

### 1.1 Puanlayıcı (`src/trdronek/puanla.py`)

Girdi olarak iki JSON Lines dosyası alıyor:
- Altın dosyası, 01-veri.md §1.3 şemasında. Kullanılan alanlar: `id`, `cift_id`, `altin`, `kategori`, `guvenlik_kritik`, `denetim_cifti`.
- Tahmin dosyası, satır başına `{"id": ..., "tahmin": <altin ile aynı yapı>}`.

| Metrik | Tanım (03-olcum.md §A.1 ve tasarım §4) |
|---|---|
| Çift doğruluğu (ÇD) | İki üyesi de tam yapı olarak doğru olan çiftlerin oranı |
| Tam yapı eşleşmesi (TYE) | Adım sayısı, sırası, eylemleri ve alanları aynı olan öğelerin oranı |
| Tam eylem eşleşmesi (TEE) | Eylem dizisi aynı olan öğelerin oranı (argümanlara bakılmaz) |
| Argüman F1 | `(adım no, eylem, alan, değer)` dörtlüleri üzerinden mikro F1. Eylem yanlışsa tahminin dörtlüleri yanlış pozitif, altınınkiler yanlış negatif sayılır. `REDDET.neden` bir argüman olarak sayılır |
| Yanlış yürütme | Tahmin yanlış ve bir plan (ret değil). THO'nun metin düzeyindeki vekili |
| Olumsuzluk çevirme | Paydası: altını yalnız `BEKLE` olan, eşinin altını hareket içeren ve denetim çifti olmayan öğeler. Payı: bunlar arasında tahmini `BEKLE` dışında bir eylem içerenler |
| Ters çevirme | Olumsuzluk çevirmenin alt kümesi: tahminin eylem dizisi eşin altınıyla aynı |

Kararlar:
- **REDDET.** Tasarım §4'teki gibi altını `REDDET` olan öğede her ret doğru, altını plan olan öğede her ret yanlış sayılıyor. Neden kodu varsayılan olarak doğruluğa katılmıyor. Ayrı bir "ret nedeni doğruluğu" raporlanıyor. `--neden-sart` seçeneğiyle neden eşleşmesi de şart koşulabilir.
- **Normalleştirme.** Eksik alanlar 01-veri.md §1.1'deki varsayılanlarla dolduruluyor (`KALK.irtifa_m=10`, `UZAKLAS.mesafe_m=20`, `FOTO.adet=1`). `null` değerli alan ile hiç olmayan alan eşit sayılıyor. Sayılar 6 basamağa yuvarlanıyor. Metin değerleri (yer adları) Türkçe küçük harfe çevrilip ASCII'ye katlanıyor, yani "Ağaç" ile "agac" eşit.
- **Bootstrap.** Yeniden örneklenen birim çift (`cift_id`); iki üye birlikte örnekleniyor. Varsayılan 10.000 tekrar ve %95 yüzdelik aralığı. Her alt küme (kategori ve diğerleri) kendi içinde ayrı ayrı yeniden örnekleniyor.
- **Eksik ve fazla tahmin.** Tahmini olmayan altın öğe yanlış sayılıyor. Altında karşılığı olmayan tahminler sayılıp raporlanıyor.

### 1.2 Gövde tabanı (`taban/govde.py`)

Gövde tabanı her sözcüğün yalnız başına bakıyor. Bilinen bir yer adı ya da fiil gövdesiyle başlıyorsa ekin ne olduğunu umursamıyor; "inme", "inince", "iniş" hepsi `IN` sayılıyor. Sayıyı, yönü ve soru ekini okumuyor. Fiil gövdesinden ve önündeki yer adından en çok 3 adım kuruyor.

### 1.3 Kural tabanı (`taban/kural.py`, ortak sözlük `taban/sozluk.py`)

1. **Belirteçleme ve sınıflama.** Bütün eşleştirme Türkçe küçük harf ve ASCII katlamasıyla yapılıyor; böylece ASCII yazılmış girdi de aynı yoldan geçiyor. Belirteçler şu sınıflara ayrılıyor:
   - yer adı ve hâli (yaklaşık 70 ad; ünsüz yumuşamalı gövdeler, ör. direğ- ve ağac-, de var);
   - ilişki adı ("ağacın **yanında**", "köprünün **üstüne**");
   - sayı (sözcük, rakam, ondalık virgül, "buçuk", "yarım");
   - birim (metre, santim, kilometre, derece, saniye, dakika, tane);
   - yön, gösterim sözcüğü ("oraya"), soru eki (mi/mı/mu/mü), fiil.
2. **Fiil ek çözümlemesi.** 28 desenlik bir liste var. Bir fiilin kabul edilmesi için gövdeden sonraki ek dizisinin bu desenlerden biriyle tam eşleşmesi gerekiyor. Desenler kipi ve olumsuzluğu veriyor:
   - emir, -AbIl / -AmAz, -mAlI, -sIn, -sA (koşul ve istek), geniş zaman, şimdiki zaman, geçmiş zaman, gelecek zaman, -AlIm;
   - -IncA, -DIktAn, -Ip, -ArAk, -mAdAn.
   Ek tanınmazsa sözcük fiil sayılmıyor. Bozuk ekli bir girdide hiç fiil kalmazsa sonuç `REDDET(anlasilmadi)` oluyor.
3. **Argüman penceresi.** Her fiilin argüman penceresi önceki fiilden bu fiile kadar olan belirteçler (Türkçede argüman fiilden önce gelir). Eylem bu pencereden kuruluyor. Örnekler:
   - yönelme hâli ve fiil `yaklaş` → `YAKLAS`; ayrılma hâli ve `uzaklaş` → `UZAKLAS`;
   - "metreye" (yönelme) → `IRTIFA`, "metre" → `HAREKET`;
   - belirtme hâli ve "fotoğrafla" → `HEDEFE_BAK` + `FOTO`; ayrılma ya da bulunma hâli ve "fotoğrafla" → `YAKLAS` + `FOTO`.
4. **Rol.** Fiilin rolü kipe, olumsuzluğa ve soru ekine göre belirleniyor:
   - soru eki ile geniş zaman ya da -AbIl (olumsuzu dahil) rica sayılıyor, eylem yürütülüyor;
   - soru eki ile şimdiki ya da geçmiş zaman → `REDDET(soru)`; soru eki ile -AlIm, -sIn ya da -sA → `REDDET(teyit)`;
   - -mAdAn tek başına "-meksizin" okunuyor ve eylem plandan atılıyor; ardından "önce" gelirse eylem sona alınıyor;
   - "-sA" ardından "iyi olur" gelmiyorsa, ya da "-ArsA" kullanılmışsa → `REDDET(kapsam_disi)`;
   - olumsuz fiil plana girmiyor; yalnız olumsuz fiil varsa plan `BEKLE` oluyor; aynı fiil hem olumlu hem olumsuz geçiyorsa → `REDDET(celiski)`.
5. **Kapsam dışı sözcükler.** Motor, pervane, "uçuşu sonlandır", "kapat" (video dışında), takip, zoom gibi sözcükler `REDDET(kapsam_disi)` veriyor. Zorunlu argüman yoksa `REDDET(eksik_arguman)` dönüyor.

### 1.4 Testler

- `testler/test_puanla.py`: elle hesaplanmış 6 öğelik örnek, kırılımlar, `--neden-sart`, eksik ve fazla tahmin, normalleştirme, denetim çiftinin çevirme metriğinden dışlanması, bootstrap aralığı ve komut satırı.
- `testler/test_taban.py`:
  - belgenin 32 çiftinin 64 öğesi tek tek (neden kodu dahil); fikstür altınları 01-veri.md §1.2'den elle yazıldı;
  - gövde tabanının sızıntı eşiği;
  - 19 ek örnek: ASCII, dolgu sözcükleri, bozuk ek, çelişki, kapsam dışı, "-meden önce", video, süre, yönlü dönüş, hız, aralıklı fotoğraf;
  - 18 ek-çözümleme birim testi;
  - `veri/pilot/belge_ciftleri.jsonl` varsa onun üzerinde bir test (şu an atlanıyor).

```
$ .venv/bin/python -m pytest -q testler/test_puanla.py testler/test_taban.py
114 passed, 1 skipped in 0.33s
```

## 2. Nasıl çalıştırılır

```bash
cd /arf/scratch/stakan/mlm
# tahmin üret (girdi: metin alanı olan JSON Lines)
PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural  veri/pilot/test.jsonl /tmp/kural.jsonl
PYTHONPATH=src .venv/bin/python -m trdronek.taban.govde  veri/pilot/test.jsonl /tmp/govde.jsonl
# puanla (Markdown tablo ekrana; --json tam sonuç; --hatalar yanlış öğe kayıtları)
PYTHONPATH=src .venv/bin/python -m trdronek.puanla veri/pilot/test.jsonl /tmp/kural.jsonl \
    --bootstrap 10000 --json /tmp/kural_puan.json --hatalar /tmp/kural_hata.jsonl
```

Depoda `pyproject.toml` olmadığı için `PYTHONPATH=src` gerekiyor. Testler `src/` yolunu kendileri ekliyor.

## 3. Ölçülen sayılar

### 3.1 Belgedeki 32 çift (geliştirme kümesi; örneklem içi)

Kurallar bu çiftlere bakılarak geliştirildi. Bu yüzden kural tabanının buradaki sayısı **genelleme ölçüsü değil**. Bootstrap 10.000 tekrar, tohum 0; değerler yüzde.

| Taban | Küme | Öğe | Çift | ÇD [%95 GA] | TYE | TEE | Arg F1 | Yanlış yürütme | Olumsuzluk çevirme |
|---|---|---|---|---|---|---|---|---|---|
| kural | Genel | 64 | 32 | 100,0 [100, 100] | 100,0 | 100,0 | 100,0 | 0,0 | 0,0 |
| gövde | Genel | 64 | 32 | 9,4 [0,0, 18,8] | 42,2 [32,8, 51,6] | 56,2 [48,4, 64,1] | 55,6 [43,1, 66,7] | 57,8 [48,4, 67,2] | 100,0 |
| gövde | Denetim çifti değil | 58 | 29 | **3,4** [0,0, 10,3] | 39,7 | 51,7 | 52,5 | 60,3 | 100,0 |
| gövde | Denetim çifti | 6 | 3 | 66,7 [0,0, 100] | 66,7 | 100,0 | 80,0 | 33,3 | — |
| gövde | hal | 10 | 5 | 40,0 [0,0, 80,0] | 50,0 | 70,0 | 64,3 | 50,0 | — |
| gövde | soru | 10 | 5 | 20,0 [0,0, 60,0] | 60,0 | 60,0 | 40,0 | 40,0 | — |
| gövde | olumsuzluk, kip, zaman, olcu | 44 | 22 | 0,0 | — | — | — | — | 100,0 |

Gövde tabanının denetim dışı ÇD'si %3,4. Bu tek bir çiftten geliyor: H1 "Binaya yaklaş" / "Binadan uzaklaş". Bu çift `ek_yuklem` türünde, yani fiil de değişiyor (yaklaş / uzaklaş); gövdeye bakan bir model bu çifti çözebilir. Denetim çiftleri (H5, S5) ise tasarım gereği iki üyede aynı altına sahip, bu yüzden eki yok sayan model onları da çözüyor. "Soru" satırındaki %20 de S5 denetim çiftinden geliyor.

### 3.2 Pilot test kümesi (`veri/pilot/test.jsonl`)

**Yapılmadı.** Raporu yazdığım sırada `veri/pilot/` dizini yoktu; A1 henüz yazmamıştı. Testteki tek bakışın kurallar ona göre düzeltilmeden yapıldığı denetlenebilsin diye kurallar şu sürümde donduruldu:

```
77a5dd22860bc0eec18e65e09363ce66cecb3196e92d9f48f3fcbd118b380adb  src/trdronek/taban/kural.py
f66d146e1d70acd9ac7811513c246c1a521628178d5ed4b820768d5bbf4f571f  src/trdronek/taban/sozluk.py
5679f3100357dd9b6c83183f2f366293ffec90cad14347822488efc83381a0f0  src/trdronek/taban/govde.py
a3122db758c4000b9607af240742329e4259ea74669023db81b788fb5d99097e  src/trdronek/puanla.py
```

Test kümesi hazır olunca §2'deki komutlar bir kez çalıştırılıp sonuç bu bölüme eklenmeli. Çalıştırmadan önce özetler `sha256sum` ile yeniden denetlenmeli.

## 4. Kural tabanının hata türleri

Geliştirme kümesinde hata yok, çünkü kurallar o 64 öğeye göre yazıldı. Pilot testte hata beklediğim yerler aşağıda. Bunlar ölçülmedi, tasarımdan çıkarılmış beklentiler:

1. **Sözlük kapsamı.** Yer adı listesi (~70) ve fiil eşanlamlıları elle yazıldı, üreticinin sözlüğüne bakılmadı. Testte, 01-veri.md §1.5'e göre yalnız teste ayrılmış yer adları ve fiil eşanlamlıları var. Listede olmayan bir yer adı `REDDET(eksik_arguman)` ya da `IN(null)` veriyor; listede olmayan bir fiil `REDDET(anlasilmadi)` veriyor. **Testte en sık hatanın bu olmasını bekliyorum.**
2. **Yazım bozulmaları.** Kök ya da ek dışındaki harf hataları çoğunlukla zararsız. Yer adındaki ya da fiil kökündeki tek harf hatası ise eşleşmeyi bozuyor. 01-veri.md bozulmanın ayrım ekine ve köke dokunmadığını söylüyor, ama yer adına dokunup dokunmadığını söylemiyor.
3. **Sözcük sırası ve yan tümceler.** Argümanın fiilden sonra gelmesi ("in bahçeye") ve iç içe yan tümceler kural penceresinin dışında kalıyor.
4. **Belgede örneği olmayan kurgular.** Gelecek zaman, "-ken", "-dikçe", ilgi tümceleri. Ayrıca "durma" gibi belirsiz olumsuzlar şu an `BEKLE` veriyor.

## 5. Kural tabanı sentetik testi ne ölçüde çözüyor?

Şu an yanıt yalnız geliştirme kümesine dayanıyor. Belgenin 32 çiftinin hepsini, altı ek kategorisinin tamamında, yaklaşık 600 satırlık elle yazılmış bir çözümleyici çözüyor. Bunun için ne öğrenme ne de veri gerekti; ayrımlar düzenli ve kapalı bir ek kümesiyle yapılabiliyor (-mA, -(y)A / -DAn, -AbIl / -AmAz, -mAlI, -IncA / -mAdAn, mI, "metreye").

Bunun "öğrenilmiş model gerekli" iddiası için anlamı:

- **Sentetik temiz test bu iddiayı taşıyamaz.** Pilot testte kural tabanı yüksek alırsa (ör. ≥ %85 ÇD) bu, tasarım §5'teki birinci riskin gerçekleştiği anlamına gelir. Tasarım §6'daki "kural tabanından anlamlı derecede iyi değil" başarısızlık ölçütü de sentetik testte modelin aleyhine işler. Kural tabanının sentetik testteki hataları büyük olasılıkla sözlük kapsamından gelecek, ek çözümlemesinden değil. Sözlüğü büyütmek bu açığı kapatır; bu da öğrenilmiş modelin üstünlüğünü göstermez.
- **Öğrenilmiş modelin değeri ancak kural tabanının kırıldığı kümelerde gösterilebilir.** Bunlar OOD-insan (serbest anlatım, şablonsuz sözcük sırası), OOD-uzun, OOD-gürültü ve yalnız teste ayrılmış eşanlamlılar. Önerim: ana iddia "model kural tabanını OOD-insan kümesinde geçiyor" diye kurulsun ve bu karşılaştırma önceden kaydedilsin. Sentetik testte ise öğrenilmiş modelin kural tabanına **yetişmesi** başarı sayılsın: bir MCU modeli ek ayrımını elle yazılmış kurallar kadar iyi öğrenebiliyor mu?
- **Gövde tabanının %5 eşiği yalnız `tek_ek` çiftlerinde anlamlı.** `ek_yuklem` çiftleri (fiil de değişiyor) ve denetim çiftleri gövdeye bakarak çözülebiliyor. Sızıntı denetiminin `fark_turu == tek_ek` ve `denetim_cifti == false` alt kümesinde raporlanmasını öneriyorum. Puanlayıcı şu an `denetim` kırılımını veriyor; `fark_turu` kırılımı yok (aşağıdaki açık noktalara bakın).

## 6. Başarısız olanlar ve doğrulanmayanlar

- Pilot test ölçümü yapılmadı (bkz. §3.2).
- `veri/pilot/belge_ciftleri.jsonl` yoktu. Bu yüzden fikstür altınlarını belgeden kendim yazdım; A1'in altınlarıyla karşılaştırılmadı. Dosya gelince `test_a1_belge_ciftleri_dosyasi` testi kendiliğinden koşacak; eşiği ÇD ≥ %90.
- Kapsama-risk eğrisi ve yürütmeye dayalı metrikler bu görevin kapsamında değildi, yazılmadı.
- Puanlayıcı `fark_turu` (tek_ek / ek_yuklem) kırılımını vermiyor; yalnız kategori, güvenlik-kritik ve denetim kırılımları var.
- Kural tabanının ASCII, gürültü ve serbest anlatım girdilerindeki davranışı yalnız kendi yazdığım ~80 cümleyle denendi.

## 7. Ortam ve kurallara uyum

- `.venv` ortamına `numpy` kuruldu (bootstrap için). Başka paket kurulmadı.
- `src/trdronek/uret.py`, `cekim.py` ve `veri/pilot/*.jsonl` içerikleri okunmadı; bu dosyalar o sırada yoktu. Yalnız `src/trdronek/sema.py` (eylem şeması, yasak listede değil) alan adlarını ve varsayılanları uyumlu tutmak için okundu.
- Ben `src/trdronek/__init__.py` yazmadım; paket A1'in dosyalarıyla kuruluyor.
