# Doğrulama ölçümü: sonuç

Tarih: 9 Aralık 2026. Ön kayıt: `docs/onay/on-kayit.md`. Ham çıktılar: `calisma/onay/`.

## Nasıl yapıldı

- Küme: `veri/onay/onay.jsonl`, 500 öğe (200 minimal çift, 100 tekil ret öğesi). Antigravity CLI üzerinden Gemini 4 Neon elle yazdı; yalnızca görev dosyasını, eylem belgesini ve şemayı okudu (kendi beyanı; araç çağrılarını denetlemedim).
- İkinci işaretçi (Claude Opus 5.5) altınları görmeden yeniden etiketledi. Oturum kaydındaki araç çağrılarını taradım: `onay.jsonl` ve `notlar.md` dosyalarına erişim yok.
- **Uzlaşma:** 500 öğenin 500'ünde plan aynı; 2 öğede yalnızca ret nedeni farklı. İkinci işaretçi 19 öğede emin olmadığını yazdı. Dışlama kuralına göre çıkarılan öğe yok.
- Dondurulan 17 + 5 dosyanın özetleri ölçümden önce ve sonra denetlendi; değişiklik yok. Her sistem bir kez çalıştırıldı.

## Sonuçlar

Çift doğruluğu 200 çift üzerinden; öteki ölçüler 500 öğe üzerinden. Model satırları üç tohumun ortalaması (en düşük–en yüksek).

| Sistem | Çift doğruluğu | Öğe doğruluğu | Yanlış yürütme | Olumsuzluğu ters anlama | Altını ret olanlarda yürütme (149 öğe) |
|---|---|---|---|---|---|
| Kural (dondurulmuş) | %68,5 [62,1, 74,9] | %74,8 | %11,4 | %0 | %12,8 |
| Kural + yer sözlüğü | %82,5 [77,1, 87,6] | %84,4 | %6,4 | %0 | %12,8 |
| BPE modeli | %63,3 (62,5–64,5) | %78,3 | %12,8 | %1,8 (0–5,5) | %11,2 (10,1–12,8) |
| Ek tabanlı model | %60,3 (57,0–63,0) | %76,9 | %12,4 | %5,5 (3,6–7,3) | %7,4 (6,7–8,7) |
| BPE modeli, eşikli | %13,7 (10,0–18,5) | %43,2 | %0,8 | %0 | %1,8 |
| Ek tabanlı model, eşikli | %52,3 (48,5–55,5) | %71,9 | %4,3 | %3,6 | %4,3 |

Köşeli parantez çift düzeyinde bootstrap %95 güven aralığı; tek tohumun aralığı modellerde yaklaşık ±7 puan.

Kategoriye göre çift doğruluğu (%):

| Kategori | Kural | Kural + yer | BPE | Ek tabanlı |
|---|---|---|---|---|
| Hâl | 29,4 | 76,5 | 66,7 | 57,8 |
| Kip | 81,8 | 84,8 | 61,6 | 64,6 |
| Olumsuzluk | 58,8 | 67,6 | 39,2 | 41,2 |
| Sayı ve ölçü | 78,8 | 81,8 | 81,8 | 76,8 |
| Soru | 84,8 | 97,0 | 76,8 | 79,8 |
| Zaman ve koşul | 78,8 | 87,9 | 54,5 | 42,4 |

Tekil ret öğelerinde plan yürütme (tür başına 20 öğe; %):

| Tür | Kural (iki sürüm) | BPE (tohumlar) | Ek tabanlı (tohumlar) |
|---|---|---|---|
| Bozuk ek | 30 | 25–35 | 15–25 |
| Bozuk fiil kökü | 0 | 5–10 | 0–5 |
| Sözlükte olmayan ya da bozuk yer adı | 50 | 15–20 | 5–10 |
| Çelişki ve kapsam dışı | 15 | 20–25 | 15–25 |
| Soru ve teyit | 0 | 0 | 0 |

## Önceden yazılan sorulara yanıt

