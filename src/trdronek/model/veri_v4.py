"""Tur 4 veri yardımcıları: sözcük son-ek karakter kodlaması + 8 yüzey ipucu + yığınlama."""

from __future__ import annotations

import torch

from .. import cozucu
from .ag_v4 import CHAR_PAD, CHAR_SOZLUK, CHAR_UNK, SONEK_UZUNLUK
from .tokenizer import PAD
from .veri import coz, guven_hesapla, hedefler, jsonl, kodla, yerler_oku
from .veri_v3 import sozcuk_ozellikleri


def sonek_kodla(sozcuk: str, uzunluk: int = SONEK_UZUNLUK) -> list[int]:
    """Sözcüğün noktalama arındırılmış son `uzunluk` karakterini sağa hizalı kodlar."""
    s = cozucu.kucuk(sozcuk).strip(".,;!?\"'() ")
    parca = s[-uzunluk:]
    ids = [CHAR_SOZLUK.get(ch, CHAR_UNK) for ch in parca]
    if len(ids) < uzunluk:
        ids = [CHAR_PAD] * (uzunluk - len(ids)) + ids
    return ids


def ornek_v4(tok, sozcukler: list[str], kayit=None, yerler=None, ozellik_modu: str = "tam",
             cift_id=None, kritik: bool = False, altin_ret: bool = False) -> dict:
    ids, widx = kodla(tok, sozcukler)
    soz_oz = sozcuk_ozellikleri(sozcukler, yerler, ozellik_modu)
    dim = len(soz_oz[0]) if soz_oz else 0
    oz = [soz_oz[w] if w >= 0 else [0.0] * dim for w in widx]
    soz_sonek = [sonek_kodla(w) for w in sozcukler]
    bos = [CHAR_PAD] * SONEK_UZUNLUK
    sonek = [soz_sonek[w] if w >= 0 else bos for w in widx]
    o = {
        "ids": ids,
        "widx": widx,
        "n_soz": len(sozcukler),
        "oz": oz,
        "oz_dim": dim,
        "sonek": sonek,
        "cift_id": cift_id,
        "kritik": kritik,
        "altin_ret": altin_ret,
    }
    if kayit is not None:
        o["hedef"] = hedefler(kayit)
    return o


def yigin_v4(ornekler: list[dict], cihaz="cpu") -> dict:
    B = len(ornekler)
    T = max(len(o["ids"]) for o in ornekler)
    W = max(o["n_soz"] for o in ornekler)
    D_oz = ornekler[0]["oz_dim"]
    ids = torch.full((B, T), PAD, dtype=torch.long)
    widx = torch.full((B, T), -1, dtype=torch.long)
    oz = torch.zeros((B, T, D_oz), dtype=torch.float) if D_oz > 0 else None
    sonek = torch.zeros((B, T, SONEK_UZUNLUK), dtype=torch.long)
    for i, o in enumerate(ornekler):
        L = len(o["ids"])
        ids[i, :L] = torch.tensor(o["ids"], dtype=torch.long)
        widx[i, :L] = torch.tensor(o["widx"], dtype=torch.long)
        sonek[i, :L] = torch.tensor(o["sonek"], dtype=torch.long)
        if oz is not None:
            oz[i, :L] = torch.tensor(o["oz"], dtype=torch.float)
    y = {
        "ids": ids.to(cihaz),
        "dolgu": (ids != PAD).to(cihaz),
        "widx": widx.to(cihaz),
        "n_soz": torch.tensor([o["n_soz"] for o in ornekler], dtype=torch.long).to(cihaz),
        "oz": oz.to(cihaz) if oz is not None else None,
        "sonek": sonek.to(cihaz),
        "kritik": torch.tensor([o["kritik"] for o in ornekler], dtype=torch.bool).to(cihaz),
        "altin_ret": torch.tensor([o["altin_ret"] for o in ornekler], dtype=torch.bool).to(cihaz),
    }
    if "hedef" in ornekler[0]:
        h = [o["hedef"] for o in ornekler]
        for k in ("adim1", "adim2", "adim3", "yon", "goreli", "donus"):
            y[k] = torch.tensor([x[k] for x in h], dtype=torch.long).to(cihaz)
        soz = torch.full((B, W), -100, dtype=torch.long)
        for i, (o, x) in enumerate(zip(ornekler, h)):
            var = set(o["widx"]) - {-1}
            for j, e in enumerate(x["sozcuk"]):
                if j in var:
                    soz[i, j] = e
        y["sozcuk"] = soz.to(cihaz)
    return y


__all__ = ["coz", "guven_hesapla", "hedefler", "jsonl", "ornek_v4", "sonek_kodla", "yerler_oku", "yigin_v4"]
