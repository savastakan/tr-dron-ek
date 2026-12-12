"""İnce ayar + tahmin. Seçim (erken durdurma) yalnızca pilot geliştirme kümesiyle.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/ince_ayar.py --tur bpe --onegitim calisma/onegitim_bpe/mlm.pt \
      --cikti calisma/bpe_on
  (--onegitim verilmezse ön eğitimsiz başlar)
Çıktı: <cikti>/en_iyi.pt, gunluk.json, tahmin_<kume>.jsonl, kapsama_risk_gelistirme.json
Test ve zor kümeler yalnızca seçim bittikten sonra, bir kez tahmin edilir.
"""
import argparse
import json
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from trdronek import puanla
from trdronek.model.ag import Ayar, Gorev, cos_lr, kodlayici_yukle, parametre_sayisi
from trdronek.model.tokenizer import yukle
from trdronek.model.veri import coz, jsonl, ornek, yerler_oku, yigin

KOK = Path(__file__).resolve().parents[1]
PILOT_YER = KOK / "src/trdronek/taban/yerler_pilot.txt"
KUMELER = {  # ad: (altın dosyası, yer sözlüğü)
    "pilot_test": ("veri/pilot/test.jsonl", PILOT_YER),
    "kalip_ayrik": ("veri/zor/kalip_ayrik.jsonl", PILOT_YER),
    "gurultu": ("veri/zor/gurultu.jsonl", PILOT_YER),
    "bozuk_ek": ("veri/zor/bozuk_ek.jsonl", PILOT_YER),
    "uzun": ("veri/zor/uzun.jsonl", PILOT_YER),
    "yeni_sozcuk": ("veri/zor/yeni_sozcuk.jsonl", KOK / "veri/zor/yeni_sozcuk_yerler.txt"),
    "serbest": ("veri/zor/serbest.jsonl", KOK / "veri/zor/serbest_yerler.txt"),
}


def veri_kur(tok, bolum):
    altin = jsonl(KOK / f"veri/pilot/{bolum}.jsonl")
    etiket = {k["id"]: k for k in jsonl(KOK / f"veri/pilot/{bolum}_etiket.jsonl")}
    orn = [ornek(tok, etiket[o["id"]]["sozcukler"], etiket[o["id"]]) for o in altin]
    return altin, orn


def kayip(c, y):
    k = (F.cross_entropy(c["adim1"], y["adim1"]) + F.cross_entropy(c["adim2"], y["adim2"])
         + F.cross_entropy(c["adim3"], y["adim3"]))
    for ad in ("yon", "goreli", "donus"):
        k = k + F.cross_entropy(c[ad].flatten(0, 1), y[ad].flatten())
    s = c["sozcuk"]
    return k + F.cross_entropy(s.flatten(0, 1), y["sozcuk"][:, : s.shape[1]].flatten(), ignore_index=-100)


@torch.no_grad()
def tahmin_et(model, tok, ogeler, yerler, cihaz, B=128):
    model.eval()
    out = []
    for i in range(0, len(ogeler), B):
        parti = ogeler[i:i + B]
        soz = [o["metin"].split(" ") for o in parti]
        y = yigin([ornek(tok, s) for s in soz], cihaz)
        c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"])
        c = {k: v.float().cpu() for k, v in c.items()}
        for j, o in enumerate(parti):
            plan, guven, tip = coz(c, j, soz[j], yerler)
            out.append({"id": o["id"], "tahmin": plan, "guven": round(guven, 5), "cozum": tip})
    model.train()
    return out


@torch.no_grad()
def dev_kayip(model, orn, cihaz, B=128):
    model.eval()
    top = 0.0
    for i in range(0, len(orn), B):
        y = yigin(orn[i:i + B], cihaz)
        c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"])
        top += kayip(c, y).item() * len(orn[i:i + B])
    model.train()
    return top / len(orn)


