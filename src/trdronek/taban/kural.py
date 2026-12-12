"""Kural tabanlı çözümleyici: düzenli ifade + elle yazılmış ek soyucu.

Akış:
  1. Belirteçlere ayır, her belirteci sınıfla (yer adı + hâl, sayı, birim, yön, soru eki, fiil).
  2. Fiil = bilinen gövde + kalan ekin desen listesinden biriyle tam eşleşmesi (kip, olumsuzluk).
  3. Her fiilin argüman penceresi, önceki fiilden bu fiile kadar olan belirteçlerdir.
  4. Kip, olumsuzluk ve soru ekine göre fiilin rolü belirlenir; roller plana ya da REDDET'e birleşir.
Kural eşleşmezse REDDET(anlasilmadi).

Kullanım: PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural GIRDI.jsonl CIKTI.jsonl
"""

from __future__ import annotations

import re
import sys

from .sozluk import (
    BIRIM,
    DEIKTIK,
    FIIL,
    FIIL_GOVDE,
    UA,
    UD,
    UI,
    belirtecler,
    birim_bul,
    calistir,
    iliski_bul,
    sayi_birlestir,
    sayi_sozcugu,
    yer_bul,
    yon_bul,
)

# --- Fiil eki çözümlemesi ------------------------------------------------------------

Y = "y?"
P = f"(?:s{UI}n(?:{UI}z)?|y?{UI}[mz]|l{UA}r)?"  # kişi eki
K = f"(?:n|m|k|n{UI}z)?"  # koşul kişi eki

# (kip, olumsuz, desen). Sıra önemli değil: desenler tam eşleşir ve çakışmaz (çakışanlar aynı sonucu verir).
EK_DESEN = [(k, n, re.compile(d)) for k, n, d in [
    ("alim", False, f"{Y}{UA}l{UI}m"),
    ("alim", True, f"m{UA}y{UA}l{UI}m"),
    ("madan", False, f"m{UA}d{UA}n"),
    ("ince", False, f"{Y}{UI}nc{UA}"),
    ("ince", True, f"m{UA}y{UI}nc{UA}"),
    ("ince", False, f"{UD}{UI}kt{UA}n"),
    ("ince", False, f"{Y}{UI}p"),
    ("ince", True, f"m{UA}y{UI}p"),
    ("ince", False, f"{Y}{UA}r{UA}k"),
    ("abil", False, f"{Y}{UA}b{UI}l(?:{UI}r{P})?"),
    ("abil", True, f"{Y}{UA}m{UA}z{P}"),
    ("meli", False, f"m{UA}l{UI}{P}"),
    ("meli", True, f"m{UA}m{UA}l{UI}{P}"),
    ("emir", False, f"s{UA}n{UA}|s{UA}n{UI}z{UA}"),
    ("sin", False, f"s{UI}n(?:l{UA}r)?"),
    ("sin", True, f"m{UA}s{UI}n(?:l{UA}r)?"),
    ("se", False, f"(?:{UA}|{UI})?rs{UA}{K}|s{UA}{K}"),
    ("se", True, f"m{UA}s{UA}{K}|m{UA}zs{UA}{K}"),
    ("genis", False, f"(?:{UA}|{UI})?r{P}"),
    ("genis", True, f"m{UA}z{P}"),
    ("simdiki", False, f"{UI}?yor{P}"),
    ("simdiki", True, f"m{UI}yor{P}"),
    ("gecmis", False, f"{UD}{UI}(?:n|m|k|n{UI}z|l{UA}r)?"),
    ("gecmis", True, f"m{UA}{UD}{UI}(?:n|m|k|n{UI}z|l{UA}r)?"),
    ("gelecek", False, f"{Y}{UA}c{UA}k{P}"),
    ("gelecek", True, f"m{UA}y{UA}c{UA}k{P}"),
    ("emir", False, f"|{Y}{UI}n|{Y}{UI}n{UI}z"),
    ("emir", True, f"m{UA}|m{UA}y{UI}n|m{UA}y{UI}n{UI}z"),
]]

SORU_EKI = re.compile(f"m{UI}(?:s{UI}n(?:{UI}z)?|y{UI}[mz])?")


