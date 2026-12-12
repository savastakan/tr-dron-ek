"""Tur 2 ince ayar: yer özelliği, ağırlık ortalaması (SWA) ile seçim, sıcaklık + güven eşiği.

Seçim ve ayar yalnızca geliştirme kümesiyle yapılır:
  - Ağırlık ortalaması: sabit takvimin ikinci yarısındaki dönem sonu ağırlıklarının ortalaması (SWA).
    Tek bir "şanslı" dönem seçilmez; dönem sayısı ve lr küçük bir taramayla (--sadece-dev) seçilir.
  - Sıcaklık T: SWA modelinin geliştirme NLL'sini (adım başları + sözcük etiketleri) en aza indirir.
  - Eşik: güven < eşik olan öğe REDDET(anlasilmadi); geliştirmede yanlış yürütme <= %2 olan en
    yüksek kapsama (en düşük eşik).
Test/zor kümeler (KUMELER) en sonda, bir kez, hem eşiksiz hem eşikli tahmin edilir.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/ince_ayar2.py --tur ek2 --onegitim calisma/tur2/onegitim_ek2/mlm.pt \
     --egitim veri/egitim2/egitim.jsonl --gelistirme veri/egitim2/gelistirme.jsonl --cikti calisma/tur2/ek2_t0
"""
import argparse
import copy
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
KUMELER = {  # ad: (altın dosyası, yer sözlüğü) - önceki turla aynı
    "pilot_test": ("veri/pilot/test.jsonl", PILOT_YER),
    "kalip_ayrik": ("veri/zor/kalip_ayrik.jsonl", PILOT_YER),
    "gurultu": ("veri/zor/gurultu.jsonl", PILOT_YER),
    "bozuk_ek": ("veri/zor/bozuk_ek.jsonl", PILOT_YER),
    "uzun": ("veri/zor/uzun.jsonl", PILOT_YER),
    "yeni_sozcuk": ("veri/zor/yeni_sozcuk.jsonl", KOK / "veri/zor/yeni_sozcuk_yerler.txt"),
    "serbest": ("veri/zor/serbest.jsonl", KOK / "veri/zor/serbest_yerler.txt"),
}
YY_HEDEF = 0.02
_YER_ONBELLEK: dict = {}


def oge_yerleri(o, varsayilan):
    """Öğenin yer sözlüğü: 'yer_sozlugu' alanı (liste ya da dosya yolu); yoksa varsayılan."""
    y = o.get("yer_sozlugu")
    if y is None:
        return varsayilan
    if isinstance(y, list):
        return y
    if y not in _YER_ONBELLEK:
        _YER_ONBELLEK[y] = yerler_oku(KOK / y)
    return _YER_ONBELLEK[y]


def etiket_yolu(yol):
    p = Path(yol)
    return p.with_name(p.stem + "_etiket.jsonl")


def veri_kur(tok, yol, yer_ac, varsayilan_yer, ret_yok=False):
    altin = jsonl(KOK / yol)
    etiket = {k["id"]: k for k in jsonl(KOK / etiket_yolu(yol))}
    if ret_yok:
        altin = [o for o in altin if o["altin"]["tip"] != "reddet"]
    orn = []
    for o in altin:
        k = etiket[o["id"]]
        yer = oge_yerleri(o, varsayilan_yer) if yer_ac else None
        orn.append(ornek(tok, k["sozcukler"], k, yer))
    return altin, orn


def kayip(c, y):
    k = (F.cross_entropy(c["adim1"], y["adim1"]) + F.cross_entropy(c["adim2"], y["adim2"])
         + F.cross_entropy(c["adim3"], y["adim3"]))
    for ad in ("yon", "goreli", "donus"):
        k = k + F.cross_entropy(c[ad].flatten(0, 1), y[ad].flatten())
    s = c["sozcuk"]
    return k + F.cross_entropy(s.flatten(0, 1), y["sozcuk"][:, : s.shape[1]].flatten(), ignore_index=-100)


@torch.no_grad()
def cikti_al(model, tok, ogeler, yer_fn, cihaz, yer_ac=True, B=128):
    """Ham başlık çıktıları (CPU) ve sözcük listeleri. yer_ac=False: model yer özelliğini görmez
    (çözücü yine yer sözlüğünü kullanır)."""
    model.eval()
    hepsi, sozler = [], []
    for i in range(0, len(ogeler), B):
        parti = ogeler[i:i + B]
        soz = [o["metin"].split(" ") for o in parti]
        y = yigin([ornek(tok, s, None, yer_fn(o) if yer_ac else None)
                   for s, o in zip(soz, parti, strict=True)], cihaz)
        c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["yer"])
        hepsi.append({k: v.float().cpu() for k, v in c.items()})
        sozler += soz
    model.train()
    return hepsi, sozler


