"""Tur 3 ön eğitimi: 6 katmanlı sıkıştırılmış kodlayıcı (MLMV3) + ek-odaklı maskeleme.

Özellikler:
  - `onegitim_<tur>.npy` (Türkçe Wikipedia) + isteğe bağlı eğitim metni karışımı (test/onay sızıntısı yok).
  - Ek-odaklı maskeleme: sözcük-içi/ek parçaları (`##...` veya kısa devam token'ları) daha yüksek
    olasılıkla maskelenir (%28'e karşı kökte %10), böylece 1 MB kodlayıcı Türkçe çekim eklerini
    öğrenmeye odaklanır.

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/onegitim_v3.py --tur bpe --adim 150000 --dakika 50 \
      --ek-metin veri/egitim3/egitim.jsonl --cikti calisma/tur3/onegitim_bpe
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from trdronek.model.ag_v3 import AyarV3, MLMV3, cos_lr, parametre_sayisi
from trdronek.model.tokenizer import CLS, MASK, yukle

KOK = Path(__file__).resolve().parents[1]


def ek_token_maskesi(tur: str, derlem_dizin: Path, V: int) -> torch.Tensor:
    """Hangi token ID'lerinin ek/sözcük-devamı adayı olduğunu gösteren (V,) bool vektörü."""
    tok = yukle(tur, derlem_dizin)
    ek_mi = torch.zeros(V, dtype=torch.bool)
    if tur == "bpe":
        # BPE'de Türkçe ek yüzeyi taşıyan kısa (1-4 harf) veya bilinen ek parçaları yüksek öncelikli
        bilinen_ek = {
            "ma", "me", "mı", "mi", "mu", "mü", "maz", "mez", "madan", "meden",
            "mak", "mek", "man", "men", "malı", "meli", "may", "mey", "mıyor", "miyor",
            "sin", "sın", "sun", "sün", "sınız", "siniz", "sunuz", "sünüz",
            "dan", "den", "tan", "ten", "da", "de", "ta", "te", "ya", "ye", "a", "e",
            "ın", "in", "un", "ün", "nın", "nin", "nun", "nün", "la", "le", "yla", "yle",
            "ınca", "ince", "unca", "ünce", "ıp", "ip", "up", "üp", "arak", "erek",
            "sa", "se", "san", "sen", "rsa", "rse", "dır", "dir", "tır", "tir",
            "yor", "ıyor", "iyor", "uyor", "üyor", "acak", "ecek", "abilir", "ebilir",
            "alım", "elim", "dık", "dik", "tık", "tik", "dığında", "diğinde",
        }
        for i in range(5, V):
            p = tok.t.id_to_token(i)
            if p and (p.lower() in bilinen_ek or (len(p) <= 3 and p.isalpha())):
                ek_mi[i] = True
    else:
        # EkTok (ek / ek2): "##" ile başlayan tüm parçalar sözcük-içi / ek token'ıdır
        for i in range(5, V):
            p = tok.ters.get(i, "")
            if p.startswith("##"):
                ek_mi[i] = True
    return ek_mi


def maskele_ek_odakli(x: torch.Tensor, V: int, ek_mi: torch.Tensor, uret, p_ek=0.28, p_kok=0.10):
    """BERT 80/10/10 ama ek/devam token'larına ağırlıklı maskeleme."""
    hedef = x.clone()
    olas = torch.where(ek_mi[x], p_ek, p_kok)
    sec = torch.rand(x.shape, generator=uret, device=x.device) < olas
    sec[:, 0] = False  # [CLS] maskelenmez
    hedef[~sec] = -100
    girdi = x.clone()
    r = torch.rand(x.shape, generator=uret, device=x.device)
    girdi[sec & (r < 0.8)] = MASK
    rast = sec & (r >= 0.8) & (r < 0.9)
    n_rast = int(rast.sum().item())
    if n_rast:
        girdi[rast] = torch.randint(5, V, (n_rast,), generator=uret, device=x.device)
    return girdi, hedef


def ek_metin_kodla(yol: Path, tur: str, derlem_dizin: Path) -> np.ndarray:
    """Sadece eğitim jsonl metinlerini token dizisine çevirir (alan/emir dili karışımı)."""
    tok = yukle(tur, derlem_dizin)
    ids_all = []
    with open(yol, encoding="utf-8") as f:
        for satir in f:
            if not satir.strip():
                continue
            o = json.loads(satir)
            ids, _ = tok.encode_sozcukler(o["metin"].split(" "))
            if ids:
                ids_all.extend(ids)
                ids_all.append(3)  # SEP
    return np.array(ids_all, dtype=np.int32)


def pencereler(veri: torch.Tensor, B: int, T: int, uret) -> torch.Tensor:
    bas = torch.randint(0, len(veri) - T, (B,), generator=uret, device=veri.device)
    x = veri[bas[:, None] + torch.arange(T, device=veri.device)[None]]
    x[:, 0] = CLS
    return x


