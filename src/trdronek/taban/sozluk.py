"""Taban çizgilerinin ortak sözlüğü ve küçük biçimbilim yardımcıları.

Yer adı listesi, fiil gövdeleri ve sayı sözcükleri 01-veri.md'deki örneklerden ve genel
Türkçe bilgisinden elle yazıldı (üreticinin sözlüğüne bakılmadı).
Bütün eşleştirme ASCII'ye katlanmış küçük harfle yapılır: ı/i, ü/u, ö/o ayrımı kaybolur,
böylece ASCII yazılmış girdi de aynı yoldan geçer.
"""

from __future__ import annotations

import json
import re
import sys

_KATLA = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def katla(s: str) -> str:
    return kucuk(s).translate(_KATLA)


# Ünlü sınıfları (katlanmış): UA = a/e, UI = ı/i/u/ü -> i/u, UD = d/t
UA, UI, UD = "[ae]", "[iu]", "[dt]"

# --- Belirteçler ------------------------------------------------------------------

_BELIRTEC = re.compile(r"\d+(?:[.,]\d+)?[\w']*|[\w']+|[,;.!?]")


def belirtecler(metin: str):
    """[(özgün_küçük, katlanmış)] ; kesme işareti silinir (Kızılay'a -> kızılaya, 10'a -> 10a)."""
    cikti = []
    for t in _BELIRTEC.findall(metin):
        o = kucuk(t).replace("'", "").replace("’", "")
        cikti.append((o, o.translate(_KATLA)))
    return cikti


# --- Hâl eki ---------------------------------------------------------------------

_POSS = f"(?:s?{UI}n)?"  # 3. kişi iyelik + kaynaştırma n (yan-ı-n-a, arka-sı-n-a, kule-si-n-e)
_HAL = [
    ("yalin", re.compile(r"")),
    ("yonelme", re.compile(f"(?:{_POSS}|y)?{UA}")),
    ("bulunma", re.compile(f"{_POSS}{UD}{UA}")),
    ("ayrilma", re.compile(f"{_POSS}{UD}{UA}n")),
    ("belirtme", re.compile(f"(?:{_POSS}|y|s)?{UI}")),
    ("ilgi", re.compile(f"n?{UI}n")),
    ("bulunma", re.compile(f"{_POSS}{UD}{UA}ki")),
    ("vasita", re.compile(f"y?l{UA}")),
]


def hal(kalan: str):
    """Ad gövdesinden sonra kalan ek dizisinin hâlini döndürür; tanınmazsa None."""
    kalan = re.sub(f"^l{UA}r", "", kalan)  # çoğul
    for ad, desen in _HAL:
        if desen.fullmatch(kalan):
            return ad
    return None


# --- Yer adları ------------------------------------------------------------------

YERLER = [
    "bina", "kule", "direk", "ağaç", "köprü", "bahçe", "depo", "otopark", "park", "okul",
    "cami", "silo", "çatı", "hangar", "tarla", "göl", "havuz", "nehir", "dere", "baraj",
    "iskele", "liman", "tepe", "orman", "çit", "duvar", "kapı", "araba", "araç", "kamyon",
    "tekne", "gemi", "istasyon", "hastane", "stadyum", "saha", "meydan", "yol", "kavşak", "anten",
    "baca", "trafo", "çadır", "kulübe", "ahır", "sera", "fabrika", "şantiye", "vinç", "türbin",
    "panel", "platform", "pist", "durak", "bayrak", "kubbe", "minare", "kale", "çeşme", "heykel",
    "anıt", "market", "çiftlik", "ambar", "kümes", "otel", "kilise", "sınır", "hedef", "işaret",
    "kaya", "ev", "nokta",
]
# "ev" yalnız EVE_DON için ayrılmış (01-veri.md §1.1); yer olarak tanınır ama ayrı ele alınır.
_YUMUSA = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}


def _yer_gövdeleri():
    g = {}
    for y in YERLER:
        g[katla(y)] = y
        if y[-1] in _YUMUSA and len(y) > 3:
            g[katla(y[:-1] + _YUMUSA[y[-1]])] = y
    return sorted(g.items(), key=lambda x: -len(x[0]))


YER_GOVDE = _yer_gövdeleri()

ILISKI = {"yan": "yan", "ust": "ust", "uzer": "ust", "on": "on", "onu": "on", "arka": "arka",
          "etraf": "etraf", "cevre": "etraf", "ic": "ic", "alt": "alt", "kenar": "yan",
          "tepe": "ust", "yakin": "yan", "civar": "yan"}

DEIKTIK = {"ora", "sura", "bura", "orda", "surda", "burda", "oraya", "suraya", "buraya",
           "orada", "surada", "burada", "oradan", "buradan", "suradan"}


def yer_bul(k: str):
    """Katlanmış sözcük bir yer adıysa (kanonik_ad, hâl) döndürür."""
    for govde, ad in YER_GOVDE:
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h is not None:
                return ad, h
    return None


def iliski_bul(k: str):
    for govde in sorted(ILISKI, key=len, reverse=True):
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h in ("yonelme", "bulunma", "ayrilma", "belirtme"):
                return ILISKI[govde], h
    return None


# --- Sayılar ve birimler ---------------------------------------------------------

