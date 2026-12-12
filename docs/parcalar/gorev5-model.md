# Görev A4b: ilk model pilotu

Kurallar `docs/parcalar/10-ortak-baglam-kod.md` içindeki gibi, şu farklarla: bu görevde GPU işi gönderebilirsin (aşağıdaki sınırlar içinde). Bağlam: `docs/tasarim.md` (özellikle §3, §4, §7.1, §7.2) ve `docs/parcalar/02-model.md`.

Yazabileceğin yollar: `src/trdronek/model/`, `egitim/` (betikler, Slurm dosyaları), `testler/test_model.py`, `veri/derlem/` (indirilen derlem ve tokenizer dosyaları), `calisma/` (kontrol noktaları, günlükler, tahmin dosyaları), `docs/raporlar/A4b-model.md`.

**Amaç:** tek tohumlu, küçük bir pilot. Soru: yaklaşık 1 MB'lık kodlayıcı, pilot eğitim kümesiyle (2800 öğe) kural tabanına yaklaşabiliyor mu ve kural tabanının kırıldığı kümelerde (yeni fiil, yeni kalıp, gürültü, bozuk ek) farklı davranıyor mu? Bu bir yön bulma deneyi; sonuç ne çıkarsa onu raporla.

**Kapsam:**
1. Ortam: `.venv` içine PyTorch (CUDA'lı) ve gereken paketleri kur. Giriş düğümünde yalnızca küçük duman testleri çalıştır.
2. Derlem: Türkçe Wikipedia (`wikimedia/wikipedia`, `20231101.tr`) yeter; bu pilotta FineWeb ve BellaTurca yok. Lisansı ve boyutu rapora yaz.
3. Tokenizer, ikisi de V=4096: (a) BPE; (b) ek tabanlı. Ek tabanlı için çözümleyiciyi (`.venv` içinde `zemberek-python` kurulu) derlemin en sık sözcük türlerinde bir kez çalıştırıp bölütlemeyi önbelleğe almak yeterli; yavaşsa kapsamı küçült ve ne kadarını kapsadığını ölç. Komut başına ve sözcük başına token sayısını ölç.
4. Model: `docs/parcalar/02-model.md` yapılandırma B (d=112, 4 katman, ileri besleme 288, 2 başlık). Çıkış başlıkları `docs/tasarim.md` §4'teki gibi (üç adım başlığı + sözcük/token etiketleme). Parametre sayısını ve fp32 boyutunu yaz. Nicemleme bu pilotta yok.
5. Koşullar (tek tohum): BPE + ön eğitim, ek tabanlı + ön eğitim, BPE ön eğitimsiz. Ön eğitim kısa tutulsun (koşul başına en çok 1 GPU-saat).
6. İnce ayar verisi: `veri/pilot/egitim.jsonl` ve A4a işçisinin yazdığı `veri/pilot/egitim_etiket.jsonl` (sözcük düzeyinde etiketler ve adım sınıfları; biçim `docs/raporlar/A4a-etiket.md` içinde olacak). Plan çözümü için A4a işçisinin `src/trdronek/cozucu.py` işlevini kullan. Bu dosyalar henüz yoksa önce 1–3'ü yap; gelmezse takıldığını bildir. Erken durdurma ve seçim yalnızca `veri/pilot/gelistirme.jsonl` ile.
7. Ölçüm: `src/trdronek/puanla.py` ile `veri/pilot/test.jsonl` ve `veri/zor/` altındaki altı küme (`kalip_ayrik`, `gurultu`, `bozuk_ek`, `uzun`, `yeni_sozcuk`, `serbest`). Yer adı sözlüğü: pilot kümeleri için `src/trdronek/taban/yerler_pilot.txt`, `yeni_sozcuk` için `veri/zor/yeni_sozcuk_yerler.txt`, `serbest` için `veri/zor/serbest_yerler.txt`. **Test ve zor kümelere hiperparametre seçmek için bakma**; her koşul için bir kez ölç. Bu kümelerin cümlelerini eğitimde ya da ön eğitimde kullanma.
8. Reddetme: bu pilotta yalnızca modelin kendi `REDDET` sınıfı; ayrıca en yüksek olasılık üzerinden kapsama-risk eğrisini geliştirme kümesinde çıkar.

**GPU işi sınırları:** `ssh -o BatchMode=yes cuda-ui '<komut>'` ile `kolyoz-cuda`; aynı anda en çok 1 iş; iş başına 16 çekirdek, 1 GPU, `--time` en çok 4 saat; toplam en çok 8 GPU-saat. `--mem-per-cpu` 16000 MB'ı geçmesin. Koşulları aynı işin içinde aynı GPU'yu paylaşan süreçlerle paralel çalıştırabilirsin. Beklerken `squeue` için döngü kurma; `sleep` ile seyrek denetle. İş bitince kuyrukta işin kalmadığını doğrula.

**Raporda:** her koşul için altı kümede çift doğruluğu, yanlış yürütme ve ret oranı (güven aralıklarıyla); kural tabanlarıyla yan yana tablo (`docs/tasarim.md` §7.2'deki sayılar; `gurultu` kümesinin `hata_kok` altınları değişiyor, o kümeyi orkestratör yeniden puanlayacak); kullanılan GPU-saat; öğrenme eğrileri; neyin denenmediği. Model kural tabanından kötüyse bunu açıkça yaz.
