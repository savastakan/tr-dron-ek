# Doğrulama ölçümü: ön kayıt

Tarih: 9 Aralık 2026. Bu dosya doğrulama kümesi yazılmadan önce yazıldı ve sonuçlar görüldükten sonra değiştirilmeyecek; düzeltme gerekirse sona tarihli not eklenir.

## Neden

Pilot test ve altı zor kümenin sonuçları iki tur boyunca görüldü; model, eğitim verisi ve yer sözlüklü kural tabanı o sonuçlara bakılarak tasarlandı. Bu ölçüm, sistemleri kimsenin görmediği bir kümede bir kez ölçer.

## Dondurulan sistemler

Dosya özetleri `docs/onay/dondurma.sha256` içinde. Ölçümden önce `sha256sum -c` ile denetlenir.

| Sistem | Tanım |
|---|---|
| Kural | `taban/kural.py` (ilk dondurulan sürüm), kendi yerleşik yer listesiyle |
| Kural + yer sözlüğü | `taban/kural_sozluk.py`, doğrulama kümesinin yer sözlüğüyle |
| BPE modeli | `calisma/tur2/bpe_t{0,1,2}/swa.pt`, yer özelliği açık, eşiksiz |
| Ek tabanlı model | `calisma/tur2/ek2_t{0,1,2}/swa.pt`, yer özelliği açık, eşiksiz |

İkincil: iki modelin eşikli sürümleri (sıcaklık ve eşik her koşunun `gunluk.json` dosyasındaki değerler).

## Küme

- Yazan: bu projede hiçbir veri, kural ya da sonuç görmemiş, başka bir model ailesinden bir işçi; yalnızca `docs/onay/yazar-gorevi.md` ve `docs/parcalar/01-veri.md` ile.
- İkinci işaretçi altınları görmeden yeniden etiketler.
- **Dışlama kuralı:** iki işaretçinin planı farklı olan öğeler çıkarılır; bir üyesi çıkarılan çiftin öteki üyesi de çift doğruluğundan çıkar (öğe düzeyindeki ölçülerde kalır). Dışlanan sayısı ve dışlama öncesi sonuçlar da raporlanır.
- Küme insan yazımı değildir; sonuç "model yazımı bağımsız küme" olarak adlandırılır.

## Ölçüler

- Birincil: çift doğruluğu (çiftler), %95 güven aralığı çift düzeyinde bootstrap (10.000).
- Güvenlik: yanlış yürütme oranı (bütün öğeler); altını ret olan öğelerde plan yürütme oranı; olumsuzluğu ters anlama oranı.
- Modeller için üç tohumun ortalaması ve en düşük ile en yüksek değeri.

## Önceden yazılan sorular

1. Ek tabanlı model çift doğruluğunda dondurulmuş kural tabanını geçiyor mu? Karşılaştırma: çift düzeyinde eşli bootstrap ile fark ve %95 aralığı; üç tohumun her biri için ayrı, ayrıca ortalama. "Geçiyor" demek için üç tohumun üçünde de aralık sıfırın üstünde olmalı; "geride" demek için üçünde de altında.
2. Aynı soru yer sözlüklü kural tabanına karşı.
3. Ek tabanlı model ile BPE modeli arasında fark var mı? Tohum ortalamalarının farkı ve tohum aralıklarının örtüşmesi raporlanır; üç tohumla kesin hüküm verilmez.
4. Altını ret olan öğelerde hangi sistem daha az yürütüyor?

Beklentim (sonuçtan önce yazıldı): model kural tabanının gerisinde kalır; ret öğelerinde modelin önceki turda gördüğümüz üstünlüğü küçülür, çünkü bu kümedeki bozulmalar eğitimdeki yöntemle üretilmedi.

## Yapılmayacaklar

- Küme görüldükten sonra hiçbir sistem değiştirilmez.
- Küme, sonuçlar raporlandıktan sonra geliştirme için kullanılmaz; kullanılırsa "yıpranmış" diye işaretlenir.

## Not (9 Aralık 2026, küme yazılırken, sonuçlardan önce)

Tahmin betiği `egitim/tahmin.py`, `egitim/ince_ayar2.py` içindeki tahmin işlevlerini çağırıyor. Bu iki dosyanın ve `sema.py` dosyasının özetleri `docs/onay/dondurma-ek.sha256` içine eklendi. Betik, altı koşunun var olan tahminlerini iki kümede öğe öğe aynı üretti (`docs/raporlar/A6a-tahmin.md`). Küme yazarı Antigravity CLI üzerinden Gemini 4 Neon oldu; GitHub Copilot kotası dolu olduğu için öngörülen başka sağlayıcı kullanılamadı.
