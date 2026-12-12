# A6b raporu: doğrulama kümesinin kör yeniden etiketlenmesi

Tarih: 9 Aralık 2026. Yazan: ikinci işaretçi (A6b işçisi).

## Özet

- `veri/onay/onay_kor.jsonl` içindeki 500 cümlenin hepsini tek tek okuyup etiketledim. Çıktı: `veri/onay/onay_etiket2.jsonl`; satır başına `{"id", "tahmin", "emin", "not"}`, sıra girdi dosyasıyla aynı.
- 500 etiketin hepsi `src/trdronek/sema.py` içindeki `dogrula` işlevinden geçti. Bütün `hedef` değerleri `veri/onay/yerler.txt` sözlüğünde.
- **Emin olmadığım öğe: 19 (%3,8).** Altı türe ayrılıyor (§3).
- Etiket dağılımı:
  - 283 eylem planı ve 68 yalnız `BEKLE` olan plan;
  - 149 ret: `anlasilmadi` 38, `soru` 29, `eksik_arguman` 27, `teyit` 24, `kapsam_disi` 21, `celiski` 10.

## 1. Yöntem

- Dayanaklar:
  - `docs/parcalar/01-veri.md` §1.1 ve §1.2;
  - görev metnindeki ek kararlar: fiil kökü bozuksa `anlasilmadi`; yer adı sözlükte yoksa ya da bozuksa `eksik_arguman`; ayrım eki bozuk ve komut belirsizse `anlasilmadi`; dolgu, hitap, noktalama, büyük harf ve Türkçe harfsiz yazım altını değiştirmez;
  - alan adları ve varsayılanlar için `sema.py`.
