"""TR-Dron-Ek planlarını ArduPilot Copter SITL'de pymavlink ile yürütür.

Plan biçimi docs/parcalar/01-veri.md §1.1 / §1.3'teki `altin` alanıdır:
  {"tip": "plan", "adimlar": [{"eylem": "KALK", "irtifa_m": 10}, ...]}
  {"tip": "reddet", "neden": "anlasilmadi"}

Kullanım (tek plan):
  .venv/bin/python sitl/yurutucu.py --plan '{"tip":"plan","adimlar":[{"eylem":"KALK","irtifa_m":10}]}'

Bağlantı tcp:127.0.0.1:5760+10*ornek. Konumlar EKF yerel NED çerçevesinde
(kuzey x, doğu y, metre); irtifa ev noktasına göre yukarı pozitif.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import time
from typing import Any

from pymavlink import mavutil
from pymavlink.dialects.v20 import ardupilotmega as M

KOK = os.path.dirname(os.path.abspath(__file__))
IKILI = os.path.join(KOK, "arducopter")
PARAM = os.path.join(KOK, "copter.parm")
EV = (-35.363261, 149.165230, 584.0, 0.0)  # lat, lon, rakım, baş

# Sahne: yer adı -> (kuzey, doğu) metre, ev noktasına göre. Çit yarıçapı 150 m.
SAHNE = {
    "bina": (40.0, 0.0), "kule": (0.0, 40.0), "direk": (-30.0, 20.0),
    "ağaç": (25.0, -25.0), "köprü": (-40.0, -10.0), "bahçe": (15.0, 30.0),
    "depo": (-20.0, -35.0), "otopark": (50.0, 30.0), "park": (-45.0, 35.0),
    "okul": (60.0, -20.0), "cami": (-60.0, 0.0), "silo": (30.0, 55.0),
    "çatı": (40.0, 5.0),
}

# Seçenekler: konum komutunun nasıl gönderileceği vb. (bkz. rapor, öneri tablosu)
AYAR = {
    "konum_yolu": "reposition_int",  # reposition_int | reposition_long | local_ned
    "in_hedefli": "git_sonra_in",   # nav_land | git_sonra_in
    "bekle_yolu": "durdur",         # durdur (LAND/RTL->GUIDED, hareketliyse BRAKE) | pause (yalnız DO_PAUSE_CONTINUE)
}

AKIS_HZ = 10


def sitl_baslat(hizlandirma=1, ornek=0, dizin=None, kamera=True, ek_param=None, ek_arg=(), df_gunlugu=False):
    """SITL sürecini başlatır; Popen döndürür. dizin: eeprom ve günlüklerin yeri."""
    dizin = dizin or os.path.join(KOK, "calisma", f"i{ornek}")
    parm = os.path.join(dizin, "ek.parm")
    try:
        os.makedirs(dizin, exist_ok=True)
        with open(PARAM) as kaynak:
            varsayilan = kaynak.read()
        with open(parm, "w") as f:
            f.write(varsayilan)
            # Konum komutlarında baş açısı değişmesin; yalnız DON/HEDEFE_BAK çevirsin
            f.write("\nWP_YAW_BEHAVIOR 0\n")
            if not df_gunlugu:
                # Koşu başına ~4 MB DataFlash günlüğü; toplu puanlamada kapalı
                f.write("\nLOG_BACKEND_TYPE 0\n")
            if kamera:
                # Scripting arka uçlu sanal kamera: foto ve video komutları kabul edilir,
                # CAMERA_FEEDBACK gelir; scripts/kamera_durum.lua video durumunu STATUSTEXT ile bildirir
                f.write("\nCAM1_TYPE 7\nSCR_ENABLE 1\n")
                os.makedirs(os.path.join(dizin, "scripts"), exist_ok=True)
                shutil.copy(os.path.join(KOK, "scripts", "kamera_durum.lua"), os.path.join(dizin, "scripts"))
            for k, v in (ek_param or {}).items():
                f.write(f"\n{k} {v}\n")
    except OSError as e:
        raise RuntimeError(f"SITL çalışma dizini hazırlanamadı ({dizin}): {e}") from e
    komut = [IKILI, "-w", "--model", "+", "--speedup", str(hizlandirma),
             "--defaults", parm, "-I", str(ornek),
             "--home", ",".join(str(v) for v in EV), *ek_arg]
    try:
        with open(os.path.join(dizin, "sitl.log"), "w") as gunluk:
            # Popen tanıtıcıyı çoğaltır; dosyayı burada kapatmak süreci etkilemez
            return subprocess.Popen(komut, cwd=dizin, stdout=gunluk, stderr=subprocess.STDOUT)
    except OSError as e:
        raise RuntimeError(f"SITL başlatılamadı: {e}") from e


def mesafe(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def aci_farki(a, b):
    """İki baş açısı arasındaki işaretli fark (derece, -180..180)."""
    return (a - b + 180.0) % 360.0 - 180.0


class Arac:
    def __init__(self, ornek=0, zaman_asimi=60):
        adres = f"tcp:127.0.0.1:{5760 + 10 * ornek}"
        bas = time.time()
        while True:
            try:
                self.m = mavutil.mavlink_connection(adres, source_system=255, autoreconnect=True)
                break
            except OSError:
                if time.time() - bas > zaman_asimi:
                    raise
                time.sleep(0.5)
        self.m.wait_heartbeat(timeout=zaman_asimi)
        self.d = {"t": 0.0, "x": 0.0, "y": 0.0, "alt": 0.0, "vx": 0.0, "vy": 0.0, "vz": 0.0, "bas": 0.0,
                      "yer": None, "silahli": False, "kip": "", "hiz": 0.0, "foto": 0, "lat": 0, "lon": 0, "video": None}
        self.iz = []          # telemetri örnekleri
        self.gonderilen = []  # (sim_zaman, ad, komut, parametreler, ack)
        self.metinler = []
        self.ackler = []
        self.son_hedef: Any = None   # DEVAM için: ("konum", x, y, alt) ya da ("kip", "LAND"/"RTL")
        self.duraklatildi = False
        self.hiz_ayari: Any = None   # HIZ: her konum komutundan sonra yeniden gönderilir
        self._akis_iste()

    # --- telemetri ---
    def _akis_iste(self):
        for mid in (33, 32, 30, 245, 74, 0):
            self.m.mav.command_long_send(self.m.target_system, self.m.target_component,
                                         M.MAV_CMD_SET_MESSAGE_INTERVAL, 0,
                                         mid, 1e6 / AKIS_HZ, 0, 0, 0, 0, 0)

    def guncelle(self, bekle=0.0):
        """Gelen iletileri işler. bekle>0 ise en az bir ileti için o kadar bekler."""
        ilk = True
        while True:
            msg = self.m.recv_match(blocking=ilk and bekle > 0, timeout=bekle if ilk else 0)
            ilk = False
            if msg is None:
                return
            tip = msg.get_type()
            d = self.d
            if tip == "LOCAL_POSITION_NED":
                d.update(x=msg.x, y=msg.y, vx=msg.vx, vy=msg.vy, vz=msg.vz)
            elif tip == "GLOBAL_POSITION_INT":
                d.update(t=msg.time_boot_ms / 1000.0, alt=msg.relative_alt / 1000.0,
                         lat=msg.lat, lon=msg.lon)
                self.iz.append(dict(d))
            elif tip == "ATTITUDE":
                d["bas"] = math.degrees(msg.yaw) % 360.0
            elif tip == "EXTENDED_SYS_STATE":
                d["yer"] = {M.MAV_LANDED_STATE_ON_GROUND: "yerde",
                            M.MAV_LANDED_STATE_IN_AIR: "havada",
                            M.MAV_LANDED_STATE_TAKEOFF: "kalkiyor",
                            M.MAV_LANDED_STATE_LANDING: "iniyor"}.get(msg.landed_state, "bilinmiyor")
            elif tip == "HEARTBEAT" and msg.type != M.MAV_TYPE_GCS:
                d["silahli"] = bool(msg.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
                d["kip"] = mavutil.mode_string_v10(msg)
            elif tip == "VFR_HUD":
                d["hiz"] = msg.groundspeed
            elif tip == "CAMERA_FEEDBACK":
                d["foto"] += 1
            elif tip == "STATUSTEXT":
                self.metinler.append((d["t"], msg.text))
                if msg.text.startswith("KAMERA video="):
                    d["video"] = msg.text.startswith("KAMERA video=1")
            elif tip == "COMMAND_ACK":
                self.ackler.append(msg)

    def sim_bekle(self, saniye):
        hedef = self.d["t"] + saniye
        while self.d["t"] < hedef:
            self.guncelle(0.5)

    def kosul_bekle(self, kosul, zaman_asimi, sabit=0.0):
        """kosul(d) `sabit` sim saniye boyunca doğru kalana dek bekler. Başarı döndürür."""
        bas = self.d["t"]
        dogru_bas = None
        while self.d["t"] - bas < zaman_asimi:
            self.guncelle(0.5)
            if kosul(self.d):
                if dogru_bas is None:
                    dogru_bas = self.d["t"]
                if self.d["t"] - dogru_bas >= sabit:
                    return True
            else:
                dogru_bas = None
        return False

    def durulmayi_bekle(self, zaman_asimi=60.0):
        """Araç durana (yatay ve dikey hız küçük, baş sabit) ya da yere inip motor kapanana dek bekler."""
        son_bas = [self.d["bas"]]

        def dur(d):
            donme = abs(aci_farki(d["bas"], son_bas[0]))
            son_bas[0] = d["bas"]
            if not d["silahli"]:
                return True
            return math.hypot(d["vx"], d["vy"]) < 0.2 and abs(d["vz"]) < 0.15 and donme < 0.5
        self.sim_bekle(1.0)
        return self.kosul_bekle(dur, zaman_asimi, sabit=2.0)

    # --- komut gönderme ---
    def _ack_bekle(self, komut, zaman_asimi=5.0):
        bas = time.time()
        while time.time() - bas < zaman_asimi:
            for i, a in enumerate(self.ackler):
                if a.command == komut:
                    del self.ackler[i]
                    return M.enums["MAV_RESULT"][a.result].name
            self.guncelle(0.2)
        return "ACK_YOK"

    def _kaydet(self, ad, komut, p, ack):
        self.gonderilen.append({"t": self.d["t"], "ad": ad, "komut": komut, "p": [None if isinstance(v, float) and math.isnan(v) else (round(v, 6) if isinstance(v, float) else v) for v in p], "ack": ack})
        return ack

    def long(self, komut, *p, ad=None):
        p = list(p) + [0] * (7 - len(p))
        self.ackler = [a for a in self.ackler if a.command != komut]
        self.m.mav.command_long_send(self.m.target_system, self.m.target_component, komut, 0, *p)
        return self._kaydet(ad or M.enums["MAV_CMD"][komut].name, komut, p, self._ack_bekle(komut))

    def int_(self, komut, cerceve, p1, p2, p3, p4, x, y, z, ad=None):
        self.ackler = [a for a in self.ackler if a.command != komut]
        self.m.mav.command_int_send(self.m.target_system, self.m.target_component, cerceve, komut,
                                    0, 0, p1, p2, p3, p4, x, y, z)
        return self._kaydet((ad or M.enums["MAV_CMD"][komut].name) + "(INT)", komut,
                            [p1, p2, p3, p4, x, y, z], self._ack_bekle(komut))

    def kip_ayarla(self, kip, zaman_asimi=10.0):
        no = self.m.mode_mapping()[kip]
        self.long(M.MAV_CMD_DO_SET_MODE, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, no, ad="DO_SET_MODE")
        return self.kosul_bekle(lambda d: d["kip"] == kip, zaman_asimi)

    # --- koordinat ---
    def yerelden_kuresele(self, x, y):
        """Yerel NED (ev noktasına göre) -> (lat*1e7, lon*1e7). Düz dünya yaklaşımı."""
        lat0, lon0 = EV[0], EV[1]
        lat = lat0 + x / 6378137.0 * 180.0 / math.pi
        lon = lon0 + y / (6378137.0 * math.cos(math.radians(lat0))) * 180.0 / math.pi
        return int(lat * 1e7), int(lon * 1e7)

    def konum(self):
        return (self.d["x"], self.d["y"])

    def konuma_git(self, x, y, alt):
        """Yatay (x,y) ve göreli irtifaya git; AYAR['konum_yolu'] seçer."""
        yol = AYAR["konum_yolu"]
        if yol == "local_ned":
            maske = 0b0000111111111000  # yalnız konum
            self.m.mav.set_position_target_local_ned_send(
                0, self.m.target_system, self.m.target_component, M.MAV_FRAME_LOCAL_NED,
                maske, x, y, -alt, 0, 0, 0, 0, 0, 0, 0, 0)
            return self._kaydet("SET_POSITION_TARGET_LOCAL_NED", 84, [x, y, -alt], "ileti(ACK yok)")
        self.son_hedef = ("konum", x, y, alt)
        if self.duraklatildi:
            # GUIDED duraklatılmışken ArduPilot yeni hedefi uygulamıyor (A0'da ölçüldü): önce sürdür
            self.long(M.MAV_CMD_DO_PAUSE_CONTINUE, 1)
            self.duraklatildi = False
        lat, lon = self.yerelden_kuresele(x, y)
        bayrak = 1  # MAV_DO_REPOSITION_FLAGS_CHANGE_MODE
        if yol == "reposition_long":
            ack = self.long(M.MAV_CMD_DO_REPOSITION, -1, bayrak, 0, math.nan, lat / 1e7, lon / 1e7, alt)
        else:
            ack = self.int_(M.MAV_CMD_DO_REPOSITION, M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
                            -1, bayrak, 0, math.nan, lat, lon, alt)
        if self.hiz_ayari is not None:
            # ArduPilot GUIDED yeni hedefte hızı varsayılana döndürüyor; hedeften SONRA gönder
            self.long(M.MAV_CMD_DO_CHANGE_SPEED, 1, self.hiz_ayari, -1)
        return ack


# ---------------- eylemler ----------------
YONLER = {"ileri": (1, 0), "geri": (-1, 0), "sag": (0, 1), "sol": (0, -1)}


def guided_ol(a):
    if a.d["kip"] != "GUIDED":
        a.kip_ayarla("GUIDED")


def kalk(a, irtifa_m=10, **_):
    if a.d["silahli"] and a.d["yer"] == "havada":
        return  # zaten havada; ArduPilot takeoff'u reddeder
    guided_ol(a)
    a.long(M.MAV_CMD_COMPONENT_ARM_DISARM, 1, ad="ARM")
    a.long(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, irtifa_m)
    a.kosul_bekle(lambda d: abs(d["alt"] - irtifa_m) < 0.5, 60)
    a.durulmayi_bekle()


def in_(a, hedef=None, **_):
    if not a.d["silahli"]:
        return
    if hedef is not None and AYAR["in_hedefli"] == "git_sonra_in":
        x, y = SAHNE[hedef]
        guided_ol(a)
        a.konuma_git(x, y, a.d["alt"])
        a.durulmayi_bekle(90)
        a.long(M.MAV_CMD_NAV_LAND)
        a.son_hedef = ("kip", "LAND")
    elif hedef is not None:
        lat, lon = a.yerelden_kuresele(*SAHNE[hedef])
        a.long(M.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, lat / 1e7, lon / 1e7, 0)
    else:
        a.long(M.MAV_CMD_NAV_LAND)
        a.son_hedef = ("kip", "LAND")
    a.kosul_bekle(lambda d: not d["silahli"], 120)


def eve_don(a, **_):
    if not a.d["silahli"]:
        return
    a.long(M.MAV_CMD_NAV_RETURN_TO_LAUNCH)
    a.son_hedef = ("kip", "RTL")
    a.kosul_bekle(lambda d: not d["silahli"], 180)


def bekle(a, sure_s=None, **_):
    if not a.d["silahli"]:
        return  # yerdeyse komut gitmez
    yol = AYAR["bekle_yolu"]
    hareketli = math.hypot(a.d["vx"], a.d["vy"]) > 0.3 or abs(a.d["vz"]) > 0.3
    if yol == "pause":
        a.duraklatildi = a.long(M.MAV_CMD_DO_PAUSE_CONTINUE, 0) == "MAV_RESULT_ACCEPTED"
    elif a.d["kip"] in ("LAND", "RTL", "AUTO", "SMART_RTL"):
        a.kip_ayarla("GUIDED")  # GUIDED'a girişte araç durma noktasında tutunur
    elif hareketli:
        # BRAKE, PAUSE'tan kısa mesafede durduruyor (A0: ~7 m/s'den 13 m'ye karşı 18 m)
        a.kip_ayarla("BRAKE")
        a.durulmayi_bekle()
        a.kip_ayarla("GUIDED")
    # havada asılıyken komut gitmez: durum zaten "bekle"
    a.sim_bekle(sure_s if sure_s else 3.0)


def devam(a, **_):
    """Son hareket hedefini (konum ya da LAND/RTL) yeniden verir."""
    h = a.son_hedef
    if h is None or not a.d["silahli"]:
        return
    if h[0] == "konum":
        a.konuma_git(*h[1:])
        a.durulmayi_bekle(120)
    else:
        a.kip_ayarla(h[1])
        a.kosul_bekle(lambda d: not d["silahli"], 180)


def hareket(a, yon, mesafe_m, **_):
    guided_ol(a)
    x, y, alt = a.d["x"], a.d["y"], a.d["alt"]
    if yon in ("yukari", "asagi"):
        alt += mesafe_m if yon == "yukari" else -mesafe_m
    else:
        ix, iy = YONLER[yon]
        b = math.radians(a.d["bas"])
        x += mesafe_m * (ix * math.cos(b) - iy * math.sin(b))
        y += mesafe_m * (ix * math.sin(b) + iy * math.cos(b))
    a.konuma_git(x, y, alt)
    a.durulmayi_bekle(90)


def irtifa(a, irtifa_m, **_):
    guided_ol(a)
    a.konuma_git(a.d["x"], a.d["y"], irtifa_m)
    a.durulmayi_bekle(90)


def _hedef_yonunde(a, hedef, mesafe_m, isaret):
    hx, hy = SAHNE[hedef]
    x, y = a.d["x"], a.d["y"]
    uz = mesafe((x, y), (hx, hy))
    if isaret > 0 and (mesafe_m is None or mesafe_m >= uz):
        return hx, hy
    ux, uy = (hx - x) / uz, (hy - y) / uz
    return x + isaret * mesafe_m * ux, y + isaret * mesafe_m * uy


def yaklas(a, hedef, mesafe_m=None, **_):
    guided_ol(a)
    a.konuma_git(*_hedef_yonunde(a, hedef, mesafe_m, +1), a.d["alt"])
    a.durulmayi_bekle(120)


def uzaklas(a, hedef, mesafe_m=20, **_):
    guided_ol(a)
    a.konuma_git(*_hedef_yonunde(a, hedef, mesafe_m if mesafe_m is not None else 20, -1), a.d["alt"])
    a.durulmayi_bekle(120)


def don(a, aci_derece, goreli=False, yon=None, **_):
    guided_ol(a)
    yon_p = {"saat": 1, "saat_tersi": -1, None: 0}[yon]
    a.long(M.MAV_CMD_CONDITION_YAW, aci_derece, 0, yon_p, 1 if goreli else 0)
    a.durulmayi_bekle()


def hedefe_bak(a, hedef, **_):
    guided_ol(a)
    lat, lon = a.yerelden_kuresele(*SAHNE[hedef])
    a.int_(M.MAV_CMD_DO_SET_ROI_LOCATION, M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
           0, 0, 0, 0, lat, lon, 0)
    a.durulmayi_bekle()


def foto(a, adet=1, aralik_s=None, **_):
    # ArduPilot çoklu çekimde 0 s aralığı reddeder (AP_Camera::take_multiple_pictures);
    # aralık verilmemişse çoklu çekim için 1 s kullan
    aralik = aralik_s or (1.0 if (adet or 1) > 1 else 0)
    a.long(M.MAV_CMD_IMAGE_START_CAPTURE, 0, aralik, adet, 0)
    a.sim_bekle(aralik * (adet or 1) + 1.0)


def video_baslat(a, **_):
    a.long(M.MAV_CMD_VIDEO_START_CAPTURE, 0, 0)
    a.sim_bekle(1.0)


def video_durdur(a, **_):
    a.long(M.MAV_CMD_VIDEO_STOP_CAPTURE, 0)
    a.sim_bekle(1.0)


def hiz(a, hiz_mps, **_):
    a.hiz_ayari = hiz_mps
    a.long(M.MAV_CMD_DO_CHANGE_SPEED, 1, hiz_mps, -1)
    a.sim_bekle(0.5)


EYLEMLER = {
    "KALK": kalk, "IN": in_, "EVE_DON": eve_don, "BEKLE": bekle, "DEVAM": devam,
    "HAREKET": hareket, "IRTIFA": irtifa, "YAKLAS": yaklas, "UZAKLAS": uzaklas,
    "DON": don, "HEDEFE_BAK": hedefe_bak, "FOTO": foto, "VIDEO_BASLAT": video_baslat,
    "VIDEO_DURDUR": video_durdur, "HIZ": hiz,
}


# ---------------- hazırlık ve plan ----------------
def hazir_ol(a, zaman_asimi=120):
    """EKF ve GPS hazır olana, yani GUIDED'da silahlanabilir olana dek bekler (silahlamaz)."""
    a.kosul_bekle(lambda d: d["t"] > 0, 30)
    bas = time.time()
    while time.time() - bas < zaman_asimi * 3:
        a.guncelle(0.5)
        # ArduPilot GPS sabitlenmeden GUIDED'a geçirmiyor; bunu hazırlık ölçütü olarak kullan
        no = a.m.mode_mapping()["GUIDED"]
        a.m.mav.command_long_send(a.m.target_system, a.m.target_component,
                                  M.MAV_CMD_DO_SET_MODE, 0, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, no, 0, 0, 0, 0, 0)
        if a._ack_bekle(M.MAV_CMD_DO_SET_MODE, 2) == "MAV_RESULT_ACCEPTED":
            a.m.mav.command_long_send(a.m.target_system, a.m.target_component,
                                      M.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)
            if a._ack_bekle(M.MAV_CMD_COMPONENT_ARM_DISARM, 3) == "MAV_RESULT_ACCEPTED":
                # deneme silahlaması başarılı: geri kapat
                a.m.mav.command_long_send(a.m.target_system, a.m.target_component,
                                          M.MAV_CMD_COMPONENT_ARM_DISARM, 0, 0, 0, 0, 0, 0, 0, 0)
                a._ack_bekle(M.MAV_CMD_COMPONENT_ARM_DISARM, 3)
                a.kosul_bekle(lambda d: not d["silahli"], 10)
                return True
        a.sim_bekle(2.0)
    return False


