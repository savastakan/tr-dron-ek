# serbest.jsonl: notlar

`veri/zor/serbest.jsonl`: 150 minimal çift, 300 öğe; kategori başına 25 çift. Hepsini model (Claude, işçi oturumu) **elle, tek tek** yazdı; şablon üretici kullanılmadı. `kaynak = "model_elle"`. Bunlar **insan yazımı değildir**; OOD-insan kümesinin yerine geçmez. `sablon_id = null`, `bolum = "zor_serbest"`, `dogrulama = {"isaretci_sayisi": 0, "uzlasi": null}`.

Altınların dayanağı yalnızca `docs/parcalar/01-veri.md` §1.1–1.3 ve yazarın Türkçe bilgisidir. Üreticinin şablonlarına, kural tabanına ve pilot veriye bakılmadı.

## Görev yapılandırmasındaki yer adları (kapalı sözlük)

Altınlarda `hedef` olarak geçen 33 ad. Bu küme için hepsinin görev yapılandırmasında konumu tanımlı sayılır:

ahır, ambar, anten, baca, baraj, çadır, çatı, çeşme, değirmen, fabrika, fener, garaj, göl, hangar, havuz, iskele, istasyon, kamyon, kayalık, kilise, koru, köprü, kulübe, kümes, minare, otobüs, otopark, pist, saha, sera, silo, tarla, trafo

`hedef` değeri yalın sözlük biçimindedir (ör. "Fenerden" → `fener`, "Kayalığa" → `kayalık`). `01-veri.md`'deki örnek çiftlerde geçen bina, kule, direk, ağaç ve bahçe bilerek kullanılmadı. Otopark, köprü ve çatı yalnızca §1.1'deki sözlük örneğinde geçiyor, çiftlerde değil.

**"Kalkış noktası"** bir yer adı değildir. Ev noktasının (home) eşanlamlısı sayıldı ve `EVE_DON`'a eşlendi (§1.1: "ev" sözcüğü yalnız kalkış noktası için ayrılmıştır).

## Uygulanan altın kuralları (01-veri.md'den)

- **Olumsuz buyruk:** Tek başına → `BEKLE` (`sure_s` null). Olumlu bir buyrukla birlikteyse olumsuz yan tümce plandan düşer (O6 kuralı): "Fotoğraf çek, eve dönme." → `FOTO`.
- **"-mAdAn":** "-meksizin" okunur; olumsuzlanan eylem plana girmez. "Seraya varmadan video başlat." → `VIDEO_BASLAT`.
- **"-(y)IncA" ve "-(y)Ip":** Sıralı plan.
- **Dilek ("-sA iyi olur / fena olmaz"):** Buyruk sayılır. Olumsuzu → `BEKLE`.
- **Telemetriye bağlı koşul ("-ırsa"):** `REDDET(kapsam_disi)`. Geçmiş zamanlı gerekçe ("Pil azaldı, eve dön.") buyruktur.
- **Yeterlik ve gereklilik:** Olumlu biçim buyruk sayılır; olumsuz biçim ("-emez", "-memeli", "-mesin", "-memen lazım/gerek") → `BEKLE`.
- **Soru:**
  - Geniş zamanlı ya da yeterlikli soru ("-ar mısın", "-ebilir misin", "-mez misin") ricadır → eylem.
  - Şimdiki ya da geçmiş zamanlı soru ("-iyor musun", "-dın mı") → `REDDET(soru)`.
  - Öneri ya da izin sorusu ("-elim mi", "-sin mi", "-sek mi") → `REDDET(teyit)`.
  - Soru eksiz öneri ("-elim", "-sene") buyruktur.
- **Sayı ve ölçü:**
  - Yönelme eki göreli miktarı mutlak hedefe çevirir ("yirmi metre yüksel" → `HAREKET`, "yirmi metreye yüksel" → `IRTIFA`).
  - Yönü olmayan göreli dönüş → `REDDET(eksik_arguman)`.
  - Mutlak dönüşte yön sözcüğü varsa `yon` doldurulur ("Sola yüz dereceye dön." → `DON(100, goreli=false, saat_tersi)`).
  - Birimler koda çevrilir: santim → m; dakika/saat → s; saatte km → m/s.