def ek_coz(kalan: str):
    """Fiil gövdesinden sonraki ek dizisi -> {"kip", "olumsuz", "soru"} ya da None."""
    for kip, olumsuz, desen in EK_DESEN:
        if desen.fullmatch(kalan):
            return {"kip": kip, "olumsuz": olumsuz, "soru": False}
    m = re.fullmatch(f"(.+?)({SORU_EKI.pattern})", kalan)  # bitişik yazılmış soru eki: "inermisin"
    if m:
        for kip, olumsuz, desen in EK_DESEN:
            if desen.fullmatch(m.group(1)) and kip in ("genis", "abil", "simdiki", "gecmis", "gelecek"):
                return {"kip": kip, "olumsuz": olumsuz, "soru": True}
    return None


def fiil_bul(o: str, k: str):
    for govde in FIIL_GOVDE:
        if k.startswith(govde):
            ek = ek_coz(k[len(govde):])
            if ek is None:
                continue
            if govde == "uc" and "ü" in o[:2]:
                continue
            return govde, FIIL[govde], ek
    return None


# --- Sözcük kümeleri ------------------------------------------------------------------

HAFIF = {"inis": "in", "kalkis": "kalk", "devam": "devam", "donus": "don", "hareket": "git",
         "kayit": "basla", "kayd": "basla", "takip": "KAPSAM", "rica": None, "ates": "KAPSAM",
         "tur": "KAPSAM", "daire": "KAPSAM"}
KAPSAM_ONEK = ("motor", "pervane", "disarm", "silahsiz", "tutucu", "kanca", "birak", "firlat",
               "isig", "isik", "far", "led", "zoom", "yakinlastir", "uzaklastir", "takip", "cember",
               "kilitle", "kamikaze", "carp", "kipine", "kipini", "moduna", "modunu", "alarm", "sonlandir")
FOTO_SOZ = ("fotograf", "foto", "resim", "resm")
VIDEO_SOZ = ("video", "kayit", "kayd", "cekim", "kamera")
HIZ_SOZ = ("hiz",)
IRTIFA_SOZ = ("irtifa", "yukseklig", "yukseklik")
EV_SOZ = ("kalkis", "baslangic")
AD_ONEK = FOTO_SOZ + VIDEO_SOZ + HIZ_SOZ + IRTIFA_SOZ
DOLGU = {"bakalim", "bakayim", "lutfen", "hadi", "haydi", "abi", "abla", "kardesim", "simdi", "hemen"}
DOLGU_SONRA = ("iyi", "olur", "guzel", "sevinirim", "memnun", "harika", "olacak")
YON_ACI = {"sag": "saat", "sol": "saat_tersi"}
PUSULA = {"kuzey": 0.0, "dogu": 90.0, "guney": 180.0, "bati": 270.0}


def _basla(k, onekler):
    return any(k.startswith(x) for x in onekler)


# --- Belirteç sınıflama ------------------------------------------------------------------

def sinifla(metin: str):
    ham = belirtecler(metin)
    out = []
    for i, (o, k) in enumerate(ham):
        t = {"o": o, "k": k, "tur": "diger"}
        if k in ",;.!?":
            t["tur"] = "nokta"
        elif SORU_EKI.fullmatch(k):
            t["tur"] = "soru"
        elif (k == "acil" and "ç" not in o) or k in DOLGU:
            t["tur"] = "dolgu"
        elif (y := yer_bul(k)) and not (y[0] == "kale" and k.startswith("kalk")):
            t.update(tur="yer", ad=y[0], hal=y[1])
            r = iliski_bul(k)
            if r and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
                # "kulenin tepesine" : tepe burada ilişki adı
                t.update(tur="iliski", hal=r[1])
        elif (r := iliski_bul(k)) and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
            t.update(tur="iliski", hal=r[1])
        elif (s := sayi_sozcugu(o, k)) and s[1] in ("yalin", "yonelme", "bulunma", "ayrilma"):
            if k in ("bir", "bi") and not _sayi_baglami(ham, i):
                t["tur"] = "dolgu"
            else:
                t.update(tur="sayi", deger=s[0], hal=s[1], birim_ek=s[2])
        elif (b := birim_bul(k)) and out and out[-1]["tur"] == "sayi":
            t.update(tur="birim", birim=b[0], carpan=b[1], hal=b[2])
        elif k in DEIKTIK or k.startswith(("ora", "bura", "sura")) and len(k) <= 7:
            t["tur"] = "deiktik"
        elif (yon := yon_bul(k)):
            t.update(tur="yon", yon=yon)
        elif k == "devam" and not (i + 1 < len(ham) and ham[i + 1][1].startswith(("et", "ed"))):
            t.update(tur="fiil", govde="devam", anahtar="devam", kip="emir", olumsuz=False, soru=False)
        elif (f := fiil_bul(o, k)) and not (_basla(k, AD_ONEK) and f[0] not in ("fotografla", "hizlan")):
            # "kaydı" kay+dı değil, kayıt adıdır; "hızı", "videoyu" da ad.
            t.update(tur="fiil", govde=f[0], anahtar=f[1], **f[2])
        out.append(t)
    # Hafif fiiller (et/yap/al): önceki ad eylemi belirler.
    for i, t in enumerate(out):
        if t["tur"] == "fiil" and t["anahtar"] == "hafif":
            onceki = out[i - 1]["k"] if i else ""
            hedef = next((v for ad, v in HAFIF.items() if onceki.startswith(ad)), "YOK")
            if hedef == "YOK" and any(_basla(x["k"], HIZ_SOZ + IRTIFA_SOZ) for x in out[:i]):
                hedef = "ayarla"  # "hızı beş metre yap", "irtifayı on metre yap"
            if hedef in ("YOK", None):
                t["tur"] = "diger"
            else:
                t["anahtar"] = hedef
    return out


