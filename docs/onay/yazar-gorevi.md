# Görev: bağımsız doğrulama kümesi yazmak

İşçi olarak çalışıyorsun; başka işçi ya da pane başlatma, `ask_user_question` kullanma.

## Kesin okuma sınırı

Bu projede yalnızca şu dosyaları okuyabilirsin:
- bu dosya,
- `docs/parcalar/01-veri.md` (eylem kümesi, altın kuralları, kategori tanımları, örnek çiftler),
- `src/trdronek/sema.py` (altın planı doğrulamak için).

Bunların dışında hiçbir dosyayı açma, listeleme, arama: `src/` altındaki öteki dosyalar, `veri/`, `docs/raporlar/`, `docs/tasarim.md`, `calisma/`, `egitim/`, `testler/`. Gerekçe: yazacağın küme, var olan sistemlerden ve verilerden bağımsız olmalı; bunlardan birini görürsen ölçüm geçersiz olur. Yanlışlıkla bir şey görürsen raporunda yaz.

Yazabileceğin yollar: `veri/onay/onay.jsonl`, `veri/onay/yerler.txt`, `veri/onay/notlar.md`. Python gerekirse `/arf/scratch/stakan/mlm/.venv/bin/python`. Paket kurma, GPU ya da Slurm kullanma.

## Ne yazacaksın

Bir dron operatörünün yazılı olarak verebileceği Türkçe komutlar. Sistem her komutu ya en çok 3 adımlık bir plana ya da `REDDET`'e çevirir (`01-veri.md` §1.1). Küme, tek bir ekin anlamı değiştirdiği **minimal çiftlerden** ve tekil ret öğelerinden oluşur.

1. **200 minimal çift (400 öğe):** altı kategoriden (olumsuzluk, hâl, kip, zaman ve koşul, soru, sayı ve ölçü; tanımlar §1.2) yaklaşık 33'er çift. Her kategoride en az 5 denetim çifti olsun (ek değişiyor ama altın plan aynı).
2. **100 tekil ret öğesi:** yaklaşık 20'şer tane: (a) ayrım eki yazım hatasıyla bozulmuş, hangi komut olduğu anlaşılmayan cümle → `REDDET(anlasilmadi)`; (b) fiil kökü yazım hatasıyla bozulmuş → `REDDET(anlasilmadi)`; (c) yer adı sözlükte olmayan ya da bozuk yazılmış → `REDDET(eksik_arguman)`; (d) çelişkili ya da kapsam dışı istek → `REDDET(celiski)` / `REDDET(kapsam_disi)`; (e) durum sorusu ya da teyit isteyen öneri → `REDDET(soru)` / `REDDET(teyit)`.
3. Tek tek, elle yaz. Şablon, üretici ya da rastgele birleştirme kullanma. Belgedeki 32 örnek çifti kopyalama ya da hafifçe değiştirme.

## Çeşitlilik

Gerçek kullanım gibi olsun: farklı sözcük sırası (devrik dahil), günlük konuşma dili, dolaylı rica, hitap ve dolgu sözcükleri, uzun ve kısa cümleler, iki adımlı planlar, belgedeki örneklerde geçmeyen fiiller, deyişler ve yer adları. Bir kısmı (yaklaşık dörtte biri) gürültülü yazılsın: Türkçe harfsiz (ASCII) yazım, küçük harf, noktalama eksikliği, anlamı değiştirmeyen küçük yazım hataları. Kendi üslubunla yaz; belgedeki örneklerin kalıbına yaslanma.

## Altın kuralları

`01-veri.md` §1.1 ve §1.2'deki kararlar geçerli. Ek olarak, belgeden sonra alınan iki karar:
- Fiil kökü yazım hatasıyla bozulmuşsa altın `REDDET(anlasilmadi)`.
- Yer adı kapalı sözlükte yoksa ya da bozuk yazılmışsa altın `REDDET(eksik_arguman)`.

Dolgu sözcüğündeki, hitaptaki ya da noktalama ve büyük harfteki hatalar altını değiştirmez.

Yer adları kapalı bir sözlükten gelir: kullandığın bütün geçerli yer adlarını yalın biçimde, satır başına bir tane `veri/onay/yerler.txt` dosyasına yaz (en az 40 ad; belgedeki örneklerde geçen adları kullanma). "Ev" ve "kalkış noktası" yer adı değildir; kalkış noktasına dönüş `EVE_DON` eylemidir.

Altınından emin olmadığın cümleyi kümeye koyma; `notlar.md` içinde "tartışmalı" başlığı altında gerekçesiyle listele. Her cümlenin tek bir doğru okuması olsun: ikinci bir işaretçi altınları görmeden yeniden etiketleyecek.

## Biçim

`veri/onay/onay.jsonl`, satır başına bir öğe, `01-veri.md` §1.3 şemasıyla. Zorunlu alanlar: `id` (`ONY-001-a` gibi), `cift_id` (tekil öğede null), `uye`, `metin`, `altin`, `kategori`, `fark_turu`, `denetim_cifti`, `guvenlik_kritik`, `zorluk`, `yazim` (`temiz`, `ascii`, `gunluk`, `hata`), `baslangic_durumu`, `kaynak` (`"model_elle_2"`), `bolum` (`"onay"`). Tekil ret öğelerinde `kategori` `"ret"`, ayrıca `ret_turu` alanı (`bozuk_ek`, `bozuk_kok`, `yer`, `celiski_kapsam`, `soru_teyit`).

Bitirmeden önce her altın planı `sema.py` doğrulayıcısından geçir; bütün metinlerin benzersiz olduğunu, çift üyelerinin altınlarının (denetim çiftleri dışında) farklı olduğunu denetle.

## Rapor

`veri/onay/notlar.md`: kategori başına sayılar, yer adı ve fiil sayısı, gürültülü öğe sayısı, zorlandığın kararlar, tartışmalı bulup kümeye koymadıkların, okuma sınırına uyup uymadığın, kendini hangi model olarak tanıdığın. Bitince son mesajında yalnızca şunu yaz: dosya yolları, en çok 6 maddelik özet, açık sorular.
