# Ön Kayıt: Tur 4 Bağımsız Doğrulama Ölçümü (`onay3`)

Tarih: 12 Aralık 2026. Bu belge `veri/onay3/onay3.jsonl` üzerinde hiçbir sistem ölçülmeden ve Tur 4 GPU işi çalıştırılmadan önce yazılmıştır.

## 1. Doğrulama kümesi
- Dosya: `veri/onay3/onay3.jsonl` (500 öğe: 200 minimal çift + 100 tekil ret) ve `veri/onay3/yerler.txt` (≥ 55 özgün yer adı).
- İzolasyon: Yalnız `docs/parcalar/01-veri.md` ve `src/trdronek/sema.py` okuyan izole yazar tarafından elle yazıldı; ikinci izole işaretçi altınları görmeden yeniden etiketleyecek (`veri/onay3/uzlasi.json`).
- Sızıntı şeffaflığı: Tam 500 öğe ve `veri/egitim4/egitim.jsonl` ile birebir metin örtüşmesi olmayan **sıfır-örtüşme alt kümesi** birlikte raporlanacaktır.

## 2. Ölçülecek sistemler (dondurma: `docs/onay3/dondurma_tur4.sha256`)

**Önceki turlardan dondurulmuş tabanlar:**
- `Kural+Sözlük-v1` (Tur 2), `Kural-v2` (Tur 3)
- `Model-v2 BPE` (Tur 2), `Model-v3 BPE int8` ve `Model-v3 Ek2 int8` (Tur 3, 3'er tohum)
- `BERTurk-v3` (Tur 3 öğretmen, 110M)
- `Melez-v2 BPE int8` (Tur 3)

**Tur 4 sistemleri (yeni):**
- `Kural-v3` (`src/trdronek/taban/kural_v3.py` — çelişki kilidi, genişletilmiş bilinmeyen yer/deiktik kilidi, `-mAsAnA`, `çıkar mısın`, `cm/s` hız, ASCII `üç`)
- `BERTurk-v4` (`calisma/tur4/ogretmen` — 110M öğretmen, bileşimsel `Veri-v4`)
- `Model-v4 BPE int8` ve `Model-v4 Ek2 int8` (3'er tohum, **≤ 1 MiB gerçek int8**, karakter son-ek modüllü + bileşimsel `Veri-v4` + BERTurk-v4 damıtma + çok-adımlı çift kaybı)
- Tur 4 ablasyonları (`Ek2`, tohum 0): `v4_ek2_karaktersiz` (karakter son-ek modülü kapalı), `v4_ek2_damitmasiz` (damıtma kapalı)
- `Melez-v3 Ek2 int8` ve `Melez-v3 BPE int8` (`Kural-v3` + `Model-v4 int8`, güvenlik kilitli, görülmüş kümelerde seçilen `tau` ile)

## 3. Önceden kaydedilen sorular (eşli çift düzeyi bootstrap %95 GA)
1. **S1 (Bileşimsel sıçrama — 1 MB Model-v4 vs Model-v3):** `Model-v4 int8`, `Model-v3 int8`'i özellikle `zaman_kosul` kategorisinde (hedef: ≥ +20 puan `zaman_kosul`, toplamda ≥ +5 puan) anlamlı biçimde geçiyor mu?
2. **S2 (Karakter son-ek modülü + ≤ 1 MiB int8):** `GorevV4` kesin olarak ≤ 1 MiB (1.048.576 bayt) içinde mi, fp32→int8 kaybı ≤ 1 puan mı ve karakter son-ek modülü `bozuk_ek` yürütme oranını `v4_ek2_karaktersiz`'e göre düşürüyor mu?
3. **S3 (Kural-v3 vs Kural-v2):** `Kural-v3`, `Kural-v2`'ye göre çift doğruluğunu koruyup/artırırken reddedilmesi gereken öğelerde yürütme oranını düşürüyor mu (olumsuzluk tersleme `%0`)?
4. **S4 (Melez-v3 Güvenlik Kilitli):** `Melez-v3 int8`, en yüksek doğruluk ve düşük ret yürütme dengesini sağlıyor mu?
