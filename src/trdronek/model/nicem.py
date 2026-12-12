"""Gerçek int8 ağırlık nicemleme (per-channel symmetric int8) ve kesin bayt bütçesi denetimi.

Amaç: "≤ 1 MiB" iddiasını parametre tahmininden çıkarıp gerçek nicemlenmiş ağırlık boyutu ve
gerçek int8 çıkarım doğruluğu ile doğrulamak.
"""

from __future__ import annotations

import copy
from pathlib import Path

import torch
from torch import nn

BIR_MIB = 1_048_576  # 1024 * 1024 bayt


def _nicemle_matris(w: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """2B ağırlık matrisini satır başına (per-channel) simetrik int8'e nicemler."""
    w_f = w.detach().float()
    azami = w_f.abs().amax(dim=-1, keepdim=True).clamp(min=1e-8)
    olcek = (azami / 127.0).squeeze(-1)  # (out_features,)
    q = torch.round(w_f / olcek.unsqueeze(-1)).clamp(-127, 127).to(torch.int8)
    return q, olcek.to(torch.float16)


def nicemle_paket(model: nn.Module) -> tuple[dict, dict]:
    """Modeli gerçek int8 sözlüğüne çevirir; (paket, bayt_raporu) döndürür.

    - 2B matrisler (Embedding, Linear.weight): int8 + satır başına fp16 ölçek
    - 1B parametreler (LayerNorm, yanlılık, küçük sorgu/özellik vektörleri): fp16
    """
    paket = {}
    int8_bayt = 0
    olcek_bayt = 0
    fp16_bayt = 0
    param_sayisi = 0

    for ad, p in model.state_dict().items():
        if not torch.is_floating_point(p):
            continue
        param_sayisi += p.numel()
        if p.ndim >= 2 and p.numel() >= 512:
            q, olcek = _nicemle_matris(p.cpu())
            paket[ad] = {"tip": "int8", "q": q, "olcek": olcek}
            int8_bayt += q.numel()
            olcek_bayt += olcek.numel() * 2
        else:
            f16 = p.detach().cpu().to(torch.float16)
            paket[ad] = {"tip": "fp16", "v": f16}
            fp16_bayt += f16.numel() * 2

    rapor = {
        "parametre": param_sayisi,
        "int8_bayt": int8_bayt,
        "olcek_bayt": olcek_bayt,
        "fp16_bayt": fp16_bayt,
        "toplam_agirlik_bayt": int8_bayt + olcek_bayt + fp16_bayt,
        "toplam_agirlik_kb": round((int8_bayt + olcek_bayt + fp16_bayt) / 1024, 2),
        "bir_mib_icinde": (int8_bayt + olcek_bayt + fp16_bayt) <= BIR_MIB,
    }
    return paket, rapor


def geri_yukle_int8(model: nn.Module, paket: dict) -> nn.Module:
    """int8 paketinden geri çözülmüş (sahte-değil, gerçek int8 yuvarlama kayıplı) kopya model kurar."""
    kopya = copy.deepcopy(model)
    durum = kopya.state_dict()
    for ad, kayit in paket.items():
        if ad not in durum:
            continue
        hedef_dtype = durum[ad].dtype
        hedef_cihaz = durum[ad].device
        if kayit["tip"] == "int8":
            w = kayit["q"].float() * kayit["olcek"].float().unsqueeze(-1)
            durum[ad] = w.to(device=hedef_cihaz, dtype=hedef_dtype)
        else:
            durum[ad] = kayit["v"].to(device=hedef_cihaz, dtype=hedef_dtype)
    kopya.load_state_dict(durum)
    return kopya


def tokenizer_bayt_hesabi(tok_yolu: Path) -> int:
    """MCU'da tutulacak sıkıştırılmış sözlük tablosunun tahmini/gerçek bayt boyutu."""
    import json
    d = json.loads(Path(tok_yolu).read_text(encoding="utf-8"))
    if "model" in d and "vocab" in d["model"]:
        # HF BPE: token dizeleri + merge çiftleri (compact 4 byte/merge)
        vocab_b = sum(len(k.encode("utf-8")) + 1 for k in d["model"]["vocab"])
        merges_b = len(d["model"].get("merges", [])) * 4
        return vocab_b + merges_b
    if "vocab" in d:
        # EkTok: yalnız sözlük dizeleri (cihazda Zemberek önbelleği yok, açgözlü tablo)
        return sum(len(k.encode("utf-8")) + 1 for k in d["vocab"])
    return Path(tok_yolu).stat().st_size


def kaydet_int8(model: nn.Module, yol: Path, tok_yolu: Path | None = None) -> dict:
    paket, rapor = nicemle_paket(model)
    if tok_yolu is not None:
        tb = tokenizer_bayt_hesabi(tok_yolu)
        rapor["tokenizer_tablo_bayt"] = tb
        rapor["toplam_cihaz_bayt"] = rapor["toplam_agirlik_bayt"] + tb
        rapor["toplam_cihaz_kb"] = round(rapor["toplam_cihaz_bayt"] / 1024, 2)
        rapor["cihaz_bir_mib_icinde"] = rapor["toplam_cihaz_bayt"] <= BIR_MIB
    torch.save({"paket": paket, "rapor": rapor}, yol)
    return rapor
