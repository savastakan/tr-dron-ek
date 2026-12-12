# Görev A3a: üreticiyle zor test kümeleri

Bağlam: `docs/tasarim.md` §7.1. Kural tabanı pilot testte %84,6 çift doğruluğu aldı; hatalarının çoğu sözlük dışı fiil ve yer adından. Amaç, öğrenilmiş model ile kural tabanını ayırt edebilecek test kümeleri. Kurallar `docs/parcalar/10-ortak-baglam-kod.md` içindeki gibi.

Yazabileceğin yollar: `src/trdronek/` (şunlar hariç: `taban/`, `puanla.py`), `testler/test_uret.py`, `testler/test_zor.py`, `veri/zor/` (şu dosya hariç: `serbest.jsonl`), `docs/raporlar/A3a-zor-veri.md`. `veri/pilot/` dosyalarını değiştirme. `src/trdronek/taban/` altını okuma.

Hepsi yalnızca test kümesidir; pilot eğitim kümesiyle cümle, sayı maskeli cümle, yer adı ve (belirtilen yerde) kalıp örtüşmesi olmamalı. Her küme §1.3 şemasında JSON Lines, çiftler bölünmeden.

1. `veri/zor/kalip_ayrik.jsonl`: pilotta hiç kullanılmamış **yeni çekirdek kalıplar** (kategori başına en az 4 yeni kalıp; ek karşıtlığı aynı altı kategoride, ama farklı tümce yapısı, farklı yüklem çerçevesi ya da farklı ek birleşimi). En az 300 çift. Pilot üreticideki 29 kalıbı değiştirme; yenilerini yalnızca bu kümede kullan.
2. `veri/zor/gurultu.jsonl`: pilot test çiftlerinin gürültülü eşleri: ASCII katlama, tek harf hatası (ayrım ekine dokunmadan; yer adına ve köke dokunan ayrı bir alt küme olarak, `yazim` alanında ayırt edilir), soru işaretsiz sorular, büyük/küçük harf ve noktalama eksikliği. En az 300 çift.
3. `veri/zor/bozuk_ek.jsonl`: ayrım eki bozulmuş öğeler, altın `REDDET(anlasilmadi)`. En az 200 öğe. Bozulmanın gerçekten belirsizlik yarattığını (bozuk biçim başka geçerli bir komuta dönüşmüyor) denetle.
4. `veri/zor/uzun.jsonl`: iki ya da üç yan tümceli, hitaplı, dolgu sözcüklü cümleler; argümanın fiilden sonra geldiği devrik cümleler dahil. En az 200 çift.
5. `veri/zor/yeni_sozcuk.jsonl`: pilotun hiçbir bölümünde geçmeyen yeni fiil eşanlamlıları ve yeni yer adlarıyla, pilot kalıplarından. Yer adı yeni olan ve fiil yeni olan öğeler `sozcukler` alanından ayırt edilebilsin. En az 300 çift.
6. Sızıntı betiğini bu kümeler için de çalıştır (pilot eğitime karşı). Raporda: küme başına çift sayısı, kategori dağılımı, her kümeden 15 rastgele örnek, kuşkulu bulduğun örnekler.

Doğallık her şeyden önemli: Türkçe konuşan biri bu cümleyi dron operatörü olarak söyler miydi? Emin olmadığın kalıbı yazma. Altını tartışmalı olan çiftleri kümeye koyma, raporda ayrı listele.
