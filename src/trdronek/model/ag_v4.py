"""Tur 4 mimarisi (≤ 1 MiB int8): GorevV3 üzerine ultra-kompakt karakter son-ek modülü.

Dondurulmuş `ag.py` ve `ag_v3.py` dosyalarına dokunmaz.
Amaç: BPE/Ek2 alt-sözcük bölünmesinde gizlenebilen 1 harflik son-ek bozulmalarını
("inm", "metree", "iskeled", "kalkınc") doğrudan yakalamak için her sözcüğün son 6
karakterini küçük bir gömme katmanıyla (+9.216 parametre ≈ ~9,2 KB int8) kodlayıcıya verir.

Bütçe hesabı (V=4096, e=40, d=120, L=6, f=288, h=4, ozellik=8, sonek_len=6):
  - GorevV3 tabanı: 952.400 param
  - Karakter son-ek modülü (48×12 + 72×120): +9.216 param
  - Toplam: 961.616 param -> gerçek int8 + ölçek + tokenizer ≈ 994 KB (Ek2) / 1.008 KB (BPE) < 1 MiB!
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import nn

from .ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON, cos_lr
from .ag_v3 import AyarV3, KodlayiciV3, parametre_sayisi

SONEK_UZUNLUK = 6
CHAR_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz0123456789.,?!'-/"
CHAR_PAD = 0
CHAR_UNK = 1
CHAR_SOZLUK = {ch: i + 2 for i, ch in enumerate(CHAR_ALFABE)}
CHAR_VOCAB = len(CHAR_ALFABE) + 2  # 48


@dataclass
class AyarV4(AyarV3):
    karakter_ek: bool = True
    char_vocab: int = CHAR_VOCAB
    char_dim: int = 12
    sonek_len: int = SONEK_UZUNLUK


class GorevV4(nn.Module):
    """6 katmanlı sıkıştırılmış kodlayıcı + 3 adımlı dikkat havuzlaması + 8 yüzey ipucu + karakter son-ek."""

    def __init__(self, a: AyarV4):
        super().__init__()
        self.a = a
        self.kod = KodlayiciV3(a)
        d = a.d
        if a.ozellik_sayisi > 0:
            self.ozellik_proj = nn.Linear(a.ozellik_sayisi, d, bias=False)
            nn.init.zeros_(self.ozellik_proj.weight)
        else:
            self.ozellik_proj = None

        if a.karakter_ek:
            self.char_gom = nn.Embedding(a.char_vocab, a.char_dim, padding_idx=CHAR_PAD)
            self.char_proj = nn.Linear(a.sonek_len * a.char_dim, d, bias=False)
            nn.init.normal_(self.char_gom.weight, std=0.02)
            with torch.no_grad():
                self.char_gom.weight[CHAR_PAD].zero_()
            nn.init.zeros_(self.char_proj.weight)  # ön eğitimli kodlayıcıyı başlangıçta bozmaz
        else:
            self.char_gom = None
            self.char_proj = None

        self.adim_sorgu = nn.Parameter(torch.randn(3, d) * 0.02)
        self.adim1 = nn.Linear(d, len(ADIM1))
        self.adim2 = nn.Linear(d, len(ADIM23))
        self.adim3 = nn.Linear(d, len(ADIM23))
        self.yon = nn.Linear(d, len(YON))
        self.goreli = nn.Linear(d, len(GORELI))
        self.donus = nn.Linear(d, len(DONUS))
        self.sozcuk = nn.Linear(d, len(SOZCUK_ETIKET))

    def forward(self, ids, dolgu, sozcuk_indis, sozcuk_sayisi, ozellik=None, sonek_ids=None):
        """ozellik: (B, T, ozellik_sayisi); sonek_ids: (B, T, sonek_len) long."""
        ek = None
        if self.ozellik_proj is not None and ozellik is not None:
            ek = self.ozellik_proj(ozellik.to(self.ozellik_proj.weight.dtype))
        if self.char_gom is not None and self.char_proj is not None and sonek_ids is not None:
            cg = self.char_gom(sonek_ids).flatten(-2)  # (B, T, sonek_len * char_dim)
            ce = self.char_proj(cg.to(self.char_proj.weight.dtype))
            ek = ce if ek is None else (ek + ce)

        h = self.kod(ids, dolgu, ek)
        B, T, d = h.shape
        cls = h[:, 0]

        skor = torch.einsum("btd,kd->bkt", h, self.adim_sorgu) / math.sqrt(d)
        skor = skor.masked_fill(~dolgu[:, None, :], -1e4)
        agirlik = skor.softmax(dim=-1)
        havuz = torch.einsum("bkt,btd->bkd", agirlik, h)
        adim_h = cls[:, None, :] + havuz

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
            "yon": self.yon(adim_h),
            "goreli": self.goreli(adim_h),
            "donus": self.donus(adim_h),
            "sozcuk": self.sozcuk(sozcuk_h),
        }


def kodlayici_yukle_v4(gorev: GorevV4, mlm_durum: dict):
    kod = {k[len("kod."):]: v for k, v in mlm_durum.items() if k.startswith("kod.")}
    eksik, fazla = gorev.kod.load_state_dict(kod, strict=False)
    assert not eksik and not fazla, (eksik, fazla)


__all__ = [
    "AyarV4", "CHAR_PAD", "CHAR_SOZLUK", "CHAR_UNK", "CHAR_VOCAB", "GorevV4",
    "SONEK_UZUNLUK", "cos_lr", "kodlayici_yukle_v4", "parametre_sayisi",
]