def _sayi_baglami(ham, i):
    """'bir' sayı mı, belirsiz tanımlık mı? Ardından birim, sayı ya da fotoğraf sözcüğü gelirse sayı."""
    if i + 1 >= len(ham):
        return False
    k = ham[i + 1][1]
    return bool(birim_bul(k)) or k.startswith(("bucuk", "fotograf", "foto", "resim", "kare", "tane"))


# --- Argüman penceresi ---------------------------------------------------------------------

def pencere(toks):
    """Bir fiilin argüman belirteçlerinden özet çıkarır."""
    ozet = {"yerler": [], "sayilar": [], "yonler": [], "deiktik": False, "foto": False,
            "video": False, "hiz": False, "irtifa": False, "ev": False, "her": False, "ara": False,
            "saat_yon": None, "pusula": None, "km_saat": False, "kapsam": False}
    i = 0
    while i < len(toks):
        t = toks[i]
        k = t["k"]
        if t["tur"] == "yer":
            hal = t["hal"]
            if i + 1 < len(toks) and toks[i + 1]["tur"] == "iliski":
                hal = toks[i + 1]["hal"]
            if t["ad"] == "ev":
                ozet["ev"] = ozet["ev"] or hal in ("yonelme", "yalin")
            elif t["ad"] == "nokta" and i and _basla(toks[i - 1]["k"], EV_SOZ):
                ozet["ev"] = True
            else:
                ozet["yerler"].append((t["ad"], hal))
        elif t["tur"] == "sayi":
            degerler, hal, j = [], t["hal"], i
            while j < len(toks) and toks[j]["tur"] == "sayi":
                degerler.append(toks[j]["deger"])
                hal = toks[j]["hal"]
                j += 1
            v = sayi_birlestir(degerler)
            birim, carpan = None, 1.0
            if toks[j - 1].get("birim_ek"):
                birim, carpan = BIRIM[toks[j - 1]["birim_ek"]]
            if j < len(toks) and toks[j]["tur"] == "birim":
                birim, carpan, hal = toks[j]["birim"], toks[j]["carpan"], toks[j]["hal"]
                j += 1
            if birim == "s" and j < len(toks) and toks[j]["k"] in ("bir", "bi"):
                j += 1  # "beş saniyede bir"
            ozet["sayilar"].append({"v": v * carpan, "birim": birim, "hal": hal, "ham": v,
                                    "km": carpan == 1000.0})
            i = j
            continue
        elif t["tur"] == "yon":
            ozet["yonler"].append(t["yon"])
        elif t["tur"] == "deiktik":
            ozet["deiktik"] = k
        else:
            if _basla(k, FOTO_SOZ):
                ozet["foto"] = True
            if _basla(k, VIDEO_SOZ):
                ozet["video"] = True
            if _basla(k, HIZ_SOZ):
                ozet["hiz"] = True
            if _basla(k, IRTIFA_SOZ):
                ozet["irtifa"] = True
            if k == "her":
                ozet["her"] = True
            if k.startswith(("arayla", "aralikla", "aralik")):
                ozet["ara"] = True
            if k.startswith("saat"):
                ozet["km_saat"] = True
                ozet["saat_yon"] = ozet["saat_yon"] or "saat"
            if k.startswith(("ters",)) and ozet["saat_yon"]:
                ozet["saat_yon"] = "saat_tersi"
            for p, aci in PUSULA.items():
                if k.startswith(p) and k[len(p):] in ("ya", "ye", "a", "e"):
                    ozet["pusula"] = aci
            if _basla(k, KAPSAM_ONEK) or k in ("yuk", "yuku", "yukunu"):
                ozet["kapsam"] = True
        i += 1
    return ozet