def kapsama_risk(altin, tahmin):
    """Güvene göre sıralayıp eşik altını reddetmenin kapsama-risk eğrisi (öğe düzeyi)."""
    kay, _ = puanla.oge_kayitlari(altin, tahmin)
    g = {t["id"]: t["guven"] for t in tahmin}
    sirali = sorted(kay, key=lambda k: -g[k["id"]])
    egri = []
    for n in range(1, len(sirali) + 1):
        cevap = sirali[:n]
        egri.append({"kapsama": round(n / len(sirali), 4), "esik": g[cevap[-1]["id"]],
                     "risk": round(sum(not k["yapi"] for k in cevap) / n, 4),
                     "yanlis_yurutme": round(sum(k["yanlis_yurutme"] for k in cevap) / n, 4)})
    return egri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", required=True, choices=["bpe", "ek", "ek2"])
    ap.add_argument("--onegitim")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--donem", type=int, default=40)
    ap.add_argument("--sabir", type=int, default=10)
    ap.add_argument("--yigin", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--tohum", type=int, default=0)
    a = ap.parse_args()
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    random.seed(a.tohum)
    torch.manual_seed(a.tohum)
    tok = yukle(a.tur, KOK / "veri/derlem")
    pilot_yer = yerler_oku(PILOT_YER)
    _, egit = veri_kur(tok, "egitim")
    dev_altin, dev = veri_kur(tok, "gelistirme")

    model = Gorev(Ayar()).to(cihaz)
    if a.onegitim:
        kodlayici_yukle(model, torch.load(a.onegitim, map_location=cihaz, weights_only=True))
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    adim_donem = (len(egit) + a.yigin - 1) // a.yigin
    toplam = adim_donem * a.donem
    gunluk = {"ayar": vars(a), "parametre": parametre_sayisi(model), "donemler": []}
    en_iyi, sabir, adim, t0 = None, 0, 0, time.time()
    for donem in range(a.donem):
        random.shuffle(egit)
        top = 0.0
        for i in range(0, len(egit), a.yigin):
            for g in opt.param_groups:
                g["lr"] = cos_lr(adim, toplam, adim_donem, a.lr, 0.0)
            y = yigin(egit[i:i + a.yigin], cihaz)
            k = kayip(model(y["ids"], y["dolgu"], y["widx"], y["n_soz"]), y)
            opt.zero_grad(set_to_none=True)
            k.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            top += k.item()
            adim += 1
        t = tahmin_et(model, tok, dev_altin, pilot_yer, cihaz)
        s, _ = puanla.puanla(dev_altin, t, bootstrap=0)
        m = s["genel"]["metrik"]
        kayit = {"donem": donem + 1, "egitim_kayip": round(top / adim_donem, 4),
                 "dev_kayip": round(dev_kayip(model, dev, cihaz), 4),
                 "dev_cd": round(m["cift_dogrulugu"], 4), "dev_tam_yapi": round(m["tam_yapi"], 4)}
        gunluk["donemler"].append(kayit)
        print(kayit, flush=True)
        anahtar = (m["cift_dogrulugu"], m["tam_yapi"], -kayit["dev_kayip"])
        if en_iyi is None or anahtar > en_iyi[0]:
            en_iyi = (anahtar, donem + 1)
            torch.save(model.state_dict(), cikti / "en_iyi.pt")
            sabir = 0
        else:
            sabir += 1
            if sabir >= a.sabir:
                break
    if en_iyi is None:
        raise RuntimeError("hiç dönem tamamlanmadı")
    gunluk["secilen_donem"] = en_iyi[1]
    gunluk["egitim_sure_s"] = round(time.time() - t0, 1)

    # seçim bitti: en iyi modelle dev + test + zor kümeleri bir kez tahmin et
    model.load_state_dict(torch.load(cikti / "en_iyi.pt", map_location=cihaz, weights_only=True))
    t_dev = tahmin_et(model, tok, dev_altin, pilot_yer, cihaz)
    (cikti / "kapsama_risk_gelistirme.json").write_text(json.dumps(kapsama_risk(dev_altin, t_dev)))
    for ad, (dosya, yer_yol) in {"gelistirme": ("veri/pilot/gelistirme.jsonl", PILOT_YER), **KUMELER}.items():
        altin = jsonl(KOK / dosya)
        t = t_dev if ad == "gelistirme" else tahmin_et(model, tok, altin, yerler_oku(yer_yol), cihaz)
        with open(cikti / f"tahmin_{ad}.jsonl", "w", encoding="utf-8") as f:
            for x in t:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        cozumler = {}
        for x in t:
            cozumler[x["cozum"]] = cozumler.get(x["cozum"], 0) + 1
        gunluk.setdefault("cozum_turleri", {})[ad] = cozumler
    (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1, ensure_ascii=False))
    print("bitti", gunluk["secilen_donem"], gunluk["egitim_sure_s"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(f"ince ayar başarısız: {e}") from e
