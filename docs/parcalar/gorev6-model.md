# Görev A5b: modeli güçlendirme turu

Kurallar `docs/parcalar/10-ortak-baglam-kod.md`; GPU işi sınırları aşağıda. Bağlam: `docs/tasarim.md` §7.3 ve kendi `docs/raporlar/A4b-model.md` raporun.

Yazabileceğin yollar: `src/trdronek/model/`, `egitim/`, `testler/test_model.py`, `veri/derlem/`, `calisma/` (önceki koşuları silme; yenilerini `calisma/tur2/` altına yaz), `docs/raporlar/A5b-model.md`.

A5a işçisi `veri/egitim2/` altına genişletilmiş eğitim ve zor bir geliştirme kümesi yazıyor (biçim `docs/raporlar/A5a-veri.md` başında olacak; her öğede `yer_sozlugu` alanı var). Veri gelene kadar kod tarafını hazırla; veri gelmezse takıldığını bildir.

1. **Yer sözlüğünü modele ver.** Kural tabanı yer sözlüğünü biliyor; model de bilmeli. Öneri: girdide, sözlükteki bir adın çekimli biçimiyle eşleşen sözcüklere ek bir gömme (ikili özellik) ekle; eşleştirme `cozucu` içindeki yalın biçime çevirme mantığıyla. Eğitimde öğenin `yer_sozlugu` alanı, testte ilgili yer sözlüğü dosyası kullanılır. Başka bir yol daha iyi görünüyorsa onu seç ve gerekçesini yaz. Bu özelliğin parametre ve cihaz maliyetini raporla.
2. **Ek tabanlı tokenizer:** kök kapsamını düzelt (alan kökleri harflerine bölünmesin). Yalnızca ön eğitim derlemi ve eğitim metni kullanılabilir; test ve zor kümelerin sözcükleri kullanılamaz. Sözlük değişirse ön eğitimi yenile.
3. **Ret:** modelin `REDDET` sınıfına ek olarak güven eşiği. Sıcaklık ölçekleme ve eşik yalnızca yeni geliştirme kümesinde ayarlanır; hedef, geliştirmede yanlış yürütme ≤ %2 olan en yüksek kapsama. Sonuçları hem eşiksiz hem eşikli raporla.
4. **Seçim:** yeni geliştirme kümesiyle; tek bir şanslı dönemi seçmemek için dönem ortalaması ya da ağırlık ortalaması gibi bir yöntem kullan ve ne yaptığını yaz.
5. **Koşullar:** ek tabanlı + ön eğitim ve BPE + ön eğitim, her biri 3 ince ayar tohumu (ön eğitim tek tohum kalabilir). Ablasyon (tek tohum, ek tabanlı): yer özelliği olmadan; ret örnekleri olmadan eğitilmiş. Küçük bir hiperparametre taraması yalnızca geliştirme kümesiyle yapılabilir.
6. **Ölçüm:** önceki turla aynı yedi küme, aynı puanlayıcı, aynı yer sözlükleri; her koşul için **bir kez**. `gurultu` kümesinde `hata_kok` öğeleri artık ret altınlı tekil öğeler; çiftler 402. Tohumlar arası ortalama ve aralık ver; ayrıca tohum başına tabloyu ekle. Kural tabanı sayıları `docs/tasarim.md` §7.2 ve §7.3'te.
7. **Önemli sınır:** test ve zor kümelerin sonuçları artık biliniyor; bu turdaki tasarım kararları o sonuçlara bakılarak verildi. Raporda bu turun sonuçlarını "geliştirme sürecinde görülmüş test kümeleri" diye adlandır; doğrulayıcı ölçüm ayrı, yeni bir kümede yapılacak. Bu turda test ve zor kümelere bakarak ayar yapma.

**GPU sınırları:** `kolyoz-cuda`, aynı anda en çok 1 iş, iş başına 16 çekirdek ve 1 GPU, `--time` en çok 4 saat, bu tur için toplam en çok 6 GPU-saat. Koşulları aynı işte aynı GPU'yu paylaşan süreçlerle paralel çalıştır. İş bitince kuyruğun boş olduğunu doğrula.

Raporda ayrıca: bir önceki tura göre her kümede değişim, güvenlik ölçüleri (olumsuzluğu ters anlama, bozuk ek ve bozuk kökte yürütme), kural tabanının hâlâ önde olduğu yerler, kullanılan GPU-saat.
