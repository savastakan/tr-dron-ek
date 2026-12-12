# Melez sistem: sonuç

Tarih: 9 Aralık 2026. Plan: `docs/onay/melez-plan.md` (hesaplamadan önce yazıldı). Betik: `egitim/melez.py`; ham çıktı `calisma/melez/melez.json`. Yeni eğitim yok; var olan tahmin dosyaları birleştirildi. Betiği iki kez çalıştırdım, çıktı bayt düzeyinde aynı.

**Bu ölçüm keşif amaçlıdır.** Doğrulama kümesi daha önce görüldü ve melez fikri o sonuçlardan sonra denendi. Yapılandırma görülmüş kümelerde seçildi, ama doğrulama kümesindeki sayı ön kayıtlı bir sınama değildir.

## Seçim (yalnızca görülmüş yedi küme, yer sözlüklü kural tabanıyla)

| Yapılandırma | Altı çift kümesinde ortalama çift doğruluğu | Bozuk ekte yürütme | Bozuk kökte yürütme |
|---|---|---|---|
| Yalnız kural + yer sözlüğü | %72,1 | %28,8 | %32,7 |
| Melez-A, BPE | %78,3 | %31,4 | %34,8 |
| Melez-A, BPE, eşikli | %73,1 | %29,3 | %32,7 |
| Melez-A, ek tabanlı | %77,2 | %32,2 | %35,2 |
| Melez-A, ek tabanlı, eşikli | %76,4 | %31,6 | %35,1 |
| **Melez-B, BPE** | **%83,2** | %31,4 | %35,0 |
| Melez-B, BPE, eşikli | %74,0 | %29,3 | %32,7 |
| Melez-B, ek tabanlı | %81,4 | %32,2 | %35,4 |
| Melez-B, ek tabanlı, eşikli | %79,9 | %31,6 | %35,2 |

Sekiz yapılandırmanın hepsi güvenlik sınırının içinde kaldı (kural tabanını en çok 5 puan aşmak). Kurala göre seçilen: **Melez-B, BPE, eşiksiz** (kural `anlasilmadi` ya da `eksik_arguman` derse modele düşer).

## Seçilen yapılandırma, küme başına

Çift doğruluğu (%); melez sütunu üç tohumun ortalaması (en düşük–en yüksek).

| Küme | Kural + yer sözlüğü | Melez | Yalnız BPE modeli |
|---|---|---|---|
| Pilot test | 93,5 | 97,3 (93,5–99,3) | 78,4 |
| Serbest | 88,7 | 92,2 (91,3–93,3) | 60,9 |
| Gürültü | 90,3 | 94,4 (91,5–96,8) | 71,0 |
| Uzun ve devrik | 67,9 | 95,1 (94,6–95,4) | 92,5 |
| Yeni çekirdek kalıplar | 51,9 | 60,9 (60,6–61,7) | 34,8 |
| Yeni sözcükler | 40,0 | 59,0 (56,7–63,3) | 40,2 |
| **Doğrulama kümesi** | **82,5** | **86,8 (86,0–88,0)** | 63,3 |

## Doğrulama kümesinde bedel

| Ölçü | Kural + yer sözlüğü | Melez | Yalnız BPE modeli |
|---|---|---|---|
| Çift doğruluğu | %82,5 | %86,8 | %63,3 |
| Öğe doğruluğu | %84,4 | %87,1 | %78,3 |
| Yanlış yürütme (500 öğe) | %6,4 | %8,9 | %12,8 |
| Olumsuzluğu ters anlama | %0 | %0 | %1,8 |
| Altını ret olanlarda yürütme (149 öğe) | %12,8 | %18,3 | %11,2 |

Kural tabanına göre fark, çift düzeyinde eşli bootstrap ile: +4,0 [+1,5, +7,0], +3,5 [+1,0, +6,5], +5,5 [+2,5, +9,0] puan (üç tohum). Üç tohumda sırasıyla 8, 7 ve 11 çift kazanıldı, kaybedilen çift yok.

## Okuma

1. Melez, kural tabanının reddettiği yerde modeli kullanarak doğrulama kümesinde çift doğruluğunu yaklaşık 4 puan artırıyor; üç tohumda da aralık sıfırın üstünde. Bu, iki sistemin hatalarının farklı yerlerde olduğunu gösteriyor.
2. Bedeli güvenlik: reddedilmesi gereken öğelerde yürütme %12,8'den %18,3'e, genel yanlış yürütme %6,4'ten %8,9'a çıkıyor. Kural tabanı haklı olarak reddettiğinde model kimi zaman yürütüyor.
3. Olumsuzluğu ters anlama melezde de %0 kaldı: kural tabanı olumsuz buyruğu tanıdığında model devreye girmiyor.
4. Seçim ölçütündeki güvenlik sınırı görülmüş kümelerde anlamsız çıktı (sekiz yapılandırmanın sekizi geçti), çünkü model o kümelerdeki bozulma türlerini eğitimde gördü. Doğrulama kümesinde aynı ölçü 5,5 puan arttı; sınır orada uygulansaydı seçilen yapılandırma elenirdi.
5. Eşikli sürümler daha temkinli: doğrulama kümesinde Melez-A, BPE, eşikli %83,2 çift doğruluğu ve %13,2 ret altınında yürütme veriyor; kazanç da bedel de küçük.

## Sınırlar

- Keşif amaçlı; yapılandırma seçimi ve melez fikri doğrulama sonuçları görüldükten sonra.
- Doğrulama kümesi model yazımı, 200 çift; kazanç 7 ile 11 çift.
- Melez sistemin flash maliyeti kural tabanı + model; kural tabanı Python'da, mikrodenetleyiciye taşınmadı.