@torch.no_grad()
def dogrulama(model, dog, ayar, a, ek_mi, cihaz, n=25):
    model.eval()
    uret = torch.Generator(device=cihaz).manual_seed(123)
    top, say = 0.0, 0
    for _ in range(n):
        x = pencereler(dog, a.yigin, a.uzunluk, uret)
        girdi, hedef = maskele_ek_odakli(x, ayar.V, ek_mi, uret, a.p_ek, a.p_kok)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            logit = model(girdi, torch.ones_like(girdi, dtype=torch.bool))
        top += F.cross_entropy(logit.float().view(-1, ayar.V), hedef.view(-1), ignore_index=-100,
                               reduction="sum").item()
        say += int((hedef != -100).sum().item())
    model.train()
    return round(top / max(say, 1), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", required=True, choices=["bpe", "ek2"])
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--ek-metin", default=None, help="yalnız eğitim jsonl (alan/emir dili karışımı)")
    ap.add_argument("--alan-orani", type=float, default=0.15, help="yığının ne kadarı alan metninden gelsin")
    ap.add_argument("--dakika", type=float, default=50)
    ap.add_argument("--adim", type=int, default=150000)
    ap.add_argument("--yigin", type=int, default=256)
    ap.add_argument("--uzunluk", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1.2e-3)
    ap.add_argument("--p-ek", type=float, default=0.28)
    ap.add_argument("--p-kok", type=float, default=0.10)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--duman", action="store_true")
    a = ap.parse_args()

    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    cihaz = "cuda" if torch.cuda.is_available() and not a.duman else "cpu"
    torch.manual_seed(a.tohum)
    uret = torch.Generator(device=cihaz).manual_seed(a.tohum)

    derlem = KOK / "veri" / "derlem"
    dizi = np.load(derlem / f"onegitim_{a.tur}.npy", mmap_mode="r")
    if a.duman:
        dizi = dizi[:1_000_000]
    n_dog = max(len(dizi) // 200, a.uzunluk * 4)
    egit = torch.from_numpy(dizi[:-n_dog].astype(np.int64)).to(cihaz)
    dog = torch.from_numpy(dizi[-n_dog:].astype(np.int64)).to(cihaz)

    alan = None
    if a.ek_metin and Path(KOK / a.ek_metin).exists():
        alan_np = ek_metin_kodla(KOK / a.ek_metin, a.tur, derlem)
        if len(alan_np) > a.uzunluk * 4:
            alan = torch.from_numpy(alan_np.astype(np.int64)).to(cihaz)
            print(f"alan metni yüklendi: {len(alan):,} token (oran={a.alan_orani})", flush=True)

    ayar = AyarV3()
    ek_mi = ek_token_maskesi(a.tur, derlem, ayar.V).to(cihaz)
    print(f"ek/devam token sayısı: {int(ek_mi.sum().item())}/{ayar.V}", flush=True)

    model = MLMV3(ayar).to(cihaz)
    bozunan = [p for n, p in model.named_parameters() if p.dim() >= 2]
    sabit = [p for n, p in model.named_parameters() if p.dim() < 2]
    opt = torch.optim.AdamW(
        [{"params": bozunan, "weight_decay": 0.01}, {"params": sabit, "weight_decay": 0.0}],
        lr=a.lr, betas=(0.9, 0.98),
    )

    toplam = 30 if a.duman else a.adim
    isinma = 5 if a.duman else 3000
    sinir = a.dakika * 60
    gunluk = {
        "ayar": vars(a),
        "mimari": vars(ayar),
        "parametre": parametre_sayisi(model),
        "egitim_token": len(egit),
        "kayip": [],
        "dogrulama": [],
    }
    t0 = time.time()
    model.train()
    adim, en_iyi = 0, None
    B_alan = int(round(a.yigin * a.alan_orani)) if alan is not None else 0
    B_wiki = a.yigin - B_alan

    for adim in range(toplam):
        for g in opt.param_groups:
            g["lr"] = cos_lr(adim, toplam, isinma, a.lr)
        if B_alan > 0 and alan is not None:
            x_w = pencereler(egit, B_wiki, a.uzunluk, uret)
            x_a = pencereler(alan, B_alan, a.uzunluk, uret)
            x = torch.cat([x_w, x_a], dim=0)
        else:
            x = pencereler(egit, a.yigin, a.uzunluk, uret)

        girdi, hedef = maskele_ek_odakli(x, ayar.V, ek_mi, uret, a.p_ek, a.p_kok)
        with torch.autocast(cihaz, dtype=torch.bfloat16, enabled=cihaz == "cuda"):
            logit = model(girdi, torch.ones_like(girdi, dtype=torch.bool))
            kayip = F.cross_entropy(logit.float().view(-1, ayar.V), hedef.view(-1), ignore_index=-100)
        opt.zero_grad(set_to_none=True)
        kayip.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        if adim % 500 == 0:
            gunluk["kayip"].append([adim, round(kayip.item(), 4), round(time.time() - t0, 1)])
        if adim % 3000 == 0 or adim == toplam - 1:
            dk = dogrulama(model, dog, ayar, a, ek_mi, cihaz)
            gunluk["dogrulama"].append([adim, dk])
            if en_iyi is None or dk < en_iyi[1]:
                en_iyi = (adim, dk)
                torch.save(model.state_dict(), cikti / "mlm.pt")
            print(adim, gunluk["kayip"][-1], gunluk["dogrulama"][-1], flush=True)
        if time.time() - t0 > sinir:
            break

    dk_son = dogrulama(model, dog, ayar, a, ek_mi, cihaz)
    gunluk["dogrulama"].append([adim, dk_son])
    gunluk["en_iyi_dogrulama"] = en_iyi
    gunluk["adim"] = adim + 1
    gunluk["sure_s"] = round(time.time() - t0, 1)
    gunluk["gorulen_token"] = (adim + 1) * a.yigin * a.uzunluk
    torch.save(model.state_dict(), cikti / "mlm_son.pt")
    (cikti / "gunluk.json").write_text(json.dumps(gunluk, indent=1, ensure_ascii=False), encoding="utf-8")
    print("bitti", gunluk["adim"], gunluk["sure_s"], gunluk["en_iyi_dogrulama"])


if __name__ == "__main__":
    main()
