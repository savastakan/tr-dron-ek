"""Tur 4 öğrenci ince ayarı (1 MB GorevV4):
  - Karakter son-ek modüllü 6 katmanlı kodlayıcı (≤ 1 MiB gerçek int8)
  - Tur 3'ün ek-odaklı 6 katmanlı ön eğitiminden sıcak başlangıç
  - Bileşimsel Veri-v4 (76K, 2 ve 3 adımlı zengin planlar)
  - BERTurk-v4 öğretmen logit damıtması + adım-1/2/3 çift ayrım cezası + çok-adımlı ağırlıklandırma
  - SWA + sıcaklık/eşik kalibrasyonu + gerçek int8 paketleme ve çıkarım ölçümü

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/ince_ayar_v4.py \
      --tur ek2 --onegitim calisma/tur3/onegitim_ek2/mlm.pt \
      --ogretmen-logit calisma/tur4/ogretmen/ogretmen_logit.pt \
      --egitim veri/egitim4/egitim.jsonl --gelistirme veri/egitim4/gelistirme.jsonl \
      --cikti calisma/tur4/v4_ek2_t0 --tohum 0
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from trdronek import puanla
from trdronek.model.ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON
from trdronek.model.ag_v4 import AyarV4, GorevV4, cos_lr, kodlayici_yukle_v4, parametre_sayisi
from trdronek.model.nicem import geri_yukle_int8, kaydet_int8, nicemle_paket
from trdronek.model.tokenizer import DOSYA as TOK_DOSYA
from trdronek.model.tokenizer import yukle
from trdronek.model.veri import coz, jsonl, yerler_oku
from trdronek.model.veri_v4 import ornek_v4, yigin_v4

import ince_ayar_v3 as iv3

KOK = Path(__file__).resolve().parents[1]
PILOT_YER = KOK / "src/trdronek/taban/yerler_pilot.txt"
KUMELER = {
    **iv3.KUMELER,
    "onay2": ("veri/onay2/onay2.jsonl", KOK / "veri/onay2/yerler.txt"),
}


def veri_kur_v4(tok, yol, oz_mod: str, varsayilan_yer):
    altin = jsonl(KOK / yol)
    etiket = {k["id"]: k for k in jsonl(KOK / iv3.etiket_yolu(yol))}
    orn = []
    for o in altin:
        k = etiket[o["id"]]
        yer = iv3.oge_yerleri(o, varsayilan_yer)
        cid = o.get("cift_id")
        if cid == o["id"]:
            cid = None
        orn.append(ornek_v4(
            tok, k["sozcukler"], k, yer, ozellik_modu=oz_mod,
            cift_id=cid, kritik=bool(o.get("guvenlik_kritik")),
            altin_ret=(o["altin"]["tip"] == "reddet"),
        ))
    return altin, orn


def kayip_v4(c: dict, y: dict, ind: list[int], orn: list[dict],
             guvenlik_w: float = 2.0, cift_w: float = 0.5,
             og_y: dict | None = None, kd_w: float = 0.5, kd_T: float = 2.0) -> torch.Tensor:
    cihaz = c["adim1"].device
    bekle_idx = ADIM1.index("BEKLE")
    yok_idx = ADIM23.index("YOK")

    # 1. Güvenlik + çok-adımlı ağırlıklı sert çapraz entropi
    w1 = torch.ones(len(ADIM1), device=cihaz)
    w1[bekle_idx] = guvenlik_w
    for idx_c, ad in enumerate(ADIM1):
        if ad.startswith("REDDET:"):
            w1[idx_c] = guvenlik_w

    # 2. ve 3. adımlarda YOK-dışı eylemlere 1.5x ağırlık (çok adımlı planlar tek adımlılar arasında ezilmesin)
    w23 = torch.full((len(ADIM23),), 1.5, device=cihaz)
    w23[yok_idx] = 1.0

    L_hard = (
        F.cross_entropy(c["adim1"], y["adim1"], weight=w1)
        + F.cross_entropy(c["adim2"], y["adim2"], weight=w23)
        + F.cross_entropy(c["adim3"], y["adim3"], weight=w23)
    )
    for ad in ("yon", "goreli", "donus"):
        L_hard = L_hard + F.cross_entropy(c[ad].flatten(0, 1), y[ad].flatten())
    s_lg = c["sozcuk"]
    # 2: ve 3: adım sözcük etiketlerine hafif ekstra ağırlık (1.5x)
    w_soz = torch.ones(len(SOZCUK_ETIKET), device=cihaz)
    for idx_s, ad_s in enumerate(SOZCUK_ETIKET):
        if ad_s.startswith(("2:", "3:")):
            w_soz[idx_s] = 1.5
    L_hard = L_hard + F.cross_entropy(
        s_lg.flatten(0, 1), y["sozcuk"][:, : s_lg.shape[1]].flatten(), weight=w_soz, ignore_index=-100
    )

    # 2. Çok adımlı minimal çift ayrım cezası (adim1, adim2, adim3 düzeyinde)
    L_cift = torch.tensor(0.0, device=cihaz)
    if cift_w > 0:
        p1 = F.softmax(c["adim1"], dim=-1)
        p2 = F.softmax(c["adim2"], dim=-1)
        a1, a2 = y["adim1"], y["adim2"]
        cezalar = []
        i, B = 0, len(ind)
        while i + 1 < B:
            ci = orn[ind[i]].get("cift_id")
            cj = orn[ind[i + 1]].get("cift_id")
            if ci is not None and ci == cj:
                if a1[i] != a1[i + 1]:
                    p_ij = p1[i, a1[i + 1]].clamp(max=0.999)
                    p_ji = p1[i + 1, a1[i]].clamp(max=0.999)
                    carpan = 2.0 if (a1[i] == bekle_idx or a1[i + 1] == bekle_idx) else 1.0
                    cezalar.append(carpan * (-torch.log1p(-p_ij) - torch.log1p(-p_ji)))
                elif a2[i] != a2[i + 1]:
                    p_ij = p2[i, a2[i + 1]].clamp(max=0.999)
                    p_ji = p2[i + 1, a2[i]].clamp(max=0.999)
                    cezalar.append(-torch.log1p(-p_ij) - torch.log1p(-p_ji))
                i += 2
            else:
                i += 1
        if cezalar:
            L_cift = torch.stack(cezalar).mean()

    # 3. Öğretmen logit damıtması (KL)
    L_kd = torch.tensor(0.0, device=cihaz)
    if og_y is not None and kd_w > 0:
        L_kd = (
            iv3._kl_logit(c["adim1"], og_y["adim1"], kd_T)
            + iv3._kl_logit(c["adim2"], og_y["adim2"], kd_T)
            + iv3._kl_logit(c["adim3"], og_y["adim3"], kd_T)
            + iv3._kl_logit(c["yon"].flatten(0, 1), og_y["yon"].flatten(0, 1), kd_T)
            + iv3._kl_logit(c["goreli"].flatten(0, 1), og_y["goreli"].flatten(0, 1), kd_T)
            + iv3._kl_logit(c["donus"].flatten(0, 1), og_y["donus"].flatten(0, 1), kd_T)
        )
        W = min(s_lg.shape[1], og_y["sozcuk"].shape[1])
        m = (y["sozcuk"][:, :W] != -100) & og_y["sozcuk_mask"][:, :W]
        if m.any():
            L_kd = L_kd + iv3._kl_logit(s_lg[:, :W][m], og_y["sozcuk"][:, :W][m], kd_T)

    return L_hard + cift_w * L_cift + kd_w * L_kd


@torch.no_grad()
def cikti_al_v4(model, tok, ogeler, yer_fn, cihaz, oz_mod="tam", B=128):
    model.eval()
    hepsi, sozler = [], []
    for i in range(0, len(ogeler), B):
        parti = ogeler[i:i + B]
        soz = [o["metin"].split(" ") for o in parti]
        y = yigin_v4(
            [ornek_v4(tok, s, None, yer_fn(o), ozellik_modu=oz_mod) for s, o in zip(soz, parti)],
            cihaz,
        )
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["oz"], y["sonek"])
        hepsi.append({k: v.float().cpu() for k, v in c.items()})
        sozler += soz
    model.train()
    return hepsi, sozler


@torch.no_grad()
def sicaklik_bul_v4(model, dev_orn, cihaz):
    model.eval()
    lg = {"adim1": [], "adim2": [], "adim3": [], "sozcuk": []}
    hd = {k: [] for k in lg}
    for i in range(0, len(dev_orn), 128):
        y = yigin_v4(dev_orn[i:i + 128], cihaz)
        c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["oz"], y["sonek"])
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", required=True, choices=["bpe", "ek2"])
    ap.add_argument("--onegitim", default=None)
    ap.add_argument("--ogretmen-logit", default=None)
    ap.add_argument("--egitim", default="veri/egitim4/egitim.jsonl")
    ap.add_argument("--gelistirme", default="veri/egitim4/gelistirme.jsonl")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--ozellik-modu", default="tam", choices=["yok", "yer", "tam"])
    ap.add_argument("--karakter-ek", type=int, default=1)
    ap.add_argument("--donem", type=int, default=14)
    ap.add_argument("--yigin", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1.5e-3)
    ap.add_argument("--guvenlik-agirlik", type=float, default=2.0)
    ap.add_argument("--cift-agirlik", type=float, default=0.5)
    ap.add_argument("--kd-agirlik", type=float, default=0.5)
    ap.add_argument("--kd-sicaklik", type=float, default=2.0)
    ap.add_argument("--yy-hedef", type=float, default=0.03)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--sadece-tahmin", action="store_true")
    ap.add_argument("--tahmin-ek", nargs="*", default=[])
    a = ap.parse_args()

    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    random.seed(a.tohum)
    torch.manual_seed(a.tohum)

    derlem = KOK / "veri" / "derlem"
    tok = yukle(a.tur, derlem)
    oz_n = {"yok": 0, "yer": 1, "tam": 8}[a.ozellik_modu]
    ayar = AyarV4(ozellik_sayisi=oz_n, karakter_ek=bool(a.karakter_ek))
    model = GorevV4(ayar).to(cihaz)
    vars_yer = yerler_oku(PILOT_YER)

    if a.sadece_tahmin:
        gunluk = json.loads((cikti / "gunluk.json").read_text(encoding="utf-8"))
        T = gunluk["T"]
        esik = gunluk["esik"]
        model.load_state_dict(torch.load(cikti / "en_iyi.pt", map_location=cihaz, weights_only=True))
        paket_int8 = torch.load(cikti / "en_iyi_int8.pt", map_location="cpu", weights_only=True)["paket"]
        model_int8 = geri_yukle_int8(model, paket_int8).to(cihaz)
    else:
        if a.onegitim:
            kodlayici_yukle_v4(model, torch.load(KOK / a.onegitim, map_location=cihaz, weights_only=True))
        print(f"GorevV4 parametre: {parametre_sayisi(model):,} (karakter_ek={ayar.karakter_ek})", flush=True)

        eg_altin, eg_orn = veri_kur_v4(tok, a.egitim, a.ozellik_modu, vars_yer)
        dev_altin, dev_orn = veri_kur_v4(tok, a.gelistirme, a.ozellik_modu, vars_yer)
        gruplar = iv3.gruplar_kur(eg_orn)

        og_l = None
        if a.ogretmen_logit and Path(KOK / a.ogretmen_logit).exists():
            og_l = torch.load(KOK / a.ogretmen_logit, map_location="cpu", weights_only=True)
            assert og_l["adim1"].shape[0] == len(eg_orn), "öğretmen logit sayısı eğitimle uyuşmuyor"
            print("öğretmen logitleri yüklendi (damıtma açık)", flush=True)

        bozunan = [p for n, p in model.named_parameters() if p.dim() >= 2]
        sabit = [p for n, p in model.named_parameters() if p.dim() < 2]
        opt = torch.optim.AdamW(
            [{"params": bozunan, "weight_decay": 0.01}, {"params": sabit, "weight_decay": 0.0}],
            lr=a.lr,
        )

        rng = random.Random(a.tohum)
        adim_tahmin = (len(eg_orn) + a.yigin - 1) // a.yigin
        toplam = adim_tahmin * a.donem
        isinma = max(1, toplam // 10)
        swa_bas = a.donem // 2
        swa_durumlar = []
        gunluk = {
            "ayar": vars(a),
            "mimari": vars(ayar),
            "parametre": parametre_sayisi(model),
            "donemler": [],
        }
        t0 = time.time()
        adim = 0

        for d in range(a.donem):
            yiginlar = iv3.yiginlar_uret(gruplar, a.yigin, rng)
            top_k, say = 0.0, 0
            for ind in yiginlar:
                lr_cur = cos_lr(min(adim, toplam - 1), toplam, isinma, a.lr)
                for g in opt.param_groups:
                    g["lr"] = lr_cur
                y = yigin_v4([eg_orn[j] for j in ind], cihaz)
                og_y = iv3.ogretmen_yigin_cek(og_l, ind, int(y["n_soz"].max().item()), cihaz) if og_l is not None else None
                with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
                    c = model(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["oz"], y["sonek"])
                    k = kayip_v4(
                        c, y, ind, eg_orn,
                        guvenlik_w=a.guvenlik_agirlik, cift_w=a.cift_agirlik,
                        og_y=og_y, kd_w=a.kd_agirlik, kd_T=a.kd_sicaklik,
                    )
                opt.zero_grad(set_to_none=True)
                k.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                top_k += k.item()
                say += 1
                adim += 1

            if d >= swa_bas:
                swa_durumlar.append({k: v.detach().cpu().clone() for k, v in model.state_dict().items()})

            if (d + 1) % 2 == 0 or d == a.donem - 1:
                hepsi, soz = cikti_al_v4(model, tok, dev_altin, lambda o: iv3.oge_yerleri(o, vars_yer), cihaz, a.ozellik_modu)
                tah = iv3.coz_hepsi(hepsi, soz, dev_altin, lambda o: iv3.oge_yerleri(o, vars_yer), T=1.0)
                s, _ = puanla.puanla(dev_altin, tah, bootstrap=0)
                m = s["genel"]["metrik"]
                kay = {
                    "donem": d + 1, "kayip": round(top_k / max(say, 1), 4),
                    "dev_cd": round(m["cift_dogrulugu"], 4), "dev_yy": round(m["yanlis_yurutme"], 4),
                    "dev_oc": round(m["olumsuzluk_cevirme"], 4), "sure_s": round(time.time() - t0, 1),
                }
                gunluk["donemler"].append(kay)
                print(f"[v4 {a.tur} t{a.tohum}]", kay, flush=True)

        model.load_state_dict(iv3.swa_ortala(swa_durumlar))
        torch.save(model.state_dict(), cikti / "en_iyi.pt")

        tok_yolu = derlem / TOK_DOSYA[a.tur]
        int8_rapor = kaydet_int8(model, cikti / "en_iyi_int8.pt", tok_yolu=tok_yolu)
        gunluk["int8_rapor"] = int8_rapor
        print("int8 bütçe:", int8_rapor, flush=True)

        paket_int8, _ = nicemle_paket(model)
        model_int8 = geri_yukle_int8(model, paket_int8).to(cihaz)

        T = sicaklik_bul_v4(model, dev_orn, cihaz)
        hepsi, soz = cikti_al_v4(model, tok, dev_altin, lambda o: iv3.oge_yerleri(o, vars_yer), cihaz, a.ozellik_modu)
        dev_tah = iv3.coz_hepsi(hepsi, soz, dev_altin, lambda o: iv3.oge_yerleri(o, vars_yer), T=T)
        esik, egri = iv3.esik_bul(dev_altin, dev_tah, a.yy_hedef)
        s_dev, _ = puanla.puanla(dev_altin, dev_tah, bootstrap=0)
        s_dev_e, _ = puanla.puanla(dev_altin, iv3.esikle(dev_tah, esik), bootstrap=0)
        gunluk["T"] = T
        gunluk["esik"] = esik
        gunluk["swa_dev"] = {k: round(v, 4) for k, v in s_dev["genel"]["metrik"].items() if v == v}
        gunluk["swa_dev_esikli"] = {k: round(v, 4) for k, v in s_dev_e["genel"]["metrik"].items() if v == v}
        (cikti / "esik_egrisi_gelistirme.json").write_text(json.dumps(egri, indent=1), encoding="utf-8")
        (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"SWA T={T} esik={esik:.4f} dev_cd={gunluk['swa_dev']['cift_dogrulugu']:.3f} dev_yy={gunluk['swa_dev']['yanlis_yurutme']:.3f}",
              flush=True)

        for ad, (yol, yer_yol) in KUMELER.items():
            ogeler = jsonl(KOK / yol)
            yerler = yerler_oku(yer_yol)
            hepsi_f, soz_f = cikti_al_v4(model, tok, ogeler, lambda o, y=yerler: y, cihaz, a.ozellik_modu)
            tah_f = iv3.coz_hepsi(hepsi_f, soz_f, ogeler, lambda o, y=yerler: y, T=T)
            tah_fe = iv3.esikle(tah_f, esik)
            hepsi_q, soz_q = cikti_al_v4(model_int8, tok, ogeler, lambda o, y=yerler: y, cihaz, a.ozellik_modu)
            tah_q = iv3.coz_hepsi(hepsi_q, soz_q, ogeler, lambda o, y=yerler: y, T=T)
            for sonek, veri_t in (("", tah_f), ("_esikli", tah_fe), ("_int8", tah_q)):
                (cikti / f"tahmin_{ad}{sonek}.jsonl").write_text(
                    "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in veri_t), encoding="utf-8"
                )
            sf, _ = puanla.puanla(ogeler, tah_f, bootstrap=0)
            sq, _ = puanla.puanla(ogeler, tah_q, bootstrap=0)
            mf, mq = sf["genel"]["metrik"], sq["genel"]["metrik"]
            print(f"  {ad:12s} | fp32 ÇD={mf['cift_dogrulugu']:.3f} YY={mf['yanlis_yurutme']:.3f} OÇ={mf['olumsuzluk_cevirme']:.3f}"
                  f" | int8 ÇD={mq['cift_dogrulugu']:.3f} YY={mq['yanlis_yurutme']:.3f}", flush=True)

    for uclu in a.tahmin_ek:
        ad, yol, yer_yol = uclu.split(":")
        ogeler = jsonl(KOK / yol)
        yerler = yerler_oku(KOK / yer_yol)
        hepsi_f, soz_f = cikti_al_v4(model, tok, ogeler, lambda o, y=yerler: y, cihaz, a.ozellik_modu)
        tah_f = iv3.coz_hepsi(hepsi_f, soz_f, ogeler, lambda o, y=yerler: y, T=T)
        tah_fe = iv3.esikle(tah_f, esik)
        hepsi_q, soz_q = cikti_al_v4(model_int8, tok, ogeler, lambda o, y=yerler: y, cihaz, a.ozellik_modu)
        tah_q = iv3.coz_hepsi(hepsi_q, soz_q, ogeler, lambda o, y=yerler: y, T=T)
        for sonek, veri_t in (("", tah_f), ("_esikli", tah_fe), ("_int8", tah_q)):
            (cikti / f"tahmin_{ad}{sonek}.jsonl").write_text(
                "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in veri_t), encoding="utf-8"
            )
        print(f"ek tahmin yazıldı: {ad} ({len(tah_f)} öğe, fp32+esikli+int8)", flush=True)


if __name__ == "__main__":
    main()
