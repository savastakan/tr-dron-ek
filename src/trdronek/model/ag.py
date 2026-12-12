"""Yapılandırma B kodlayıcı (docs/parcalar/02-model.md): pre-LN, d=112, 4 katman, FFN 288,
2 başlık, RoPE (aralıklı çiftler), GELU. MLM başı gömmeyle bağlı. Görev başları docs/tasarim.md §4.
"""
import math
from dataclasses import dataclass

import torch
import torch.nn.functional as F
from torch import nn

EYLEMLER = ["KALK", "IN", "EVE_DON", "BEKLE", "DEVAM", "HAREKET", "IRTIFA", "YAKLAS", "UZAKLAS",
            "DON", "HEDEFE_BAK", "FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "HIZ"]
NEDENLER = ["anlasilmadi", "eksik_arguman", "kapsam_disi", "soru", "teyit", "celiski"]
ADIM1 = EYLEMLER + [f"REDDET:{n}" for n in NEDENLER]          # 21 sınıf
ADIM23 = EYLEMLER + ["YOK"]                                    # 16 sınıf
YON = ["-", "ileri", "geri", "sol", "sag", "yukari", "asagi"]  # "-" = alan yok
GORELI = ["-", "true", "false"]
DONUS = ["-", "saat", "saat_tersi"]
ALANLAR = ["hedef", "mesafe_m", "irtifa_m", "aci_derece", "hiz_mps", "sure_s", "adet", "aralik_s"]
SOZCUK_ETIKET = ["O"] + [f"{k}:{a}{b}" for k in (1, 2, 3) for a in ALANLAR
                         for b in ("", ".birim") if not (a == "hedef" and b)]


@dataclass
class Ayar:
    V: int = 4096
    d: int = 112
    L: int = 4
    f: int = 288
    h: int = 2
    azami_uzunluk: int = 128
    birakma: float = 0.1


def rope(x, cos, sin):
    """x: (B, h, T, hd); aralıklı çiftler (0,1), (2,3), ... (C çalışma zamanıyla aynı)."""
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1).flatten(-2)


class Katman(nn.Module):
    def __init__(self, a: Ayar):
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
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=maske,
                                           dropout_p=self.p if self.training else 0.0)
        x = x + self.drop(self.o(y.transpose(1, 2).reshape(B, T, D)))
        return x + self.drop(self.f2(self.drop(F.gelu(self.f1(self.ln2(x))))))


class Kodlayici(nn.Module):
    cos: torch.Tensor
    sin: torch.Tensor

    def __init__(self, a: Ayar):
        super().__init__()
        self.a = a
        self.gom = nn.Embedding(a.V, a.d)
        self.katmanlar = nn.ModuleList(Katman(a) for _ in range(a.L))
        self.ln = nn.LayerNorm(a.d)
        self.drop = nn.Dropout(a.birakma)
        hd = a.d // a.h
        frek = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        aci = torch.arange(a.azami_uzunluk).float()[:, None] * frek[None]
        self.register_buffer("cos", aci.cos(), persistent=False)
        self.register_buffer("sin", aci.sin(), persistent=False)
        nn.init.normal_(self.gom.weight, std=0.02)

    def forward(self, ids, dolgu, ek=None):
        """ids: (B,T); dolgu: (B,T) bool, True = gerçek token; ek: (B,T,d) gömmeye eklenir."""
        T = ids.shape[1]
        maske = dolgu[:, None, None, :]
        x = self.gom(ids)
        if ek is not None:
            x = x + ek
        x = self.drop(x)
        cos, sin = self.cos[:T], self.sin[:T]
        for k in self.katmanlar:
            x = k(x, maske, cos, sin)
        return self.ln(x)


