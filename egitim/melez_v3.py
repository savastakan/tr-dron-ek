"""Güvenlik Kilitli Melez-v3: KuralV3 + 1 MB Model-v4 (gerçek int8).

Eşik `tau` yalnızca görülmüş geliştirme kümelerinde seçilir; görülmemiş `onay3` üzerinde
yalnız seçilen tek yapılandırma dondurulduktan sonra bir kez ölçülür.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/melez_v3.py --model-koku calisma/tur4 --on-ek v4_ek2 --sonek _int8 --cikti calisma/tur4/melez_v3_ek2_int8
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

from trdronek.taban.kural_sozluk import yer_sozlugu_oku
from trdronek.taban.kural_v3 import KuralV3

import melez_v2 as mv2

KOK = Path(__file__).resolve().parents[1]
GORULMUS_KUMELER = {
    **mv2.GORULMUS_KUMELER,
    "onay2": ("veri/onay2/onay2.jsonl", KOK / "veri/onay2/yerler.txt"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-koku", default="calisma/tur4")
    ap.add_argument("--on-ek", default="v4_ek2")
    ap.add_argument("--sonek", default="_int8")
    ap.add_argument("--tohumlar", default="0,1,2")
    ap.add_argument("--cikti", default="calisma/tur4/melez_v3_ek2_int8")
    a = ap.parse_args()

    cikti = Path(KOK / a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    tohumlar = [int(x) for x in a.tohumlar.split(",") if x.strip()]
    mk = KOK / a.model_koku

    kural_onbellek, ogeler_onbellek = {}, {}
    for ad, (yol, yer_yol) in GORULMUS_KUMELER.items():
        ogeler = mv2.oku_jsonl(KOK / yol)
        k3 = KuralV3(yer_sozlugu_oku(yer_yol))
        kural_onbellek[ad] = [{"id": o["id"], "tahmin": t, "meta": m}
                              for o in ogeler for t, m in [k3.coz_ayrintili(o["metin"])]]
        ogeler_onbellek[ad] = ogeler

    aday_taular = [0.0, 0.25, 0.40, 0.55, 0.70, 0.85]
    secim_kumeleri = ["pilot_test", "serbest", "gurultu", "uzun", "kalip_ayrik", "yeni_sozcuk", "onay", "onay2"]
    en_iyi_tau, en_iyi_skor, secim_tablo = 0.0, -1.0, []

    for tau in aday_taular:
        cd_list, yy_list, ret_list = [], [], []
        for ad in secim_kumeleri:
            for t in tohumlar:
                mt = {x["id"]: x for x in mv2.oku_jsonl(mk / f"{a.on_ek}_t{t}" / f"tahmin_{ad}{a.sonek}.jsonl")}
                mlz = mv2.birlestir(ogeler_onbellek[ad], kural_onbellek[ad], mt, tau=tau, kilit_acik=True)
                r = mv2.olc(ogeler_onbellek[ad], mlz)
                if r["cd"] is not None:
                    cd_list.append(r["cd"])
                yy_list.append(r["yy"])
                if r["ret_yur"] is not None:
                    ret_list.append(r["ret_yur"])
        ort_cd = st.mean(cd_list)
        ort_yy = st.mean(yy_list)
        ort_ret = st.mean(ret_list) if ret_list else 0.0
        skor = ort_cd - 2.0 * ort_yy
        secim_tablo.append({"tau": tau, "ort_cd": round(ort_cd, 4), "ort_yy": round(ort_yy, 4),
                            "ort_ret_yur": round(ort_ret, 4), "skor": round(skor, 4)})
        if skor > en_iyi_skor:
            en_iyi_skor = skor
            en_iyi_tau = tau

    print(f"[Melez-v3 {a.on_ek}{a.sonek}] seçilen güvenlik-kilitli tau = {en_iyi_tau}", flush=True)
    ozet = {"secilen_tau": en_iyi_tau, "secim_tablo": secim_tablo, "sonuclar": {}}
    for ad in GORULMUS_KUMELER:
        ogeler = ogeler_onbellek[ad]
        kc = kural_onbellek[ad]
        r_k3 = mv2.olc(ogeler, kc)
        m_list, kl_list = [], []
        for t in tohumlar:
            mt_raw = mv2.oku_jsonl(mk / f"{a.on_ek}_t{t}" / f"tahmin_{ad}{a.sonek}.jsonl")
            mt = {x["id"]: x for x in mt_raw}
            m_list.append(mv2.olc(ogeler, mt_raw))
            mlz_k = mv2.birlestir(ogeler, kc, mt, tau=en_iyi_tau, kilit_acik=True)
            kl_list.append(mv2.olc(ogeler, mlz_k))

        def avg(lst):
            out_d = {}
            for k in ("cd", "tye", "yy", "oc", "ret_yur"):
                vals = [x[k] for x in lst if x[k] is not None]
                out_d[k] = round(st.mean(vals), 4) if vals else None
            return out_d

        ozet["sonuclar"][ad] = {"kural_v3": r_k3, "model_v4": avg(m_list), "melez_v3_kilitli": avg(kl_list)}
        print(f"  {ad:12s} | KuralV3={r_k3['cd']} (YY={r_k3['yy']}, RetY={r_k3['ret_yur']})"
              f" | ModelV4={ozet['sonuclar'][ad]['model_v4']['cd']}"
              f" | MelezV3={ozet['sonuclar'][ad]['melez_v3_kilitli']['cd']}", flush=True)

    (cikti / "melez_v3.json").write_text(json.dumps(ozet, indent=1, ensure_ascii=False), encoding="utf-8")
    print("yazıldı:", cikti / "melez_v3.json")


if __name__ == "__main__":
    main()