# --- Eylem kurucuları ----------------------------------------------------------------------

def _sayi(oz, birim=None, hal=None, haric_hal=None):
    for s in oz["sayilar"]:
        if birim is not None and s["birim"] != birim:
            continue
        if hal is not None and s["hal"] != hal:
            continue
        if haric_hal is not None and s["hal"] == haric_hal:
            continue
        return s
    return None


def _yer(oz, *haller):
    for ad, h in oz["yerler"]:
        if h in haller:
            return ad
    return None


EKSIK = ("RET", "eksik_arguman")
ANLASILMADI = ("RET", "anlasilmadi")
KAPSAM = ("RET", "kapsam_disi")


def _dikey(oz, yon):
    """çık / yüksel / alçal / in + sayı: göreli HAREKET ya da mutlak IRTIFA."""
    s = _sayi(oz, "m") or (_sayi(oz, None) if oz["irtifa"] else None)
    if s is None:
        return None
    if s["hal"] == "yonelme" or oz["irtifa"]:
        return [{"eylem": "IRTIFA", "irtifa_m": s["v"]}]
    return [{"eylem": "HAREKET", "yon": yon, "mesafe_m": s["v"]}]


def _hiz(oz):
    s = _sayi(oz, "m") or _sayi(oz, None)
    if s is None:
        return EKSIK
    v = s["ham"] * 1000 / 3600 if (s["km"] and oz["km_saat"]) else s["ham"]
    return [{"eylem": "HIZ", "hiz_mps": round(v, 3)}]


def _foto(oz):
    adet, aralik = 1, None
    for s in oz["sayilar"]:
        if s["birim"] == "s" and (s["hal"] == "bulunma" or oz["her"] or oz["ara"]):
            aralik = s["v"]
        elif s["birim"] in (None, "adet"):
            adet = int(s["v"]) if float(s["v"]).is_integer() else s["v"]
    adimlar = []
    if (y := _yer(oz, "belirtme", "ilgi", "yonelme")):
        adimlar.append({"eylem": "HEDEFE_BAK", "hedef": y})
    elif (y := _yer(oz, "ayrilma", "bulunma")):
        adimlar.append({"eylem": "YAKLAS", "hedef": y, "mesafe_m": None})
    adimlar.append({"eylem": "FOTO", "adet": adet, "aralik_s": aralik})
    return adimlar


