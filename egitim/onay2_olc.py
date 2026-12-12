"""Tur 3 ön kayıtlı bağımsız doğrulama (veri/onay2) tek seferlik toplu ölçüm betiği.

Çalıştırılmadan önce tüm Tur 3 dosyalarının SHA-256 özetleri `docs/onay2/dondurma_tur3.sha256`
içine kaydedilir; ardından tüm sistemler (Tur 2 tabanları + Tur 3 modelleri/kuralları/melezleri)
`veri/onay2/onay2.jsonl` üzerinde bir kez çalıştırılıp çift düzeyinde eşli bootstrap ile puanlanır.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/onay2_olc.py
"""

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
from trdronek.taban.kural import coz as kural_v1_coz
from trdronek.taban.kural_sozluk import KuralSozluk, yer_sozlugu_oku
from trdronek.taban.kural_v2 import KuralV2

KOK = Path(__file__).resolve().parents[1]
ONAY2 = KOK / "veri" / "onay2" / "onay2.jsonl"
YERLER2 = KOK / "veri" / "onay2" / "yerler.txt"
CIKTI = KOK / "calisma" / "onay2"
DONDURMA = KOK / "docs" / "onay2" / "dondurma_tur3.sha256"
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
    """Tüm Tur 3 kod, ağırlık ve kural dosyalarının SHA-256 özetlerini kaydeder."""
    hedefler = [
        "src/trdronek/taban/kural_v2.py",
        "src/trdronek/model/ag_v3.py",
        "src/trdronek/model/veri_v3.py",
        "src/trdronek/model/nicem.py",
        "egitim/melez_v2.py",
        "calisma/tur3/ogretmen/en_iyi.pt",
        "calisma/tur3/melez_v2_bpe/melez_v2.json",
        "calisma/tur3/melez_v2_ek2/melez_v2.json",
    ]
    for k in ("v3_bpe_t0", "v3_bpe_t1", "v3_bpe_t2", "v3_ek2_t0", "v3_ek2_t1", "v3_ek2_t2",
              "v3_bpe_damitmasiz", "v3_bpe_yalniz_yer", "v3_bpe_ciftsiz"):
        for f in ("en_iyi.pt", "en_iyi_int8.pt", "gunluk.json"):
            hedefler.append(f"calisma/tur3/{k}/{f}")
    satirlar = []
    for rel in hedefler:
        p = KOK / rel
        if p.exists():
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            satirlar.append(f"{h}  {rel}")
    DONDURMA.parent.mkdir(parents=True, exist_ok=True)
    DONDURMA.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print(f"donduruldu: {len(satirlar)} dosya -> {DONDURMA}", flush=True)


