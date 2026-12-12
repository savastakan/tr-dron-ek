"""Güvenlik Kilitli Melez-v2: KuralV2 + 1 MB Model-v3.

Melez-v1'den temel farkı:
  - Melez-v1, kural tabanı `anlasilmadi` veya `eksik_arguman` dediğinde körlemesine modele düşüyordu;
    bu yüzden bozuk ekli / bozuk köklü / sözlük dışı yer adlı komutlarda ret yürütme %12,8 -> %18,3 çıktı.
  - Melez-v2, `KuralV2.coz_ayrintili()` üstverisini kullanır:
      1. KuralV2 plan döndürürse doğrudan KuralV2 yürütülür (olumsuzluk tersleme %0 korunur).
      2. KuralV2 `guvenlik_kilidi == True` ile reddederse (bozuk ek/kök/birim/yer, bilinmeyen yer adı,
         çelişki, kapsam dışı, soru, teyit) ASLA modele düşülmez -> `REDDET` korunur.
      3. Yalnız KuralV2 `guvenlik_kilidi == False` (temiz cümle ama tanınmayan fiil/yapı) dediğinde
         kalibre Model-v3 (veya int8 sürümü) `guven >= tau` şartıyla devreye girer.

Eşik `tau` yalnızca görülmüş geliştirme kümelerinde seçilir; görülmemiş `onay2` üzerinde yalnız
seçilen tek yapılandırma bir kez ölçülür.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/melez_v2.py --model-koku calisma/tur3 --tur bpe --cikti calisma/tur3/melez_v2
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

from trdronek import puanla
from trdronek.taban.kural_sozluk import yer_sozlugu_oku
from trdronek.taban.kural_v2 import KuralV2

KOK = Path(__file__).resolve().parents[1]
PILOT_YER = KOK / "src/trdronek/taban/yerler_pilot.txt"

GORULMUS_KUMELER = {
    "pilot_test": ("veri/pilot/test.jsonl", PILOT_YER),
    "serbest": ("veri/zor/serbest.jsonl", KOK / "veri/zor/serbest_yerler.txt"),
    "gurultu": ("veri/zor/gurultu.jsonl", PILOT_YER),
    "uzun": ("veri/zor/uzun.jsonl", PILOT_YER),
    "kalip_ayrik": ("veri/zor/kalip_ayrik.jsonl", PILOT_YER),
    "yeni_sozcuk": ("veri/zor/yeni_sozcuk.jsonl", KOK / "veri/zor/yeni_sozcuk_yerler.txt"),
    "bozuk_ek": ("veri/zor/bozuk_ek.jsonl", PILOT_YER),
    "onay": ("veri/onay/onay.jsonl", KOK / "veri/onay/yerler.txt"),
}


def oku_jsonl(yol: Path) -> list[dict]:
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def birlestir(ogeler: list[dict], kural_cikti: list[dict], model_cikti: dict[str, dict],
              tau: float = 0.0, kilit_acik: bool = True) -> list[dict]:
    out = []
    for o, kc in zip(ogeler, kural_cikti):
        oid = o["id"]
        kt = kc["tahmin"]
        meta = kc["meta"]
        if kt["tip"] == "plan":
            out.append({"id": oid, "tahmin": kt, "kaynak": "kural_v2"})
            continue
        if kilit_acik and meta.get("guvenlik_kilidi", False):
            out.append({"id": oid, "tahmin": kt, "kaynak": "kural_v2_kilit"})
            continue
        # Yumuşak ret -> kalibre modele düş
        mc = model_cikti[oid]
        mt = mc["tahmin"]
        if mt["tip"] == "plan" and mc.get("guven", 1.0) >= tau:
            out.append({"id": oid, "tahmin": mt, "kaynak": "model_v3"})
        else:
            out.append({"id": oid, "tahmin": kt, "kaynak": "kural_v2_ret"})
    return out


def olc(ogeler: list[dict], tahmin: list[dict], bootstrap: int = 0) -> dict:
    s, _ = puanla.puanla(ogeler, tahmin, bootstrap=bootstrap)
    m = s["genel"]["metrik"]
    ret_idx = [i for i, o in enumerate(ogeler) if o["altin"]["tip"] == "reddet"]
    ret_yur = (sum(tahmin[i]["tahmin"]["tip"] == "plan" for i in ret_idx) / len(ret_idx)) if ret_idx else None
    return {
        "cd": None if m["cift_dogrulugu"] != m["cift_dogrulugu"] else round(m["cift_dogrulugu"], 4),
        "tye": round(m["tam_yapi"], 4),
        "yy": round(m["yanlis_yurutme"], 4),
        "oc": None if m["olumsuzluk_cevirme"] != m["olumsuzluk_cevirme"] else round(m["olumsuzluk_cevirme"], 4),
        "ret_yur": None if ret_yur is None else round(ret_yur, 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-koku", default="calisma/tur3")
    ap.add_argument("--on-ek", default="v3_bpe", help="tohum klasör öneki: <on_ek>_t0, _t1, _t2")
    ap.add_argument("--sonek", default="", help="'' (fp32) veya '_int8'")
    ap.add_argument("--tohumlar", default="0,1,2")
    ap.add_argument("--cikti", default="calisma/tur3/melez_v2")
    ap.add_argument("--ek-kume", nargs="*", default=[], help="AD:ALTIN:YER (ör. onay2:veri/onay2/onay2.jsonl:veri/onay2/yerler.txt)")
    a = ap.parse_args()

    cikti = Path(KOK / a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    tohumlar = [int(x) for x in a.tohumlar.split(",") if x.strip()]
    mk = KOK / a.model_koku

    # 1. Görülmüş kümelerde KuralV2 çalıştır ve en iyi güvenlik-kilitli tau'yu seç
    kural_onbellek = {}
    ogeler_onbellek = {}
    for ad, (yol, yer_yol) in GORULMUS_KUMELER.items():
        ogeler = oku_jsonl(KOK / yol)
        k2 = KuralV2(yer_sozlugu_oku(yer_yol))
        kc = []
        for o in ogeler:
            t, m = k2.coz_ayrintili(o["metin"])
            kc.append({"id": o["id"], "tahmin": t, "meta": m})
        ogeler_onbellek[ad] = ogeler
        kural_onbellek[ad] = kc

    aday_taular = [0.0, 0.25, 0.40, 0.55, 0.70, 0.85]
    secim_tablo = []
    secim_kumeleri = ["pilot_test", "serbest", "gurultu", "uzun", "kalip_ayrik", "yeni_sozcuk", "onay"]
    en_iyi_tau, en_iyi_skor = 0.0, -1.0

    for tau in aday_taular:
        cd_list, yy_list, ret_list = [], [], []
        for ad in secim_kumeleri:
            for t in tohumlar:
                mt_yol = mk / f"{a.on_ek}_t{t}" / f"tahmin_{ad}{a.sonek}.jsonl"
                mt = {x["id"]: x for x in oku_jsonl(mt_yol)}
                mlz = birlestir(ogeler_onbellek[ad], kural_onbellek[ad], mt, tau=tau, kilit_acik=True)
                r = olc(ogeler_onbellek[ad], mlz)
                if r["cd"] is not None:
                    cd_list.append(r["cd"])
                yy_list.append(r["yy"])
                if r["ret_yur"] is not None:
                    ret_list.append(r["ret_yur"])
        ort_cd = st.mean(cd_list)
        ort_yy = st.mean(yy_list)
        ort_ret = st.mean(ret_list) if ret_list else 0.0
        # Güvenlik ağırlıklı seçim: yanlış yürütme artışı ağır cezalı
        skor = ort_cd - 2.0 * ort_yy
        secim_tablo.append({"tau": tau, "ort_cd": round(ort_cd, 4), "ort_yy": round(ort_yy, 4),
                            "ort_ret_yur": round(ort_ret, 4), "skor": round(skor, 4)})
        if skor > en_iyi_skor:
            en_iyi_skor = skor
            en_iyi_tau = tau

    print(f"seçilen güvenlik-kilitli tau = {en_iyi_tau} (görülmüş kümelerde)", flush=True)

    # 2. Tüm kümelerde (görülmüş + ek) KuralV2, Model-v3, Melez-v2 (kilitli) ve kilitsiz ablasyon
    tum_kumeler = dict(GORULMUS_KUMELER)
    for uclu in a.ek_kume:
        ad, yol, yer_yol = uclu.split(":")
        tum_kumeler[ad] = (yol, KOK / yer_yol)
        ogeler = oku_jsonl(KOK / yol)
        k2 = KuralV2(yer_sozlugu_oku(KOK / yer_yol))
        kural_onbellek[ad] = [{"id": o["id"], "tahmin": t, "meta": m}
                              for o in ogeler for t, m in [k2.coz_ayrintili(o["metin"])]]
        ogeler_onbellek[ad] = ogeler

    ozet = {"secilen_tau": en_iyi_tau, "secim_tablo": secim_tablo, "sonuclar": {}}
    for ad in tum_kumeler:
        ogeler = ogeler_onbellek[ad]
        kc = kural_onbellek[ad]
        r_kural = olc(ogeler, kc)
        m_list, kilitli_list, kilitsiz_list = [], [], []
        for t in tohumlar:
            mt_yol = mk / f"{a.on_ek}_t{t}" / f"tahmin_{ad}{a.sonek}.jsonl"
            if not mt_yol.exists():
                continue
            mt_raw = oku_jsonl(mt_yol)
            mt = {x["id"]: x for x in mt_raw}
            m_list.append(olc(ogeler, mt_raw))
            mlz_k = birlestir(ogeler, kc, mt, tau=en_iyi_tau, kilit_acik=True)
            mlz_u = birlestir(ogeler, kc, mt, tau=0.0, kilit_acik=False)
            kilitli_list.append(olc(ogeler, mlz_k))
            kilitsiz_list.append(olc(ogeler, mlz_u))
            (cikti / f"tahmin_{ad}_melez_v2_t{t}.jsonl").write_text(
                "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in mlz_k), encoding="utf-8"
            )

        def avg(lst):
            if not lst:
                return None
            out_d = {}
            for k in ("cd", "tye", "yy", "oc", "ret_yur"):
                vals = [x[k] for x in lst if x[k] is not None]
                out_d[k] = round(st.mean(vals), 4) if vals else None
            cds = [x["cd"] for x in lst if x["cd"] is not None]
            if cds:
                out_d["cd_min"], out_d["cd_max"] = min(cds), max(cds)
            return out_d

        ozet["sonuclar"][ad] = {
            "kural_v2": r_kural,
            "model_v3": avg(m_list),
            "melez_v2_kilitli": avg(kilitli_list),
            "melez_v2_kilitsiz": avg(kilitsiz_list),
        }
        mk_r = ozet["sonuclar"][ad]["melez_v2_kilitli"]
        print(f"  {ad:12s} | KuralV2={r_kural['cd']} (YY={r_kural['yy']}, RetY={r_kural['ret_yur']})"
              f" | ModelV3={ozet['sonuclar'][ad]['model_v3']['cd'] if m_list else None}"
              f" | MelezV2={mk_r['cd'] if mk_r else None} (YY={mk_r['yy'] if mk_r else None}, RetY={mk_r['ret_yur'] if mk_r else None})",
              flush=True)

    (cikti / "melez_v2.json").write_text(json.dumps(ozet, indent=1, ensure_ascii=False), encoding="utf-8")
    print("yazıldı:", cikti / "melez_v2.json")


if __name__ == "__main__":
    main()
