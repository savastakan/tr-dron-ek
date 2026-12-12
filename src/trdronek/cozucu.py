"""Sözcük etiketleri + adım sınıflarından altın planı kuran belirlenimci çözücü.

Yalnız standart kütüphaneyi kullanır; model tarafında da bu işlev kullanılır.
Biçim: docs/raporlar/A4a-etiket.md

    coz(sozcukler, etiketler, adim_siniflari, yerler) -> plan sözlüğü
    sozcukler:      ["Kuleye", "beş", "metre", "yaklaş."]   (boşlukla bölünmüş cümle)
    etiketler:      ["1:hedef", "1:mesafe_m", "1:mesafe_m.birim", "O"]
    adim_siniflari: [{"eylem": "YAKLAS", "yon": None, "goreli": None, "donus_yonu": None,
                      "neden": None}]
    yerler:         kapalı yer adı sözlüğü (yalın biçimler)

Çözülemeyen durumda CozumHatasi fırlatır.
"""
import re

# sema.EYLEMLER ile aynı (testler eşitliği denetler); ZORUNLU alanlar burada None değil "!" ile
ZORUNLU = "!"
VARSAYILAN = {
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
SAYISAL = ("mesafe_m", "irtifa_m", "aci_derece", "hiz_mps", "sure_s", "adet", "aralik_s")

_ASCII = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
_SAYI = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8,
    "dokuz": 9, "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60,
    "yetmiş": 70, "seksen": 80, "doksan": 90,
}
_SAYI_ASCII = {k.translate(_ASCII): v for k, v in _SAYI.items()}
# birim sözcüğünün başı -> çarpan (çekimli biçimler önekle eşleşir: metreye, dakikada ...)
_BIRIM = [("santimetre", 0.01), ("santim", 0.01), ("cm", 0.01), ("metre", 1), ("m", 1),
          ("derece", 1), ("saniye", 1), ("dakika", 60)]


class CozumHatasi(ValueError):
    pass


def kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def katla(s: str) -> str:
    return kucuk(s).translate(_ASCII)


def _temiz(sozcuk: str) -> str:
    s = kucuk(sozcuk).split("'")[0].split("’")[0]
    return re.sub(r"[^\w,]", "", s).strip(",")


def sayi_oku(sozcukler: list) -> float:
    """Türkçe sayı sözcükleri ya da rakam: ["iki", "yüz", "on"] -> 210; ["1,5"] -> 1.5."""
    toplam, gordu = 0.0, False
    for w in sozcukler:
        t = _temiz(w)
        if not t:
            continue
        if re.fullmatch(r"\d+(,\d+)?", t):
            toplam += float(t.replace(",", "."))
        elif t in _SAYI:
            toplam += _SAYI[t]
        elif t.translate(_ASCII) in _SAYI_ASCII:  # "Iki" (katlanmış "İki") -> "ıki" -> "iki"
            toplam += _SAYI_ASCII[t.translate(_ASCII)]
        elif t.translate(_ASCII) == "yuz":
            toplam = (toplam or 1) * 100
        elif t.translate(_ASCII) in ("bucuk", "yarim"):
            toplam += 0.5
        else:
            raise CozumHatasi(f"sayı okunamadı: {sozcukler}")
        gordu = True
    if not gordu:
        raise CozumHatasi(f"sayı yok: {sozcukler}")
    return toplam


def birim_carpani(sozcukler: list) -> float:
    if not sozcukler:
        return 1
    t = katla(_temiz(" ".join(sozcukler)))
    for bas, carpan in _BIRIM:
        if t.startswith(bas):
            return carpan
    raise CozumHatasi(f"bilinmeyen birim: {sozcukler}")


def _yumusat(s: str) -> str:
    if s.endswith("nk"):
        return s[:-1] + "g"
    t = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}
    return s[:-1] + t[s[-1]] if s and s[-1] in t else s


def yalin(sozcuk: str, yerler) -> str:
    """Çekimli yer adını sözlükteki yalın biçime çevirir: "direğe" -> "direk".
    En uzun önek eşleşmesi; ASCII katlanmış yazımı da tanır."""
    t = _temiz(sozcuk)
    tk = katla(t)
    en_iyi = None
    for y in yerler:
        for g in {kucuk(y), _yumusat(kucuk(y))}:
            eslesti = t.startswith(g) or tk.startswith(katla(g))
            if eslesti and (en_iyi is None or len(y) > len(en_iyi)):
                en_iyi = y
    if en_iyi is None:
        raise CozumHatasi(f"yer adı sözlükte yok: {sozcuk}")
    return en_iyi


def _sayi_duzelt(x: float):
    x = round(x, 6)
    return int(x) if x == int(x) else x


def coz(sozcukler: list, etiketler: list, adim_siniflari: list, yerler) -> dict:
    if len(sozcukler) != len(etiketler):
        raise CozumHatasi("sözcük ve etiket sayısı farklı")
    if not adim_siniflari:
        raise CozumHatasi("adım yok")
    if adim_siniflari[0]["eylem"] == "REDDET":
        return {"tip": "reddet", "neden": adim_siniflari[0]["neden"]}
    # etiketleri adım ve alana göre topla
    gruplar: dict = {}
    for w, e in zip(sozcukler, etiketler, strict=True):
        if e == "O":
            continue
        no, alan = e.split(":", 1)
        gruplar.setdefault((int(no), alan), []).append(w)
    adimlar = []
    for k, sinif in enumerate(adim_siniflari, 1):
        eylem = sinif["eylem"]
        if eylem not in VARSAYILAN:
            raise CozumHatasi(f"bilinmeyen eylem: {eylem}")
        d = {"eylem": eylem, **VARSAYILAN[eylem]}
        if eylem == "HAREKET":
            d["yon"] = sinif["yon"]
        if eylem == "DON":
            d["goreli"] = sinif["goreli"]
            d["yon"] = sinif["donus_yonu"]
        for (no, alan), ws in gruplar.items():
            if no != k or alan.endswith(".birim"):
                continue
            if alan not in d:
                raise CozumHatasi(f"{eylem} için alan yok: {alan}")
            if alan == "hedef":
                d["hedef"] = yalin(ws[0], yerler)
            elif alan in SAYISAL:
                deger = sayi_oku(ws) * birim_carpani(gruplar.get((no, alan + ".birim"), []))
                d[alan] = _sayi_duzelt(deger)
            else:
                raise CozumHatasi(f"sözcükten okunmayan alan: {alan}")
        eksik = [a for a, v in d.items() if v == ZORUNLU]
        if eksik:
            raise CozumHatasi(f"{eylem} zorunlu alan eksik: {eksik}")
        adimlar.append(d)
    return {"tip": "plan", "adimlar": adimlar}


def adim_siniflari(altin: dict) -> list:
    """Altın plandan adım sınıfları (eğitim hedefi)."""
    if altin["tip"] == "reddet":
        return [{"eylem": "REDDET", "yon": None, "goreli": None, "donus_yonu": None,
                 "neden": altin["neden"]}]
    out = []
    for a in altin["adimlar"]:
        e = a["eylem"]
        out.append({"eylem": e, "yon": a["yon"] if e == "HAREKET" else None,
                    "goreli": a["goreli"] if e == "DON" else None,
                    "donus_yonu": a["yon"] if e == "DON" else None, "neden": None})
    return out
