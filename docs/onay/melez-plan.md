# Melez sistem: ölçüm planı

Tarih: 9 Aralık 2026. Hesaplamadan önce yazıldı. Bu ölçüm ön kayıtlı doğrulama ölçümünün parçası değil; doğrulama kümesi artık görüldü, buradaki her sayı keşif amaçlıdır.

## Tanım

Önce kural tabanı çalışır. Kural tabanı bir plan ya da "anladım ama yapmam" türünden bir ret (`soru`, `teyit`, `kapsam_disi`, `celiski`) verirse sonuç odur. Kural tabanı "anlamadım" türünden bir ret verirse modelin tahmini kullanılır.

- **Melez-A:** yalnızca `anlasilmadi` retinde modele düşer.
- **Melez-B:** `anlasilmadi` ve `eksik_arguman` retlerinde modele düşer.

## Izgara

Kural tabanı: yer sözlüklü sürüm (ana) ve dondurulmuş sürüm. Model: BPE ve ek tabanlı, her biri 3 tohum, eşiksiz ve eşikli. Yeni eğitim yok; var olan tahmin dosyaları birleştirilir.

## Seçim kuralı

Yapılandırma yalnızca daha önce görülmüş yedi kümede seçilir: yer sözlüklü kural tabanıyla kurulan sekiz yapılandırma (A/B × BPE/ek × eşiksiz/eşikli) arasından, bozuk ek ve bozuk kök öğelerinde plan yürütme oranı kural tabanınınkini 5 puandan fazla aşmayanlar içinde, altı çift kümesindeki ortalama çift doğruluğu en yüksek olan. Seçilen yapılandırma doğrulama kümesinde ana sonuç olarak verilir; ızgaranın tamamı da gösterilir.

## Bilinen zayıflık

Model eğitimde bozuk ek ve bozuk kök örneklerini görülmüş kümelerle aynı yöntemle gördü; bu yüzden seçim ölçütündeki güvenlik sınırı görülmüş kümelerde iyimserdir. Doğrulama kümesindeki ret öğeleri bunu sınar.