def eylem_kur(anahtar, oz):
    """Fiil anahtarı + pencere özeti -> adım listesi ya da ("RET", neden)."""
    if oz["kapsam"] or anahtar == "KAPSAM":
        return KAPSAM
    if oz["hiz"] and anahtar in ("git", "ilerle", "cik", "ayarla", "hiz", "alcal", "hafif"):
        return _hiz(oz)
    if anahtar == "hiz":
        return _hiz(oz)
    if anahtar == "kalk":
        s = _sayi(oz, "m") or _sayi(oz, None)
        return [{"eylem": "KALK", "irtifa_m": s["v"] if s else 10}]
    if anahtar == "in":
        if (d := _dikey(oz, "asagi")):
            return d
        if (y := _yer(oz, "yonelme", "bulunma")):
            return [{"eylem": "IN", "hedef": y}]
        if oz["deiktik"] and not oz["deiktik"].startswith("bura"):
            return EKSIK  # "oraya in": nereye olduğu metinde yok
        return [{"eylem": "IN", "hedef": None}]
    if anahtar in ("yuksel", "cik", "alcal"):
        yon = "asagi" if anahtar == "alcal" else "yukari"
        if (d := _dikey(oz, yon)):
            return d
        if anahtar == "yuksel" and not oz["sayilar"]:
            return [{"eylem": "KALK", "irtifa_m": 10}]
        return EKSIK
    if anahtar == "ayarla":
        if oz["hiz"]:
            return _hiz(oz)
        if oz["irtifa"] and (s := _sayi(oz)):
            return [{"eylem": "IRTIFA", "irtifa_m": s["v"]}]
        return ANLASILMADI
    if anahtar in ("don", "cevir"):
        if oz["ev"] or "geri" in oz["yonler"]:
            return [{"eylem": "EVE_DON"}] if anahtar == "don" else EKSIK
        if (y := _yer(oz, "yonelme")):
            return [{"eylem": "HEDEFE_BAK", "hedef": y}]
        s = _sayi(oz, "derece") or _sayi(oz, None)
        if s is None:
            if oz["pusula"] is not None:
                return [{"eylem": "DON", "aci_derece": oz["pusula"], "goreli": False, "yon": None}]
            return EKSIK
        if s["hal"] == "yonelme":
            return [{"eylem": "DON", "aci_derece": s["v"], "goreli": False, "yon": None}]
        yon = oz["saat_yon"] or next((YON_ACI[y] for y in oz["yonler"] if y in YON_ACI), None)
        if yon is None:
            return EKSIK
        return [{"eylem": "DON", "aci_derece": s["v"], "goreli": True, "yon": yon}]
    if anahtar in ("git", "ilerle", "gel", "var", "yaklas"):
        mesafe = _sayi(oz, "m", haric_hal="yonelme")
        if oz["ev"] and anahtar in ("git", "gel"):
            return [{"eylem": "EVE_DON"}]
        if anahtar == "gel" and "geri" in oz["yonler"]:
            return [{"eylem": "EVE_DON"}]
        if (y := _yer(oz, "yonelme")):
            return [{"eylem": "YAKLAS", "hedef": y, "mesafe_m": mesafe["v"] if mesafe else None}]
        if anahtar in ("git", "ilerle") and (y := _yer(oz, "ayrilma")):
            return [{"eylem": "UZAKLAS", "hedef": y, "mesafe_m": mesafe["v"] if mesafe else 20}]
        yonler = [y for y in oz["yonler"] if y in ("ileri", "geri", "sol", "sag", "yukari", "asagi")]
        if anahtar == "ilerle" and not yonler:
            yonler = ["ileri"]
        if yonler and anahtar in ("git", "ilerle"):
            if mesafe is None:
                return EKSIK
            return [{"eylem": "HAREKET", "yon": yonler[0], "mesafe_m": mesafe["v"]}]
        return EKSIK
    if anahtar == "uzaklas":
        mesafe = _sayi(oz, "m")
        if (y := _yer(oz, "ayrilma")):
            return [{"eylem": "UZAKLAS", "hedef": y, "mesafe_m": mesafe["v"] if mesafe else 20}]
        if mesafe and "geri" in oz["yonler"]:
            return [{"eylem": "HAREKET", "yon": "geri", "mesafe_m": mesafe["v"]}]
        return EKSIK
    if anahtar == "bekle":
        s = _sayi(oz, "s")
        bekle = {"eylem": "BEKLE", "sure_s": s["v"] if s else None}
        if (y := _yer(oz, "bulunma")):
            return [{"eylem": "YAKLAS", "hedef": y, "mesafe_m": None}, bekle]
        return [bekle]
    if anahtar == "devam":
        return [{"eylem": "DEVAM"}]
    if anahtar == "cek":
        if oz["video"] and not oz["foto"]:
            return [{"eylem": "VIDEO_BASLAT"}]
        if oz["foto"]:
            return _foto(oz)
        return ANLASILMADI
    if anahtar == "fotografla":
        return _foto(oz)
    if anahtar == "bak":
        if (y := _yer(oz, "yonelme", "belirtme")):
            return [{"eylem": "HEDEFE_BAK", "hedef": y}]
        return EKSIK
    if anahtar == "basla":
        return [{"eylem": "VIDEO_BASLAT"}] if oz["video"] or oz["foto"] is False else ANLASILMADI
    if anahtar in ("durdur", "kapat"):
        if oz["video"]:
            return [{"eylem": "VIDEO_DURDUR"}]
        # "durdur" tek başına dur demektir; "kapat", "bitir", "sonlandır" (motor, uçuş) kapsam dışı
        return [{"eylem": "BEKLE", "sure_s": None}] if anahtar == "durdur" else KAPSAM
    return ANLASILMADI


