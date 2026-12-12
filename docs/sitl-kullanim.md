# ArduCopter SITL'de Canlı Deneme

> 🇬🇧 English: [sitl-kullanim.en.md](sitl-kullanim.en.md)

Türkçe komut yazılır → `Kural-v3` plana çevirir → plan pymavlink ile ArduCopter SITL'deki araca gönderilir.

![SITL demo uçuşu](img/sitl_demo.png)

*`sitl/demo_ucus.py` varsayılan senaryosu (ArduCopter 4.7.3 SITL, ×5 hızlandırma). "iskeleye **inmeden** fotoğraf çek" komutunda araç havada kalıp çeker; "iskeleye **inince** fotoğraf çek" komutunda iskeleye gidip iner, sonra çeker. "kuşa uç" `eksik_arguman` ile reddedilir ve araca komut gitmez.*

## 1. SITL ikilisini derleme

ArduCopter SITL ikilisi depoda yoktur (GPLv3). Uçuş doğrulamasında kullanılan sürüm `sitl/git-version.txt` dosyasında yazar (`Copter-4.7.3`). Linux'ta ya da Windows'ta WSL2 (Ubuntu) içinde:

```bash
git clone --depth 1 --branch Copter-4.7.3 https://github.com/ArduPilot/ardupilot
cd ardupilot && git submodule update --init --recursive --depth 1
pip install empy==3.3.4 future pexpect
./waf configure --board sitl
./waf copter                       # 2 çekirdekte ~5 dk
cp build/sitl/bin/arducopter /yol/tr-dron-ek/sitl/
```

Yerel Windows'ta Mission Planner'ın simülasyon için indirdiği `ArduCopter.exe` de kullanılabilir; yolu `--ikili` ya da `TRDRONEK_SITL` ortam değişkeniyle verilir.

## 2. Kurulum

```bash
cd tr-dron-ek
pip install -e . pymavlink
```

## 3. Etkileşimli uçuş (`sitl/canli.py`)

```bash
PYTHONPATH=src python sitl/canli.py
```

SITL başlar, araç ~30 s içinde hazır olur (EKF/GPS) ve `>` istemi çıkar. Araç yerde başlar; ilk komut kalkış olmalıdır. Tüm komutlar aynı uçuşta sırayla yürütülür. Çıkmak için `çık` ya da boş satır.

```
> 10 metreye kalk
> kuleye 5 metre yaklaş
> binaya bak ve 3 fotoğraf çek
> 90 derece sağa dön
> hızını 3 metreye düşür
> 5 saniye bekle
> eve dön
```

Her komut için çözülen plan ve sonrasındaki araç durumu yazdırılır:

```
> 10 metreye kalk
  plan: {"tip": "plan", "adimlar": [{"eylem": "KALK", "irtifa_m": 10.0}]}
  bitti (13.9 s): kip GUIDED, silahlı, kuzey 0.0 m, doğu -0.0 m, irtifa 10.0 m, baş 360°, foto 0
```

| Seçenek | Açıklama |
|---|---|
| `--komut "…"` (tekrarlanabilir) | Komutları sırayla yürütüp çıkar (etkileşimsiz) |
| `--ikili YOL` | SITL ikilisi (varsayılan `TRDRONEK_SITL`, yoksa `sitl/arducopter`) |
| `--ornek N` | SITL örnek numarası; MAVLink TCP `5760+10·N` (varsayılan N=1 → 5770) |
| `--fg` | FlightGear görüntüsü (UDP `5503+10·N`) |

**Yer adları:** `sitl/yurutucu.py` içindeki `SAHNE` (bina, kule, direk, ağaç, köprü, …) ile `src/trdronek/taban/yerler_pilot.txt` sözlüğü birleşir; sözlükteki yerler 150 m çitin içinde 38 m / 58 m halkalara yerleştirilir (toplam 58 yer). Liste başlangıçta yazdırılır.

## 4. Demo uçuşu ve grafik (`sitl/demo_ucus.py`)

```bash
PYTHONPATH=src python sitl/demo_ucus.py --hizlandirma 5 --png docs/img/sitl_demo.png
PYTHONPATH=src python sitl/demo_ucus.py --komut "15 metreye kalk" --komut "camiye git" --komut "in"
```

`canli.py` ile aynı akıştır; ek olarak hızlandırma alır, telemetri izini `sitl/calisma/demo_iz.json` dosyasına yazar ve `--png` verilirse üstten görünüm + irtifa grafiği çizer (matplotlib gerekir).

## 5. Tek planı doğrudan yürütme

Çözücüyü atlayıp altın plan biçiminde bir planı uçurmak için:

```bash
python sitl/yurutucu.py --plan '{"tip":"plan","adimlar":[{"eylem":"FOTO","adet":3}]}' \
                        --baslangic '{"havada": true, "irtifa_m": 15}' --hizlandirma 5
```

## Not: çoklu fotoğrafta aralık

ArduPilot `MAV_CMD_IMAGE_START_CAPTURE` komutunda adet > 1 iken 0 s aralığı reddeder (`AP_Camera::take_multiple_pictures`, `time_interval_ms == 0 → false`). Çözücü "3 fotoğraf çek" gibi aralıksız komutlarda `aralik_s: null` üretir; yürütücü bu durumda 1 s aralık gönderir (`sitl/yurutucu.py`, `foto`). Bu düzeltmeden önce aralıksız çoklu çekim komutları SITL'de hiç fotoğraf üretmiyordu; `sitl/sonuclar/` altındaki eski koşularda çoklu çekim yalnız `aralik_s: 1` ile denenmişti.
