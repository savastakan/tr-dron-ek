"""Eylem kümesi ve altın plan biçimi (docs/parcalar/01-veri.md §1.1, §1.3).

Altın plan biçimi:
  {"tip": "plan", "adimlar": [{"eylem": "IN", "hedef": null}, ...]}   (1-3 adım)
  {"tip": "reddet", "neden": "soru"}
Her adımda eylemin bütün alanları bulunur; verilmeyenler varsayılanla doldurulur.
"""

ZORUNLU = object()

EYLEMLER = {
    "KALK": {"irtifa_m": 10},
    "IN": {"hedef": None},
    "EVE_DON": {},
    "BEKLE": {"sure_s": None},
    "DEVAM": {},
    "HAREKET": {"yon": ZORUNLU, "mesafe_m": ZORUNLU},
    "IRTIFA": {"irtifa_m": ZORUNLU},
    "YAKLAS": {"hedef": ZORUNLU, "mesafe_m": None},
    "UZAKLAS": {"hedef": ZORUNLU, "mesafe_m": 20},
    "DON": {"aci_derece": ZORUNLU, "goreli": ZORUNLU, "yon": None},
    "HEDEFE_BAK": {"hedef": ZORUNLU},
    "FOTO": {"adet": 1, "aralik_s": None},
    "VIDEO_BASLAT": {},
    "VIDEO_DURDUR": {},
    "HIZ": {"hiz_mps": ZORUNLU},
}

YONLER = ("ileri", "geri", "sol", "sag", "yukari", "asagi")
DON_YONLERI = (None, "saat", "saat_tersi")
NEDENLER = ("anlasilmadi", "eksik_arguman", "kapsam_disi", "soru", "teyit", "celiski")
EN_COK_ADIM = 3


def _sayi(x):
    """1.0 -> 1 (JSON'da 1 yazılsın)."""
    if isinstance(x, float) and x == int(x):
        return int(x)
    return x


def adim(eylem: str, **alanlar) -> dict:
    if eylem not in EYLEMLER:
        raise ValueError(f"bilinmeyen eylem: {eylem}")
    sema = EYLEMLER[eylem]
    fazla = set(alanlar) - set(sema)
    if fazla:
        raise ValueError(f"{eylem} için bilinmeyen alan: {sorted(fazla)}")
    d: dict = {"eylem": eylem}
    for ad, vars_ in sema.items():
        if ad in alanlar:
            d[ad] = _sayi(alanlar[ad])
        elif vars_ is ZORUNLU:
            raise ValueError(f"{eylem}.{ad} zorunlu")
        else:
            d[ad] = vars_
    return d


def plan(*adimlar: dict) -> dict:
    p = {"tip": "plan", "adimlar": list(adimlar)}
    dogrula(p)
    return p


def reddet(neden: str) -> dict:
    p = {"tip": "reddet", "neden": neden}
    dogrula(p)
    return p


def dogrula(altin: dict) -> None:
    """Altın planın biçimini denetler; hatalıysa ValueError."""
    tip = altin.get("tip")
    if tip == "reddet":
        if set(altin) != {"tip", "neden"} or altin["neden"] not in NEDENLER:
            raise ValueError(f"geçersiz ret: {altin}")
        return
    if tip != "plan" or set(altin) != {"tip", "adimlar"}:
        raise ValueError(f"geçersiz plan: {altin}")
    adimlar = altin["adimlar"]
    if not 1 <= len(adimlar) <= EN_COK_ADIM:
        raise ValueError(f"adım sayısı 1-{EN_COK_ADIM} olmalı: {altin}")
    for a in adimlar:
        e = a.get("eylem")
        if e not in EYLEMLER or set(a) != {"eylem", *EYLEMLER[e]}:
            raise ValueError(f"geçersiz adım: {a}")
        if e == "HAREKET" and (a["yon"] not in YONLER or not a["mesafe_m"] > 0):
            raise ValueError(f"geçersiz HAREKET: {a}")
        if e == "DON":
            if a["yon"] not in DON_YONLERI or not isinstance(a["goreli"], bool):
                raise ValueError(f"geçersiz DON: {a}")
            if a["goreli"] and a["yon"] is None:
                raise ValueError(f"göreli dönüşte yön zorunlu: {a}")
