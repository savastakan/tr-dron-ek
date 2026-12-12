"""Tur 2 ölçümü: her koşulun tahminlerini bir kez puanlar (eşiksiz ve eşikli).

Kullanım: PYTHONPATH=src .venv/bin/python egitim/olc2.py
Çıktı: calisma/tur2/olcum.json, calisma/tur2/olcum.md
Metrikler (küme başına): ÇD + %95 GA (çift bootstrap 10.000), yanlış yürütme + GA, ret oranı + GA,
olumsuzluk çevirme, ret altınlı öğelerde plan yürütme (bozuk ek; gürültüde hata_kok).
"""
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from trdronek import puanla

KOK = Path(__file__).resolve().parents[1]
C = KOK / "calisma" / "tur2"
KUMELER = {"pilot_test": "veri/pilot/test.jsonl", "kalip_ayrik": "veri/zor/kalip_ayrik.jsonl",
           "gurultu": "veri/zor/gurultu.jsonl", "bozuk_ek": "veri/zor/bozuk_ek.jsonl",
           "uzun": "veri/zor/uzun.jsonl", "yeni_sozcuk": "veri/zor/yeni_sozcuk.jsonl",
           "serbest": "veri/zor/serbest.jsonl"}
KOSULLAR = ["bpe_t0", "bpe_t1", "bpe_t2", "ek2_t0", "ek2_t1", "ek2_t2", "ek2_yersiz", "ek2_retsiz"]


def oran_ga(kayitlar, alan, B=10000, tohum=0, secici=lambda k: True):
    """Öğe düzeyi oranı (alan True olanlar / seçilenler); çift düzeyinde bootstrap GA."""
    gr = defaultdict(lambda: [0, 0])
    for k in kayitlar:
        if secici(k):
            gr[k["cift_id"]][0] += bool(k[alan])
            gr[k["cift_id"]][1] += 1
    if not gr:
        return None, None
    X = np.array(list(gr.values()), dtype=float)
    rng = np.random.default_rng(tohum)
    S = X[rng.integers(0, len(X), size=(B, len(X)))].sum(1)
    o = S[:, 0] / S[:, 1]
    return float(X[:, 0].sum() / X[:, 1].sum()), [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))]


def kume_olc(altin, tahmin):
    kay, _ = puanla.oge_kayitlari(altin, tahmin)
    oz = puanla.ozet(kay, bootstrap=10000)
    m, ga = oz["metrik"], oz["ga95"]
    ret, ret_ga = oran_ga(kay, "tahmin_ret")
    yurut, yurut_ga = oran_ga(kay, "tahmin_ret", secici=lambda k: k["altin_ret"])
    hk = {k["id"] for k in kay if k.get("yazim") == "hata_kok"}
    kok_yurut = None
    if hk:
        kk = [k for k in kay if k["id"] in hk]
        kok_yurut = sum(not k["tahmin_ret"] for k in kk) / len(kk)
    kat = defaultdict(list)
    for k in kay:
        kat[k["kategori"]].append(k)
    return {"n_oge": oz["n_oge"], "n_cift": oz["n_cift"],
            "cd": m["cift_dogrulugu"], "cd_ga": ga.get("cift_dogrulugu"),
            "yy": m["yanlis_yurutme"], "yy_ga": ga.get("yanlis_yurutme"),
            "ret": ret, "ret_ga": ret_ga, "tam_yapi": m["tam_yapi"],
            "olumsuzluk_cevirme": m["olumsuzluk_cevirme"],
            "ret_altinda_yurutme": None if yurut is None else 1 - yurut,
            "ret_altinda_yurutme_ga": None if yurut_ga is None else [1 - yurut_ga[1], 1 - yurut_ga[0]],
            "hata_kok_yurutme": kok_yurut,
            "kategori_cd": {a: puanla.ozet(ks, bootstrap=0)["metrik"]["cift_dogrulugu"] for a, ks in sorted(kat.items())}}


def nan_yok(v):
    if isinstance(v, dict):
        return {k: nan_yok(x) for k, x in v.items()}
    if isinstance(v, list):
        return [nan_yok(x) for x in v]
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def main():
    altinlar = {ad: puanla.oku_jsonl(KOK / d) for ad, d in KUMELER.items()}
    sonuc = {}
    for k in KOSULLAR:
        if not (C / k / "tahmin_pilot_test.jsonl").exists():
            print("yok:", k)
            continue
        try:
            g = json.loads((C / k / "gunluk.json").read_text())
        except (OSError, json.JSONDecodeError) as e:
            print("günlük okunamadı:", k, e)
            continue
        sonuc[k] = {"dev": {"swa": g["dev_swa"], "swa_esikli": g["dev_swa_esikli"],
                            "kapsama_esikli": g["dev_swa_kapsama_esikli"], "son_donem": g["dev_son_donem"],
                            "sicaklik": g["sicaklik"], "esik": g["esik"]},
                    "esiksiz": {}, "esikli": {}}
        for ad in KUMELER:
            for tur, ek in (("esiksiz", ""), ("esikli", "_esikli")):
                t = puanla.oku_jsonl(C / k / f"tahmin_{ad}{ek}.jsonl")
                sonuc[k][tur][ad] = kume_olc(altinlar[ad], t)
        print("tamam", k, flush=True)
    (C / "olcum.json").write_text(json.dumps(nan_yok(sonuc), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(f"ölçüm başarısız: {e}") from e
