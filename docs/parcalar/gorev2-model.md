# Görev A0: ArduPilot SITL'de eylemleri denemek

Yazabileceğin yollar: `sitl/`, `docs/raporlar/A0-sitl.md`.

1. ArduPilot Copter SITL'i kur. Önce hazır ikiliyi dene: https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/arducopter (varlığı doğrulandı). Varsayılan parametre dosyasını ArduPilot deposundan tek dosya olarak indir. Çalışmazsa kaynak koddan derlemeyi dene; o da olmazsa nedenini raporla ve dur.
2. `sitl/yurutucu.py` yaz: `docs/parcalar/01-veri.md` §1.1'deki JSON planı alır, pymavlink ile SITL'e gönderir. Her eylem için bir işlev.
3. 15 eylemin her birini SITL'de tek tek yürüt ve telemetriyle sonucu ölç (konum, irtifa, baş açısı, yerde/havada, kip). Her eylem için: gönderilen MAVLink komutu ya da iletisi, ArduPilot'un yanıtı (COMMAND_ACK), ölçülen son durum, çalıştı mı.
4. ArduPilot'ta çalışmayan ya da farklı davranan eylemler için çalışan bir karşılık bul (ör. `SET_POSITION_TARGET_LOCAL_NED`, GUIDED kip) ve dene. Eylem tablosunda önerdiğin değişiklikleri raporda ayrı bir tabloda ver; `01-veri.md` dosyasını değiştirme.
5. `sitl/puanla_durum.py` yaz: altın plan ile yürütme sonrası telemetriyi karşılaştıran durum yüklemleri (`docs/parcalar/03-olcum.md` §A.4'teki tablo, Bölüm 1 adlarıyla). Altın planların kendisi bu yüklemleri geçmeli; her eylem için en az 3 kez dene ve geçme oranını yaz.
6. Bir komutun simülasyonda gerçek zamana göre ne kadar sürdüğünü ve hızlandırma (`--speedup`) ile ne kadara indiğini ölç; 4000 test öğesi için toplam süreyi tahmin et.

Kamera eylemleri (`FOTO`, `VIDEO_*`) SITL'de kamera olmadan sınanamayabilir; o durumda komutun kabul edilip edilmediğini yaz ve nasıl puanlanabileceğini öner.