- Cümleleri 100'lük beş blok hâlinde ekrana yazdırıp sırayla okudum. Her etiketi elle bir satır olarak yazdım (`L("ONY-…", [A("YAKLAS", hedef="…")], emin, "not")`). Küçük bir yardımcı (`/tmp/a6b/ortak.py`) yalnızca bu satırları `sema.adim/plan/reddet` ile JSON'a çevirip doğruladı. Etiket seçen bir kural ya da betik yok.
- Çift eşlerini kimlikten aramadım; her cümleyi tek başına etiketledim. Başlangıç durumunu gördüm ama §1.3 gereği etiketi durumla değiştirmedim.
- **Etiket dışı tek toplu işlem:** bitirdikten sonra hareket dışı olumsuz buyrukların `emin` işaretlerini bir tarama ile listeleyip tutarlı hâle getirdim (§3'teki not). Etiketlerin hiçbiri bu taramayla değişmedi.

## 2. Uyguladığım kurallar ve okumalar

| Durum | Karar |
|---|---|
| Olumsuz buyruk (-mA, -mAmAlI, -AmAz, -mAsIn, -mAsAn iyi olur, -mAyAlIm, -mAsAnA) | `BEKLE` |
| Olumsuz yan tümce + olumlu buyruk ("Limana uç, hangara inme") | Olumlu buyruk (O6) |
| Aynı buyruğun olumlusu ve olumsuzu, ya da birbirini dışlayan iki buyruk ("Burada sabit kal ama on metre ileri git", "hem sağa hem sola") | `REDDET(celiski)` |
| -mAdAn | "-meksizin": eylem plana girmez (§1.2.4) |
| Geniş zaman ya da -AbIl + mi; olumsuz biçimli rica ("inmez misin") | Yürütülür |
| Şimdiki, geçmiş zaman sorusu; durum sorusu ("Hızın şu an kaç?") | `REDDET(soru)` |
| -sIn mi, -AlIm mı | `REDDET(teyit)` |
| Koşul (-ArsA, -IrsA) | `REDDET(kapsam_disi)` |
| Gerekçe yan tümcesi ("Pil azaldı, …", "Sis bastırdı, …") | Koşul sayılmadı (Z5-A) |
| "Mümkünse", "zahmet olmazsa" | Kalıplaşmış nezaket, telemetri koşulu değil |
| Kümede olmayan eylemler (uçuşu sonlandırma, motor kapatma, takip, devriye, tutucu, kol uçuşu, kip değiştirme) | `REDDET(kapsam_disi)` |
| Gösterimsel yer ("oraya", "şuradan") | `REDDET(eksik_arguman)` (§1.7) |
| "metreye", "dereceye" | Mutlak (`IRTIFA`, `DON goreli=false`) |
| Yalın "metre", "derece" | Göreli; dönüşte yön yoksa `REDDET(eksik_arguman)` |
| Ayrılma hâli + fotoğraf ("Kayalıktan fotoğrafla") | `YAKLAS` + `FOTO` (H4-B) |
| Belirtme hâli + fotoğraf | `HEDEFE_BAK` + `FOTO` (H4-A) |
| Bulunma hâli + bekle ya da dur ("Atölyede bekle", "yanında dur") | `YAKLAS` + `BEKLE` (H3-A) |
| Bulunma hâli + iniş ("Avluda iniş yap") | `IN(yer)` (H5) |
| "Kalkış noktası", "başlangıç noktası", "kalkış yeri" | Ev, `EVE_DON` |
| "Pistten havalan" | `KALK`; kalkış yeri bir alan değil |
| Eşanlamlılar | yanaş, sokul = yaklaş; açıl, ayrıl = uzaklaş; tırman = yüksel; kay = yanal `HAREKET`; odaklan, doğrult, çevir = `HEDEFE_BAK`; kare, resim = fotoğraf; kaydı aç / kayda başla = `VIDEO_BASLAT`; kapat, sonlandır (video) = `VIDEO_DURDUR`; "yerden kesil" = kalk; "inişe geç" / "inişe başla" = in |
| Ölçü dönüşümleri | santim → m; dakika → s ("üç dakika arayla" → `aralik_s=180`) |

Bozuk yazımlar:
- **Fiil kökü bozuk → `anlasilmadi`:** klak, gti, havalna, kno, bekel, çeivr, yüksl, alçla, fotoğrfla, durdru, dvam, ypa, çke, doğrltu, başlta, yaklşa, uzaklşa, kya, dnö, inşi (iniş).
- **Ayrım eki bozuk → `anlasilmadi`:** kalkm, kalksm, inm, inmsn, dönm, dönmsin, uzaklaşm, inmce, kalkmnca, kalkamsn, inemrsin, başltymusun, inymusun.
- **Birim sözcüğü bozuk ("metry", "derecy") → `anlasilmadi`:** metre/metreye ve derece/dereceye arasındaki ayrım bozulmuş oluyor (N1, N3).
- **Yer adı bozuk ya da sözlükte yok → `eksik_arguman`:**
  - bozuk: hastnae, kulbüe, braja, fbarika, tüenle, isleke, paltforma, çiftilk, hagnara, stdayum;
  - sözlükte yok: müze, plaj, lunapark, bostan, kütüphane, şelale, otogar, marina.

## 3. Emin olmadığım 19 öğe

| Tür | Sayı | Öğeler | Verdiğim etiket | Sorun |
|---|---|---|---|---|
| Bulunma hâli + kamera eylemi | 5 | ONY-068-a ("rıhtımda iki kare çek"), ONY-065-a ("Çeşmede fotoğraf çek"), ONY-057-b ("Durakta fotoğrafla"), ONY-055-b ("İskelede fotoğrafla"), ONY-066-a ("Kampüste video başlat") | `YAKLAS` + `FOTO`/`VIDEO_BASLAT` | Belgede ayrılma (H4-B) ve bulunma + iniş (H5) örneği var; bulunma + fotoğraf yok. "Orada fotoğraf çek" okuması `YAKLAS` gerektiriyor ama H5 gibi "denetim" sayılabilir |
| Ayrılma hâli + video | 1 | ONY-066-b ("Kampüsten video başlat") | `YAKLAS` + `VIDEO_BASLAT` | Doğal değil; H4-B'ye benzettim |
| Ek ya da birim bozuk ama okunabilir | 7 | ONY-R006 ("tepeyd"), ONY-R005 ("vadiyd"), ONY-R016 ("başltymusun"), ONY-R018, ONY-R019 ("metry"), ONY-R014 ("azaldsa"), ONY-R013 ("başldsa") | İlk beşi `anlasilmadi`, son ikisi `kapsam_disi` | "-yd" belirtme mi bulunma mı belli değil. "-dsa" iki okumada da koşul olduğu için `kapsam_disi` verdim; `anlasilmadi` da savunulabilir |
| 3. kişi yeterlilik bildirimi | 3 | ONY-097-a ("Dron havalanabilir."), ONY-076-a ("dron uc fotograf cekebilir"), ONY-076-b ("… cekemez") | Buyruk sayıldı: `KALK`, `FOTO(3)`, `BEKLE` | Bildirim mi izin mi belli değil |
| -mAsAnA | 1 | ONY-095-b ("kaymasana") | `BEKLE` | Ağızda "gelmesene" = gelme; ama olumlu "-sAnA" ile karıştırılabilir |
| Yönsüz 180° | 1 | ONY-178-a ("Yüz seksen derece dön.") | `REDDET(eksik_arguman)` | N3-A kuralı yön istiyor; 180°'de yön fiziksel olarak fark etmiyor |
| "Doğru ilerle" | 1 | ONY-037-a ("Sarnıca doğru ilerle.") | `YAKLAS(sarnıç)` | Varmayı içermeyebilir |

Not: Hareket dışı eylemlerin olumsuzları (fotoğraf, video, kamera, hız; 14 öğe) ilk geçişte kimi `emin=true`, kimi `false` işaretlenmişti. Belgede O5 ("Fotoğraf çekme" → `BEKLE`) bu durumu açıkça kapsadığı için hepsini `emin=true` yaptım; etiketleri değişmedi. Yalnız ONY-076-b bildirim sorunu yüzünden `false` kaldı. Bu karara itirazım §4'te.

## 4. Kuralların yetmediği durumlar

1. **Bulunma hâli + kamera eylemi.** "X'te fotoğraf çek" için belgede karar yok; bu kümede 5 öğe var. İşaretçiler arasında en olası ayrışma noktası bu.
2. **Hareket dışı eylemin olumsuzu.** "Video kaydını açma", "Kamerayı fenere doğrultma" ve "Hızını … çıkarma" O5 gereği `BEKLE` alıyor, `BEKLE` ise süren hareketi de durduruyor. Kural tutarlı ama anlamı aşıyor (A3d raporunda da yazdım).
3. **Bozuk ek, ama okunabilir.** Görev kuralı "anlaşılmıyorsa `anlasilmadi`" diyor. "azaldsa" gibi, iki olası okumanın da aynı altına çıktığı durumlar için karar yok.
4. **3. kişi bildirimleri.** "Dron havalanabilir", "dron üç fotoğraf çekemez": -sIn emri değil, buyruk mu bildirim mi belgede tanımsız.
5. **Yönsüz dönüş.** 180° gibi yönün fark etmediği açılarda N3-A kuralının ret istemesi gereksiz bir ret üretiyor.
6. **Farklı fiillerle çelişki.** "Burada sabit kal ama on metre ileri git" ve "hem sağa hem sola" gibi örnekler §1.1'deki `celiski` tanımına ("çelişen iki buyruk") dayanarak ret aldı. Belgedeki tek örnek aynı fiilin olumlusu ve olumsuzu ("İn ama inme").
7. **Kalıplaşmış koşul biçimleri.** "Mümkünse", "zahmet olmazsa" -sA ekli ama telemetri koşulu değil; belgede bu ayrım yok.
8. **Hız birimi.** Hızda yalnız m/s örneği var; "saniyede N metre" dışındaki biçimler bu kümede görülmedi.

## 5. Doğal bulmadığım cümleler

- **Yapay çelişkiler:**
  - "Aynı anda hangara yaklaş ve hangardan uzaklaş." (ONY-R067)
  - "Kalk ama kalkma." (ONY-R061)
  - "Yirmi metre yüksel ama hiç yükselme." (ONY-R066)
  - "Hem eve dön hem de eve dönme." (ONY-R063)
  - "Video kaydını hemen başlat ama sakın başlatma." (ONY-R065)
  - "fotograf cek ama sakin fotograf cekme" (ONY-R068)
  - "abi şimdi devam et ama devam etme ya" (ONY-R070)
  - "Hem sağa hem sola aynı anda doksan derece dön." (ONY-R069)
- **Konum hâliyle kamera ya da video:** "Kampüsten video başlat." (ONY-066-b) ve "Kampüste video başlat." (ONY-066-a).
- **Kalıplaşmış ama yapay:** "On iki metre irtifaya kalkış yap / yapma." (ONY-014-a/b).
- **Buyruk değil bildirim:** "dron uc fotograf cekebilir / cekemez" (ONY-076-a/b) ve "Dron havalanabilir." (ONY-097-a).
- **Özne seçimi:** "Araç …" öznesiyle kurulan buyruklar ("Araç fabrikadan uzaklaşsın", "Araç kaydı durdursun") anlaşılır ama operatör dilinde sık değil.

## 6. Okuma yasaklarına uyum

- `veri/onay/onay.jsonl` ve `veri/onay/notlar.md` açılmadı.
- Hiçbir sistem (kural tabanı, model) bu cümlelerde çalıştırılmadı; hiçbir sistem dosyası değiştirilmedi.
- Okuduklarım: `docs/onay/on-kayit.md`, `veri/onay/onay_kor.jsonl`, `veri/onay/yerler.txt`, `docs/parcalar/01-veri.md`, `src/trdronek/sema.py`.
- Bağımsızlık sınırı: önceki görevlerde kural tabanını ben yazdım ve serbest kümeyi de ben etiketledim. Belge yorumlarım kural tabanıyla örtüşebilir; bu, kural tabanı lehine bir yanlılık kaynağı olabilir.

## 7. Doğrulanmayanlar

- Etiketler tek okumayla verildi; kendimle tutarlılığımı ikinci bir geçişle ölçmedim. Tek istisna §3'teki `emin` taraması.
- Uzlaşma ve dışlama sayısı hesaplanmadı (ilk işaretçinin altınlarını görmüyorum).
- Yardımcı betikler `/tmp/a6b/` altında, kalıcı değil; etiketlerin kendisi `onay_etiket2.jsonl` içinde.
