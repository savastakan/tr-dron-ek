# A6a: dondurulmuş modeller için tahmin betiği

Tarih: 9 Aralık 2026. Görev: `docs/parcalar/gorev7-model.md`. Bağlam: `docs/onay/on-kayit.md`.

**Sonuç:** `egitim/tahmin.py` altı ana koşunun her birinde, serbest ve pilot test kümelerinde, eşiksiz ve eşikli tahminleri kayıtlı GPU çıktılarıyla **öğe öğe aynı** üretiyor (12 karşılaştırmanın 12'sinde 0 farklı öğe). Dondurulmuş 17 dosyanın özetleri değişmedi.

Yalnızca şu dosyalar yazıldı: `egitim/tahmin.py`, `testler/test_tahmin.py`, bu rapor. `veri/onay/` okunmadı; model kodu, tokenizer'lar ve ağırlıklar değiştirilmedi. GPU işi gönderilmedi.

## 1. Betik

```bash
cd /arf/scratch/stakan/mlm
PYTHONPATH=src .venv/bin/python egitim/tahmin.py --kosu calisma/tur2/ek2_t0 \
    --girdi <girdi.jsonl> --yer <yer_sozlugu.txt> --cikti <dizin> [--ad <küme adı>] [--is-parcacigi 4]
```

- **Girdi:** JSON Lines, her satırda en az `id` ve `metin`. Eksik satır varsa satır numarasıyla hata verir.
- **Yer sözlüğü:** Satır başına bir yalın ad; `#` ile başlayan satırlar atlanır. Okuma `veri.yerler_oku` ile, önceki turla aynı.
- **Çıktı:** `<dizin>/tahmin_<ad>.jsonl` (eşiksiz) ve `<dizin>/tahmin_<ad>_esikli.jsonl`. Her satır `{"id", "tahmin", "guven", "cozum"}`; biçim önceki `tahmin_<küme>.jsonl` dosyalarıyla aynı.
- **Koşudan okunanlar** (`gunluk.json`): tokenizer türü (`ayar.tur`), yer özelliği (`ayar.yer`), sıcaklık (`sicaklik`) ve eşik (`esik`). Ağırlık: `<kosu>/swa.pt`, `weights_only=True` ile CPU'ya yüklenir.
- **Tahmin yolu kopyalanmadı:** `egitim/ince_ayar2.py` içindeki `cikti_al`, `coz_hepsi` ve `esikle` işlevleri doğrudan çağrılıyor. Kodlama, yer özelliği, sıcaklıklı güven, çözücü ve eşikleme eğitimdeki tahminle aynı yoldan geçiyor. `ince_ayar2.py` değiştirilmedi; şu anki özeti `7b93cd1e…`. İleride değişirse `tahmin.py` de etkilenir.
- **CPU iş parçacığı:** Varsayılan 4 (`--is-parcacigi`); `tahmin_et` her çağrıda `torch.set_num_threads` ile sınırlar.

| Koşu | Tür | Yer özelliği | T | Eşik |
|---|---|---|---|---|
| bpe_t0 | bpe | açık | 2,65 | 0,837645 |
| bpe_t1 | bpe | açık | 2,55 | 0,837139 |
| bpe_t2 | bpe | açık | 2,45 | 0,890552 |
| ek2_t0 | ek2 | açık | 2,80 | 0,429991 |
| ek2_t1 | ek2 | açık | 2,85 | 0,427656 |
| ek2_t2 | ek2 | açık | 2,70 | 0,582710 |

## 2. Doğrulama: CPU tahmini ile kayıtlı GPU tahmini

Karşılaştırılan: `tahmin` alanı, öğe öğe. Kimlik sırası da denetlendi. Kayıtlı dosyalar iş 1695344'te (H100, bf16 kullanılmadan fp32) yazılmıştı.

| Koşu | Küme | Öğe | Eşiksiz farklı | Eşikli farklı |
|---|---|---|---|---|
| bpe_t0 | serbest | 300 | 0 | 0 |
| bpe_t0 | pilot_test | 804 | 0 | 0 |
| bpe_t1 | serbest | 300 | 0 | 0 |
| bpe_t1 | pilot_test | 804 | 0 | 0 |
| bpe_t2 | serbest | 300 | 0 | 0 |
| bpe_t2 | pilot_test | 804 | 0 | 0 |
| ek2_t0 | serbest | 300 | 0 | 0 |
| ek2_t0 | pilot_test | 804 | 0 | 0 |
| ek2_t1 | serbest | 300 | 0 | 0 |
| ek2_t1 | pilot_test | 804 | 0 | 0 |
| ek2_t2 | serbest | 300 | 0 | 0 |
| ek2_t2 | pilot_test | 804 | 0 | 0 |

**Sayısal fark:**
- `guven` alanında CPU ile GPU arasındaki en büyük fark 2,0·10⁻⁶. Bu, kayıtlı değerin 6 basamağa yuvarlanmasıyla aynı düzeyde; planı değiştirecek bir fark yok.
- 12 karşılaştırmada güveni koşunun eşiğine 10⁻⁴'ten yakın 4 öğe var. Bu öğelerde eşikli karar başka donanımda, ilke olarak, ters dönebilir; burada dönmedi.

**Testler** (`testler/test_tahmin.py`, 14 test):
- 12 koşu × küme karşılaştırması;
- dondurma özetlerinin denetimi;
- komut satırı: çıktı biçimi ve eksik `metin` alanında hata.

```
$ .venv/bin/python -m pytest -q -p no:warnings testler/test_tahmin.py
..............                                                           [100%]
14 passed in 16.24s
```

Altı koşu × iki küme, 4 iş parçacığıyla toplam yaklaşık 19 s sürüyor.

## 3. Dondurma denetimi

```
$ sha256sum -c docs/onay/dondurma.sha256
src/trdronek/taban/kural.py: OK
src/trdronek/taban/sozluk.py: OK
src/trdronek/taban/kural_sozluk.py: OK
src/trdronek/puanla.py: OK
src/trdronek/cozucu.py: OK
src/trdronek/model/ag.py: OK
src/trdronek/model/veri.py: OK
src/trdronek/model/tokenizer.py: OK
src/trdronek/model/metin.py: OK
veri/derlem/tok_bpe.json: OK
veri/derlem/tok_ek2.json: OK
calisma/tur2/bpe_t0/swa.pt: OK
calisma/tur2/bpe_t1/swa.pt: OK
calisma/tur2/bpe_t2/swa.pt: OK
calisma/tur2/ek2_t0/swa.pt: OK
calisma/tur2/ek2_t1/swa.pt: OK
calisma/tur2/ek2_t2/swa.pt: OK
```

## 4. Notlar ve doğrulanmayanlar

- **Kural ihlali:** Testlerin ilk çalıştırmasında iş parçacığı sınırı yoktu. PyTorch giriş düğümünde varsayılan 112 iş parçacığı açtı (23 saniyede yaklaşık 7,7 CPU-dakika). Bu, "en çok 4 süreç" kuralının ruhuna aykırıydı. Sınır `tahmin_et` içine konup testler 4 iş parçacığıyla yeniden çalıştırıldı.
- **Dondurma kapsamı:** `ince_ayar2.py` dondurma listesinde değil. Tahmin yolu ona bağlı olduğu için ölçümden önce onun da değişmediğini denetlemek yararlı olur (özet yukarıda).
- **Pyright uyarısı:** Düzenleyicideki Pyright, `testler/test_tahmin.py` içindeki `import tahmin` satırını çözemiyor. Yol çalışma anında `sys.path` ile ekleniyor; testler geçiyor.
- **Başka donanımda doğrulanmadı:** Başka bir CPU türünde ya da farklı bir PyTorch sürümünde (burada 2.14.1+cu126) aynılık denenmedi. Eşiğe çok yakın 4 öğe orada farklı çıkabilir.
