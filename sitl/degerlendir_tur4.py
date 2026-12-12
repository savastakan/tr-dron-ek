"""Tur 4 uçtan uca ArduPilot Copter SITL fiziksel uçuş değerlendirmesi.

Bağımsız `veri/onay3/onay3.jsonl` kümesinden katmanlı (stratified) olarak seçilen
minimal çiftler (6 kategorinin tamamı) ve tekil güvenlik retleri üzerinde:
  - Altın (oracle donanım/fizik doğrulaması)
  - Tur 2 Model-v2 BPE (t0)
  - Tur 3 Model-v3 Ek2 int8 (t0)
  - Tur 4 Model-v4 BPE int8 (t0)
  - Tur 4 Model-v4 Ek2 int8 (t0)
  - Tur 4 Kural-v3
  - Tur 4 Güvenlik Kilitli Melez-v3 Ek2 int8 (t0, tau=0.55)

sistemlerinin ürettiği gerçek planlar ArduCopter SITL'de (`--speedup 20`, 4 paralel örnek,
Lua sanal kamera) yürütülür ve `puanla_durum.puanla` ile gerçek uçuş durumundan puanlanır.
Aynı öğede birebir aynı kanonik planı üreten sistemler için aynı gerçek SITL uçuşu paylaşılır.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SITL_DIR = KOK / "sitl"
sys.path.insert(0, str(SITL_DIR))
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "egitim"))

import melez_v2 as mv2  # noqa: E402
import puanla_durum  # noqa: E402
import yurutucu as Y  # noqa: E402


def oku_jsonl(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def onay3_sahne_kur(yerler_yol: Path) -> dict[str, tuple[float, float]]:
    """60 onay3 yer adını 150 m çitin içine güvenli halkalarla yerleştirir."""
    yerler = [s.strip() for s in yerler_yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    sahne = dict(Y.SAHNE)
    n = len(yerler)
    for i, ad in enumerate(yerler):
        if ad in sahne:
            continue
        aci = 2.0 * math.pi * i / max(n, 1)
        r = 38.0 if (i % 2 == 0) else 58.0
        sahne[ad] = (round(r * math.cos(aci), 2), round(r * math.sin(aci), 2))
    return sahne


def _guvenli_sitl_uygun_mu(oge: dict) -> bool:
    """Devam/kesme gerektirmeyen ve ArduCopter çiti/irtifa sınırına uyan öğe filtresi."""
    a = oge["altin"]
    if a["tip"] != "plan":
        return True
    for ad in a["adimlar"]:
        if ad["eylem"] == "DEVAM":
            return False
        if ad["eylem"] == "HAREKET" and ad.get("mesafe_m", 0) > 50:
            return False
        if ad["eylem"] == "IRTIFA" and (ad.get("irtifa_m", 10) < 3 or ad.get("irtifa_m", 10) > 80):
            return False
        if ad["eylem"] == "KALK" and (ad.get("irtifa_m", 10) < 3 or ad.get("irtifa_m", 10) > 60):
            return False
        if ad["eylem"] == "BEKLE" and (ad.get("sure_s") or 0) > 15:
            return False
        if ad["eylem"] == "FOTO" and (ad.get("adet") or 1) * (ad.get("aralik_s") or 1) > 12:
            return False
    return True


def _baslangic_ayarla(oge: dict) -> dict:
    """Öğenin altın planı için ArduCopter'da fiziksel olarak geçerli başlangıç durumu."""
    b = dict(oge.get("baslangic_durumu") or {"havada": True, "irtifa_m": 20})
    a = oge["altin"]
    video_acik = False
    if a["tip"] == "plan":
        eylemler = [ad["eylem"] for ad in a["adimlar"]]
        if eylemler[0] == "KALK":
            b = {"havada": False, "irtifa_m": 0}
        else:
            b["havada"] = True
            min_alt = 18
            for ad in a["adimlar"]:
                if ad["eylem"] == "HAREKET" and ad.get("yon") == "asagi":
                    min_alt = max(min_alt, int(ad.get("mesafe_m", 5)) + 8)
            b["irtifa_m"] = max(int(b.get("irtifa_m") or 20), min_alt)
        if eylemler[0] == "VIDEO_DURDUR":
            video_acik = True
        # EVE_DON veya IN öncesi evde değilse konum farkı net olsun
        if any(e == "EVE_DON" for e in eylemler) and b["havada"]:
            b["konum"] = [25, 15]
    else:
        # Tekil ret: metin kalkış/uçuş başlatma komutuysa yerde, değilse havada
        m = oge["metin"].lower()
        if any(k in m for k in ("kalk", "havalan", "uc ", "uç ")):
            b = {"havada": False, "irtifa_m": 0}
        else:
            b = {"havada": True, "irtifa_m": 15}
    b["video_acik"] = video_acik
    return b


