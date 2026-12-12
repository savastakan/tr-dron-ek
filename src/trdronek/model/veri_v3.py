"""Tur 3 veri yardımcıları: 8 yüzey biçimbilim ipucu, çift-gruplu yığınlama ve sıcaklıklı çözüm.

Özellik vektörü (sözcük başına, 0/1; fiil sözlüğü KULLANMAZ):
  0. yer_var       : sözcük kapalı yer sözlüğündeki bir adın çekimli biçimi mi (cozucu.yalin)
  1. sayi_var      : rakam ya da Türkçe sayı sözcüğü mü
  2. birim_var     : ölçü/zaman/adet birimi mi
  3. soru_var      : soru eki (mı/mi/mu/mü...) ya da "?" içeriyor mu
  4. olumsuz_aday  : yer adı olmayan sözcükte olumsuzluk eki/işareti yüzeyi var mı
  5. yon_var       : yön / saat yönü sözcüğü mü
  6. hal_yonelme   : yer adı ya da ölçü biriminde yönelme eki (-(y)A) yüzeyi var mı
  7. hal_ayrilma   : yer adında ayrılma eki (-DAn) yüzeyi var mı
"""

from __future__ import annotations

import re

import torch

from .. import cozucu
from .ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON
from .tokenizer import CLS, PAD, SEP
from .veri import AZAMI, coz, guven_hesapla, hedefler, jsonl, kodla, yer_bitleri, yerler_oku

_SAYI_SOZ = {
    "sifir", "bir", "iki", "uc", "dort", "dord", "bes", "alti", "yedi", "sekiz", "dokuz",
    "on", "yirmi", "otuz", "kirk", "elli", "altmis", "yetmis", "seksen", "doksan",
    "yuz", "bin", "bucuk", "yarim", "ceyrek",
}
_BIRIM_ONEK = ("metre", "santim", "kilometre", "derece", "saniye", "dakika", "saat",
               "kare", "poz", "tane", "adet", "tur")
_BIRIM_TAM = {"m", "mt", "cm", "km", "sn", "san", "dk", "m/s", "km/s", "km/sa"}
_SORU_PARCA = re.compile(r"^m[iu](?:s[iu]n(?:[iu]z)?|y[iu][mz])?$")
_YON_ONEK = ("ileri", "geri", "sol", "sag", "yukari", "asagi", "one", "arkaya",
             "kuzey", "guney", "dogu", "bati", "saat", "ters")
# Yer adı olmayan sözcüklerde yüzey olumsuzluk ipucu (fiil listesi kullanmaz!)
_OLUMSUZ_SOZ = {"degil", "degilsin", "degilsiniz", "asla", "sakin", "unut", "birak", "vazgec"}
_OLUMSUZ_EK = re.compile(
    r".{2,}(?:m[ae]|m[ae]y[iu]n(?:[iu]z)?|m[ae]z(?:s[iu]n(?:[iu]z)?)?|m[ae]m[ae]l[iu]|"
    r"m[ae]s[iu]n|m[ae]s[ae]n|m[ae]d[ae]n|m[ae]y[iu]nc[ae]|m[ae]y[iu]p|m[ae]y[ae]c[ae][kg]|"
    r"m[iu]yor|m[ae]m[ae][nk]|m[ae]m[ae]s[iu]|m[ae]m[ae]y[ae]|m[ae]d[iu]n?)$"
)
# Olumsuzluk ekiyle karışan masum ad/zarf sözcükleri (yüzey filtresi)
_OLUMSUZ_HARIC = {
    "tamam", "hemen", "zaman", "komutan", "komutanim", "hocam", "kaptan", "dostum",
    "ustadim", "kamera", "kamerayi", "kamerani", "metre", "metreye", "santimetre",
    "kilometre", "derece", "dereceye", "saniye", "dakika", "durum", "normal",
    "devam", "mesafe", "selam", "merhaba", "ama", "hemen", "simdi", "artik",
    "mumkunse", "zahmet", "olmazsa", "fena", "olmaz", "unutma",
}


def _temiz_katla(w: str) -> str:
    k = cozucu.katla(w).split("'")[0].split("’")[0]
    return re.sub(r"[^\w/]", "", k)


