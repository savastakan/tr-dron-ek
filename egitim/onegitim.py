"""Maskeli ön eğitim (MLM), yapılandırma B. Süre bütçeli; aynı GPU'da iki koşu paralel çalışabilir.

Kullanım: PYTHONPATH=src .venv/bin/python egitim/onegitim.py --tur bpe --dakika 45 --cikti calisma/onegitim_bpe
Veri: veri/derlem/onegitim_<tur>.npy (son %0,5'i doğrulama)
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from trdronek.model.ag import MLM, Ayar, cos_lr, parametre_sayisi
from trdronek.model.tokenizer import CLS, MASK

KOK = Path(__file__).resolve().parents[1]


def maskele(x, V, oran, uret):
    """BERT 80/10/10. x: (B,T) [CLS] hariç maskelenir. Döner: girdi, hedef (-100 = kayıp yok)."""
    hedef = x.clone()
    sec = torch.rand(x.shape, generator=uret, device=x.device) < oran
    sec[:, 0] = False
    hedef[~sec] = -100
    girdi = x.clone()
    r = torch.rand(x.shape, generator=uret, device=x.device)
    girdi[sec & (r < 0.8)] = MASK
    rast = sec & (r >= 0.8) & (r < 0.9)
    girdi[rast] = torch.randint(5, V, (int(rast.sum().item()),), generator=uret, device=x.device)
    return girdi, hedef


def pencereler(veri, B, T, uret):
    bas = torch.randint(0, len(veri) - T, (B,), generator=uret, device=veri.device)
    x = veri[bas[:, None] + torch.arange(T, device=veri.device)[None]]
    x[:, 0] = CLS
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", required=True, choices=["bpe", "ek", "ek2"])
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--dakika", type=float, default=45)
    ap.add_argument("--adim", type=int, default=80000,
                    help="kosinüs takvimi bu adım sayısına göre; süre bütçesine sığacak biçimde seç")
    ap.add_argument("--yigin", type=int, default=256)
    ap.add_argument("--uzunluk", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--duman", action="store_true", help="CPU'da birkaç adım, küçük veri")
    a = ap.parse_args()
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() and not a.duman else "cpu"
    torch.manual_seed(a.tohum)
    uret = torch.Generator(device=cihaz).manual_seed(a.tohum)

    dizi = np.load(KOK / "veri" / "derlem" / f"onegitim_{a.tur}.npy", mmap_mode="r")
    if a.duman:
        dizi = dizi[:2_000_000]
    n_dog = len(dizi) // 200
    egit = torch.from_numpy(dizi[:-n_dog].astype(np.int64)).to(cihaz)
    dog = torch.from_numpy(dizi[-n_dog:].astype(np.int64)).to(cihaz)

    ayar = Ayar()
    model = MLM(ayar).to(cihaz)
    bozunan = [p for n, p in model.named_parameters() if p.dim() >= 2]
    sabit = [p for n, p in model.named_parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": bozunan, "weight_decay": 0.01},
                             {"params": sabit, "weight_decay": 0.0}], lr=a.lr, betas=(0.9, 0.98))
    toplam = 30 if a.duman else a.adim
    isinma = 5 if a.duman else 2000
    sinir = a.dakika * 60
    gunluk = {"ayar": vars(a), "parametre": parametre_sayisi(model), "egitim_token": len(egit),
              "kayip": [], "dogrulama": []}
    t0 = time.time()
    model.train()
    adim, en_iyi = 0, None
    for adim in range(toplam):
        for g in opt.param_groups:
            g["lr"] = cos_lr(adim, toplam, isinma, a.lr)
        x = pencereler(egit, a.yigin, a.uzunluk, uret)
        girdi, hedef = maskele(x, ayar.V, 0.15, uret)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            logit = model(girdi, torch.ones_like(girdi, dtype=torch.bool))
            kayip = F.cross_entropy(logit.float().view(-1, ayar.V), hedef.view(-1), ignore_index=-100)
        opt.zero_grad(set_to_none=True)
        kayip.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if adim % 200 == 0:
            gunluk["kayip"].append([adim, round(kayip.item(), 4), round(time.time() - t0, 1)])
        if adim % 2000 == 0 or adim == toplam - 1:
            dk = dogrulama(model, dog, ayar, a, cihaz)
            gunluk["dogrulama"].append([adim, dk])
            if en_iyi is None or dk < en_iyi[1]:
                # ilk denemede BPE koşusu 52k. adımdan sonra ıraksadı: en iyi doğrulama noktası saklanır
                en_iyi = (adim, dk)
                torch.save(model.state_dict(), cikti / "mlm.pt")
            print(adim, gunluk["kayip"][-1], gunluk["dogrulama"][-1], flush=True)
        if time.time() - t0 > sinir:
            # süre bütçesi doldu: kalan adımlar için lr zaten kosinüsle iniyordu; burada kesilir
            break
    gunluk["dogrulama"].append([adim, dogrulama(model, dog, ayar, a, cihaz)])
    gunluk["en_iyi_dogrulama"] = en_iyi
    gunluk["adim"] = adim + 1
    gunluk["sure_s"] = round(time.time() - t0, 1)
    gunluk["gorulen_token"] = (adim + 1) * a.yigin * a.uzunluk
    torch.save(model.state_dict(), cikti / "mlm_son.pt")
    (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1))
    print("bitti", gunluk["adim"], gunluk["sure_s"], gunluk["dogrulama"][-1])


@torch.no_grad()
def dogrulama(model, dog, ayar, a, cihaz, n=20):
    model.eval()
    uret = torch.Generator(device=cihaz).manual_seed(123)
    top, say = 0.0, 0
    for _ in range(n):
        x = pencereler(dog, a.yigin, a.uzunluk, uret)
        girdi, hedef = maskele(x, ayar.V, 0.15, uret)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            logit = model(girdi, torch.ones_like(girdi, dtype=torch.bool))
        top += F.cross_entropy(logit.float().view(-1, ayar.V), hedef.view(-1), ignore_index=-100,
                               reduction="sum").item()
        say += (hedef != -100).sum().item()
    model.train()
    return round(top / say, 4)


if __name__ == "__main__":
    main()