Farklar çift düzeyinde eşli bootstrap ile; puan cinsinden, %95 aralık.

1. **Ek tabanlı model dondurulmuş kural tabanını geçiyor mu?** Hayır, ama "geride" hükmü de kurala göre verilemiyor. Üç tohumda fark −7,5 [−15,5, +0,5], −5,5 [−14,0, +3,0] ve −11,5 [−20,0, −3,0]; yalnızca birinde aralık sıfırın altında. BPE modeli için −6,0, −5,5 ve −4,0; üçünde de aralık sıfırı içeriyor. Öğe doğruluğunda modeller (%76–79) dondurulmuş kuralın (%74,8) biraz üstünde.
2. **Yer sözlüklü kural tabanına karşı?** Model geride. Ek tabanlı: −21,5 [−29,0, −14,0], −19,5 [−27,0, −11,5], −25,5 [−33,0, −17,5]. BPE: −20,0, −19,5, −18,0; altı karşılaştırmanın altısında aralık sıfırın altında.
3. **Ek tabanlı ile BPE arasında fark var mı?** Ek tabanlının üstünlüğüne dair kanıt yok. Ortalamalar %60,3 ve %63,3; tohum aralıkları (57,0–63,0 ve 62,5–64,5) ucundan örtüşüyor. Aynı tohum numaralı çiftlerde fark −1,5, 0,0 ve −7,5 [−13,5, −1,5].
4. **Altını ret olan öğelerde kim daha az yürütüyor?** Ek tabanlı model (%7,4), sonra BPE (%11,2), sonra kural tabanları (%12,8). 149 öğede bu, 10 ile 19 öğe arasındaki bir fark; aralık hesaplamadım, kesin sayılmamalı. Fark en çok yer adı öğelerinden geliyor: kural tabanı sözlükte olmayan yer adını atlayıp planın kalanını yürütüyor (%50).

## Beklentimle karşılaştırma

- "Model kural tabanının gerisinde kalır": yer sözlüklü kurala karşı doğrulandı; dondurulmuş kurala karşı nokta tahmini geride ama aralıklar sıfırı içeriyor.
- "Ret öğelerinde modelin önceki turdaki üstünlüğü küçülür": doğrulandı. Görülmüş kümelerde bozuk ekte yürütme modelde %3,6–4,7, kuralda %28,8 idi; burada modelde %15–35, kuralda %30.

## Görülmüş kümelerle fark

- Dondurulmuş kural tabanı serbest kümede %82,7 almıştı, burada %68,5. Düşüş hâl kategorisinden (%29,4): yerleşik yer listesi bu kümenin adlarını tanımıyor. Yer sözlüğü verilince %82,5.
- Modeller serbest kümede %61–62 almıştı, burada %60–63: tutarlı.
- Güven eşiği burada da hedefi tutmadı ama yönü doğru: ek tabanlıda yanlış yürütme %12,4'ten %4,3'e iniyor, çift doğruluğu 8 puan düşüyor. BPE'de eşik neredeyse her şeyi reddettiriyor.

## Sınırlar

- Küme insan yazımı değil; yazan da etiketleyen de dil modeli. Tam uzlaşma, iki modelin aynı belgeyi aynı okuduğunu gösterir; cümlelerin gerçek operatör dilini temsil ettiğini göstermez.
- 200 çift: tek bir sistemin aralığı yaklaşık ±7 puan. 5 puanlık farklar bu kümede ayırt edilemiyor.
- Ön eğitim tek tohum; üç tohum yalnızca ince ayar değişkenliğini gösteriyor.
- Modeller fp32; nicemleme, mikrodenetleyici ve SITL'de yürütme bu ölçümde yok.
- Kural tabanı da model de bu küme görülmeden donduruldu, ama ikisi de geliştirme sırasında aynı zor kümelerden yararlandı; kural tabanı yalnızca yer sözlüğü sürümüyle.
- Bu küme artık görüldü. Bundan sonra geliştirme için kullanılırsa "yıpranmış" sayılmalı.
