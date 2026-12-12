"""Tur 4 ön kayıtlı bağımsız doğrulama (`veri/onay3`) tek seferlik toplu ölçüm betiği."""

from __future__ import annotations

import hashlib
import json
import os
import random
import statistics as st
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from trdronek import puanla
from trdronek.sizinti import normal
from trdronek.taban.kural_sozluk import KuralSozluk, yer_sozlugu_oku
from trdronek.taban.kural_v2 import KuralV2
from trdronek.taban.kural_v3 import KuralV3

KOK = Path(__file__).resolve().parents[1]
ONAY3 = KOK / "veri" / "onay3" / "onay3.jsonl"
YERLER3 = KOK / "veri" / "onay3" / "yerler.txt"
CIKTI = KOK / "calisma" / "onay3"
DONDURMA = KOK / "docs" / "onay3" / "dondurma_tur4.sha256"
SEAL_PY = os.environ.get("SEAL_PY", sys.executable)  # transformers kurulu ortam (BERTurk öğretmeni)
VENV_PY = str(KOK / ".venv" / "bin" / "python")

sys.path.insert(0, str(KOK / "egitim"))
import melez_v2 as mv2  # noqa: E402


def oku(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def yaz(yol: Path, satirlar: list[dict]):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in satirlar), encoding="utf-8")


def dondur():
    hedefler = [
        "src/trdronek/taban/kural_v3.py",
        "src/trdronek/model/ag_v4.py",
        "src/trdronek/model/veri_v4.py",
        "egitim/melez_v3.py",
        "calisma/tur4/ogretmen/en_iyi.pt",
        "calisma/tur4/melez_v3_ek2_int8/melez_v3.json",
        "calisma/tur4/melez_v3_bpe_int8/melez_v3.json",
    ]
    for k in ("v4_bpe_t0", "v4_bpe_t1", "v4_bpe_t2", "v4_ek2_t0", "v4_ek2_t1", "v4_ek2_t2",
              "v4_ek2_karaktersiz", "v4_ek2_damitmasiz"):
        for f in ("en_iyi.pt", "en_iyi_int8.pt", "gunluk.json"):
            hedefler.append(f"calisma/tur4/{k}/{f}")
    satirlar = []
    for rel in hedefler:
        p = KOK / rel
        if p.exists():
            satirlar.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    DONDURMA.parent.mkdir(parents=True, exist_ok=True)
    DONDURMA.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print(f"donduruldu: {len(satirlar)} dosya -> {DONDURMA}", flush=True)