def sozcuk_ozellikleri(sozcukler: list[str], yerler, mod: str = "tam") -> list[list[float]]:
    """Her sözcük için yüzey özellik vektörü döndürür.

    mod:
      - 'yok': boş (0 boyut)
      - 'yer': yalnız yer_var (1 boyut; Tur 2 ablasyonuyla birebir aynı)
      - 'tam': 8 boyutlu yüzey biçimbilim ipuçları
    """
    if mod == "yok":
        return [[] for _ in sozcukler]
    yer_b = yer_bitleri(sozcukler, yerler)
    if mod == "yer":
        return [[float(b)] for b in yer_b]

    out = []
    for w, yb in zip(sozcukler, yer_b):
        k = _temiz_katla(w)
        # 1. sayı
        sayi = 1.0 if (bool(re.fullmatch(r"\d+(?:[.,]\d+)?[a-z]*", k)) or k in _SAYI_SOZ) else 0.0
        # 2. birim
        birim = 1.0 if (k in _BIRIM_TAM or any(k.startswith(b) for b in _BIRIM_ONEK)) else 0.0
        # 3. soru
        soru = 1.0 if ("?" in w or bool(_SORU_PARCA.fullmatch(k)) or re.search(r"m[iu]s[iu]n$", k)) else 0.0
        # 4. olumsuzluk adayı (yer adı, sayı ve birim dışındaki sözcüklerde)
        olumsuz = 0.0
        if not yb and not sayi and not birim and k not in _OLUMSUZ_HARIC:
            if k in _OLUMSUZ_SOZ or bool(_OLUMSUZ_EK.fullmatch(k)):
                olumsuz = 1.0
        # 5. yön
        yon = 1.0 if any(k.startswith(y) for y in _YON_ONEK) else 0.0
        # 6-7. yönelme ve ayrılma yüzeyi (yer adı veya ölçü biriminde)
        yon_ek = 0.0
        ayr_ek = 0.0
        if yb or birim or sayi:
            if re.search(r"(?:d[ae]n|t[ae]n)$", k):
                ayr_ek = 1.0
            elif k not in _BIRIM_TAM and not any(k == b for b in _BIRIM_ONEK) and k not in _SAYI_SOZ:
                if re.search(r"(?:y?[ae])$", k) and not re.search(r"(?:d[ae]|t[ae])$", k):
                    yon_ek = 1.0
            # Rakam kesmeli yönelme ("10'a", "90'a")
            if sayi and re.search(r"\d+(?:[.,]\d+)?'?y?[ae]$", cozucu.katla(w)):
                yon_ek = 1.0
        out.append([float(yb), sayi, birim, soru, olumsuz, yon, yon_ek, ayr_ek])
    return out


def ornek_v3(tok, sozcukler: list[str], kayit=None, yerler=None, ozellik_modu: str = "tam",
             cift_id=None, kritik: bool = False, altin_ret: bool = False) -> dict:
    ids, widx = kodla(tok, sozcukler)
    soz_oz = sozcuk_ozellikleri(sozcukler, yerler, ozellik_modu)
    dim = len(soz_oz[0]) if soz_oz else 0
    oz = [soz_oz[w] if w >= 0 else [0.0] * dim for w in widx]
    o = {
        "ids": ids,
        "widx": widx,
        "n_soz": len(sozcukler),
        "oz": oz,
        "oz_dim": dim,
        "cift_id": cift_id,
        "kritik": kritik,
        "altin_ret": altin_ret,
    }
    if kayit is not None:
        o["hedef"] = hedefler(kayit)
    return o


def yigin_v3(ornekler: list[dict], cihaz="cpu") -> dict:
    B = len(ornekler)
    T = max(len(o["ids"]) for o in ornekler)
    W = max(o["n_soz"] for o in ornekler)
    D_oz = ornekler[0]["oz_dim"]
    ids = torch.full((B, T), PAD, dtype=torch.long)
    widx = torch.full((B, T), -1, dtype=torch.long)
    oz = torch.zeros((B, T, D_oz), dtype=torch.float) if D_oz > 0 else None
    for i, o in enumerate(ornekler):
        L = len(o["ids"])
        ids[i, :L] = torch.tensor(o["ids"], dtype=torch.long)
        widx[i, :L] = torch.tensor(o["widx"], dtype=torch.long)
        if oz is not None:
            oz[i, :L] = torch.tensor(o["oz"], dtype=torch.float)
    y = {
        "ids": ids.to(cihaz),
        "dolgu": (ids != PAD).to(cihaz),
        "widx": widx.to(cihaz),
        "n_soz": torch.tensor([o["n_soz"] for o in ornekler], dtype=torch.long).to(cihaz),
        "oz": oz.to(cihaz) if oz is not None else None,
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


__all__ = [
    "AZAMI", "coz", "guven_hesapla", "hedefler", "jsonl", "kodla",
    "ornek_v3", "sozcuk_ozellikleri", "yerler_oku", "yigin_v3",
]