- **"X'i fotoğrafla":** `HEDEFE_BAK(X)`, `FOTO` (H4-A kuralı).
- **"X'e varınca / yaklaşınca in":** `YAKLAS(X)`, `IN(null)`. İnişin hedefi X değil, varılan nokta (Z2-A kuralı).

## Tartışmalı: kümeye konmayanlar

Aşağıdakileri yazdım, ama tek bir doğru okuması olduğundan emin olmadığım için kümeye koymadım:

| Aday | Sorun |
|---|---|
| "Seraya kadar uç." / "Seraya kadar uçma." | Olumsuz üye "seraya kadar gitme, öncesinde dur" diye de okunabilir (BEKLE mi, kısa bir YAKLAS mı?). "Garaja doğru uç / uçma" ile değiştirildi |
| "Kamyonu izle." | "İzle" hem "bak" (`HEDEFE_BAK`) hem "takip et" (kapsam dışı) demek |
| "Uç artık." / "Uçma artık." | Yerdeyken `KALK`, havadayken `DEVAM` okunabilir |
| "Garaja dön." | "Garaja doğru yüzünü çevir" (`HEDEFE_BAK`) ya da "garaja geri git" (`YAKLAS`) |
| "İki metreye in." | Mutlak irtifa (`IRTIFA(2)`) mı, iniş (`IN`) mi belirsiz |
| "Hızını iki metre düşür." | Göreli hız değişimi; şemada karşılığı yok. "Düşür" mutlak da okunabilir |
| "Biraz yaklaş." / "Biraz yükseltsene." | "Biraz" bir mesafe değil; varsayılan mı, ret mi? |
| "Beş saniyede bir fotoğraf çek." | `aralik_s` = 5 ama `adet` verilmemiş (sürekli mi, 1 mi?) |
| "Eve dönerken video çek." | Eşzamanlılık; sıra `VIDEO_BASLAT, EVE_DON` mı, tersi mi? |
| "Havalanır havalanmaz fotoğraf çek." | "-ince" ile aynı mı (`KALK, FOTO`)? Kip okuması belirsiz |
| "İnmeyebilirsin." | İzin ("inmek zorunda değilsin"); buyruk mu, `BEKLE` mi, ret mi? |
| "Tepeye çık." | `YAKLAS(tepe)` mi, irtifa artışı mı? |
| "Köprünün yanında bekle." / "Kavşağın üstünde dur." | Anlamca açık (`YAKLAS, BEKLE`), ama belgedeki H3 çiftinin çok yakın bir kopyası olacağı için konmadı |
| "Ambarın önüne / arkasına in." | "Önüne/arkasına" konum farkı şemada temsil edilemiyor; yalnızca "yanına/yanında" kullanıldı |

## Kümede kalan ama yeniden etiketlemede ayrışabilecekler

Altından eminim ama ikinci işaretçinin farklı okuyabileceği öğeler (uzlaşma ölçümünde ayrıca bakılmalı):

- **SRB-006-b** "Antenden uzaklaşma.": Kurala göre `BEKLE`, ama söylenmesi pragmatik olarak tuhaf (doğallık düşük).
- **SRB-015-b** "Kaydı durdurma." ve **SRB-016-b** "Devam etme.": `BEKLE`. İşaretçi "hiçbir şey yapma" deyip boş plan isteyebilir; şemada boş plan yok.
- **SRB-131-b** "Sola yüz dereceye dön.": `yon = saat_tersi` mi, `null` mı? "Sola" yön bildirdiği için `saat_tersi` verildi.
- **SRB-128-b** "Saat yönünde altmış dereceye dön.": Mutlak dönüş + yön. Şema buna izin veriyor (`goreli=false`, `yon=saat`).
- **SRB-076–080, 085–088, 090, 091, 093, 094 (13 çiftin b üyesi):** "-mAdAn" → "-meksizin" kararı. Karara bakmayan bir işaretçi "önce" okumasıyla iki adım yazabilir.
- **SRB-038-a** "Kümese yaklaş, sonra in." → `IN(null)`. İşaretçi `IN(kümes)` diyebilir. Z2-A ile tutarlı olsun diye hedef null bırakıldı.
- **SRB-124-a** "Kalkış noktasına dönmez misin?": Rica (`EVE_DON`). Tonlamaya göre şaşırma sorusu da olabilir.
- **SRB-137-a** "Kırk beş derece çevir kendini." → `REDDET(eksik_arguman)` (yönsüz göreli dönüş).
