# Görev A6a: dondurulmuş modeller için tahmin betiği

Kurallar `docs/parcalar/10-ortak-baglam-kod.md`. Bağlam: `docs/onay/on-kayit.md`.

Yazabileceğin yollar: `egitim/tahmin.py`, `testler/test_tahmin.py`, `docs/raporlar/A6a-tahmin.md`. **Başka hiçbir dosyayı değiştirme**: `src/trdronek/model/`, tokenizer dosyaları ve `calisma/tur2/` altındaki ağırlıklar donduruldu (özetleri `docs/onay/dondurma.sha256`). `veri/onay/` altını okuma; o küme şu an yazılıyor.

1. `egitim/tahmin.py`: bir koşu dizini (`calisma/tur2/<koşul>`), bir girdi dosyası (JSON Lines, `id` ve `metin`) ve bir yer sözlüğü dosyası alır; eşiksiz ve eşikli tahmin dosyalarını yazar (biçim önceki `tahmin_<küme>.jsonl` ile aynı). Sıcaklık ve eşik koşunun `gunluk.json` dosyasından okunur. CPU'da çalışmalı; GPU işi gönderme.
2. Doğrulama: altı ana koşunun her biri için `veri/zor/serbest.jsonl` ve `veri/pilot/test.jsonl` üzerinde betiği çalıştır ve çıktının `tahmin` alanlarının var olan dosyalarla öğe öğe aynı olduğunu göster (eşiksiz ve eşikli). Farklılık varsa (ör. CPU ve GPU arasındaki sayısal fark yüzünden) kaç öğede olduğunu ve nedenini raporla; ağırlıkları ya da model kodunu değiştirerek düzeltme.
3. Bitince `sha256sum -c docs/onay/dondurma.sha256` çıktısını rapora koy.
