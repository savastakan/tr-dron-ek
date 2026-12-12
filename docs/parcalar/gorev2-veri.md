# Görev A1: çekim modülü, şablon üretici, pilot veri

Yazabileceğin yollar: `src/trdronek/` (şu dosyalar hariç: `src/trdronek/taban/`, `src/trdronek/puanla.py`), `testler/test_cekim.py`, `testler/test_uret.py`, `veri/pilot/`, `docs/raporlar/A1-veri.md`.

1. `src/trdronek/cekim.py`: `docs/parcalar/01-veri.md` §1.4.2'deki kuralları uygulayan çekim modülü (ünlü uyumu, ünsüz benzeşmesi, ünsüz yumuşaması, kaynaştırma, istisna sözlüğü). Ad hâl ekleri ve belgede geçen fiil ekleri.
2. `testler/test_cekim.py`: her kural için birim testleri. Beklenen biçimleri elle yaz, modülün çıktısından kopyalama. Belgedeki 32 çiftte geçen her çekimli biçim testlerde olsun.
3. `src/trdronek/uret.py`: anlamsal çerçeveden altın planı ve yüzey cümlesini üreten şablon üretici; §1.3'teki JSON şemasıyla JSON Lines yazar. Tohumlu ve yeniden üretilebilir olsun.
4. Pilot küme: 2000 çift (4000 öğe), altı kategoriye dengeli, denetim çiftleri dahil. §1.5'teki bölme kurallarıyla `veri/pilot/egitim.jsonl`, `gelistirme.jsonl`, `test.jsonl`. Ayrıca belgedeki 32 çifti elle yazılmış altınlarıyla `veri/pilot/belge_ciftleri.jsonl` olarak koy (üreticiden değil, belgeden).
5. Sızıntı denetimi betiği: eğitim ile test arasında birebir ve sayı maskeli cümle örtüşmesi, şablon ve yer adı ayrıklığı. Sonuçları rapora yaz.
6. Raporda: kategori başına çift sayısı, benzersiz cümle sayısı, şablon sayısı, güvenlik-kritik oranı, üretilen cümlelerden rastgele 40 örnek (kategori başına en az 5) ve dilbilgisi açısından kuşkulu bulduğun örnekler.

Biçimbilim çözümleyicisiyle denetim (Zemberek) bu aşamada isteğe bağlı: kolayca çalışıyorsa (Java 11 var) kullan, uğraştırıyorsa atla ve raporda belirt.

Önemli: A2 işçisi kural tabanlı çözümleyiciyi senin şablonlarını görmeden yazacak. Şablonlarını `docs/` altına kopyalama.
