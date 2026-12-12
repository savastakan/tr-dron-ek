# Görev A3b: elle yazılmış serbest test kümesi

Bağlam: `docs/tasarim.md` §7.1. Kurallar `docs/parcalar/10-ortak-baglam-kod.md` içindeki gibi.

Yazabileceğin yollar: `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`.

**Okumaman gereken yollar:** `src/trdronek/uret.py`, `src/trdronek/taban/`, `veri/pilot/` (içerikleri), `docs/raporlar/A1-veri.md`, `docs/raporlar/A2-taban.md`. Gerekçe: bu küme hem üreticinin şablonlarından hem kural tabanının kurallarından bağımsız olmalı. Dayanağın yalnızca `docs/parcalar/01-veri.md` (eylem kümesi, altın kuralları, kategori tanımları) ve kendi Türkçe bilgin. `src/trdronek/sema.py` dosyasını okuyabilir ve altınlarını onunla doğrulayabilirsin.

1. Bir dron operatörünün gerçekten söyleyebileceği cümlelerden, **üretici kullanmadan, tek tek elle** 150 minimal çift (300 öğe) yaz: altı kategorinin her birinden 25 çift. Her kategoride en az 4 denetim çifti (ek değişiyor, altın aynı) olsun.
2. Çeşitlilik hedefi: farklı sözcük sırası (devrik cümleler dahil), günlük konuşma dili, dolaylı rica, hitap, dolgu sözcükleri, belgedeki örneklerde geçmeyen fiiller ve yer adları, iki adımlı planlar. Belgedeki 32 çifti kopyalama ya da hafifçe değiştirme.
3. Altını `01-veri.md` §1.1 ve §1.2'deki kararlara göre ver (olumsuz buyruk → `BEKLE`, "-meden" → "-meksizin" okuması, yönsüz göreli dönüş → ret, vb.). Yer adı kapalı sözlükten gelir varsayımı için: kullandığın bütün yer adlarını `serbest_notlar.md` içinde listele (görev yapılandırmasında tanımlı sayılırlar).
4. Öğe şeması §1.3; `kaynak` alanı `"model_elle"` olsun (bunlar insan yazımı **değil**; raporda ve notlarda böyle adlandır). `sablon_id` null.
5. Altınından emin olmadığın çiftleri kümeye koyma; `serbest_notlar.md` içinde "tartışmalı" başlığı altında gerekçesiyle listele.
6. Bitince her altın planı `sema.py` doğrulayıcısından geçir. Raporda: kategori başına sayı, kullanılan fiil ve yer adı sayısı, 20 örnek, zorlandığın kararlar.

Bu kümeyi ikinci bir işçi altınları görmeden yeniden etiketleyecek; uzlaşma ölçülecek. Cümlelerin tek bir doğru okuması olmasına özen göster.
