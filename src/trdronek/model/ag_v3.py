"""Tur 3 mimarisi (≤ 1 MiB int8): sıkıştırılmış gömme (factorized embedding) + 6 katman, 4 başlık,
RoPE, GELU, adım-odaklı dikkat havuzlaması ve hafif yüzey biçimbilim ipuçları.

Tur 2'deki `ag.py` dosyasına dokunmaz.
Bütçe hesabı (V=4096, e=40, d=120, L=6, f=288, h=4, ozellik=8):
  - Sıkıştırılmış gömme (4096×40 + 40×120): ~168.8K param (Tur 2'de 458.8K idi; ~290K tasarruf)
  - 6 Transformer katmanı (d=120, f=288, h=4): ~768.8K param
  - Yüzey ipucu projeksiyonu + 3 adımlı dikkat havuzlaması + görev başları: ~14.9K param
  - Toplam: ~952K param → int8 + ölçekler ≈ ~960 KB (+ BPE tablosu ≈ ~995 KB < 1 MiB).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
import torch.nn.functional as F
from torch import nn

from .ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON, cos_lr, rope

OZELLIK_ADLARI = (
    "yer_var",
    "sayi_var",
    "birim_var",
    "soru_var",
    "olumsuz_aday",
    "yon_var",
    "hal_yonelme",
    "hal_ayrilma",
)


@dataclass
class AyarV3:
    V: int = 4096
    e: int = 40            # sıkıştırılmış gömme boyutu (ALBERT yaklaşımı)
    d: int = 120           # gizli boyut (h=4 ile hd=30, çift)
    L: int = 6             # 6 katman (Tur 2'de 4 idi)
    f: int = 288           # FFN ara boyutu
    h: int = 4             # 4 dikkat başlığı (Tur 2'de 2 idi)
    azami_uzunluk: int = 128
    birakma: float = 0.1
    ozellik_sayisi: int = 8  # 0=kapalı, 1=yalnız yer, 8=tam yüzey ipuçları


class KatmanV3(nn.Module):
    def __init__(self, a: AyarV3):
        super().__init__()
        self.h, self.hd = a.h, a.d // a.h
        self.ln1, self.ln2 = nn.LayerNorm(a.d), nn.LayerNorm(a.d)
        self.qkv = nn.Linear(a.d, 3 * a.d)
        self.o = nn.Linear(a.d, a.d)
        self.f1, self.f2 = nn.Linear(a.d, a.f), nn.Linear(a.f, a.d)
        self.drop = nn.Dropout(a.birakma)
        self.p = a.birakma

    def forward(self, x, maske, cos, sin):
        B, T, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, T, 3, self.h, self.hd).permute(2, 0, 3, 1, 4)
        q, k = rope(q, cos, sin), rope(k, cos, sin)
        y = F.scaled_dot_product_attention(
            q, k, v, attn_mask=maske, dropout_p=self.p if self.training else 0.0
        )
        x = x + self.drop(self.o(y.transpose(1, 2).reshape(B, T, D)))
        return x + self.drop(self.f2(self.drop(F.gelu(self.f1(self.ln2(x))))))


class KodlayiciV3(nn.Module):
    cos: torch.Tensor
    sin: torch.Tensor

    def __init__(self, a: AyarV3):
        super().__init__()
        self.a = a
        self.gom = nn.Embedding(a.V, a.e)
        self.gom_proj = nn.Linear(a.e, a.d)
        self.katmanlar = nn.ModuleList(KatmanV3(a) for _ in range(a.L))
        self.ln = nn.LayerNorm(a.d)
        self.drop = nn.Dropout(a.birakma)
        hd = a.d // a.h
        frek = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        aci = torch.arange(a.azami_uzunluk).float()[:, None] * frek[None]
        self.register_buffer("cos", aci.cos(), persistent=False)
        self.register_buffer("sin", aci.sin(), persistent=False)
        nn.init.normal_(self.gom.weight, std=0.02)

    def forward(self, ids, dolgu, ek=None):
        T = ids.shape[1]
        maske = dolgu[:, None, None, :]
        x = self.gom_proj(self.gom(ids))
        if ek is not None:
            x = x + ek
        x = self.drop(x)
        cos, sin = self.cos[:T], self.sin[:T]
        for k in self.katmanlar:
            x = k(x, maske, cos, sin)
        return self.ln(x)


class MLMV3(nn.Module):
    """Ön eğitim (MLM) başı: d -> e -> V (sıkıştırılmış gömmeyle ağırlık paylaşır)."""

    def __init__(self, a: AyarV3):
        super().__init__()
        self.kod = KodlayiciV3(a)
        self.don = nn.Linear(a.d, a.e)
        self.ln = nn.LayerNorm(a.e)
        self.yanlilik = nn.Parameter(torch.zeros(a.V))

    def forward(self, ids, dolgu):
        h = self.kod(ids, dolgu)
        h = self.ln(F.gelu(self.don(h)))
        return h @ self.kod.gom.weight.T + self.yanlilik


class GorevV3(nn.Module):
    """6 katmanlı kodlayıcı + 3 adımlı dikkat havuzlaması + hafif yüzey ipuçları."""

    def __init__(self, a: AyarV3):
        super().__init__()
        self.a = a
        self.kod = KodlayiciV3(a)
        d = a.d
        if a.ozellik_sayisi > 0:
            self.ozellik_proj = nn.Linear(a.ozellik_sayisi, d, bias=False)
            nn.init.zeros_(self.ozellik_proj.weight)  # başlangıçta ön eğitimli kodlayıcıyı bozmaz
        else:
            self.ozellik_proj = None
        # 3 adım için öğrenilen dikkat sorguları (3 * d = 360 parametre)
        self.adim_sorgu = nn.Parameter(torch.randn(3, d) * 0.02)
        self.adim1 = nn.Linear(d, len(ADIM1))
        self.adim2 = nn.Linear(d, len(ADIM23))
        self.adim3 = nn.Linear(d, len(ADIM23))
        # Adım başına paylaşılan hafif argüman başları
        self.yon = nn.Linear(d, len(YON))
        self.goreli = nn.Linear(d, len(GORELI))
        self.donus = nn.Linear(d, len(DONUS))
        self.sozcuk = nn.Linear(d, len(SOZCUK_ETIKET))

    def forward(self, ids, dolgu, sozcuk_indis, sozcuk_sayisi, ozellik=None):
        """ozellik: (B, T, ozellik_sayisi) float."""
        ek = None
        if self.ozellik_proj is not None and ozellik is not None:
            ek = self.ozellik_proj(ozellik.to(self.ozellik_proj.weight.dtype))
        h = self.kod(ids, dolgu, ek)  # (B, T, d)
        B, T, d = h.shape
        cls = h[:, 0]  # (B, d)

        # Adım-odaklı dikkat havuzlaması: her adım tüm gerçek token'lara kendi sorgusuyla odaklanır
        skor = torch.einsum("btd,kd->bkt", h, self.adim_sorgu) / math.sqrt(d)
        skor = skor.masked_fill(~dolgu[:, None, :], -1e4)
        agirlik = skor.softmax(dim=-1)  # (B, 3, T)
        havuz = torch.einsum("bkt,btd->bkd", agirlik, h)  # (B, 3, d)
        adim_h = cls[:, None, :] + havuz  # (B, 3, d)

        # Sözcük düzeyinde ortalama havuzlama
        W = int(sozcuk_sayisi.max().item()) if sozcuk_sayisi.numel() else 1
        idx = sozcuk_indis.clamp(min=0)
        gecerli = (sozcuk_indis >= 0).float()
        top = torch.zeros(B, max(W, 1), d, device=h.device, dtype=h.dtype)
        top.scatter_add_(1, idx[..., None].expand(-1, -1, d), h * gecerli[..., None])
        say = torch.zeros(B, max(W, 1), device=h.device, dtype=h.dtype)
        say.scatter_add_(1, idx, gecerli)
        sozcuk_h = top / say.clamp(min=1)[..., None]

        return {
            "adim1": self.adim1(adim_h[:, 0]),
            "adim2": self.adim2(adim_h[:, 1]),
            "adim3": self.adim3(adim_h[:, 2]),
            "yon": self.yon(adim_h),          # (B, 3, 7)
            "goreli": self.goreli(adim_h),    # (B, 3, 3)
            "donus": self.donus(adim_h),      # (B, 3, 3)
            "sozcuk": self.sozcuk(sozcuk_h),  # (B, W, 46)
        }


def parametre_sayisi(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())


def kodlayici_yukle_v3(gorev: GorevV3, mlm_durum: dict):
    kod = {k[len("kod."):]: v for k, v in mlm_durum.items() if k.startswith("kod.")}
    eksik, fazla = gorev.kod.load_state_dict(kod, strict=False)
    assert not eksik and not fazla, (eksik, fazla)


__all__ = [
    "AyarV3", "GorevV3", "KodlayiciV3", "MLMV3", "OZELLIK_ADLARI",
    "cos_lr", "kodlayici_yukle_v3", "parametre_sayisi",
]
