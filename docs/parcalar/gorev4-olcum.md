# Görev A3d: serbest kümenin kör yeniden etiketlenmesi

Yazabileceğin yollar: `veri/zor/serbest_etiket2.jsonl`, `docs/raporlar/A3d-kor-etiket.md`.

**Okumaman gereken yollar:** `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`. Bunlarda ilk işaretçinin altınları var; görürsen ölçüm geçersiz olur. Kural tabanı kodunu (`src/trdronek/taban/`) çalıştırıp çıktısına da bakma: etiketleri kendi okumanla ver.

1. `veri/zor/serbest_kor.jsonl` içindeki 300 cümlenin (alanlar: `id`, `metin`, `baslangic_durumu`) her birine, yalnızca `docs/parcalar/01-veri.md` §1.1 ve §1.2'deki kurallara dayanarak altın plan ver. Sıra karıştırılmıştır; çift eşlerini kimlikten bulmaya çalışma, her cümleyi tek başına etiketle.
2. Yer adları kapalı sözlüktendir: `veri/zor/serbest_yerler.txt`. "Kalkış noktası" bir yer adı değildir; ev noktasıdır.
3. Çıktı: satır başına `{"id": ..., "tahmin": <§1.3'teki altin yapısı>, "emin": true|false, "not": "..."}`. Emin olmadığın öğelerde `emin=false` ve kısa gerekçe yaz; yine de tek bir etiket ver.
4. Her etiketi `src/trdronek/sema.py` doğrulayıcısından geçir.
5. Tek tek, okuyarak etiketle; kural ya da betik yazıp toplu etiketleme. Raporda: emin olmadığın öğe sayısı ve türleri, belgedeki kuralların yetmediği durumlar.