# --- Rol ve birleştirme ----------------------------------------------------------------------

_KOSUL = re.compile(f".{{2,}}(?:(?:{UA}|{UI})?r|m{UA}z|{UD}{UI}y)s{UA}{K}")


def _sonraki(toks, i):
    j = i + 1
    while j < len(toks) and toks[j]["tur"] == "nokta" and toks[j]["k"] != "?":
        j += 1
    return toks[j] if j < len(toks) else None


def rol(toks, i, soru_isareti):
    t = toks[i]
    sonra = _sonraki(toks, i)
    soru = t["soru"] or (sonra is not None and sonra["tur"] == "soru")
    kip, olumsuz = t["kip"], t["olumsuz"]
    if not soru and soru_isareti and kip in ("simdiki", "gecmis", "gelecek"):
        soru = True
    if soru:
        if kip in ("genis", "abil"):
            return "poz"
        if kip in ("simdiki", "gecmis", "gelecek"):
            return "soru"
        if kip in ("alim", "sin", "se", "meli", "emir"):
            return "teyit"
        return "soru"
    if kip == "madan":
        return "once" if sonra is not None and sonra["k"] in ("once",) else "atla"
    if kip == "se":
        devam = [x["k"] for x in toks[i + 1:i + 3]]
        if not any(d in DOLGU_SONRA for d in devam):
            return "kosul"
    if kip in ("simdiki", "gecmis"):
        return "bilgi"
    return "neg" if olumsuz else "poz"


def coz(metin: str) -> dict:
    toks = sinifla(metin)
    soru_isareti = any(t["k"] == "?" for t in toks)
    kosul = any(
        t["tur"] != "fiil" and (t["k"] == "eger" or (_KOSUL.fullmatch(t["k"]) and not t["k"].startswith("ister")
                                                     and not any(x["k"] in DOLGU_SONRA for x in toks[i + 1:i + 3])))
        for i, t in enumerate(toks))
    if any(t["tur"] == "diger" and (_basla(t["k"], KAPSAM_ONEK) or t["k"] in ("yuku", "yukunu"))
           for t in toks):
        return {"tip": "reddet", "neden": "kapsam_disi"}

    fiiller = [i for i, t in enumerate(toks) if t["tur"] == "fiil"]
    if not fiiller:
        return {"tip": "reddet", "neden": "kapsam_disi" if kosul else "anlasilmadi"}

    roller = []
    bas = 0
    for i in fiiller:
        oz = pencere(toks[bas:i])
        bas = i + 1
        r = rol(toks, i, soru_isareti)
        roller.append((r, toks[i]["anahtar"], eylem_kur(toks[i]["anahtar"], oz)))

    adlar = [r for r, _, _ in roller]
    if kosul or "kosul" in adlar or any(s == KAPSAM for r, _, s in roller if r == "poz"):
        return {"tip": "reddet", "neden": "kapsam_disi"}
    if "soru" in adlar:
        return {"tip": "reddet", "neden": "soru"}
    if "teyit" in adlar:
        return {"tip": "reddet", "neden": "teyit"}
    poz = {a for r, a, _ in roller if r == "poz"}
    neg = {a for r, a, _ in roller if r == "neg"}
    if poz & neg:
        return {"tip": "reddet", "neden": "celiski"}

    plan, bekleyen = [], []
    for r, _, s in roller:
        if r not in ("poz", "once"):
            continue
        if isinstance(s, tuple):
            return {"tip": "reddet", "neden": s[1]}
        if r == "once":
            bekleyen.extend(s)
            continue
        plan.extend(s)
        plan.extend(bekleyen)
        bekleyen = []
    plan.extend(bekleyen)
    if not plan:
        if neg:
            return {"tip": "plan", "adimlar": [{"eylem": "BEKLE", "sure_s": None}]}
        return {"tip": "reddet", "neden": "anlasilmadi"}
    return {"tip": "plan", "adimlar": plan[:3]}


if __name__ == "__main__":
    sys.exit(calistir(coz))
