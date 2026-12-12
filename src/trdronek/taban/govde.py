"""Ekleri görmezden gelen alt sınır tabanı (sızıntı denetimi).

Yalnızca fiil gövdesine ve yer adına bakar: sözcüğün başı bilinen bir gövdeyle eşleşiyorsa
ekin ne olduğu önemsenmez ("inme", "inince", "iniş" hepsi IN). Sayılar, birimler, yön
sözcükleri ve soru eki de okunmaz. Tek ekle ayrışan çiftlerin iki üyesine aynı çıktıyı
verdiği için bu çiftlerde çift doğruluğu ~0 olmalıdır; yüksek çıkarsa veri sızıntısı vardır.

Kullanım: PYTHONPATH=src .venv/bin/python -m trdronek.taban.govde GIRDI.jsonl CIKTI.jsonl
"""

from __future__ import annotations

import sys

from .sozluk import FIIL, FIIL_GOVDE, YER_GOVDE, belirtecler, calistir


def _yer(k):
    for govde, ad in YER_GOVDE:
        if k.startswith(govde):
            return ad
    return None


def _fiil(k):
    for govde in FIIL_GOVDE:
        if k.startswith(govde) and FIIL[govde] != "hafif":
            return FIIL[govde]
    return None


def _adim(anahtar, yer):
    if anahtar == "in":
        return {"eylem": "IN", "hedef": yer}
    if anahtar == "kalk":
        return {"eylem": "KALK", "irtifa_m": 10}
    if anahtar in ("yuksel", "cik"):
        return {"eylem": "HAREKET", "yon": "yukari", "mesafe_m": None}
    if anahtar == "alcal":
        return {"eylem": "HAREKET", "yon": "asagi", "mesafe_m": None}
    if anahtar in ("don", "cevir"):
        return {"eylem": "EVE_DON"} if yer == "ev" else {"eylem": "DON"}
    if anahtar in ("git", "ilerle", "gel", "var", "yaklas"):
        if yer == "ev":
            return {"eylem": "EVE_DON"}
        return {"eylem": "YAKLAS", "hedef": yer} if yer else {"eylem": "HAREKET", "yon": "ileri"}
    if anahtar == "uzaklas":
        return {"eylem": "UZAKLAS", "hedef": yer, "mesafe_m": 20}
    if anahtar == "bekle":
        return {"eylem": "BEKLE"}
    if anahtar in ("cek", "fotografla"):
        return {"eylem": "FOTO", "adet": 1}
    if anahtar == "bak":
        return {"eylem": "HEDEFE_BAK", "hedef": yer}
    if anahtar == "basla":
        return {"eylem": "VIDEO_BASLAT"}
    if anahtar in ("durdur", "kapat"):
        return {"eylem": "VIDEO_DURDUR"}
    if anahtar == "hiz":
        return {"eylem": "HIZ"}
    if anahtar == "devam":
        return {"eylem": "DEVAM"}
    return None


def coz(metin: str) -> dict:
    adimlar, yer = [], None
    for _, k in belirtecler(metin):
        if (y := _yer(k)):
            yer = y
            continue
        if (f := _fiil(k)) and (a := _adim(f, yer)):
            adimlar.append(a)
            yer = None
    if not adimlar:
        return {"tip": "reddet", "neden": "anlasilmadi"}
    return {"tip": "plan", "adimlar": adimlar[:3]}


if __name__ == "__main__":
    sys.exit(calistir(coz))