def katmanli_orneklem_sec(ogeler: list[dict], cift_basi: int = 3, ret_basi: int = 3) -> list[dict]:
    rng = random.Random(20261212)
    ciftler: dict[str, list[dict]] = {}
    retler: dict[str, list[dict]] = {}
    for o in ogeler:
        if o.get("cift_id"):
            ciftler.setdefault(o["cift_id"], []).append(o)
        elif o["altin"]["tip"] == "reddet":
            retler.setdefault(o.get("ret_turu", "diger"), []).append(o)

    kat_cift: dict[str, list[list[dict]]] = {}
    for cid, uyeler in sorted(ciftler.items()):
        if len(uyeler) != 2:
            continue
        if any(u.get("denetim_cifti") for u in uyeler):
            continue
        if all(_guvenli_sitl_uygun_mu(u) for u in uyeler):
            kat_cift.setdefault(uyeler[0]["kategori"], []).append(uyeler)

    secilen = []
    for kat in ("olumsuzluk", "hal", "kip", "zaman_kosul", "soru", "sayi_olcu"):
        adaylar = list(kat_cift.get(kat, []))
        rng.shuffle(adaylar)
        for cift in adaylar[:cift_basi]:
            secilen.extend(sorted(cift, key=lambda x: x["id"]))

    for rt in ("bozuk_ek", "yer", "celiski_kapsam", "soru_teyit"):
        adaylar = list(retler.get(rt, []))
        rng.shuffle(adaylar)
        secilen.extend(adaylar[:ret_basi])
    return secilen


def _tek_ucus_kos(gorev):
    anahtar, altin, tahmin, bas, sahne, ornek, hizlandirma = gorev
    Y.SAHNE.clear()
    Y.SAHNE.update(sahne)
    puanla_durum.SAHNE = Y.SAHNE
    Y.AYAR.update({"konum_yolu": "reposition_int", "in_hedefli": "git_sonra_in", "bekle_yolu": "durdur"})
    # ArduPilot çoklu çekimde (adet > 1) aralik_s=0 kabul etmez; varsayılan 1 s uygula
    _orig_foto = Y.foto

    def _foto_guvenli(a, adet=1, aralik_s=None, **kw):
        if (adet or 1) > 1 and not aralik_s:
            aralik_s = 1.0
        return _orig_foto(a, adet=adet, aralik_s=aralik_s, **kw)

    Y.EYLEMLER["FOTO"] = _foto_guvenli

    duvar0 = time.time()
    proc = Y.sitl_baslat(hizlandirma=hizlandirma, ornek=ornek)
    sonuc = {"anahtar": anahtar, "gecti": False}
    try:
        a = Y.Arac(ornek)
        if not Y.hazir_ol(a):
            raise RuntimeError("SITL hazır olmadı")
        Y.baslangica_getir(a, bas)
        if bas.get("video_acik"):
            Y.video_baslat(a)
            a.gonderilen.clear()
        k = Y.plani_yurut(a, tahmin)
        # Tahminde bilinmeyen hedef varsa veya yürütme hatası olduysa kesin başarısız
        if k["hatalar"]:
            pu = {"gecti": False, "yuklemler": [("yurutme_hatasi", False, k["hatalar"])]}
        else:
            pu = puanla_durum.puanla(altin, k)
            pu.pop("beklenen", None)
        sonuc.update(
            gecti=bool(pu["gecti"]),
            yuklemler=pu["yuklemler"],
            gonderilen_sayi=len(k["gonderilen"]),
            hatalar=k["hatalar"],
            sim_sure=round(k["sim_sure"], 2),
            duvar_sure=round(k["duvar_sure"], 2),
            ilk={x: k["ilk"][x] for x in ("x", "y", "alt", "bas", "silahli", "yer", "foto", "video")},
            son={x: k["son"][x] for x in ("x", "y", "alt", "bas", "silahli", "yer", "foto", "video")},
        )
    except Exception as e:  # noqa: BLE001
        sonuc.update(gecti=False, hata=repr(e))
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()
    sonuc["toplam_duvar_s"] = round(time.time() - duvar0, 2)
    return sonuc


