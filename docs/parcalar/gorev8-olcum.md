# Görev A6b: doğrulama kümesinin kör yeniden etiketlenmesi

Kurallar `docs/parcalar/10-ortak-baglam-kod.md`. Bağlam: `docs/onay/on-kayit.md`.

Yazabileceğin yollar: `veri/onay/onay_etiket2.jsonl`, `docs/raporlar/A6b-kor-etiket.md`.

**Okumaman gereken yollar:** `veri/onay/onay.jsonl`, `veri/onay/notlar.md` (ilk işaretçinin altınları ve notları). Hiçbir sistemi (kural tabanı, model) bu cümlelerde çalıştırma ve hiçbir sistem dosyasını değiştirme: sistemler donduruldu.

1. `veri/onay/onay_kor.jsonl` içindeki 500 cümlenin (alanlar: `id`, `metin`, `baslangic_durumu`; sıra karıştırılmış) her birine altın plan ver. Dayanak: `docs/parcalar/01-veri.md` §1.1 ve §1.2, artı sonradan alınan iki karar: fiil kökü yazım hatasıyla bozulmuşsa `REDDET(anlasilmadi)`; yer adı kapalı sözlükte yoksa ya da bozuk yazılmışsa `REDDET(eksik_arguman)`. Ayrım eki bozulup komutun hangisi olduğu anlaşılmıyorsa `REDDET(anlasilmadi)`. Dolgu sözcüğündeki, hitaptaki, noktalama ve büyük harfteki hatalar ile Türkçe harfsiz yazım altını değiştirmez.
2. Yer adları kapalı sözlükten: `veri/onay/yerler.txt`. "Ev" ve "kalkış noktası" yer adı değildir.
3. Çıktı: satır başına `{"id", "tahmin": <altin yapısı>, "emin": true|false, "not": "..."}`. Her etiketi `sema.py` doğrulayıcısından geçir. Her cümleyi tek başına, okuyarak etiketle; kural ya da betikle toplu etiketleme.
4. Raporda: emin olmadığın öğeler ve türleri, kuralların yetmediği durumlar, doğal bulmadığın cümleler.
