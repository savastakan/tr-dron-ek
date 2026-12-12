# Görev A3c: puanlayıcı kırılımı ve sözlüğü dışarıdan alan kural tabanı

Bağlam: `docs/tasarim.md` §7.1. Kurallar `docs/parcalar/10-ortak-baglam-kod.md` içindeki gibi. Önceki görevdeki okuma yasağı sürüyor: `src/trdronek/uret.py`, `cekim.py` ve `veri/pilot/` ile `veri/zor/` altındaki cümlelere bakıp kural yazma.

Yazabileceğin yollar: `src/trdronek/puanla.py`, `src/trdronek/taban/`, `testler/test_puanla.py`, `testler/test_taban.py`, `docs/raporlar/A3c-taban.md`.

Not: orkestratör `puanla.py` içine `_nan_temizle` ekledi (NaN geçersiz JSON üretiyordu). Dondurulmuş kural tabanını pilot testte bir kez çalıştırdı: çift doğruluğu %84,6; sonuçlar `docs/raporlar/calisma/` altında. O dizindeki `kural_hata.jsonl` yalnızca kimlik ve sayı içerir; okuyabilirsin.

1. `puanla.py`: `fark_turu`, `yazim`, `zorluk` ve `kaynak` kırılımlarını ekle; var olan çıktıyı bozma. Testlerini yaz.
2. `taban/kural.py`'yi **değiştirme** (dondurulmuş sürüm `kural-v1` olarak kalmalı). Yeni bir `taban/kural_sozluk.py` yaz: aynı kuralları kullanır, ama yer adı sözlüğünü dışarıdan bir dosyadan alır (satır başına bir yalın yer adı) ve çekimli biçimleri kendisi çözer (ünlü uyumu, yumuşama, kaynaştırma). Gerekçe: tasarımda yer adları görev yapılandırmasından gelen kapalı bir sözlük; kural tabanının bu sözlüğü bilmesi meşru. Fiil sözlüğü v1'deki gibi kalsın; fiil eklemek bu görevde yok.
3. Yer adı listesini `veri/pilot/uretim_bilgisi.json` içindeki yer bölmesinden programla çıkar (dosyadaki yer adı listelerini okuyabilirsin; cümleleri değil).
4. `kural_sozluk` tabanını pilot testte bir kez çalıştır ve `kural-v1` ile yan yana raporla. Bu ikinci ölçüm test sonucu görüldükten sonra tasarlandı; raporda **sonradan eklenen, ön kayıtsız** diye işaretle.
5. `kural_sozluk`'ün sürüm özetini (sha256) rapora yaz; zor test kümeleri hazır olunca orkestratör iki tabanı onlar üzerinde çalıştıracak.
