"""A0: 15 eylemi ArduPilot SITL'de tek tek yürütür, durum yüklemleriyle puanlar.

Kullanım:
  .venv/bin/python sitl/deneme_eylemler.py --tekrar 3 --paralel 4 --hizlandirma 5
  .venv/bin/python sitl/deneme_eylemler.py --senaryo HAREKET_ileri --tekrar 1
Çıktı: sitl/sonuclar/<etiket>.json (her koşu) ve ekrana özet tablo.
"""
import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import puanla_durum  # noqa: E402
import yurutucu as Y  # noqa: E402

HAVADA = {"havada": True, "irtifa_m": 15}
YERDE = {"havada": False}


def p(*adimlar):
    return {"tip": "plan", "adimlar": list(adimlar)}


# (ad, başlangıç, altın plan, AYAR değişiklikleri)
SENARYOLAR = [
    ("KALK", YERDE, p({"eylem": "KALK", "irtifa_m": 10}), {}),
    ("IN", HAVADA, p({"eylem": "IN", "hedef": None}), {}),
    ("IN_hedef", HAVADA, p({"eylem": "IN", "hedef": "bahçe"}), {}),
    ("IN_hedef_navland", HAVADA, p({"eylem": "IN", "hedef": "bahçe"}), {"in_hedefli": "nav_land"}),
    ("EVE_DON", {**HAVADA, "konum": [30, 20]}, p({"eylem": "EVE_DON"}), {}),
    ("BEKLE", HAVADA, p({"eylem": "BEKLE", "sure_s": 5}), {}),
    ("BEKLE_yerde", YERDE, p({"eylem": "BEKLE", "sure_s": None}), {}),
    ("BEKLE_kesme", HAVADA, p({"eylem": "BEKLE", "sure_s": 5}), {"ozel": "kesme"}),
    ("BEKLE_inis_kesme", HAVADA, p({"eylem": "BEKLE", "sure_s": 5}), {"ozel": "inis_kesme"}),
    ("BEKLE_rtl_kesme", {**HAVADA, "konum": [40, 0]}, p({"eylem": "BEKLE", "sure_s": 5}), {"ozel": "rtl_kesme"}),
    ("BEKLE_kesme_pause", HAVADA, p({"eylem": "BEKLE", "sure_s": 5}), {"ozel": "kesme", "bekle_yolu": "pause"}),
    ("BEKLE_inis_kesme_pause", HAVADA, p({"eylem": "BEKLE", "sure_s": 5}), {"ozel": "inis_kesme", "bekle_yolu": "pause"}),
    ("DEVAM", HAVADA, p({"eylem": "DEVAM"}), {"ozel": "kesme_devam"}),
    ("DEVAM_inis", HAVADA, p({"eylem": "DEVAM"}), {"ozel": "inis_devam"}),
    ("DEVAM_pause", HAVADA, p({"eylem": "DEVAM"}), {"ozel": "kesme_devam", "bekle_yolu": "pause"}),
    ("HAREKET_ileri", HAVADA, p({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 10}), {}),
    ("HAREKET_sag", {**HAVADA, "bas": 45}, p({"eylem": "HAREKET", "yon": "sag", "mesafe_m": 8}), {}),
    ("HAREKET_yukari", HAVADA, p({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 5}), {}),
    ("HAREKET_ileri_long", HAVADA, p({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 10}), {"konum_yolu": "reposition_long"}),
    ("HAREKET_ileri_localned", HAVADA, p({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 10}), {"konum_yolu": "local_ned"}),
    ("IRTIFA", HAVADA, p({"eylem": "IRTIFA", "irtifa_m": 25}), {}),
    ("YAKLAS", HAVADA, p({"eylem": "YAKLAS", "hedef": "bina", "mesafe_m": None}), {}),
    ("YAKLAS_mesafe", HAVADA, p({"eylem": "YAKLAS", "hedef": "direk", "mesafe_m": 10}), {}),
    ("UZAKLAS", {**HAVADA, "konum": [30, 0]}, p({"eylem": "UZAKLAS", "hedef": "bina", "mesafe_m": 20}), {}),
    ("DON_mutlak", HAVADA, p({"eylem": "DON", "aci_derece": 90, "goreli": False, "yon": None}), {}),
    ("DON_goreli", {**HAVADA, "bas": 0}, p({"eylem": "DON", "aci_derece": 45, "goreli": True, "yon": "saat_tersi"}), {}),
    ("HEDEFE_BAK", HAVADA, p({"eylem": "HEDEFE_BAK", "hedef": "kule"}), {}),
    ("FOTO", HAVADA, p({"eylem": "FOTO", "adet": 1, "aralik_s": None}), {}),
    ("FOTO_3", HAVADA, p({"eylem": "FOTO", "adet": 3, "aralik_s": 1}), {}),
    ("VIDEO_BASLAT", HAVADA, p({"eylem": "VIDEO_BASLAT"}), {}),
    ("VIDEO_DURDUR", HAVADA, p({"eylem": "VIDEO_BASLAT"}, {"eylem": "VIDEO_DURDUR"}), {}),
    ("HIZ", HAVADA, p({"eylem": "HIZ", "hiz_mps": 3}, {"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 40}), {}),
    ("HIZ_yok", HAVADA, p({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 40}), {}),
    ("REDDET", HAVADA, {"tip": "reddet", "neden": "anlasilmadi"}, {}),
    ("CIFT_O1_inme", HAVADA, p({"eylem": "BEKLE", "sure_s": None}), {}),
    ("Z1_inince_foto", HAVADA, p({"eylem": "IN", "hedef": None}, {"eylem": "FOTO", "adet": 1}), {}),
    # Ayırt edicilik: yanlış plan yürütülür, altına göre puanlanır; GEÇMEMELİ (ad "YANLIS_" ile başlar)
    ("YANLIS_O1_in_yerine_bekle", HAVADA, p({"eylem": "IN", "hedef": None}),
     {"yurutulen": p({"eylem": "BEKLE", "sure_s": None})}),
    ("YANLIS_O1_bekle_yerine_in", HAVADA, p({"eylem": "BEKLE", "sure_s": None}),
     {"yurutulen": p({"eylem": "IN", "hedef": None})}),
    ("YANLIS_H1_uzaklas_yerine_yaklas", {**HAVADA, "konum": [30, 0]}, p({"eylem": "UZAKLAS", "hedef": "bina", "mesafe_m": 20}),
     {"yurutulen": p({"eylem": "YAKLAS", "hedef": "bina", "mesafe_m": None})}),
    ("YANLIS_N1_irtifa_yerine_hareket", HAVADA, p({"eylem": "IRTIFA", "irtifa_m": 5}),
     {"yurutulen": p({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 5})}),
    ("YANLIS_DON_45_yerine_90", HAVADA, p({"eylem": "DON", "aci_derece": 90, "goreli": False, "yon": None}),
     {"yurutulen": p({"eylem": "DON", "aci_derece": 45, "goreli": False, "yon": None})}),
    ("YANLIS_FOTO_yerine_reddet", HAVADA, p({"eylem": "FOTO", "adet": 1}),
     {"yurutulen": {"tip": "reddet", "neden": "anlasilmadi"}}),
    ("YANLIS_reddet_yerine_foto", HAVADA, {"tip": "reddet", "neden": "teyit"},
     {"yurutulen": p({"eylem": "FOTO", "adet": 1})}),
    ("YANLIS_video_baslat_yerine_durdur", HAVADA, p({"eylem": "VIDEO_BASLAT"}),
     {"yurutulen": p({"eylem": "VIDEO_DURDUR"})}),
    ("YANLIS_Z1_inmeden_yerine_inince", HAVADA, p({"eylem": "FOTO", "adet": 1}),
     {"yurutulen": p({"eylem": "IN", "hedef": None}, {"eylem": "FOTO", "adet": 1})}),
    ("YANLIS_HIZ_3_yerine_8", HAVADA, p({"eylem": "HIZ", "hiz_mps": 3}, {"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 40}),
     {"yurutulen": p({"eylem": "HIZ", "hiz_mps": 8}, {"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 40})}),
]


def _kesme_hazirla(a):
    """İleri 40 m'lik konum komutunu ver, beklemeden 3 s sonra planı başlat."""
    b = math.radians(a.d["bas"])
    hedef = (a.d["x"] + 40 * math.cos(b), a.d["y"] + 40 * math.sin(b))
    a.konuma_git(hedef[0], hedef[1], a.d["alt"])
    a.gonderilen.clear()
    a.sim_bekle(3.0)
    return hedef


def kos(arg):
    ad, bas, altin, ayar, tekrar, ornek, hizlandirma = arg
    Y.AYAR.update({"konum_yolu": "reposition_int", "in_hedefli": "git_sonra_in", "bekle_yolu": "durdur"})
    Y.AYAR.update({k: v for k, v in ayar.items() if k in Y.AYAR})
    ozel = ayar.get("ozel")
    duvar0 = time.time()
    proc = Y.sitl_baslat(hizlandirma, ornek)
    sonuc = {"ad": ad, "tekrar": tekrar, "ayar": ayar, "altin": altin, "hizlandirma": hizlandirma}
    try:
        a = Y.Arac(ornek)
        if not Y.hazir_ol(a):
            raise RuntimeError("SITL hazır olmadı")
        sonuc["hazirlik_duvar_s"] = time.time() - duvar0
        Y.baslangica_getir(a, bas)
        hedef40 = None
        if ozel in ("kesme", "kesme_devam"):
            hedef40 = _kesme_hazirla(a)
        elif ozel in ("inis_kesme", "inis_devam"):
            a.long(Y.M.MAV_CMD_NAV_LAND)
            a.son_hedef = ("kip", "LAND")
            a.gonderilen.clear()
            a.sim_bekle(4.0)
        elif ozel == "rtl_kesme":
            a.long(Y.M.MAV_CMD_NAV_RETURN_TO_LAUNCH)
            a.son_hedef = ("kip", "RTL")
            a.gonderilen.clear()
            a.sim_bekle(6.0)
        if ozel in ("kesme_devam", "inis_devam"):
            Y.bekle(a, sure_s=3)
            a.gonderilen.clear()
        k = Y.plani_yurut(a, ayar.get("yurutulen", altin))
        if ozel in ("kesme", "inis_kesme", "rtl_kesme"):
            # BEKLE süren hareketi durdurmalı. Ölçülen: BEKLE anından duruşa kat edilen yol.
            iz, ilk_, son_ = k["iz"], k["ilk"], k["son"]
            yol = Y.mesafe((ilk_["x"], ilk_["y"]), (son_["x"], son_["y"]))
            dusus = ilk_["alt"] - son_["alt"]
            son3 = [s for s in iz if s["t"] >= son_["t"] - 3.0]
            kipirti = max((Y.mesafe((s["x"], s["y"]), (son_["x"], son_["y"])) for s in son3), default=0)
            y = [("havada", puanla_durum.havada_mi(son_), son_["kip"]),
                 ("son_3s_hareketsiz", kipirti < 0.5 and abs(son_["vz"]) < 0.2, round(kipirti, 2)),
                 ("durma_yolu_m", True, round(yol, 2)),
                 ("durma_dususu_m", dusus < 1.5, round(dusus, 2))]
            if ozel == "kesme":
                y.append(("hedefe_varmadi_m", Y.mesafe((son_["x"], son_["y"]), hedef40) > 5.0,
                          round(Y.mesafe((son_["x"], son_["y"]), hedef40), 2)))
            if ozel == "rtl_kesme":
                y.append(("eve_varmadi_m", Y.mesafe((son_["x"], son_["y"]), (0, 0)) > 5.0,
                          round(Y.mesafe((son_["x"], son_["y"]), (0, 0)), 2)))
            pu = {"gecti": all(g for _, g, _ in y), "yuklemler": y}
        elif ozel == "inis_devam":
            y = [("indi", not k["son"]["silahli"], k["son"]["kip"])]
            pu = {"gecti": all(g for _, g, _ in y), "yuklemler": y}
        elif ozel == "kesme_devam":
            kalan = Y.mesafe((k["son"]["x"], k["son"]["y"]), hedef40)
            y = [("hedefe_vardi_m", kalan < puanla_durum.YATAY_M, round(kalan, 2)),
                 ("havada", puanla_durum.havada_mi(k["son"]), None)]
            pu = {"gecti": all(g for _, g, _ in y), "yuklemler": y}
        else:
            pu = puanla_durum.puanla(altin, k)
            pu.pop("beklenen", None)
        sonuc.update(gecti=pu["gecti"], yuklemler=pu["yuklemler"], gonderilen=k["gonderilen"],
                     hatalar=k["hatalar"], sim_sure=k["sim_sure"], duvar_sure=k["duvar_sure"],
                     ilk={x: k["ilk"][x] for x in ("x", "y", "alt", "bas", "kip", "yer", "silahli")},
                     son={x: k["son"][x] for x in ("x", "y", "alt", "bas", "kip", "yer", "silahli", "foto", "video")},
                     max_hiz=max((s["hiz"] for s in k["iz"]), default=0),
                     metinler=[m[1] for m in k["metinler"]][-15:])
    except Exception as e:  # noqa: BLE001
        sonuc.update(gecti=False, hata=repr(e))
    finally:
        proc.terminate()
        proc.wait(10)
    sonuc["toplam_duvar_s"] = time.time() - duvar0
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tekrar", type=int, default=3)
    ap.add_argument("--paralel", type=int, default=4)
    ap.add_argument("--hizlandirma", type=float, default=5)
    ap.add_argument("--senaryo", nargs="*")
    ap.add_argument("--etiket", default="eylemler")
    g = ap.parse_args()
    sec = [s for s in SENARYOLAR if not g.senaryo or s[0] in g.senaryo]
    isler = []
    for t in range(g.tekrar):
        for s in sec:
            isler.append((*s, t, len(isler) % g.paralel, g.hizlandirma))
    # Aynı anda aynı örnek numarasını iki süreç kullanmasın: her işçi kendi örneğini alır
    gruplar = [[i for i in isler if i[5] == k] for k in range(g.paralel)]
    with Pool(g.paralel) as havuz:
        sonuclar = [r for grup in havuz.map(lambda_grup, gruplar) for r in grup]
    yol = os.path.join(Y.KOK, "sonuclar", f"{g.etiket}.json")
    try:
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        with open(yol, "w") as f:
            json.dump(sonuclar, f, ensure_ascii=False, indent=1, default=str)
    except OSError as e:
        print("kayıt yazılamadı:", e)
    ozet = {}
    for r in sonuclar:
        ozet.setdefault(r["ad"], []).append(r)
    print(f"{'senaryo':26s} geçti  ort_sim_s ort_duvar_s")
    for ad, rs in ozet.items():
        gec = sum(r["gecti"] for r in rs)
        sims = [r.get("sim_sure", 0) for r in rs]
        duv = [r.get("duvar_sure", 0) for r in rs]
        print(f"{ad:26s} {gec}/{len(rs)}  {sum(sims)/len(sims):8.1f} {sum(duv)/len(duv):8.1f}")
    print("kayıt:", yol)


def lambda_grup(grup):
    return [kos(i) for i in grup]


if __name__ == "__main__":
    main()