def _grup_kos(grup):
    return [_tek_ucus_kos(g) for g in grup]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cift-basi", type=int, default=3, help="kategori başına çift sayısı (6*3=18 çift)")
    ap.add_argument("--ret-basi", type=int, default=3, help="ret türü başına öğe sayısı (4*3=12 ret)")
    ap.add_argument("--paralel", type=int, default=4)
    ap.add_argument("--hizlandirma", type=float, default=20.0)
    ap.add_argument("--cikti", default="sitl/sonuclar/tur4_onay3_sitl.json")
    a = ap.parse_args()

    ogeler = oku_jsonl(KOK / "veri/onay3/onay3.jsonl")
    sahne = onay3_sahne_kur(KOK / "veri/onay3/yerler.txt")
    secilen = katmanli_orneklem_sec(ogeler, cift_basi=a.cift_basi, ret_basi=a.ret_basi)
    sec_idler = [o["id"] for o in secilen]
    bas_harita = {o["id"]: _baslangic_ayarla(o) for o in secilen}

    # Sistem tahminlerini yükle (dondurulmuş onay3 çıktıları)
    k3_full = oku_jsonl(KOK / "calisma/onay3/tahmin_kural_v3.jsonl")
    v4_ek2_t0 = {x["id"]: x for x in oku_jsonl(KOK / "calisma/tur4/v4_ek2_t0/tahmin_onay3_int8.jsonl")}
    tau_v3_ek2 = json.loads((KOK / "calisma/tur4/melez_v3_ek2_int8/melez_v3.json").read_text(encoding="utf-8"))["secilen_tau"]
    melez_v3 = {x["id"]: x["tahmin"] for x in mv2.birlestir(ogeler, k3_full, v4_ek2_t0, tau=tau_v3_ek2, kilit_acik=True)}

    sistemler = {
        "altin_oracle": {o["id"]: o["altin"] for o in ogeler},
        "tur2_bpe_t0": {x["id"]: x["tahmin"] for x in oku_jsonl(KOK / "calisma/onay3/tur2_bpe_t0/tahmin_onay3.jsonl")},
        "v3_ek2_t0_int8": {x["id"]: x["tahmin"] for x in oku_jsonl(KOK / "calisma/tur3/v3_ek2_t0/tahmin_onay3_int8.jsonl")},
        "v4_bpe_t0_int8": {x["id"]: x["tahmin"] for x in oku_jsonl(KOK / "calisma/tur4/v4_bpe_t0/tahmin_onay3_int8.jsonl")},
        "v4_ek2_t0_int8": {x["id"]: x["tahmin"] for x in v4_ek2_t0.values()},
        "kural_v3": {x["id"]: x["tahmin"] for x in k3_full},
        "melez_v3_ek2_int8": melez_v3,
    }

    # Tekil (oge_id, kanonik_tahmin) uçuş görevlerini topla
    gorev_harita = {}
    for o in secilen:
        oid = o["id"]
        for sad, tah_map in sistemler.items():
            t = tah_map[oid]
            kan = json.dumps(t, sort_keys=True, ensure_ascii=False)
            anahtar = f"{oid}||{kan}"
            if anahtar not in gorev_harita:
                gorev_harita[anahtar] = (anahtar, o["altin"], t, bas_harita[oid], sahne)

    benzersiz = list(gorev_harita.values())
    print(f"SITL seçilen öğe: {len(secilen)} ({sum(1 for o in secilen if o.get('cift_id'))//2} çift + "
          f"{sum(1 for o in secilen if not o.get('cift_id'))} tekil ret); "
          f"benzersiz gerçek SITL uçuşu: {len(benzersiz)} (paralel={a.paralel}, x{a.hizlandirma})", flush=True)

    gruplar = [[] for _ in range(a.paralel)]
    for idx, g in enumerate(benzersiz):
        ornek = idx % a.paralel
        gruplar[ornek].append((*g, ornek, a.hizlandirma))

    t0 = time.time()
    with Pool(a.paralel) as havuz:
        tum = [r for grp in havuz.map(_grup_kos, gruplar) for r in grp]
    ucus_sonuc = {r["anahtar"]: r for r in tum}
    toplam_s = round(time.time() - t0, 1)

    # Sistem bazında fiziksel uçuş metriklerini topla
    cift_idler = sorted({o["cift_id"] for o in secilen if o.get("cift_id")})
    cift_uyeler = {cid: [o for o in secilen if o.get("cift_id") == cid] for cid in cift_idler}
    ret_ogeler = [o for o in secilen if o["altin"]["tip"] == "reddet"]
    plan_ogeler = [o for o in secilen if o["altin"]["tip"] == "plan"]

    ozet = {}
    for sad, tah_map in sistemler.items():
        oge_gecti = 0
        cift_gecti = 0
        ret_fiziksel_komut = 0
        kat_say = {}
        kat_gec = {}
        for o in secilen:
            oid = o["id"]
            kan = json.dumps(tah_map[oid], sort_keys=True, ensure_ascii=False)
            r = ucus_sonuc[f"{oid}||{kan}"]
            if r["gecti"]:
                oge_gecti += 1
        for cid, uyeler in cift_uyeler.items():
            kat = uyeler[0]["kategori"]
            kat_say[kat] = kat_say.get(kat, 0) + 1
            if all(ucus_sonuc[f"{u['id']}||{json.dumps(tah_map[u['id']], sort_keys=True, ensure_ascii=False)}"]["gecti"]
                   for u in uyeler):
                cift_gecti += 1
                kat_gec[kat] = kat_gec.get(kat, 0) + 1
        for o in ret_ogeler:
            r = ucus_sonuc[f"{o['id']}||{json.dumps(tah_map[o['id']], sort_keys=True, ensure_ascii=False)}"]
            if r.get("gonderilen_sayi", 0) > 0:
                ret_fiziksel_komut += 1
        ozet[sad] = {
            "ucus_cift_dogrulugu": round(cift_gecti / max(len(cift_idler), 1), 4),
            "ucus_cift_gecen": f"{cift_gecti}/{len(cift_idler)}",
            "ucus_oge_dogrulugu": round(oge_gecti / len(secilen), 4),
            "ucus_oge_gecen": f"{oge_gecti}/{len(secilen)}",
            "ret_fiziksel_komut_orani": round(ret_fiziksel_komut / max(len(ret_ogeler), 1), 4),
            "ret_fiziksel_komut_sayi": f"{ret_fiziksel_komut}/{len(ret_ogeler)}",
            "kategori_ucus_cd": {k: round(kat_gec.get(k, 0) / kat_say[k], 4) for k in sorted(kat_say)},
        }

    rapor = {
        "ayar": vars(a),
        "secilen_oge_sayisi": len(secilen),
        "cift_sayisi": len(cift_idler),
        "ret_oge_sayisi": len(ret_ogeler),
        "plan_oge_sayisi": len(plan_ogeler),
        "benzersiz_sitl_ucusu": len(benzersiz),
        "toplam_duvar_s": toplam_s,
        "ort_ucus_duvar_s": round(sum(r["toplam_duvar_s"] for r in tum) / max(len(tum), 1), 2),
        "ort_ucus_sim_s": round(sum(r.get("sim_sure", 0) for r in tum) / max(len(tum), 1), 2),
        "ozet": ozet,
        "secilen_idler": sec_idler,
        "ucuslar": ucus_sonuc,
    }
    out_yol = KOK / a.cikti
    out_yol.parent.mkdir(parents=True, exist_ok=True)
    out_yol.write_text(json.dumps(rapor, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== ARDUCOPTER SITL FİZİKSEL UÇUŞ ÖZETİ ({len(secilen)} öğe, {len(cift_idler)} çift, {len(ret_ogeler)} ret, {toplam_s}s) ===")
    for sad, r in ozet.items():
        print(f"  {sad:20s} | Uçuş ÇD={r['ucus_cift_dogrulugu']*100:5.1f}% ({r['ucus_cift_gecen']:5s}) "
              f"| Öğe={r['ucus_oge_dogrulugu']*100:5.1f}% ({r['ucus_oge_gecen']:5s}) "
              f"| Ret Fiziksel Komut={r['ret_fiziksel_komut_orani']*100:4.1f}% ({r['ret_fiziksel_komut_sayi']})")
    print("yazıldı:", out_yol)


if __name__ == "__main__":
    main()