class MLM(nn.Module):
    def __init__(self, a: Ayar):
        super().__init__()
        self.kod = Kodlayici(a)
        self.don = nn.Linear(a.d, a.d)
        self.ln = nn.LayerNorm(a.d)
        self.yanlilik = nn.Parameter(torch.zeros(a.V))

    def forward(self, ids, dolgu):
        h = self.kod(ids, dolgu)
        h = self.ln(F.gelu(self.don(h)))
        return h @ self.kod.gom.weight.T + self.yanlilik


class Gorev(nn.Module):
    """Üç adım başı ([CLS]) + adım başına yön/göreli/dönüş yönü + sözcük etiketi.
    yer_ozelligi: yer sözlüğüyle eşleşen sözcüğün token'larına öğrenilen tek bir vektör eklenir
    (d parametre; sıfırla başlar, ön eğitimli kodlayıcıyı başlangıçta değiştirmez)."""

    def __init__(self, a: Ayar, yer_ozelligi: bool = False):
        super().__init__()
        self.kod = Kodlayici(a)
        d = a.d
        self.yer = nn.Parameter(torch.zeros(d)) if yer_ozelligi else None
        self.adim1 = nn.Linear(d, len(ADIM1))
        self.adim2 = nn.Linear(d, len(ADIM23))
        self.adim3 = nn.Linear(d, len(ADIM23))
        self.yon = nn.Linear(d, 3 * len(YON))
        self.goreli = nn.Linear(d, 3 * len(GORELI))
        self.donus = nn.Linear(d, 3 * len(DONUS))
        self.sozcuk = nn.Linear(d, len(SOZCUK_ETIKET))

    def forward(self, ids, dolgu, sozcuk_indis, sozcuk_sayisi, yer=None):
        """sozcuk_indis: (B,T) token -> sözcük indisi (-1 = sözcük değil). Sözcük temsili =
        o sözcüğün token'larının ortalaması. yer: (B,T) 0/1, token'ın sözcüğü yer adı mı.
        Döner: sözlük (logitler)."""
        ek = None
        if self.yer is not None and yer is not None:
            ek = yer[..., None].to(self.yer.dtype) * self.yer
        h = self.kod(ids, dolgu, ek)
        cls = h[:, 0]
        B, T, d = h.shape
        W = int(sozcuk_sayisi.max().item()) if sozcuk_sayisi.numel() else 1
        idx = sozcuk_indis.clamp(min=0)
        gecerli = (sozcuk_indis >= 0).float()
        top = torch.zeros(B, max(W, 1), d, device=h.device, dtype=h.dtype)
        top.scatter_add_(1, idx[..., None].expand(-1, -1, d), h * gecerli[..., None])
        say = torch.zeros(B, max(W, 1), device=h.device, dtype=h.dtype)
        say.scatter_add_(1, idx, gecerli)
        sozcuk_h = top / say.clamp(min=1)[..., None]
        return {
            "adim1": self.adim1(cls), "adim2": self.adim2(cls), "adim3": self.adim3(cls),
            "yon": self.yon(cls).view(B, 3, len(YON)),
            "goreli": self.goreli(cls).view(B, 3, len(GORELI)),
            "donus": self.donus(cls).view(B, 3, len(DONUS)),
            "sozcuk": self.sozcuk(sozcuk_h),
        }


def parametre_sayisi(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())


def kodlayici_yukle(gorev: Gorev, mlm_durum: dict):
    """Ön eğitimli MLM ağırlıklarından kodlayıcıyı yükler."""
    kod = {k[len("kod."):]: v for k, v in mlm_durum.items() if k.startswith("kod.")}
    eksik, fazla = gorev.kod.load_state_dict(kod, strict=False)
    assert not fazla and not eksik, (eksik, fazla)


def cos_lr(adim, toplam, isinma, tepe, taban_oran=0.1):
    if adim < isinma:
        return tepe * (adim + 1) / isinma
    p = (adim - isinma) / max(1, toplam - isinma)
    return tepe * (taban_oran + (1 - taban_oran) * 0.5 * (1 + math.cos(math.pi * min(1.0, p))))
