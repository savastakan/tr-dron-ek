# A3d raporu: serbest kümenin kör yeniden etiketlenmesi

Tarih: 9 Aralık 2026. Yazan: ikinci işaretçi (A3d işçisi).

## Özet

- `veri/zor/serbest_kor.jsonl` içindeki 300 cümlenin her birini tek tek okuyup altın plan verdim. Çıktı: `veri/zor/serbest_etiket2.jsonl`; satır başına `{"id", "tahmin", "emin", "not"}`, sıra girdi dosyasıyla aynı.
- 300 etiketin hepsi `src/trdronek/sema.py` içindeki `dogrula` işlevinden geçti. Bütün `hedef` değerleri `veri/zor/serbest_yerler.txt` sözlüğünde.
- **Emin olmadığım öğe: 13 (%4,3).** Altı türe ayrılıyor (§3).
- Etiket dağılımı:
  - 216 hareket ya da kamera içeren plan;
  - 61 yalnız `BEKLE` olan plan (bunların 6'sı süreli bekleme, 55'i olumsuz buyruk ya da süresiz bekle);
  - 14 `REDDET(soru)`, 6 `REDDET(teyit)`, 2 `REDDET(kapsam_disi)`, 1 `REDDET(eksik_arguman)`.

## 1. Yöntem

- Dayanak yalnızca `docs/parcalar/01-veri.md` §1.1 ve §1.2. Alan adlarını ve varsayılanları `sema.py` dosyasından aldım.
- Cümleleri 100'lük üç blok hâlinde ekrana yazdırıp sırayla okudum. Her cümlenin etiketini elle bir satır olarak yazdım; örnek: `L("SRB-…", [A("YAKLAS", hedef="sera")], True, "not")`. Küçük bir yardımcı (`/tmp/a3d/ortak.py`) yalnızca bu satırları `sema.adim/plan/reddet` ile JSON'a çevirip doğruladı. Etiket seçen bir kural ya da betik yok.
- Başlangıç durumu (`havada`, `irtifa_m`) her satırda gösterildi. Ama §1.3'e göre "altın plan bu durumdan bağımsızdır"; etiketi durumla değiştirmedim. Durumla çelişen cümleleri `emin=false` işaretledim.
- Çift eşlerini kimlikten bulmaya çalışmadım; her cümleyi tek başına etiketledim.

## 2. Uyguladığım belge kuralları

| Kural (belgedeki yer) | Uygulama |
|---|---|
| Olumsuz buyruk → `BEKLE` (§1.1) | -mA, -mAmAlI, -AmAz, -mAsIn, -mAsAn iyi olur ("fena olmaz" dahil), -mAyAlIm |
| Olumsuz yan tümce düşer, olumlu kalan yürür (O6) | "Beklemeyin, hemen inin." → `IN`; "Köprüye yaklaş, on metre yükselme." → `YAKLAS(köprü)` |
| -mAdAn "-meksizin" okunur, eylem plana girmez (§1.2.4) | 14 öğe |
| -IncA, -Ip, "sonra", virgül, "ve" → sıralı plan | — |
| Geniş zaman ya da -AbIl + mi = rica, yürütülür (S3, S5) | "dönmez misin" dahil |
| Şimdiki ya da geçmiş zaman sorusu → `REDDET(soru)` | — |
| -sIn mi, -AlIm mı, -sAk mı → `REDDET(teyit)` | — |
| Koşul -sA (telemetri) → `REDDET(kapsam_disi)` (Z5-B) | "-sA iyi olur" istek sayıldı; "Pil azaldı, …" gibi gerekçe yan tümcesi koşul sayılmadı (Z5-A) |
| "metreye" / "dereceye" mutlak (`IRTIFA`, `DON goreli=false`); yalın "metre" göreli (N1, N3) | — |
| Göreli dönüşte yön yoksa → `REDDET(eksik_arguman)` (N3-A) | "Kırk beş derece çevir kendini." |
| Belirtme hâli + fotoğrafla → `HEDEFE_BAK` + `FOTO` (H4-A); "yanında in" = "yanına in" (H5) | — |
| "Kalkış noktası" = ev → `EVE_DON` (görev metni) | — |

