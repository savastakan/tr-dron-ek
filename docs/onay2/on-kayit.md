# Ön Kayıt: Tur 3 Bağımsız Doğrulama Ölçümü (`onay2`)

Tarih: 12 Aralık 2026. Bu belge `veri/onay2/onay2.jsonl` üzerinde hiçbir sistem ölçülmeden ve Tur 3 GPU işleri bitmeden önce yazılmıştır.

## 1. Doğrulama kümesi
- Dosya: `veri/onay2/onay2.jsonl` (500 öğe: 200 minimal çift + 100 tekil ret) ve `veri/onay2/yerler.txt` (60 yeni yer adı).
- Üretim: Projede yalnızca `docs/parcalar/01-veri.md` ve `src/trdronek/sema.py` okuyan izole bir işçi tarafından elle yazıldı; Tur 3'ün yeni kuralları, verisi ve modelleri yazılmadan önce başlatıldı.
- Kör doğrulama: İkinci izole işçi altın etiketleri görmeden tüm 500 öğeyi yeniden etiketliyor (`onay2_etiket2.jsonl`). Plan uzlaşması `uzlasi.json` içinde raporlanacaktır.
- Sızıntı şeffaflığı: Hem tam 500 öğe hem de `veri/egitim3/egitim.jsonl` ile metin örtüşmesi olan tekil kısa komutların çıkarıldığı **sıfır örtüşmeli alt küme** ayrıca raporlanacaktır.

## 2. Ölçülecek sistemler (her biri tek seferde, dondurulduktan sonra)

**Dondurulmuş Tur 2 tabanları:**
1. `Kural-v1` (`src/trdronek/taban/kural.py`, yerleşik yer listesi)
2. `Kural+Sözlük-v1` (`src/trdronek/taban/kural_sozluk.py`)
3. `Model-v2 BPE` ve `Model-v2 Ek2` (`calisma/tur2/{bpe,ek2}_t{0,1,2}`, 3 tohum)
4. `Melez-v1` (`Kural+Sözlük-v1` → `Model-v2 BPE`, eşiksiz)

**Tur 3 sistemleri (dondurma özetleri `docs/onay2/dondurma_tur3.sha256` içinde kaydedilecek):**
5. `Kural-v2` (`src/trdronek/taban/kural_v2.py` — genişletilmiş dilbilgisi + sert güvenlik kilidi)
6. `BERTurk Öğretmen` (110M, `calisma/tur3/ogretmen` — büyük kodlayıcı tavanı)
7. `Model-v3 BPE` ve `Model-v3 Ek2` (1 MB `GorevV3`, 3 tohum — **fp32**, **eşikli** ve **gerçek int8**)
8. Tur 3 ablasyonları (BPE, tohum 0): `damıtmasız`, `yalnız yer ipucu`, `çift/güvenlik cezasız`
9. `Melez-v2 (Güvenlik Kilitli)`: `Kural-v2` + `Model-v3` (görülmüş kümelerde seçilen tek `tau` eşiğiyle; hem fp32 hem gerçek int8) + `Melez-v2 (Kilitsiz)` ablasyonu

## 3. Önceden kaydedilen sorular ve karar kuralları

Eşli çift düzeyinde bootstrap (%95 güven aralığı, `bootstrap=1000`):

1. **S1 (Kulvar A — 1 MB model iyileşmesi):** `Model-v3` (≤ 1 MiB, gerçek int8), `Model-v2`'yi (`%60–63` bandı) anlamlı biçimde geçiyor mu? (Karar: üç tohumun tamamında eşli fark aralığı sıfırın üstünde, hedef ≥ +10 puan.)
2. **S2 (Kulvar A — int8 kaybı ve 1 MiB sınırı):** `Model-v3`'ün gerçek int8 nicemlenmiş ağırlık + tokenizer tablosu kesin olarak `≤ 1.048.576` bayt (1 MiB) içinde mi ve fp32→int8 doğruluk kaybı ≤ 1,5 puan mı?
3. **S3 (Kulvar A — Ek tabanlı vs BPE):** Yeni 6 katmanlı mimari ve ek-odaklı ön eğitimle `Model-v3 Ek2` ile `Model-v3 BPE` arasında ≥ 3 puanlık tutarlı bir fark oluştu mu?
4. **S4 (Kulvar B — Kural-v2):** `Kural-v2`, `Kural+Sözlük-v1`'i çift doğruluğunda geçip olumsuzluğu ters anlamayı `%0` tutarken reddedilmesi gereken öğelerde yürütme oranını düşürüyor mu?
5. **S5 (Kulvar B — Güvenlik Kilitli Melez-v2):** `Melez-v2 (Güvenlik Kilitli)`, `Kural-v2`'nin üstüne çift doğruluğu eklerken `Melez-v1`'deki güvenlik bedelini (ret yürütme artışını) kontrol altında tutuyor mu (ret yürütme artışı ≤ +2 puan, olumsuzluk tersleme `%0`)?
6. **S6 (Ablasyonlar):** Damıtma, yüzey ipuçları ve çift/güvenlik cezasından hangisi tek başına en yüksek kazancı sağlıyor?

## 4. Beklentiler (önceden yazıldı)
- `Kural-v2` hem doğrulukta hem de bozuk/bilinmeyen girdilerin reddinde `Kural+Sözlük-v1`'i belirgin geçer.
- `Model-v3` (damıtma + 6 katman + Veri-v3 + çift cezası), `Model-v2`'ye göre çift doğruluğunda büyük (+12–20 puan) sıçrama yapar ve olumsuzluk terslemeyi belirgin düşürür; ancak tek başına `Kural-v2`'nin hâlâ biraz gerisinde kalabilir.
- `Melez-v2 (Güvenlik Kilitli)` en yüksek toplam çift doğruluğunu, `%0` olumsuzluk tersleme ve düşük ret yürütme ile verir.