def baslangica_getir(a, baslangic=None):
    """baslangic_durumu: {"havada": bool, "irtifa_m": h, "konum": [x,y]?, "bas": derece?}"""
    b: dict = baslangic or {"havada": False}
    if b.get("havada"):
        kalk(a, b.get("irtifa_m", 10))
        konum = b.get("konum")
        if konum:
            a.konuma_git(float(konum[0]), float(konum[1]), b.get("irtifa_m", 10))
            a.durulmayi_bekle(90)
        if b.get("bas") is not None:
            don(a, b["bas"], goreli=False)
    a.gonderilen.clear()


def plani_yurut(a, altin, ek_bekleme=2.0):
    """Planı yürütür; kayıt sözlüğü döndürür (başlangıç/son durum, iz, gönderilenler)."""
    ilk = dict(a.d)
    iz_bas = len(a.iz)
    duvar_bas = time.time()
    hatalar = []
    if altin.get("tip") == "plan":
        for adim in altin["adimlar"]:
            arg = {k: v for k, v in adim.items() if k != "eylem"}
            try:
                EYLEMLER[adim["eylem"]](a, **arg)
            except Exception as e:  # noqa: BLE001 - yürütme hatası kayda geçsin
                hatalar.append(f"{adim['eylem']}: {e!r}")
    a.sim_bekle(ek_bekleme)
    return {"ilk": ilk, "son": dict(a.d), "iz": a.iz[iz_bas:], "gonderilen": list(a.gonderilen),
                "hatalar": hatalar, "sim_sure": a.d["t"] - ilk["t"], "duvar_sure": time.time() - duvar_bas,
                "metinler": [m for m in a.metinler if m[0] >= ilk["t"]]}


def calistir(altin, baslangic=None, hizlandirma=1, ornek=0):
    """SITL'i başlat, hazırla, planı yürüt, kapat. Kayıt döndürür."""
    p = sitl_baslat(hizlandirma, ornek)
    try:
        a = Arac(ornek)
        if not hazir_ol(a):
            raise RuntimeError("SITL hazır olmadı")
        hazir_duvar = time.time()
        baslangica_getir(a, baslangic)
        k = plani_yurut(a, altin)
        k["hazirlik_duvar_s"] = time.time() - hazir_duvar
        return k
    finally:
        p.terminate()
        p.wait(10)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, help="altin JSON")
    ap.add_argument("--baslangic", default='{"havada": true, "irtifa_m": 15}')
    ap.add_argument("--hizlandirma", type=float, default=1)
    ap.add_argument("--ornek", type=int, default=0)
    g = ap.parse_args()
    try:
        plan, bas_durum = json.loads(g.plan), json.loads(g.baslangic)
    except json.JSONDecodeError as e:
        raise SystemExit(f"Geçersiz JSON: {e}") from e
    k = calistir(plan, bas_durum, g.hizlandirma, g.ornek)
    k.pop("iz")
    print(json.dumps(k, ensure_ascii=False, indent=1, default=str))
