# Görev A5a: genişletilmiş eğitim ve geliştirme verisi

Kurallar `docs/parcalar/10-ortak-baglam-kod.md`. Bağlam: `docs/tasarim.md` §7.3 ve `docs/raporlar/A4b-model.md` (model neden geride kaldı).

Yazabileceğin yollar: `src/trdronek/` (şunlar hariç: `taban/`, `puanla.py`, `model/`), `testler/test_egitim2.py` ve kendi önceki test dosyaların, `veri/egitim2/`, `docs/raporlar/A5a-veri.md`. `veri/pilot/` ve `veri/zor/` altındaki dosyalar bayt düzeyinde aynı kalmalı.

Amaç: modelin bilinen eksiklerini **eğitim verisiyle** kapatmak; test kümelerine dokunmadan. Çıktılar `veri/egitim2/` altında: `egitim.jsonl`, `gelistirme.jsonl` ve ikisinin `_etiket.jsonl` dosyaları (A4a biçimi; `cozucu.coz` ile gidiş-dönüş %100 olmalı).

1. **Daha çok çekirdek kalıp:** altı kategoride toplam en az 90 kalıp (pilotun 29'u dahil). Farklı tümce yapıları, yüklem çerçeveleri, kip ve zaman kurguları, devrik sıra, uzun ve sarmalı cümleler.
2. **Daha çok sözcük:** eğitimde en az 300 yer adı (yumuşayan, kaynaştıran, ince ek alan kökler dengeli) ve eylem başına daha çok fiil eşanlamlısı. Amaç, modelin "bu konumdaki çekimli ad hedeftir" genellemesini öğrenmesi.
3. **Ret örnekleri:** bozuk ek → `REDDET(anlasilmadi)`; bozuk fiil kökü → `REDDET(anlasilmadi)`; sözlükte olmayan ya da bozuk yer adı → `REDDET(eksik_arguman)`; `celiski`, `kapsam_disi`, `soru`, `teyit`, `eksik_arguman` nedenlerinin hepsi yeterince temsil edilsin. Yer adı sözlüğü öğe başına değişebildiği için her öğeye `yer_sozlugu` alanı koy (o öğe için geçerli yalın adlar listesi: hedef adları artı rastgele çeldiriciler); "sözlükte olmayan yer adı" örnekleri bu alanla tanımlanır.
4. **Gürültü artırma:** ASCII katlama, küçük harf ve noktalamasız, soru işaretsiz, dolgu sözcüğünde harf hatası; altını değiştirmeyen türler. Oranları raporla.
5. **Zor bir geliştirme kümesi:** eğitimde hiç geçmeyen kendi kalıpları, yer adları ve fiil eşanlamlılarıyla; ret öğeleri ve gürültülü öğeler dahil; en az 500 çift artı 200 tekil ret öğesi. Pilot geliştirme kümesi testten çok kolay çıktı; bu küme seçim ve eşik ayarı için kullanılacak.
6. **Boyut:** eğitimde en az 15.000 çift artı ret öğeleri.

**Sızıntı yasağı (en önemli kural).** Eğitim ve yeni geliştirme kümesi şunlarla ayrık olmalı: `veri/pilot/test.jsonl` ve `veri/zor/` altındaki altı test kümesi (`serbest` dahil). Ayrıklık ölçütleri: birebir ve normalleştirilmiş cümle, sayı maskeli cümle, yer adı, fiil eşanlamlısı ve çekirdek kalıp. Yani `kalip_ayrik` kümesinin 26 kalıbını, `yeni_sozcuk` kümesinin 14 fiil eşanlamlısını ve 30 yer adını, pilotta yalnızca teste ayrılmış yer adlarını ve eşanlamlıları eğitime ya da yeni geliştirmeye **koyma**; bunların yakın türevlerini de yazma. `serbest.jsonl` içeriğini okuma. Sızıntı betiğini yedi test kümesinin hepsine karşı çalıştır ve sonucu rapora koy. Test kümelerindeki kalıpları bilerek yazdığın için tam bağımsızlık mümkün değil; hangi yeni kalıpların test kalıplarına yapıca yakın olduğunu raporda dürüstçe listele.

Raporda: sayılar, kategori ve ret nedeni dağılımı, kalıp listesi (yalnızca adları ve birer örnek), gürültü oranları, sızıntı tablosu, kuşkulu bulduğun örnekler. Biçim hazır olunca (dosyalar yazılmadan önce bile) raporun başına biçimi yaz; model işçisi bekliyor.