def coz_hepsi(hepsi, sozler, ogeler, yer_fn, T=1.0, B=128):
    out = []
    for p, c in enumerate(hepsi):
        for j in range(c["adim1"].shape[0]):
            i = p * B + j
            plan, guven, tip = coz(c, j, sozler[i], yer_fn(ogeler[i]), T)
            out.append({"id": ogeler[i]["id"], "tahmin": plan, "guven": round(guven, 6), "cozum": tip})
    return out


def esikle(tahmin, esik):
    out = []
    for t in tahmin:
        t = dict(t)
        if t["tahmin"]["tip"] == "plan" and t["guven"] < esik:
            t["tahmin"] = {"tip": "reddet", "neden": "anlasilmadi"}
            t["cozum"] = "esik_ret"
        out.append(t)
    return out


def sicaklik_bul(model, dev_orn, cihaz):
    """Geliştirmede adım başları + sözcük etiketlerinin NLL'sini en aza indiren T (ızgara)."""
    model.eval()
    lg = {"adim1": [], "adim2": [], "adim3": [], "sozcuk": []}
    hd = {k: [] for k in lg}
    with torch.no_grad():
        for i in range(0, len(dev_orn), 128):
            y = yigin(dev_orn[i:i + 128], cihaz)
            c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["yer"])
            for k in ("adim1", "adim2", "adim3"):
                lg[k].append(c[k].float().cpu())
                hd[k].append(y[k].cpu())
            s = c["sozcuk"].float().cpu()
            t = y["sozcuk"][:, : s.shape[1]].cpu()
            m = t != -100
            lg["sozcuk"].append(s[m])
            hd["sozcuk"].append(t[m])
    model.train()
    lg = {k: torch.cat(v) for k, v in lg.items()}
    hd = {k: torch.cat(v) for k, v in hd.items()}
    en_iyi = (1.0, float("inf"))
    for T in [x / 20 for x in range(10, 101)]:
        nll = sum(F.cross_entropy(lg[k] / T, hd[k]).item() for k in lg)
        if nll < en_iyi[1]:
            en_iyi = (T, nll)
    return en_iyi[0]


