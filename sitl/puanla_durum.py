"""Altın plan ile yürütme sonrası telemetriyi karşılaştıran durum yüklemleri.

docs/parcalar/03-olcum.md §A.4'teki tablonun Bölüm 1 (01-veri.md §1.1) adlarıyla
uygulanmasıdır. Yaklaşım: altın planı başlangıç durumundan "beklenen son duruma"
taşı, sonra yürütme kaydındaki gözlenen son durum ve iz ile karşılaştır.

Girdi `kayit`, yurutucu.plani_yurut() çıktısıdır:
  ilk, son: telemetri sözlüğü (x, y, alt, bas, silahli, yer, foto ...)
  iz: örnek listesi; gonderilen: gönderilen komutlar ve ACK'leri
"""
import math

try:
    from .yurutucu import SAHNE
except ImportError:  # betik olarak çalıştırıldığında
    from yurutucu import SAHNE

# Eşikler (03-olcum.md §A.4'teki tahminler; A0 denemeleriyle sınandı)
YATAY_M = 2.0
DIKEY_M = 1.0
BAS_DERECE = 10.0
UZAKLAS_GERI_M = 0.5   # uzaklaşırken hedefe en çok bu kadar yaklaşılabilir (gürültü payı)
HIZ_PAY = 0.2          # HIZ: seyir hızı [v(1-pay), v(1+pay)]

YONLER = {"ileri": (1, 0), "geri": (-1, 0), "sag": (0, 1), "sol": (0, -1)}