Belgede açık olmayan ama yakın kurala bağladığım okumalar (emin işaretledim, notta yazdım):
- **Gereklilik kurguları.** "-mAn gerek / lazım" -mAlI gibi sayıldı; olumsuzu `BEKLE`.
- **Eşanlamlılar.** "Yanaş" = yaklaş, "açıl" = uzaklaş, "tırman" = yüksel, "kay" = yanal `HAREKET`, "kaydı/videoyu kapat" = `VIDEO_DURDUR`, "kayda başla" = `VIDEO_BASLAT`, "uçuşa devam et" = `DEVAM`.
- **Yükseklik ifadeleri.** "Yüksekliği N metre azalt/artır" göreli `HAREKET`; "Yüksekliği N metreye …" ve "yüksekliği N metre yap" mutlak `IRTIFA`.
- **Ölçü dönüşümleri.**
  - açı: çeyrek tur = 90°, yarım tur = 180°;
  - süre: yarım saat = 1800 s, bir buçuk dakika = 90 s;
  - hız: saatte 18 km = 5 m/s;
  - uzunluk: santim → metre.
- **Yer adının nitelemesi.** "Gölün ortasına/ortasından", "havuzun üstüne/üstünden" yer adının kendisi sayıldı.
- **Tanımlık "bir".** "Bir fotoğraf çekip…" ve "şu çadıra bir yaklaş" içindeki "bir" tanımlık ya da adet 1; ikisinde de sonuç aynı.
- **Kalkış yeri.** "Pistten havalan", "sahadan kalk", "tarladan kalk": `KALK` (kalkış yeri bir alan değil).

## 3. Emin olmadığım 13 öğe