def esik_bul(dev_altin, dev_tahmin):
    """Yanlış yürütme <= YY_HEDEF olan en yüksek kapsamalı eşik. Döner: eşik, eğri."""
    adaylar = sorted({0.0} | {t["guven"] for t in dev_tahmin if t["tahmin"]["tip"] == "plan"})
    egri, secilen = [], None
    for e in adaylar:
        t = esikle(dev_tahmin, e)
        s, kay = puanla.puanla(dev_altin, t, bootstrap=0)
        m = s["genel"]["metrik"]
        kapsama = sum(1 for x in t if x["tahmin"]["tip"] == "plan") / len(t)
        egri.append({"esik": e, "kapsama": round(kapsama, 4), "yy": round(m["yanlis_yurutme"], 4),
                     "cd": round(m["cift_dogrulugu"], 4) if m["cift_dogrulugu"] == m["cift_dogrulugu"] else None,
                     "tam_yapi": round(m["tam_yapi"], 4)})
        if secilen is None and m["yanlis_yurutme"] <= YY_HEDEF:
            secilen = e
        if len(egri) > 1 and kapsama == 0:
            break
    return (secilen if secilen is not None else 1.01), egri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", required=True, choices=["bpe", "ek", "ek2"])
    ap.add_argument("--onegitim")
    ap.add_argument("--egitim", required=True)
    ap.add_argument("--gelistirme", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--yer", type=int, default=1, help="1 = yer özelliği açık")
    ap.add_argument("--ret-yok", action="store_true", help="ablasyon: altını ret olan öğeleri eğitimden çıkar")
    ap.add_argument("--donem", type=int, default=30)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--yigin", type=int, default=32)
    ap.add_argument("--swa-bas", type=float, default=0.5, help="SWA'ya katılan ilk dönem oranı")
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--sadece-dev", action="store_true", help="tarama: test/zor kümeleri tahmin etme")
    a = ap.parse_args()
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    random.seed(a.tohum)
    torch.manual_seed(a.tohum)
    tok = yukle(a.tur, KOK / "veri/derlem")
    pilot_yer = yerler_oku(PILOT_YER)
    _, egit = veri_kur(tok, a.egitim, a.yer, pilot_yer, a.ret_yok)
    dev_altin, dev = veri_kur(tok, a.gelistirme, a.yer, pilot_yer)

    def dev_yer(o):
        return oge_yerleri(o, pilot_yer)

    model = Gorev(Ayar(), yer_ozelligi=bool(a.yer)).to(cihaz)
    if a.onegitim:
        kodlayici_yukle(model, torch.load(a.onegitim, map_location=cihaz, weights_only=True))
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    adim_donem = (len(egit) + a.yigin - 1) // a.yigin
    toplam = adim_donem * a.donem
    swa_ilk = int(a.donem * a.swa_bas)
    swa, swa_n = None, 0
    gunluk = {"ayar": vars(a), "parametre": parametre_sayisi(model), "egitim_oge": len(egit),
              "gelistirme_oge": len(dev), "donemler": []}
    adim, t0 = 0, time.time()
    for donem in range(a.donem):
        random.shuffle(egit)
        top = 0.0
        for i in range(0, len(egit), a.yigin):
            for g in opt.param_groups:
                g["lr"] = cos_lr(adim, toplam, adim_donem, a.lr, 0.0)
            y = yigin(egit[i:i + a.yigin], cihaz)
            k = kayip(model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["yer"]), y)
            opt.zero_grad(set_to_none=True)
            k.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            top += k.item()
            adim += 1
        if donem >= swa_ilk:
            durum = {n: p.detach().clone() for n, p in model.state_dict().items()}
            if swa is None:
                swa = durum
            else:
                for n in swa:
                    if swa[n].is_floating_point():
                        swa[n] += (durum[n] - swa[n]) / (swa_n + 1)
            swa_n += 1
        h, s = cikti_al(model, tok, dev_altin, dev_yer, cihaz, bool(a.yer))
        sc, _ = puanla.puanla(dev_altin, coz_hepsi(h, s, dev_altin, dev_yer), bootstrap=0)
        m = sc["genel"]["metrik"]
        gunluk["donemler"].append({"donem": donem + 1, "egitim_kayip": round(top / adim_donem, 4),
                                   "dev_cd": round(m["cift_dogrulugu"], 4), "dev_yy": round(m["yanlis_yurutme"], 4)})
        print(gunluk["donemler"][-1], flush=True)
    gunluk["egitim_sure_s"] = round(time.time() - t0, 1)

    # SWA modeli: geliştirmede ölç, sıcaklık ve eşik bul
    if swa is None:
        raise ValueError("SWA ağırlığı toplanmadı (--donem ve --swa-bas'ı denetleyin)")
    son = copy.deepcopy(model.state_dict())
    model.load_state_dict(swa)
    torch.save(swa, cikti / "swa.pt")
    T = sicaklik_bul(model, dev, cihaz)
    h, s = cikti_al(model, tok, dev_altin, dev_yer, cihaz, bool(a.yer))
    dev_t = coz_hepsi(h, s, dev_altin, dev_yer, T)
    esik, egri = esik_bul(dev_altin, dev_t)
    sc, _ = puanla.puanla(dev_altin, dev_t, bootstrap=0)
    sc_e, _ = puanla.puanla(dev_altin, esikle(dev_t, esik), bootstrap=0)
    gunluk.update({"swa_donem": [swa_ilk + 1, a.donem], "sicaklik": T, "esik": esik,
                   "dev_swa": sc["genel"]["metrik"], "dev_swa_esikli": sc_e["genel"]["metrik"],
                   "dev_swa_kapsama_esikli": sum(1 for x in esikle(dev_t, esik) if x["tahmin"]["tip"] == "plan") / len(dev_t)})
    (cikti / "esik_egrisi_gelistirme.json").write_text(json.dumps(egri))
    model.load_state_dict(son)
    hs, ss = cikti_al(model, tok, dev_altin, dev_yer, cihaz, bool(a.yer))
    gunluk["dev_son_donem"] = puanla.puanla(dev_altin, coz_hepsi(hs, ss, dev_altin, dev_yer), bootstrap=0)[0]["genel"]["metrik"]
    model.load_state_dict(swa)
    print("SWA dev", {k: round(v, 4) for k, v in gunluk["dev_swa"].items() if v == v},
          "T", T, "eşik", esik, "eşikli", {k: round(v, 4) for k, v in gunluk["dev_swa_esikli"].items() if v == v})

    if not a.sadece_dev:
        for ad, (dosya, yer_yol) in KUMELER.items():
            altin = jsonl(KOK / dosya)
            yer_k = yerler_oku(yer_yol)

            def yer_fn(o, yer_k=yer_k):
                return yer_k
            h, s = cikti_al(model, tok, altin, yer_fn, cihaz, bool(a.yer))
            t = coz_hepsi(h, s, altin, yer_fn, T)
            for ek, tt in (("", t), ("_esikli", esikle(t, esik))):
                with open(cikti / f"tahmin_{ad}{ek}.jsonl", "w", encoding="utf-8") as f:
                    for x in tt:
                        f.write(json.dumps(x, ensure_ascii=False) + "\n")
    (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(f"ince ayar 2 başarısız: {e}") from e