def calistir(cmd: list[str]):
    env = {
        **os.environ,
        "PYTHONPATH": f"{KOK / 'src'}:{KOK / 'egitim'}",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    r = subprocess.run(cmd, cwd=KOK, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"komut başarısız: {' '.join(cmd)}\n{r.stderr[-800:]}")


def metrikler(ogeler: list[dict], tahmin: list[dict], bootstrap: int = 1000) -> dict:
    s, kay = puanla.puanla(ogeler, tahmin, bootstrap=bootstrap)
    m = s["genel"]["metrik"]
    ga = s["genel"].get("ga95", {})
    ret_idx = [i for i, o in enumerate(ogeler) if o["altin"]["tip"] == "reddet"]
    ret_yur = sum(tahmin[i]["tahmin"]["tip"] == "plan" for i in ret_idx) / len(ret_idx) if ret_idx else None
    kat = {k: round(v["metrik"]["cift_dogrulugu"], 4) for k, v in s.get("kategori", {}).items() if k != "ret"}
    ret_tur = {}
    for rt in ("bozuk_ek", "bozuk_kok", "yer", "celiski_kapsam", "soru_teyit"):
        idx = [i for i, o in enumerate(ogeler) if o.get("ret_turu") == rt]
        if idx:
            ret_tur[rt] = round(sum(tahmin[i]["tahmin"]["tip"] == "plan" for i in idx) / len(idx), 4)
    return {
        "cd": round(m["cift_dogrulugu"], 4),
        "cd_ga": [round(x, 4) for x in ga.get("cift_dogrulugu", [0, 0])],
        "tye": round(m["tam_yapi"], 4),
        "yy": round(m["yanlis_yurutme"], 4),
        "oc": round(m["olumsuzluk_cevirme"], 4),
        "ret_yur": round(ret_yur, 4) if ret_yur is not None else None,
        "kategori": kat,
        "ret_turu": ret_tur,
        "_kay": kay,
    }


def esli_fark(kay_a, kay_b, B: int = 2000) -> list[float]:
    def cift_map(kay):
        gr = defaultdict(list)
        for k in kay:
            gr[k["cift_id"]].append(k)
        return {cid: (1.0 if all(x["yapi"] for x in ks) else 0.0) for cid, ks in gr.items() if len(ks) == 2}

    ca, cb = cift_map(kay_a), cift_map(kay_b)
    ortak = sorted(set(ca) & set(cb))
    farklar = [ca[c] - cb[c] for c in ortak]
    n = len(farklar)
    nokta = sum(farklar) / n
    rng = random.Random(42)
    ornek = sorted(sum(farklar[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return [round(nokta, 4), round(ornek[int(0.025 * B)], 4), round(ornek[int(0.975 * B)], 4)]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    dondur()

    ogeler = oku(ONAY3)
    yerler = yer_sozlugu_oku(YERLER3)

    eg4_metin = {normal(x["metin"]) for x in oku(KOK / "veri/egitim4/egitim.jsonl")}
    cakisan_cift = {o["cift_id"] for o in ogeler if o.get("cift_id") and normal(o["metin"]) in eg4_metin}
    temiz_ind = [i for i, o in enumerate(ogeler)
                 if (o.get("cift_id") not in cakisan_cift) and (o.get("cift_id") or normal(o["metin"]) not in eg4_metin)]
    temiz_ogeler = [ogeler[i] for i in temiz_ind]
    print(f"onay3: {len(ogeler)} öğe; sıfır-örtüşme: {len(temiz_ogeler)} öğe (çıkarılan çift: {len(cakisan_cift)})", flush=True)

    # 1) Kural tabanları: v1+sözlük, v2, v3
    ks1, k2, k3 = KuralSozluk(yerler), KuralV2(yerler), KuralV3(yerler)
    t_ks1 = [{"id": o["id"], "tahmin": ks1.coz(o["metin"])} for o in ogeler]
    t_k2_full = [{"id": o["id"], "tahmin": t, "meta": m} for o in ogeler for t, m in [k2.coz_ayrintili(o["metin"])]]
    t_k3_full = [{"id": o["id"], "tahmin": t, "meta": m} for o in ogeler for t, m in [k3.coz_ayrintili(o["metin"])]]
    yaz(CIKTI / "tahmin_kural_sozluk_v1.jsonl", t_ks1)
    yaz(CIKTI / "tahmin_kural_v2.jsonl", t_k2_full)
    yaz(CIKTI / "tahmin_kural_v3.jsonl", t_k3_full)

    # 2) Tur 2 BPE tabanı (3 tohum)
    tur2_tah = {}
    for s in range(3):
        ad = f"tur2_bpe_t{s}"
        hd = CIKTI / ad
        if not (hd / "tahmin_onay3.jsonl").exists():
            calistir([VENV_PY, "egitim/tahmin.py", "--kosu", f"calisma/tur2/bpe_t{s}",
                      "--girdi", str(ONAY3), "--yer", str(YERLER3), "--cikti", str(hd), "--ad", "onay3"])
        tur2_tah[ad] = oku(hd / "tahmin_onay3.jsonl")

    # 3) Tur 3 modelleri (BPE & Ek2 int8, 3'er tohum) + BERTurk-v3
    tur3_tah = {}
    for tur in ("bpe", "ek2"):
        for s in range(3):
            ad = f"v3_{tur}_t{s}"
            kdir = KOK / "calisma" / "tur3" / ad
            if not (kdir / "tahmin_onay3_int8.jsonl").exists():
                calistir([VENV_PY, "egitim/ince_ayar_v3.py", "--tur", tur, "--ozellik-modu", "tam",
                          "--cikti", str(kdir), "--sadece-tahmin",
                          "--tahmin-ek", "onay3:veri/onay3/onay3.jsonl:veri/onay3/yerler.txt"])
            tur3_tah[f"{ad}_int8"] = oku(kdir / "tahmin_onay3_int8.jsonl")

    snap = str(sorted((Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub" / "models--dbmdz--bert-base-turkish-cased" / "snapshots").glob("*"))[0])
    for tur_ad, og_dir in (("ogretmen_v3", "calisma/tur3/ogretmen"), ("ogretmen_v4", "calisma/tur4/ogretmen")):
        if not (KOK / og_dir / "tahmin_onay3.jsonl").exists():
            calistir([SEAL_PY, "egitim/ogretmen.py", "--model", snap, "--cikti", og_dir,
                      "--sadece-tahmin", "--tahmin-ek", "onay3:veri/onay3/onay3.jsonl:veri/onay3/yerler.txt"])
    t_og3 = oku(KOK / "calisma/tur3/ogretmen/tahmin_onay3.jsonl")
    t_og4 = oku(KOK / "calisma/tur4/ogretmen/tahmin_onay3.jsonl")

    # 4) Tur 4 modelleri (BPE & Ek2, 3'er tohum, fp32 + eşikli + gerçek int8 + 2 ablasyon)
    tur4_kosular = [
        ("v4_bpe_t0", "bpe", 1), ("v4_bpe_t1", "bpe", 1), ("v4_bpe_t2", "bpe", 1),
        ("v4_ek2_t0", "ek2", 1), ("v4_ek2_t1", "ek2", 1), ("v4_ek2_t2", "ek2", 1),
        ("v4_ek2_karaktersiz", "ek2", 0), ("v4_ek2_damitmasiz", "ek2", 1),
    ]
    tur4_tah = {}
    for ad, tur, kek in tur4_kosular:
        kdir = KOK / "calisma" / "tur4" / ad
        if not (kdir / "tahmin_onay3_int8.jsonl").exists():
            calistir([VENV_PY, "egitim/ince_ayar_v4.py", "--tur", tur, "--ozellik-modu", "tam",
                      "--karakter-ek", str(kek), "--cikti", str(kdir), "--sadece-tahmin",
                      "--tahmin-ek", "onay3:veri/onay3/onay3.jsonl:veri/onay3/yerler.txt"])
        for sn in ("", "_esikli", "_int8"):
            tur4_tah[f"{ad}{sn}"] = oku(kdir / f"tahmin_onay3{sn}.jsonl")

    # 5) Melez-v2 (Tur 3) ve Melez-v3 (Tur 4, güvenlik kilitli)
    tau_v2 = json.loads((KOK / "calisma/tur3/melez_v2_bpe_int8/melez_v2.json").read_text(encoding="utf-8"))["secilen_tau"]
    tau_v3_ek2 = json.loads((KOK / "calisma/tur4/melez_v3_ek2_int8/melez_v3.json").read_text(encoding="utf-8"))["secilen_tau"]
    tau_v3_bpe = json.loads((KOK / "calisma/tur4/melez_v3_bpe_int8/melez_v3.json").read_text(encoding="utf-8"))["secilen_tau"]

    melez_v2_lst, melez_v3_ek2, melez_v3_bpe, melez_v3_kilitsiz = [], [], [], []
    for s in range(3):
        mt3 = {x["id"]: x for x in tur3_tah[f"v3_bpe_t{s}_int8"]}
        mt4e = {x["id"]: x for x in tur4_tah[f"v4_ek2_t{s}_int8"]}
        mt4b = {x["id"]: x for x in tur4_tah[f"v4_bpe_t{s}_int8"]}
        melez_v2_lst.append(mv2.birlestir(ogeler, t_k2_full, mt3, tau=tau_v2, kilit_acik=True))
        melez_v3_ek2.append(mv2.birlestir(ogeler, t_k3_full, mt4e, tau=tau_v3_ek2, kilit_acik=True))
        melez_v3_bpe.append(mv2.birlestir(ogeler, t_k3_full, mt4b, tau=tau_v3_bpe, kilit_acik=True))
        melez_v3_kilitsiz.append(mv2.birlestir(ogeler, t_k3_full, mt4e, tau=0.0, kilit_acik=False))

    tekiller = {
        "kural_sozluk_v1": t_ks1,
        "kural_v2": t_k2_full,
        "kural_v3": t_k3_full,
        "ogretmen_v3_berturk": t_og3,
        "ogretmen_v4_berturk": t_og4,
        "v4_ek2_karaktersiz_int8": tur4_tah["v4_ek2_karaktersiz_int8"],
        "v4_ek2_damitmasiz_int8": tur4_tah["v4_ek2_damitmasiz_int8"],
    }
    gruplar = {
        "tur2_bpe": [tur2_tah[f"tur2_bpe_t{s}"] for s in range(3)],
        "v3_bpe_int8": [tur3_tah[f"v3_bpe_t{s}_int8"] for s in range(3)],
        "v3_ek2_int8": [tur3_tah[f"v3_ek2_t{s}_int8"] for s in range(3)],
        "melez_v2_bpe_int8": melez_v2_lst,
        "v4_bpe": [tur4_tah[f"v4_bpe_t{s}"] for s in range(3)],
        "v4_bpe_int8": [tur4_tah[f"v4_bpe_t{s}_int8"] for s in range(3)],
        "v4_bpe_esikli": [tur4_tah[f"v4_bpe_t{s}_esikli"] for s in range(3)],
        "v4_ek2": [tur4_tah[f"v4_ek2_t{s}"] for s in range(3)],
        "v4_ek2_int8": [tur4_tah[f"v4_ek2_t{s}_int8"] for s in range(3)],
        "v4_ek2_esikli": [tur4_tah[f"v4_ek2_t{s}_esikli"] for s in range(3)],
        "melez_v3_ek2_int8": melez_v3_ek2,
        "melez_v3_bpe_int8": melez_v3_bpe,
        "melez_v3_ek2_kilitsiz": melez_v3_kilitsiz,
    }

    sonuc = {"tau": {"v2": tau_v2, "v3_ek2": tau_v3_ek2, "v3_bpe": tau_v3_bpe},
             "tam": {}, "sifir_ortusme": {}, "esli_farklar": {}}
    kay_tam = {}
    for ad, tah in tekiller.items():
        r = metrikler(ogeler, tah, bootstrap=1000)
        kay_tam[ad] = r.pop("_kay")
        sonuc["tam"][ad] = r
        rt = metrikler(temiz_ogeler, [tah[i] for i in temiz_ind], bootstrap=500)
        rt.pop("_kay")
        sonuc["sifir_ortusme"][ad] = rt

    for ad, lst in gruplar.items():
        r_list, rt_list = [], []
        kay_tam[ad] = []
        for tah in lst:
            r = metrikler(ogeler, tah, bootstrap=1000)
            kay_tam[ad].append(r.pop("_kay"))
            r_list.append(r)
            rt = metrikler(temiz_ogeler, [tah[i] for i in temiz_ind], bootstrap=500)
            rt.pop("_kay")
            rt_list.append(rt)

        def ozetle(rl):
            out = {}
            for k in ("cd", "tye", "yy", "oc", "ret_yur"):
                vals = [x[k] for x in rl if x[k] is not None]
                out[k] = round(st.mean(vals), 4) if vals else None
                out[f"{k}_aralik"] = [min(vals), max(vals)] if vals else None
            out["kategori"] = {kat: round(st.mean(x["kategori"][kat] for x in rl), 4) for kat in rl[0]["kategori"]}
            out["ret_turu"] = {rt_k: round(st.mean(x["ret_turu"][rt_k] for x in rl), 4) for rt_k in rl[0]["ret_turu"]}
            return out

        sonuc["tam"][ad] = ozetle(r_list)
        sonuc["sifir_ortusme"][ad] = ozetle(rt_list)

    sonuc["esli_farklar"]["v4_ek2_vs_v3_ek2"] = [esli_fark(kay_tam["v4_ek2_int8"][s], kay_tam["v3_ek2_int8"][s]) for s in range(3)]
    sonuc["esli_farklar"]["v4_bpe_vs_v3_bpe"] = [esli_fark(kay_tam["v4_bpe_int8"][s], kay_tam["v3_bpe_int8"][s]) for s in range(3)]
    sonuc["esli_farklar"]["ogretmen_v4_vs_v3"] = esli_fark(kay_tam["ogretmen_v4_berturk"], kay_tam["ogretmen_v3_berturk"])
    sonuc["esli_farklar"]["kural_v3_vs_kural_v2"] = esli_fark(kay_tam["kural_v3"], kay_tam["kural_v2"])
    sonuc["esli_farklar"]["melez_v3_vs_kural_v3"] = [esli_fark(kay_tam["melez_v3_ek2_int8"][s], kay_tam["kural_v3"]) for s in range(3)]

    (CIKTI / "sonuc_onay3.json").write_text(json.dumps(sonuc, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n=== ONAY3 ÖZET (TAM 500 ÖĞE, 200 ÇİFT) ===")
    for ad, r in sonuc["tam"].items():
        print(f"  {ad:26s} | ÇD={r['cd']*100:5.1f}% | YY={r['yy']*100:4.1f}% | OÇ={r['oc']*100:4.1f}% | RetY={r['ret_yur']*100:5.1f}% | Zam={r['kategori']['zaman_kosul']*100:5.1f}%")
    print("\nyazıldı:", CIKTI / "sonuc_onay3.json")


if __name__ == "__main__":
    main()