def _mesafe(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _aci_farki(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def _yon_acisi(p, q):
    """p'den q'ya pusula açısı (derece, kuzey=0, doğu=90)."""
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 360.0


def havada_mi(d):
    return bool(d.get("silahli")) and d.get("yer") != "yerde"


def beklenen_durum(altin, ilk):
    """Altın planı ilk durumdan yürütür (ideal); beklenen son durum + iz kısıtları döndürür."""
    e = {"x": ilk["x"], "y": ilk["y"], "alt": ilk["alt"], "bas": ilk["bas"],
         "havada": havada_mi(ilk), "foto": 0, "video": None, "hiz": None, "roi": None,
         "uzaklas": [], "reddet": altin.get("tip") == "reddet"}
    if e["reddet"]:
        return e
    for adim in altin["adimlar"]:
        ey = adim["eylem"]
        if ey == "KALK":
            if not e["havada"]:
                e.update(alt=adim.get("irtifa_m", 10), havada=True)
        elif ey == "IN":
            if e["havada"]:
                if adim.get("hedef"):
                    e["x"], e["y"] = SAHNE[adim["hedef"]]
                e.update(alt=0.0, havada=False)
        elif ey == "EVE_DON":
            if e["havada"]:
                e.update(x=0.0, y=0.0, alt=0.0, havada=False)
        elif ey in ("BEKLE", "DEVAM"):
            pass
        elif ey == "HAREKET" and e["havada"]:
            m, yon = adim["mesafe_m"], adim["yon"]
            if yon in ("yukari", "asagi"):
                e["alt"] += m if yon == "yukari" else -m
            else:
                ix, iy = YONLER[yon]
                b = math.radians(e["bas"])
                e["x"] += m * (ix * math.cos(b) - iy * math.sin(b))
                e["y"] += m * (ix * math.sin(b) + iy * math.cos(b))
        elif ey == "IRTIFA" and e["havada"]:
            e["alt"] = adim["irtifa_m"]
        elif ey in ("YAKLAS", "UZAKLAS") and e["havada"]:
            h = SAHNE[adim["hedef"]]
            p = (e["x"], e["y"])
            uz = _mesafe(p, h)
            if ey == "YAKLAS":
                m = adim.get("mesafe_m")
                if m is None or m >= uz:
                    e["x"], e["y"] = h
                else:
                    e["x"] += m * (h[0] - p[0]) / uz
                    e["y"] += m * (h[1] - p[1]) / uz
            else:
                m = adim.get("mesafe_m")
                m = 20 if m is None else m
                e["x"] -= m * (h[0] - p[0]) / uz
                e["y"] -= m * (h[1] - p[1]) / uz
                e["uzaklas"].append(adim["hedef"])
        elif ey == "DON" and e["havada"]:
            a = adim["aci_derece"]
            if adim.get("goreli"):
                a = e["bas"] + (-a if adim.get("yon") == "saat_tersi" else a)
            e["bas"] = a % 360.0
            e["roi"] = None
        elif ey == "HEDEFE_BAK" and e["havada"]:
            e["roi"] = adim["hedef"]
        elif ey == "FOTO":
            e["foto"] += adim.get("adet", 1) or 1
        elif ey == "VIDEO_BASLAT":
            e["video"] = True
        elif ey == "VIDEO_DURDUR":
            e["video"] = False
        elif ey == "HIZ":
            e["hiz"] = adim["hiz_mps"]
    if e["roi"] and e["havada"]:
        e["bas"] = _yon_acisi((e["x"], e["y"]), SAHNE[e["roi"]])
    return e


def _kabul(gonderilen, komut):
    return [g for g in gonderilen if g["komut"] == komut and g["ack"] == "MAV_RESULT_ACCEPTED"]


def puanla(altin, kayit):
    """{'gecti': bool, 'yuklemler': [(ad, gecti, ayrinti), ...]} döndürür."""
    ilk, son, iz, gon = kayit["ilk"], kayit["son"], kayit["iz"], kayit["gonderilen"]
    e = beklenen_durum(altin, ilk)
    y = []

    if e["reddet"]:
        y.append(("komut_gonderilmedi", len(gon) == 0, len(gon)))
    y.append(("havada_yerde", havada_mi(son) == e["havada"], f"beklenen havada={e['havada']}"))
    yatay = _mesafe((son["x"], son["y"]), (e["x"], e["y"]))
    y.append(("yatay_konum", yatay < YATAY_M, round(yatay, 2)))
    if e["havada"]:
        dikey = abs(son["alt"] - e["alt"])
        y.append(("irtifa", dikey < DIKEY_M, round(dikey, 2)))
        bfark = abs(_aci_farki(son["bas"], e["bas"]))
        y.append(("bas_acisi", bfark < BAS_DERECE, round(bfark, 1)))
    for hedef in e["uzaklas"]:
        h = SAHNE[hedef]
        d = [_mesafe((s["x"], s["y"]), h) for s in iz]
        geri = max((max(d[:i + 1]) - d[i] for i in range(len(d))), default=0.0)
        y.append((f"uzaklas_monoton:{hedef}", geri <= UZAKLAS_GERI_M, round(geri, 2)))
    sayi = son.get("foto", 0) - ilk.get("foto", 0)   # CAMERA_FEEDBACK sayısı
    y.append(("foto_sayisi", sayi == e["foto"], sayi))
    if e["video"] is not None:
        # kamera_durum.lua'nın STATUSTEXT ile bildirdiği kayıt durumu
        y.append(("video_durumu", son.get("video") is e["video"], son.get("video")))
    elif son.get("video") is not None and ilk.get("video") is not None:
        y.append(("video_degismedi", son.get("video") == ilk.get("video"), son.get("video")))
    if e["hiz"] is not None:
        v = e["hiz"]
        hk = _kabul(gon, 178)
        t0 = hk[0]["t"] if hk else None
        gs = [s["hiz"] for s in iz if t0 is not None and s["t"] > t0]
        if gs and max(gs) > 0.5:
            y.append(("seyir_hizi", v * (1 - HIZ_PAY) <= max(gs) <= v * (1 + HIZ_PAY), round(max(gs), 2)))
        else:
            y.append(("hiz_komut_kabul", bool(hk), len(hk)))
    return {"gecti": all(g for _, g, _ in y), "yuklemler": y, "beklenen": e}