| Tür | Sayı | Öğeler | Verdiğim etiket | Sorun |
|---|---|---|---|---|
| `mesafe_m`'nin anlamı ("on metre daha … yaklaş/uzaklaş") | 2 | SRB-044-a, SRB-044-b | `YAKLAS/UZAKLAS(istasyon, 10)` | Belge `mesafe_m`'yi "gidilecek mesafe" mi "hedefe kalınacak uzaklık" mı diye tanımlamıyor; "daha" göreliliği vurguluyor |
| Mutlak dönüşte yön ("saat yönünde altmış dereceye", "sola yüz dereceye") | 2 | SRB-128-b, SRB-131-b | `DON(goreli=false, yon=verilen)` | N3-B mutlak dönüşte `yon=null` örneği veriyor; yön verilince tutulup tutulmayacağı tanımsız |
| Başlangıç durumuyla çelişen ya da yapılamaz komut | 3 | SRB-142-b ("on metreye artır", 15 m'de), SRB-136-b ("yedi metreye tırman", 15 m'de), SRB-134-b ("yetmiş metre alçal", 15 m'de) | Harfiyen `IRTIFA` / `HAREKET` | Altın durumdan bağımsız; ama güvenli okuma `REDDET` olabilir |
| Hareketle ilgisiz eylemin olumsuzu | 3 | SRB-054-b ("videoyu kapatmamalısın"), SRB-015-b ("kaydı durdurma"), SRB-010-b ("hızını … düşürme") | `BEKLE` (§1.1 kuralı) | Kural, aracı durduran bir eylem veriyor; doğal anlam "hiçbir şey yapma" |
| -mAdAn ile "önce" okuması güçlü | 2 | SRB-093-b ("koruya yaklaşmadan on metre yüksel"), SRB-077-b ("seraya varmadan video başlat") | Yalnız ana eylem | İki okumada da plan aynı çıkıyor ama anlam farklı |
| "Doğru uç" | 1 | SRB-020-a ("garaja doğru uç") | `YAKLAS(garaj)` | Hedefe varmayı içermeyebilir; kapalı kümede daha yakın eylem yok |

## 4. Belgedeki kuralların yetmediği durumlar

1. **Olumsuz buyruğun kapsamı.** §1.1 "olumsuz buyruk → `BEKLE`" diyor ve BEKLE süren hareketi de durduruyor. Kamera, video ya da hız komutlarının olumsuzu ("kaydı durdurma", "hızını düşürme") bu kuralla aracı durduruyor; bu, cümlenin anlamından güçlü bir etki. Öneri: hareket dışı eylemlerin olumsuzu için ayrı bir karar ("boş plan" ya da `REDDET(kapsam_disi)`).
2. **`mesafe_m` tanımı.** `YAKLAS` ve `UZAKLAS` için `mesafe_m`'nin "bu kadar git" mi yoksa "hedefe bu kadar uzaklıkta dur" mu olduğu yazılmalı. "On metre daha", "on metre yanaş" gibi kurgular ikisine de okunabiliyor.
3. **Mutlak dönüşte yön.** `DON goreli=false` için `yon` alanının ne zaman dolu olacağı tanımsız. MAVLink `CONDITION_YAW` param3 mutlak dönüşte de yön alıyor.
4. **Duruma bağlı tutarsızlık.** "Altın durumdan bağımsız" ilkesi, durumla çelişen mutlak hedeflerde ("on metreye artır", 15 m'de) ve fiziksel olarak yapılamaz göreli hareketlerde ("yetmiş metre alçal", 15 m'de) belirsiz kalıyor. Bunların `REDDET` mi yoksa harfiyen plan mı alacağı belgede yok.
5. **Belgede örneği olmayan kurgular.** Gereklilik ("-mAn gerek/lazım"), "-sAnA" emri, "fena olmaz", "-sAk mı", "-ArsAn iyi olur" ve devrik cümleler. Bunları en yakın kurala bağladım (§2); işaretçiler arasında ayrışma burada beklenebilir.
6. **"Bekleme, hemen in" türü.** Olumsuz `BEKLE` ile olumlu bir eylemin birlikte geçmesi O6 kuralıyla çözülüyor, ama "olumsuz BEKLE = DEVAM mı?" sorusu belgede yok.

## 5. Okuma yasaklarına uyum

Aşağıdakilerin hiçbirini açmadım:
- `veri/zor/serbest.jsonl`, `veri/zor/serbest_notlar.md`, `docs/raporlar/A3b-serbest.md`;
- `docs/raporlar/calisma/serbest_*` (kural tabanının bu kümedeki çıktıları);
- `src/trdronek/taban/` altındaki kod: çalıştırmadım, çıktısına bakmadım;
- serbest kümeye dair özet içerebileceği için `docs/tasarim.md` dosyasının bu görevden sonra eklenmiş olabilecek bölümleri.

Okuduklarım: `serbest_kor.jsonl` (id, metin, başlangıç durumu), `serbest_yerler.txt`, `01-veri.md` ve `sema.py`. Önceki görevlerde kural tabanını yazdığım için onun kurallarını biliyorum. Bu ikinci işaretçinin ilk işaretçiden ve kural tabanından bağımsızlığını kısmen azaltır: aynı belge yorumlarını paylaşıyoruz.

## 6. Doğrulanmayanlar

- Etiketler tek okumayla verildi; ikinci bir geçişle kendimle tutarlılığımı ölçmedim.
- Uzlaşma (kappa) bu görevde hesaplanmadı. İlk işaretçinin etiketlerini görmediğim için hesaplayamam; orkestratör yapacak.
- Çıktı dosyasını üreten yardımcı betikler `/tmp/a3d/` altında. Yazma iznim yalnız iki dosyada olduğu için kalıcı değiller. Etiketlerin kendisi `serbest_etiket2.jsonl` içinde.