def calistir(cmd: list[str]):
    env = {
        **os.environ,
        "PYTHONPATH": str(KOK / "src"),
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
    kat = {}
    for k, v in s.get("kategori", {}).items():
        if k == "ret":
            continue
        kat[k] = round(v["metrik"]["cift_dogrulugu"], 4)
    # Tekil ret türü kırılımı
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
    """a - b çift düzeyinde eşli bootstrap %95 GA (nokta, alt, üst)."""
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
    alt = ornek[int(0.025 * B)]
    ust = ornek[int(0.975 * B)]
    return [round(nokta, 4), round(alt, 4), round(ust, 4)]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    dondur()

    ogeler = oku(ONAY2)
    yerler = yer_sozlugu_oku(YERLER2)

    # Sıfır örtüşmeli alt küme (egitim3 ile birebir normalize metin örtüşmeyen çift ve tekil öğeler)
    eg3_metin = {normal(x["metin"]) for x in oku(KOK / "veri/egitim3/egitim.jsonl")}
    cakisan_cift = {o["cift_id"] for o in ogeler if o.get("cift_id") and normal(o["metin"]) in eg3_metin}
    temiz_ind = [i for i, o in enumerate(ogeler)
                 if (o.get("cift_id") not in cakisan_cift) and (o.get("cift_id") or normal(o["metin"]) not in eg3_metin)]
    temiz_ogeler = [ogeler[i] for i in temiz_ind]
    print(f"onay2: {len(ogeler)} öğe; sıfır-örtüşme alt kümesi: {len(temiz_ogeler)} öğe "
          f"(çıkarılan çift: {len(cakisan_cift)})", flush=True)

    # 1) Kural sistemleri (v1, v1+sözlük, v2)
    t_k1 = [{"id": o["id"], "tahmin": kural_v1_coz(o["metin"])} for o in ogeler]
    ks1 = KuralSozluk(yerler)
    t_ks1 = [{"id": o["id"], "tahmin": ks1.coz(o["metin"])} for o in ogeler]
    k2 = KuralV2(yerler)
    t_k2_full = [{"id": o["id"], "tahmin": t, "meta": m} for o in ogeler for t, m in [k2.coz_ayrintili(o["metin"])]]
    yaz(CIKTI / "tahmin_kural_v1.jsonl", t_k1)
    yaz(CIKTI / "tahmin_kural_sozluk_v1.jsonl", t_ks1)
    yaz(CIKTI / "tahmin_kural_v2.jsonl", t_k2_full)

    # 2) Tur 2 dondurulmuş modeller (CPU tahmin)
    tur2_tah = {}
    for tur in ("bpe", "ek2"):
        for s in range(3):
            ad = f"tur2_{tur}_t{s}"
            hedef_dir = CIKTI / ad
            if not (hedef_dir / "tahmin_onay2.jsonl").exists():
                calistir([VENV_PY, "egitim/tahmin.py", "--kosu", f"calisma/tur2/{tur}_t{s}",
                          "--girdi", str(ONAY2), "--yer", str(YERLER2), "--cikti", str(hedef_dir), "--ad", "onay2"])
            tur2_tah[ad] = oku(hedef_dir / "tahmin_onay2.jsonl")

    # Melez-v1: Kural+Sözlük-v1 -> Tur 2 BPE (anlasilmadi / eksik_arguman)
    melez_v1_tah = []
    for s in range(3):
        mt = {x["id"]: x["tahmin"] for x in tur2_tah[f"tur2_bpe_t{s}"]}
        mlz = [
            {"id": o["id"], "tahmin": mt[o["id"]] if (k["tahmin"]["tip"] == "reddet" and k["tahmin"].get("neden") in ("anlasilmadi", "eksik_arguman")) else k["tahmin"]}
            for o, k in zip(ogeler, t_ks1)
        ]
        yaz(CIKTI / f"tahmin_melez_v1_t{s}.jsonl", mlz)
        melez_v1_tah.append(mlz)

    # 3) BERTurk Öğretmen (CPU/GPU tek seferlik tahmin)
    snap_glob = sorted((Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub" / "models--dbmdz--bert-base-turkish-cased" / "snapshots").glob("*"))
    og_snap = str(snap_glob[0])
    calistir([SEAL_PY, "egitim/ogretmen.py", "--model", og_snap, "--cikti", "calisma/tur3/ogretmen",
              "--sadece-tahmin", "--tahmin-ek", "onay2:veri/onay2/onay2.jsonl:veri/onay2/yerler.txt"])
    t_ogretmen = oku(KOK / "calisma/tur3/ogretmen/tahmin_onay2.jsonl")

    # 4) Tur 3 öğrenci modelleri (fp32, eşikli, gerçek int8) + ablasyonlar
    tur3_kosular = [
        ("v3_bpe_t0", "bpe", "tam"), ("v3_bpe_t1", "bpe", "tam"), ("v3_bpe_t2", "bpe", "tam"),
        ("v3_ek2_t0", "ek2", "tam"), ("v3_ek2_t1", "ek2", "tam"), ("v3_ek2_t2", "ek2", "tam"),
        ("v3_bpe_damitmasiz", "bpe", "tam"),
        ("v3_bpe_yalniz_yer", "bpe", "yer"),
        ("v3_bpe_ciftsiz", "bpe", "tam"),
    ]
    tur3_tah = {}
    for ad, tur, oz_mod in tur3_kosular:
        kdir = KOK / "calisma" / "tur3" / ad
        if not (kdir / "en_iyi.pt").exists():
            continue
        calistir([VENV_PY, "egitim/ince_ayar_v3.py", "--tur", tur, "--ozellik-modu", oz_mod,
                  "--cikti", str(kdir), "--sadece-tahmin",
                  "--tahmin-ek", "onay2:veri/onay2/onay2.jsonl:veri/onay2/yerler.txt"])
        for sn in ("", "_esikli", "_int8"):
            tur3_tah[f"{ad}{sn}"] = oku(kdir / f"tahmin_onay2{sn}.jsonl")

    # 5) Melez-v2 (Güvenlik Kilitli — görülmüş kümelerde seçilen tau ile!) + Kilitsiz ablasyon
    tau_bpe = json.loads((KOK / "calisma/tur3/melez_v2_bpe/melez_v2.json").read_text(encoding="utf-8"))["secilen_tau"]
    tau_bpe_int8 = json.loads((KOK / "calisma/tur3/melez_v2_bpe_int8/melez_v2.json").read_text(encoding="utf-8"))["secilen_tau"]
    tau_ek2 = json.loads((KOK / "calisma/tur3/melez_v2_ek2/melez_v2.json").read_text(encoding="utf-8"))["secilen_tau"]

    melez_v2 = {"bpe": [], "bpe_int8": [], "ek2": [], "bpe_kilitsiz": []}
    for s in range(3):
        mt_b = {x["id"]: x for x in tur3_tah[f"v3_bpe_t{s}"]}
        mt_bi = {x["id"]: x for x in tur3_tah[f"v3_bpe_t{s}_int8"]}
        mt_e = {x["id"]: x for x in tur3_tah[f"v3_ek2_t{s}"]}
        melez_v2["bpe"].append(mv2.birlestir(ogeler, t_k2_full, mt_b, tau=tau_bpe, kilit_acik=True))
        melez_v2["bpe_int8"].append(mv2.birlestir(ogeler, t_k2_full, mt_bi, tau=tau_bpe_int8, kilit_acik=True))
        melez_v2["ek2"].append(mv2.birlestir(ogeler, t_k2_full, mt_e, tau=tau_ek2, kilit_acik=True))
        melez_v2["bpe_kilitsiz"].append(mv2.birlestir(ogeler, t_k2_full, mt_b, tau=0.0, kilit_acik=False))
        yaz(CIKTI / f"tahmin_melez_v2_bpe_t{s}.jsonl", melez_v2["bpe"][-1])
        yaz(CIKTI / f"tahmin_melez_v2_bpe_int8_t{s}.jsonl", melez_v2["bpe_int8"][-1])

    # 6) Tüm puanlamaları ve eşli bootstrap farklarını hesapla
    tekiller = {
        "kural_v1": t_k1,
        "kural_sozluk_v1": t_ks1,
        "kural_v2": t_k2_full,
        "ogretmen_berturk": t_ogretmen,
        "v3_bpe_damitmasiz": tur3_tah["v3_bpe_damitmasiz"],
        "v3_bpe_yalniz_yer": tur3_tah["v3_bpe_yalniz_yer"],
        "v3_bpe_ciftsiz": tur3_tah["v3_bpe_ciftsiz"],
    }
    gruplar = {
        "tur2_bpe": [tur2_tah[f"tur2_bpe_t{s}"] for s in range(3)],
        "tur2_ek2": [tur2_tah[f"tur2_ek2_t{s}"] for s in range(3)],
        "melez_v1": melez_v1_tah,
        "v3_bpe": [tur3_tah[f"v3_bpe_t{s}"] for s in range(3)],
        "v3_bpe_esikli": [tur3_tah[f"v3_bpe_t{s}_esikli"] for s in range(3)],
        "v3_bpe_int8": [tur3_tah[f"v3_bpe_t{s}_int8"] for s in range(3)],
        "v3_ek2": [tur3_tah[f"v3_ek2_t{s}"] for s in range(3)],
        "v3_ek2_esikli": [tur3_tah[f"v3_ek2_t{s}_esikli"] for s in range(3)],
        "v3_ek2_int8": [tur3_tah[f"v3_ek2_t{s}_int8"] for s in range(3)],
        "melez_v2_bpe": melez_v2["bpe"],
        "melez_v2_bpe_int8": melez_v2["bpe_int8"],
        "melez_v2_ek2": melez_v2["ek2"],
        "melez_v2_bpe_kilitsiz": melez_v2["bpe_kilitsiz"],
    }

    sonuc = {"tau": {"bpe": tau_bpe, "bpe_int8": tau_bpe_int8, "ek2": tau_ek2},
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
            out["kategori"] = {
                kat: round(st.mean(x["kategori"][kat] for x in rl), 4)
                for kat in rl[0]["kategori"]
            }
            out["ret_turu"] = {
                rt_k: round(st.mean(x["ret_turu"][rt_k] for x in rl), 4)
                for rt_k in rl[0]["ret_turu"]
            }
            return out

        sonuc["tam"][ad] = ozetle(r_list)
        sonuc["sifir_ortusme"][ad] = ozetle(rt_list)

    # Ön kayıtlı eşli karşılaştırmalar (3 tohum ayrı ayrı)
    sonuc["esli_farklar"]["v3_bpe_vs_tur2_bpe"] = [esli_fark(kay_tam["v3_bpe"][s], kay_tam["tur2_bpe"][s]) for s in range(3)]
    sonuc["esli_farklar"]["v3_bpe_int8_vs_tur2_bpe"] = [esli_fark(kay_tam["v3_bpe_int8"][s], kay_tam["tur2_bpe"][s]) for s in range(3)]
    sonuc["esli_farklar"]["v3_ek2_vs_tur2_ek2"] = [esli_fark(kay_tam["v3_ek2"][s], kay_tam["tur2_ek2"][s]) for s in range(3)]
    sonuc["esli_farklar"]["v3_ek2_vs_v3_bpe"] = [esli_fark(kay_tam["v3_ek2"][s], kay_tam["v3_bpe"][s]) for s in range(3)]
    sonuc["esli_farklar"]["kural_v2_vs_kural_sozluk_v1"] = esli_fark(kay_tam["kural_v2"], kay_tam["kural_sozluk_v1"])
    sonuc["esli_farklar"]["melez_v2_bpe_vs_kural_v2"] = [esli_fark(kay_tam["melez_v2_bpe"][s], kay_tam["kural_v2"]) for s in range(3)]
    sonuc["esli_farklar"]["melez_v2_bpe_vs_melez_v1"] = [esli_fark(kay_tam["melez_v2_bpe"][s], kay_tam["melez_v1"][s]) for s in range(3)]

    (CIKTI / "sonuc_onay2.json").write_text(json.dumps(sonuc, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n=== ONAY2 ÖZET (TAM 500 ÖĞE, 200 ÇİFT) ===")
    for ad, r in sonuc["tam"].items():
        print(f"  {ad:24s} | ÇD={r['cd']*100:5.1f}% | YY={r['yy']*100:4.1f}% | OÇ={r['oc']*100:4.1f}% | RetY={r['ret_yur']*100:5.1f}%")
    print("\nyazıldı:", CIKTI / "sonuc_onay2.json")


if __name__ == "__main__":
    main()
