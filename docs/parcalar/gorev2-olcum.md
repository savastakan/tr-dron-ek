# Görev A2: puanlayıcı ve taban çizgileri

Yazabileceğin yollar: `src/trdronek/puanla.py`, `src/trdronek/taban/`, `testler/test_puanla.py`, `testler/test_taban.py`, `docs/raporlar/A2-taban.md`.

**Okumaman gereken yollar:** `src/trdronek/uret.py`, `src/trdronek/cekim.py` ve `veri/pilot/egitim.jsonl`, `veri/pilot/test.jsonl`, `veri/pilot/gelistirme.jsonl` dosyalarının içeriği (puanlamak için programla okutabilirsin, ama cümlelere bakıp kural yazma). Gerekçe: kural tabanlı çözümleyici üreticinin şablonlarına bakılarak yazılırsa ölçüm anlamsızlaşır. Kurallarını yalnızca `docs/parcalar/01-veri.md` belgesine ve kendi Türkçe bilgine dayandır. Bu kuralı çiğnemek zorunda kalırsan raporda açıkça yaz.

1. `src/trdronek/puanla.py`: JSON Lines altın dosyası ile tahmin dosyasını alır; `docs/parcalar/03-olcum.md` §A.1'deki metin düzeyindeki metrikleri hesaplar: çift doğruluğu, tam yapı eşleşmesi, tam eylem eşleşmesi, argüman F1, olumsuzluk çevirme hatası; kategori ve güvenlik-kritik kırılımı; çift düzeyinde bootstrap güven aralığı. `REDDET` puanlaması `docs/tasarim.md` §4'teki gibidir. Yürütmeye dayalı metrikler bu görevde yok.
2. `testler/test_puanla.py`: elle hesaplanmış küçük örneklerle birim testleri.
3. `src/trdronek/taban/govde.py`: ekleri görmezden gelen alt sınır tabanı (yalnızca fiil gövdesine ve yer adına bakar). Amaç sızıntı denetimi: çift doğruluğu %5'in altında olmalı.
4. `src/trdronek/taban/kural.py`: düzenli ifade ve ek çözümlemesine dayalı kural tabanlı çözümleyici. Dışarıdan çözümleyici kullanmak isteğe bağlı; kendi ek soyucunu yazabilirsin. Kural eşleşmezse `REDDET(anlasilmadi)` döndürür.
5. Önce `veri/pilot/belge_ciftleri.jsonl` (belgedeki 32 çift; A1 işçisi yazacak, henüz yoksa `01-veri.md` §1.2'den kendi küçük fikstürünü çıkar) üzerinde geliştir. Sonra A1 işçisinin pilot test kümesi (`veri/pilot/test.jsonl`) hazır olduğunda iki tabanı onun üzerinde **bir kez** çalıştır ve sonucu, kuralları ona göre düzeltmeden raporla. Dosya henüz yoksa bu adımı yapılmadı diye bildir; bekleme.
6. Raporda: her taban için metrik tablosu (güven aralıklarıyla), kural tabanının en sık yaptığı hata türleri, ve şu soruya yanıt: kural tabanı sentetik testi ne ölçüde çözüyor, bu projenin "öğrenilmiş model gerekli" iddiası için ne anlama geliyor?
