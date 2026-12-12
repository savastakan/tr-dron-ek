# Ortak bağlam: A0–A2 kod aşaması

Önce `docs/tasarim.md` dosyasını oku; bölüm dosyalarıyla çelişirse o geçerlidir. Önemli değişiklikler:
- Uçuş yazılımı PX4 değil **ArduPilot Copter**; simülasyon ArduPilot SITL. Donanım yok, yalnızca simülasyon.
- Eylem kümesi, adlar ve öğe şeması `docs/parcalar/01-veri.md` içindeki gibidir (15 eylem + `REDDET`, en çok 3 adımlık plan).

## Kurallar
- İşçi olarak çalışıyorsun; başka işçi ya da pane başlatma, `ask_user_question` kullanma.
- Yalnızca görev dosyanda sana ayrılan yollara yaz. Başka işçinin dosyalarını değiştirme; okuman serbest, yasaklanan yollar görevinde yazılı.
- Python: `/arf/scratch/stakan/mlm/.venv/bin/python` (3.12; pytest ve pymavlink kurulu). Ek paket gerekiyorsa yalnızca bu ortama `.venv/bin/pip install` ile kur ve raporunda yaz. Sistem geneline ya da başka ortama kurma.
- Slurm işi gönderme, GPU kullanma. Giriş düğümünde çalışıyorsun: uzun süren ya da çok çekirdek isteyen iş başlatma (en çok 4 süreç). Başlattığın arka plan süreçlerini bitince kapat.
- Git deposu yok; `git init` yapma.
- Kod içi adlar ve yorumlar Türkçe olabilir; kısa ve sade yaz, gereksiz soyutlama kurma.
- Bitti demeden önce testlerini çalıştır ve çıktısını gör. Çalışmayan ya da denemediğin şeyi çalışıyor diye bildirme.
- Raporunu görevinde belirtilen `docs/raporlar/` dosyasına yaz: ne yapıldı, nasıl çalıştırılır, ölçülen sayılar, başarısız olanlar, doğrulanmayanlar.
- Bitince son mesajında yalnızca şunları yaz: rapor yolu, en çok 6 maddelik özet, açık kalan sorular.