SAYI = {"sifir": 0, "bir": 1, "iki": 2, "uc": 3, "dort": 4, "dord": 4, "bes": 5, "alti": 6,
        "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40,
        "elli": 50, "altmis": 60, "yetmis": 70, "seksen": 80, "doksan": 90, "yuz": 100,
        "bin": 1000, "bucuk": 0.5, "yarim": 0.5, "ceyrek": 0.25}

BIRIM = {"metre": ("m", 1.0), "m": ("m", 1.0), "mt": ("m", 1.0), "metrelik": ("m", 1.0),
         "santim": ("m", 0.01), "santimetre": ("m", 0.01), "cm": ("m", 0.01),
         "kilometre": ("m", 1000.0), "km": ("m", 1000.0),
         "derece": ("derece", 1.0), "saniye": ("s", 1.0), "sn": ("s", 1.0), "san": ("s", 1.0),
         "dakika": ("s", 60.0), "dk": ("s", 60.0), "tane": ("adet", 1.0), "adet": ("adet", 1.0),
         "kare": ("adet", 1.0), "kez": ("adet", 1.0), "kere": ("adet", 1.0), "poz": ("adet", 1.0)}


def sayi_sozcugu(o: str, k: str):
    """(değer, hâl) ya da None. 'ön' / 'üç' gibi özgün yazımı farklı sözcükler ayıklanır."""
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(.*)", k)
    if m:
        h = hal(m.group(2))
        if h is None and m.group(2) in BIRIM:
            return float(m.group(1).replace(",", ".")), "yalin", m.group(2)
        return (float(m.group(1).replace(",", ".")), h, None) if h is not None else None
    for govde in sorted(SAYI, key=len, reverse=True):
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h is None:
                continue
            ozgun = o[:len(govde)]
            if govde == "on" and "ö" in ozgun:
                return None
            if govde == "uc" and "u" in ozgun:  # 'uç' fiili, 'üç' değil
                return None
            if govde == "alti" and h != "yalin":  # "altına" = alt+ı+n+a
                return None
            return SAYI[govde], h, None
    return None


def birim_bul(k: str):
    """(tür, çarpan, hâl) ya da None."""
    for govde in sorted(BIRIM, key=len, reverse=True):
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h is not None:
                return BIRIM[govde][0], BIRIM[govde][1], h
    return None


def sayi_birlestir(degerler):
    toplam, cur = 0.0, 0.0
    for v in degerler:
        if v == 100:
            cur = (cur or 1) * 100
        elif v == 1000:
            toplam += (cur or 1) * 1000
            cur = 0.0
        else:
            cur += v
    return toplam + cur


# --- Yön sözcükleri ----------------------------------------------------------------

YON = {"ileri": "ileri", "geri": "geri", "sol": "sol", "sag": "sag", "yukari": "yukari",
       "asagi": "asagi", "yukar": "yukari", "asag": "asagi"}


def yon_bul(k: str):
    for govde in sorted(YON, key=len, reverse=True):
        if k.startswith(govde) and hal(k[len(govde):]) in ("yalin", "yonelme", "ilgi"):
            if govde == "sol" and k.startswith("solu"):
                continue
            return YON[govde]
    return None


# --- Fiil gövdeleri ----------------------------------------------------------------

FIIL = {
    "in": "in", "indir": "in", "kon": "in",
    "kalk": "kalk", "havalan": "kalk",
    "yuksel": "yuksel", "cik": "cik", "cikar": "cik", "alcal": "alcal",
    "don": "don", "cevir": "cevir",
    "git": "git", "gid": "git", "uc": "git", "ilerle": "ilerle", "kay": "git", "gel": "gel",
    "var": "var", "yaklas": "yaklas", "uzaklas": "uzaklas", "acil": "uzaklas", "cekil": "uzaklas",
    "bekle": "bekle", "dur": "bekle", "kal": "bekle",
    "surdur": "devam",
    "cek": "cek", "fotografla": "fotografla", "goruntule": "fotografla",
    "bak": "bak", "izle": "bak", "odaklan": "bak", "yonel": "bak",
    "basla": "basla", "baslat": "basla", "durdur": "durdur", "bitir": "kapat", "kes": "kapat",
    "kapat": "kapat", "sonlandir": "kapat",
    "hizlan": "hiz", "yavasla": "hiz", "ayarla": "ayarla", "getir": "ayarla", "dusur": "ayarla",
    "et": "hafif", "ed": "hafif", "yap": "hafif", "al": "hafif",
}
FIIL_GOVDE = sorted(FIIL, key=len, reverse=True)


# --- Dosya G/Ç -------------------------------------------------------------------

def calistir(coz, argv=None):
    """Ortak komut satırı: GIRDI.jsonl (metin alanı) -> CIKTI.jsonl ({"id", "tahmin"})."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("kullanım: python -m trdronek.taban.<ad> GIRDI.jsonl CIKTI.jsonl", file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as f:
            ogeler = [json.loads(s) for s in f if s.strip()]
        with open(argv[1], "w", encoding="utf-8") as f:
            for o in ogeler:
                f.write(json.dumps({"id": o["id"], "tahmin": coz(o["metin"])}, ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError) as e:
        print(f"hata: {e}", file=sys.stderr)
        return 2
    print(f"{len(ogeler)} öğe -> {argv[1]}")
    return 0
