"""Şablon üretici: anlamsal çerçeve -> altın plan + yüzey cümlesi (01-veri.md §1.4).

Kullanım:
  python -m trdronek.uret --cikis veri/pilot --tohum 20261209 --cift 2000

Şablon = kalıp × biçim (önek/sonek). Bölme §1.5'e göre:
  - her şablon tek bölümde (her kalıbın biçimleri 70/10/20 dağıtılır),
  - yer adları bölümler arasında ayrık (70/10/20),
  - her eylemin en az bir eşanlamlısı yalnız testte.
"""
import argparse
import json
import random
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import cekim as c
from .sema import adim, plan, reddet

BOLUMLER = ("egitim", "gelistirme", "test")
ORANLAR = {"egitim": 0.7, "gelistirme": 0.1, "test": 0.2}
KATEGORILER = ("olumsuzluk", "hal", "kip", "zaman_kosul", "soru", "sayi_olcu")
DENETIM_ORANI = 0.1

# ---------------------------------------------------------------- sözcükler

YERLER = [
    "bina", "kule", "direk", "ağaç", "köprü", "bahçe", "depo", "otopark", "park",
    "okul", "cami", "silo", "çatı", "hangar", "liman", "iskele", "çiftlik", "ambar",
    "tarla", "çeşme", "anten", "baca", "kavşak", "köşk", "stadyum", "hastane",
    "istasyon", "sokak", "durak", "tank", "konak", "kulübe", "pist", "rampa",
    "havuz", "kaya", "tepe", "sera", "fabrika", "şantiye", "vinç", "terminal",
    "santral", "anıt", "çadır", "pazar", "mezarlık", "ahır", "kümes", "ırmak",
    "minare", "kayık", "tabela", "trafo", "kapı", "çit", "kamyon", "otobüs",
]

# eylem -> (ortak eşanlamlılar, yalnız testte görülenler)
ESANLAM = {
    "IN": (["in", "iniş yap"], ["yere kon"]),
    "IN_YER": (["in", "iniş yap"], ["kon"]),
    "KALK": (["kalk"], ["havalan"]),
    "EVE_DON": (["eve dön", "eve geri dön"], ["kalkış noktasına dön"]),
    "YAKLAS": (["yaklaş", "git"], ["uç"]),
    "UZAKLAS": (["uzaklaş"], ["geri çekil"]),
    "FOTO": (["fotoğraf çek"], ["resim çek"]),
    "BEKLE": (["bekle"], ["dur"]),
    "DEVAM": (["devam et"], ["göreve devam et"]),
    "VIDEO_BASLAT": (["video kaydını başlat", "kaydı başlat"], ["video çekmeye başla"]),
    "VIDEO_DURDUR": (["video kaydını durdur", "kaydı durdur"], ["kaydı kes"]),
    "HEDEFE_BAK": (["bak"], []),
    "yukari": (["yüksel", "çık"], ["tırman"]),
    "asagi": (["alçal"], []),
    "ileri": (["ileri git"], ["ilerle"]),
    "geri": (["geri git"], ["geri gel"]),
    "sol": (["sola git"], ["sola kay"]),
    "sag": (["sağa git"], ["sağa kay"]),
}
TEST_ESANLAM = {k: v[1] for k, v in ESANLAM.items()}

# İniş hedefi olabilecek yerler (vinç, çit, anten gibi yerlere iniş seçilmez).
INILEBILIR = {"bahçe", "otopark", "park", "çatı", "tarla", "stadyum", "pist", "rampa",
              "tepe", "iskele", "sokak", "pazar", "kaya", "şantiye", "çiftlik", "liman",
              "okul", "kamyon"}

OZNELER = ["dron", "araç", "hava aracı"]
DURUMLAR = [("rüzgâr", "art"), ("batarya", "azal"), ("hava", "karar"),
            ("yağmur", "başla"), ("sinyal", "zayıfla"), ("görüş", "azal")]
KRITIK_EYLEM = {"IN", "KALK", "EVE_DON", "YAKLAS"}


@dataclass
class Baglam:
    rng: random.Random
    bolum: str
    yerler: list

    def es(self, anahtar: str) -> str:
        ortak, testte = ESANLAM[anahtar]
        if self.bolum == "test" and testte and self.rng.random() < 0.4:
            return self.rng.choice(testte)
        return self.rng.choice(ortak)

    def yer(self) -> str:
        return self.rng.choice(self.yerler)

    def inis_yeri(self) -> str:
        return self.rng.choice([y for y in self.yerler if y in INILEBILIR])

    def sayi(self, n) -> tuple:
        """(yazılış, biçim): sözcük ya da rakam."""
        if self.rng.random() < 0.5:
            return c.sayi_sozcuk(n), "sozcuk"
        return c.sayi_rakam(n), "rakam"


# ---------------------------------------------------------------- etiket işaretleri
# ISARETLE açıkken argüman taşıyan parçalar görünmez işaretlerle sarılır:
#   \x01<indis>\x02<metin>\x03 ; indis _ISARETLER listesine bakar: (tür, değer)
# tür: "hedef" (değer: yer adı), "sayi" ya da "birim" (değer: alanın altındaki sayısal değeri).
# İşaretler rastgele sayı üretecini kullanmaz; kapalıyken metin birebir aynıdır.
ISARETLE = False
_ISARETLER: list = []


def isaret(tur: str, deger, metin: str) -> str:
    if not ISARETLE:
        return metin
    _ISARETLER.append((tur, deger))
    return f"\x01{len(_ISARETLER) - 1}\x02{metin}\x03"


def sade(metin: str) -> str:
    """İşaretleri siler."""
    if "\x01" not in metin:
        return metin
    return re.sub(r"\x01\d+\x02", "", metin).replace("\x03", "")


def _durum(havada: bool, irtifa: float = 15) -> dict:
    return {"havada": havada, "irtifa_m": irtifa if havada else 0}


# Ortak yardımcı: çekilecek bir eylem ifadesi seç.
# Döner: on (fiilden önceki sözcükler), fiil, adımlar, kritik, havada, sözcükler
def eylem_ifadesi(b: Baglam, izinli=("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO", "YUKSEL")):
    tur = b.rng.choice(izinli)
    if tur == "IN":
        f = b.es("IN")
        return "", f, [adim("IN")], True, True, {"fiil": f}
    if tur == "IN_YER":
        y, f = b.inis_yeri(), b.es("IN_YER")
        return isaret("hedef", y, c.hal(y, "yonelme")) + " ", f, [adim("IN", hedef=y)], True, True, {"hedef": y, "fiil": f}
    if tur == "KALK":
        f = b.es("KALK")
        return "", f, [adim("KALK")], True, False, {"fiil": f}
    if tur == "EVE_DON":
        f = b.es("EVE_DON")
        return "", f, [adim("EVE_DON")], True, True, {"fiil": f}
    if tur == "YAKLAS":
        y, f = b.yer(), b.es("YAKLAS")
        return isaret("hedef", y, c.hal(y, "yonelme")) + " ", f, [adim("YAKLAS", hedef=y)], True, True, {"hedef": y, "fiil": f}
    if tur == "FOTO":
        f = b.es("FOTO")
        return "", f, [adim("FOTO")], False, True, {"fiil": f}
    if tur == "YUKSEL":
        n = b.rng.choice([2, 3, 5, 10, 15, 20])
        s, bic = b.sayi(n)
        f = b.es("yukari")
        return f"{isaret('sayi', n, s)} {isaret('birim', n, 'metre')} ", f, [adim("HAREKET", yon="yukari", mesafe_m=n)], False, True, \
            {"fiil": f, "sayi_bicimi": bic}
    raise ValueError(tur)


def cift(a, b_, alt_a, alt_b, *, alt, fark, ayrim, kritik, zorluk, sozcukler, havada,
         irtifa=15, nokta=(".", "."), denetim=False):
    return {"a": a, "b": b_, "altin_a": alt_a, "altin_b": alt_b, "alt_kategori": alt,
            "fark_turu": fark, "ayrim_eki": {"a": ayrim[0], "b": ayrim[1]},
            "guvenlik_kritik": kritik, "zorluk": zorluk, "sozcukler": sozcukler,
            "baslangic": _durum(havada, irtifa), "nokta": nokta, "denetim": denetim}


def _bekle():
    return plan(adim("BEKLE"))


# ---------------------------------------------------------------- olumsuzluk

def o_tek(b):
    e = b.rng.choice(["IN", "KALK", "EVE_DON", "FOTO", "DEVAM", "VIDEO_BASLAT", "VIDEO_DURDUR"])
    f = b.es(e)
    return cift(f, c.olumsuz(f), plan(adim(e)), _bekle(), alt="emir_olumsuz", fark="tek_ek",
                ayrim=("Ø", "-mA"), kritik=e in KRITIK_EYLEM, zorluk=1,
                sozcukler={"fiil": f}, havada=e != "KALK")


def o_yer(b):
    e = b.rng.choice(["YAKLAS", "IN", "HEDEFE_BAK", "UZAKLAS"])
    y = b.inis_yeri() if e == "IN" else b.yer()
    f = b.es("IN_YER" if e == "IN" else e)
    hal_adi = "ayrilma" if e == "UZAKLAS" else "yonelme"
    on = isaret("hedef", y, c.hal(y, hal_adi)) + " "
    altin = plan(adim(e, hedef=y))
    return cift(on + f, on + c.olumsuz(f), altin, _bekle(), alt="emir_olumsuz_yer",
                fark="tek_ek", ayrim=("Ø", "-mA"), kritik=e in ("YAKLAS", "IN"), zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True)


def o_sayi(b):
    yon = b.rng.choice(["yukari", "asagi", "ileri"])
    n = b.rng.choice([2, 3, 4, 5, 8, 10, 12, 15])
    s, bic = b.sayi(n)
    f = b.es(yon)
    on = f"{isaret('sayi', n, s)} {isaret('birim', n, 'metre')} "
    return cift(on + f, on + c.olumsuz(f), plan(adim("HAREKET", yon=yon, mesafe_m=n)), _bekle(),
                alt="emir_olumsuz_sayi", fark="tek_ek", ayrim=("Ø", "-mA"),
                kritik=yon in ("asagi", "ileri"), zorluk=2,
                sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)


def o_kapsam(b):
    secenek = ["IN", "EVE_DON", "FOTO", "BEKLE", "YAKLAS"]
    x, z = b.rng.sample(secenek, 2)
    y = b.yer()

    def ifade(e):
        f = b.es(e)
        on = isaret("hedef", y, c.hal(y, "yonelme")) + " " if e == "YAKLAS" else ""
        alt = adim(e, hedef=y) if e == "YAKLAS" else adim(e)
        return on, f, alt

    on1, f1, a1 = ifade(x)
    on2, f2, a2 = ifade(z)
    a = f"{on1}{c.olumsuz(f1)}, {on2}{f2}"
    b_ = f"{on1}{f1}, {on2}{c.olumsuz(f2)}"
    soz = {"fiil": f"{f1}|{f2}"}
    if "YAKLAS" in (x, z):
        soz["hedef"] = y
    return cift(a, b_, plan(a2), plan(a1), alt="olumsuzluk_kapsami", fark="kapsam",
                ayrim=("-mA (1. yüklem)", "-mA (2. yüklem)"),
                kritik=bool({x, z} & KRITIK_EYLEM), zorluk=3, sozcukler=soz, havada=True)


def o_den_gelecek(b):
    on, f, _, _, havada, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(on + c.olumsuz(f), on + c.gelecek_olumsuz(f), _bekle(), _bekle(),
                alt="olumsuz_emir_gelecek", fark="tek_ek", ayrim=("-mA", "-mA-(y)AcAk-sIn"),
                kritik=False, zorluk=2, sozcukler=soz, havada=havada, denetim=True)


# ---------------------------------------------------------------- hal

def h_yak_uz(b):
    y = b.yer()
    mesafe = b.rng.choice([None, None, 5, 10, 15, 20, 30])
    soz = {"hedef": y}
    if mesafe:
        s, soz["sayi_bicimi"] = b.sayi(mesafe)
        orta = f" {isaret('sayi', mesafe, s)} {isaret('birim', mesafe, 'metre')}"
        fy = "yaklaş"
    else:
        orta = ""
        fy = b.es("YAKLAS")
    fu = b.es("UZAKLAS")
    soz["fiil"] = f"{fy}|{fu}"
    a = f"{isaret('hedef', y, c.hal(y, 'yonelme'))}{orta} {fy}"
    b_ = f"{isaret('hedef', y, c.hal(y, 'ayrilma'))}{orta} {fu}"
    alt_b = adim("UZAKLAS", hedef=y, mesafe_m=mesafe) if mesafe else adim("UZAKLAS", hedef=y)
    return cift(a, b_, plan(adim("YAKLAS", hedef=y, mesafe_m=mesafe)), plan(alt_b),
                alt="yonelme_ayrilma", fark="ek_yuklem", ayrim=("-(y)A", "-DAn"),
                kritik=True, zorluk=2, sozcukler=soz, havada=True)


def h_konum(b):
    y = b.yer()
    konum = b.rng.choice(["yan", "ön", "üst", "yan"])
    k = c.iyelik3(konum)
    fb, fu = b.es("BEKLE"), b.es("UZAKLAS")
    t = isaret("hedef", y, c.hal(y, "tamlayan"))
    a = f"{t} {c.hal(k, 'bulunma', iyelikli=True)} {fb}"
    b_ = f"{t} {c.hal(k, 'ayrilma', iyelikli=True)} {fu}"
    return cift(a, b_, plan(adim("YAKLAS", hedef=y), adim("BEKLE")),
                plan(adim("UZAKLAS", hedef=y)), alt="bulunma_ayrilma", fark="ek_yuklem",
                ayrim=("-(n)DA", "-(n)DAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"{fb}|{fu}", "konum": konum}, havada=True)


def h_bel_ayr(b):
    y = b.yer()
    return cift(f"{isaret('hedef', y, c.hal(y, 'belirtme'))} fotoğrafla",
                f"{isaret('hedef', y, c.hal(y, 'ayrilma'))} fotoğrafla",
                plan(adim("HEDEFE_BAK", hedef=y), adim("FOTO")),
                plan(adim("YAKLAS", hedef=y), adim("FOTO")),
                alt="belirtme_ayrilma", fark="tek_ek", ayrim=("-(y)I", "-DAn"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "fotoğrafla"}, havada=True)


def h_den_inis(b):
    y = b.inis_yeri()
    f = "kon" if b.bolum == "test" and b.rng.random() < 0.3 else "iniş yap"
    alt = plan(adim("IN", hedef=y))
    return cift(f"{isaret('hedef', y, c.hal(y, 'yonelme'))} {f}",
                f"{isaret('hedef', y, c.hal(y, 'bulunma'))} {f}", alt, alt,
                alt="yonelme_bulunma", fark="tek_ek", ayrim=("-(y)A", "-DA"), kritik=False,
                zorluk=2, sozcukler={"hedef": y, "fiil": f}, havada=True, denetim=True)


def h_den_foto(b):
    y = b.yer()
    alt = plan(adim("HEDEFE_BAK", hedef=y), adim("FOTO"))
    foto = c.hal(c.iyelik3("fotoğraf"), "belirtme", iyelikli=True)
    return cift(f"{isaret('hedef', y, c.hal(y, 'belirtme'))} fotoğrafla",
                f"{isaret('hedef', y, c.hal(y, 'tamlayan'))} {foto} çek", alt, alt,
                alt="belirtme_tamlayan", fark="ek_yuklem", ayrim=("-(y)I", "-(n)In"),
                kritik=False, zorluk=2, sozcukler={"hedef": y, "fiil": "fotoğrafla|fotoğraf çek"},
                havada=True, denetim=True)


# ---------------------------------------------------------------- kip

def _kip(b, fa, fb, alt, ayrim, ozne=False, denetim=False):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(b)
    bas = ""
    if ozne:
        o = b.rng.choice(OZNELER)
        soz["ozne"] = o
        bas = o + " "
    alt_b = plan(*adimlar) if denetim else _bekle()
    return cift(bas + on + fa(f), bas + on + fb(f), plan(*adimlar), alt_b, alt=alt,
                fark="tek_ek", ayrim=ayrim, kritik=kritik and not denetim,
                zorluk=2 if on else 1, sozcukler=soz, havada=havada, denetim=denetim)


def k_yeter(b):
    return _kip(b, c.yeterlilik, c.yetersizlik, "yeterlilik", ("-(y)Abil", "-(y)AmA"))


def k_gerek(b):
    return _kip(b, c.gereklilik, lambda f: c.gereklilik(f, olumsuz_mu=True), "gereklilik",
                ("-mAlI", "-mA-mAlI"))


def k_istek3(b):
    return _kip(b, c.istek3, lambda f: c.istek3(f, olumsuz_mu=True), "istek_3kisi",
                ("-sIn", "-mA-sIn"), ozne=True)


def k_gerek3(b):
    return _kip(b, lambda f: c.gereklilik(f, "o"),
                lambda f: c.gereklilik(f, "o", olumsuz_mu=True), "gereklilik_3kisi",
                ("-mAlI", "-mA-mAlI"), ozne=True)


def k_den(b):
    return _kip(b, c.yeterlilik, c.gereklilik, "yeterlilik_gereklilik",
                ("-(y)Abil", "-mAlI"), denetim=True)


# ---------------------------------------------------------------- zaman ve koşul

def _ikinci(b):
    e = b.rng.choice(["FOTO", "VIDEO_BASLAT", "FOTO"])
    f = b.es(e)
    return f, adim(e)


def z_ince(b):
    e1 = b.rng.choice(["IN", "KALK"])
    f1 = b.es(e1)
    f2, a2 = _ikinci(b)
    return cift(f"{c.ince(f1)} {f2}", f"{c.meden(f1)} {f2}", plan(adim(e1), a2), plan(a2),
                alt="ince_meden", fark="tek_ek", ayrim=("-(y)IncA", "-mAdAn"), kritik=True,
                zorluk=3, sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


def z_var(b):
    y = b.yer()
    e2 = b.rng.choice(["IN", "BEKLE", "FOTO"])
    f2 = "in" if e2 == "IN" else b.es(e2)
    on = isaret("hedef", y, c.hal(y, "yonelme"))
    return cift(f"{on} {c.ince('var')} {f2}", f"{on} {c.meden('var')} {f2}",
                plan(adim("YAKLAS", hedef=y), adim(e2)), plan(adim(e2)),
                alt="ince_meden_yer", fark="tek_ek", ayrim=("-(y)IncA", "-mAdAn"),
                kritik=e2 == "IN", zorluk=3, sozcukler={"hedef": y, "fiil": f"var|{f2}"},
                havada=True)


def z_se(b):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(
        b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(on + c.dilek(f), on + c.dilek(f, olumsuz_mu=True), plan(*adimlar), _bekle(),
                alt="dilek_sart", fark="tek_ek", ayrim=("-sA", "-mA-sA"), kritik=kritik,
                zorluk=2, sozcukler=soz, havada=havada)


def z_kosul(b):
    ozne, fiil = b.rng.choice(DURUMLAR)
    e = b.rng.choice(["IN", "EVE_DON", "BEKLE"])
    f = b.es(e)
    return cift(f"{ozne} {c.gecmis(fiil)}, {f}", f"{ozne} {c.kosul_genis(fiil)} {f}",
                plan(adim(e)), reddet("kapsam_disi"), alt="kosul", fark="tek_ek",
                ayrim=("-DI", "-Ar-sA"), kritik=e != "BEKLE", zorluk=2,
                sozcukler={"fiil": f"{fiil}|{f}", "ozne": ozne}, havada=True)


def z_den_dikten(b):
    e1 = b.rng.choice(["IN", "KALK"])
    f1 = b.es(e1)
    f2, a2 = _ikinci(b)
    alt = plan(adim(e1), a2)
    return cift(f"{c.ince(f1)} {f2}", f"{c.dikten(f1)} sonra {f2}", alt, alt,
                alt="ince_dikten", fark="tek_ek", ayrim=("-(y)IncA", "-DIktAn sonra"),
                kritik=False, zorluk=2, sozcukler={"fiil": f"{f1}|{f2}"},
                havada=e1 != "KALK", denetim=True)


# ---------------------------------------------------------------- soru

def s_teyit(b):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(b)
    v = c.istek1c(f)
    return cift(on + v, on + c.soru(v), plan(*adimlar), reddet("teyit"), alt="istek_1cogul",
                fark="tek_ek", ayrim=("Ø", "mI"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada, nokta=(".", "?"))


def s_istek3(b):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    v = c.istek3(f)
    return cift(f"{o} {on}{v}", f"{o} {on}{c.soru(v)}", plan(*adimlar), reddet("teyit"),
                alt="istek_3kisi_soru", fark="tek_ek", ayrim=("Ø", "mI"), kritik=kritik,
                zorluk=3, sozcukler=soz, havada=havada, nokta=(".", "?"))


def s_rica(b):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(b)
    return cift(on + c.soru(c.genis_zaman(f), "sen"), on + c.soru(c.simdiki(f), "sen"),
                plan(*adimlar), reddet("soru"), alt="rica_durum", fark="tek_ek",
                ayrim=("-Ar mI", "-Iyor mI"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada, nokta=("?", "?"))


def s_gecmis(b):
    on, f, adimlar, kritik, havada, soz = eylem_ifadesi(b)
    return cift(on + c.soru(c.genis_zaman(f), "sen"), on + c.soru(c.gecmis(f, "sen")),
                plan(*adimlar), reddet("soru"), alt="rica_gecmis", fark="tek_ek",
                ayrim=("-Ar mI", "-DI mI"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada, nokta=("?", "?"))


def s_den(b):
    on, f, adimlar, _, havada, soz = eylem_ifadesi(b)
    alt = plan(*adimlar)
    return cift(on + c.soru(c.genis_zaman(f), "sen"), on + c.soru(c.olumsuz_genis(f), "sen"),
                alt, alt, alt="rica_olumsuz_rica", fark="tek_ek", ayrim=("-Ar mI", "-mAz mI"),
                kritik=False, zorluk=3, sozcukler=soz, havada=havada, nokta=("?", "?"),
                denetim=True)


# ---------------------------------------------------------------- sayı ve ölçü

def n_goreli_mutlak(b):
    yon = b.rng.choice(["yukari", "asagi"])
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25] if yon == "yukari"
                     else [2, 3, 4, 5, 6, 8, 10, 12, 15])
    s, bic = b.sayi(n)
    f = b.es(yon)
    sn = isaret("sayi", n, s)
    return cift(f"{sn} {isaret('birim', n, 'metre')} {f}",
                f"{sn} {isaret('birim', n, c.hal('metre', 'yonelme'))} {f}",
                plan(adim("HAREKET", yon=yon, mesafe_m=n)), plan(adim("IRTIFA", irtifa_m=n)),
                alt="goreli_mutlak_irtifa", fark="tek_ek", ayrim=("Ø", "-(y)A"), kritik=True,
                zorluk=2, sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)


def n_derece(b):
    n = b.rng.choice([30, 45, 60, 90, 120, 135, 150, 180, 210, 225, 270, 300, 315])
    s, bic = b.sayi(n)
    sn = isaret("sayi", n, s)
    return cift(f"{sn} {isaret('birim', n, 'derece')} dön",
                f"{sn} {isaret('birim', n, c.hal('derece', 'yonelme'))} dön",
                reddet("eksik_arguman"), plan(adim("DON", aci_derece=n, goreli=False)),
                alt="goreli_mutlak_aci", fark="tek_ek", ayrim=("Ø", "-(y)A"), kritik=False,
                zorluk=3, sozcukler={"fiil": "dön", "sayi_bicimi": bic}, havada=True)


def n_birim(b):
    yon = b.rng.choice(["yukari", "asagi", "ileri", "geri", "sol", "sag"])
    n = b.rng.choice([10, 20, 30, 40, 50, 60, 70, 80, 90])
    s, bic = b.sayi(n)
    f = b.es(yon)
    k = n / 100
    return cift(f"{isaret('sayi', k, s)} {isaret('birim', k, 'santim')} {f}",
                f"{isaret('sayi', n, s)} {isaret('birim', n, 'metre')} {f}",
                plan(adim("HAREKET", yon=yon, mesafe_m=n / 100)),
                plan(adim("HAREKET", yon=yon, mesafe_m=n)),
                alt="birim", fark="birim_sozcugu", ayrim=("santim", "metre"), kritik=True,
                zorluk=2, sozcukler={"fiil": f, "sayi_bicimi": bic},
                havada=True, irtifa=100)


def n_den_bicim(b):
    n = b.rng.choice([0.5, 1.5, 2, 2.5, 3, 4, 5, 7, 10, 12, 15, 25])
    sozc, rakam = c.sayi_sozcuk(n), c.sayi_rakam(n)
    if b.rng.random() < 0.3:
        alt = plan(adim("HIZ", hiz_mps=n))
        kuyruk, f = f" {isaret('birim', n, c.hal('metre', 'yonelme'))} ayarla", "ayarla"
        bas = "hızını saniyede "
    else:
        yon = b.rng.choice(["yukari", "ileri", "geri", "sol", "sag"])
        f = b.es(yon)
        alt = plan(adim("HAREKET", yon=yon, mesafe_m=n))
        kuyruk, bas = f" {isaret('birim', n, 'metre')} {f}", ""
    sozc, rakam = isaret("sayi", n, sozc), isaret("sayi", n, rakam)
    return cift(bas + sozc + kuyruk, bas + rakam + kuyruk, alt, alt, alt="sayi_yazimi",
                fark="yazim", ayrim=("sözcük", "rakam"), kritik=False, zorluk=1,
                sozcukler={"fiil": f, "sayi_bicimi": "sozcuk|rakam"}, havada=True, denetim=True)


# ---------------------------------------------------------------- kalıplar ve biçimler

B_EMIR = [("", ""), ("lütfen ", ""), ("", " lütfen"), ("hemen ", ""), ("şimdi ", ""),
          ("dron, ", ""), ("tamam, ", ""), ("abi ", ""), ("hadi ", ""), ("", " hemen")]
B_OLUMSUZ = [("", ""), ("lütfen ", ""), ("", " lütfen"), ("şimdi ", ""), ("dron, ", ""),
             ("tamam, ", ""), ("hayır, ", ""), ("abi ", ""), ("hemen ", ""), ("bu sefer ", ""),
             ("dinle, ", "")]
B_KIP = [("", ""), ("artık ", ""), ("şimdi ", ""), ("dron, ", ""), ("tamam, ", ""),
         ("bence ", ""), ("abi ", ""), ("bu durumda ", ""), ("öyleyse ", ""), ("evet, ", "")]
B_OZNE = [("", ""), ("tamam, ", ""), ("şimdi ", ""), ("bence ", ""), ("artık ", ""),
          ("bu durumda ", ""), ("haydi, ", ""), ("bu arada ", ""), ("anlaşıldı, ", "")]
B_ZAMAN = [("", ""), ("lütfen ", ""), ("dron, ", ""), ("tamam, ", ""), ("", " lütfen"),
           ("abi ", ""), ("bu sefer ", ""), ("bak, ", ""), ("unutma, ", "")]
B_SE = [("", " iyi olur"), ("", " daha iyi olur"), ("bence ", " iyi olur"), ("", " fena olmaz"),
        ("dron, ", " iyi olur"), ("tamam, ", " iyi olur"), ("bence ", " daha iyi olur"),
        ("abi ", " iyi olur")]
B_KOSUL = [("", ""), ("dron, ", ""), ("dikkat, ", ""), ("tamam, ", ""), ("", " lütfen"),
           ("abi ", ""), ("uyarı: ", "")]
B_SORU = [("", ""), ("dron, ", ""), ("tamam, ", ""), ("peki ", ""), ("şimdi ", ""),
          ("abi ", ""), ("o zaman ", "")]


@dataclass
class Kalip:
    ad: str
    kategori: str
    islev: Callable
    bicimler: list
    denetim: bool = False


KALIPLAR = [
    Kalip("OLU-tek", "olumsuzluk", o_tek, B_OLUMSUZ),
    Kalip("OLU-yer", "olumsuzluk", o_yer, B_OLUMSUZ),
    Kalip("OLU-sayi", "olumsuzluk", o_sayi, B_OLUMSUZ),
    Kalip("OLU-kapsam", "olumsuzluk", o_kapsam, B_EMIR),
    Kalip("OLU-den", "olumsuzluk", o_den_gelecek, B_OLUMSUZ, denetim=True),
    Kalip("HAL-yakuz", "hal", h_yak_uz, B_EMIR),
    Kalip("HAL-konum", "hal", h_konum, B_EMIR),
    Kalip("HAL-belayr", "hal", h_bel_ayr, B_EMIR),
    Kalip("HAL-den", "hal", h_den_inis, B_EMIR, denetim=True),
    Kalip("HAL-denfoto", "hal", h_den_foto, B_EMIR, denetim=True),
    Kalip("KIP-yeter", "kip", k_yeter, B_KIP),
    Kalip("KIP-gerek", "kip", k_gerek, B_KIP),
    Kalip("KIP-istek3", "kip", k_istek3, B_OZNE),
    Kalip("KIP-gerek3", "kip", k_gerek3, B_OZNE),
    Kalip("KIP-den", "kip", k_den, B_KIP, denetim=True),
    Kalip("ZAM-ince", "zaman_kosul", z_ince, B_ZAMAN),
    Kalip("ZAM-var", "zaman_kosul", z_var, B_ZAMAN),
    Kalip("ZAM-se", "zaman_kosul", z_se, B_SE),
    Kalip("ZAM-kosul", "zaman_kosul", z_kosul, B_KOSUL),
    Kalip("ZAM-den", "zaman_kosul", z_den_dikten, B_ZAMAN, denetim=True),
    Kalip("SOR-teyit", "soru", s_teyit, B_SORU),
    Kalip("SOR-istek3", "soru", s_istek3, B_SORU),
    Kalip("SOR-rica", "soru", s_rica, B_SORU),
    Kalip("SOR-gecmis", "soru", s_gecmis, B_SORU),
    Kalip("SOR-den", "soru", s_den, B_SORU, denetim=True),
    Kalip("SAY-gm", "sayi_olcu", n_goreli_mutlak, B_EMIR),
    Kalip("SAY-derece", "sayi_olcu", n_derece, B_EMIR),
    Kalip("SAY-birim", "sayi_olcu", n_birim, B_EMIR),
    Kalip("SAY-den", "sayi_olcu", n_den_bicim, B_EMIR, denetim=True),
]


def _uc_parca(liste, rng, en_az_bir=True):
    """Listeyi 70/10/20 böl (gelistirme ve test en az 1)."""
    liste = list(liste)
    rng.shuffle(liste)
    n = len(liste)
    nt = max(1, round(n * ORANLAR["test"]))
    ng = max(1, round(n * ORANLAR["gelistirme"]))
    return {"test": liste[:nt], "gelistirme": liste[nt:nt + ng], "egitim": liste[nt + ng:]}


def yer_bolmesi(rng) -> dict:
    """Yer adlarını ayrık böl. Dört grup ayrı ayrı 70/10/20 bölünür:
    (iniş yeri mi) × (yumuşayan ya da ünlüyle biten mi). Böylece her bölümde iniş yeri
    bulunur ve testtekilerin çoğu (nüfustaki oran %60) yumuşama/kaynaştırma ister."""
    sonuc = {b: [] for b in BOLUMLER}
    for inis in (True, False):
        for zor in (True, False):
            grup = sorted(y for y in YERLER if (y in INILEBILIR) == inis
                          and (c.ad_yumusar_mi(y) or c.unluyle_biter(y)) == zor)
            for b, parca in _uc_parca(grup, rng).items():
                sonuc[b] += parca
    return {b: sorted(v) for b, v in sonuc.items()}


def sablon_bolmesi(rng) -> dict:
    """kalıp adı -> bölüm -> biçim indisleri.
    Aynı biçim listesini paylaşan kalıplar aynı bölmeyi alır: aynı A cümlesini üretebilen
    iki kalıp (ör. -ince ve denetim eşi) o cümleyi iki ayrı bölüme düşüremesin.
    Ayrıca aynı (önek, sonek) her listede aynı bölüme düşer; yoksa "Lütfen <SAYI> metre çık"
    gibi sayı maskeli bir cümle iki bölümde görünebilir."""
    atanan = {}  # (önek, sonek) -> bölüm
    listeler = []
    for k in KALIPLAR:
        if all(k.bicimler is not x for x in listeler):
            listeler.append(k.bicimler)
    for liste in listeler:
        yeni = [t for t in liste if t not in atanan]
        rng.shuffle(yeni)
        mevcut = [atanan[t] for t in liste if t in atanan]
        for b in ("test", "gelistirme", "egitim"):
            if b not in mevcut and yeni:
                atanan[yeni.pop()] = b
                mevcut.append(b)
        for t in yeni:
            # oranın en çok gerisinde kalan bölüme ver
            b = min(BOLUMLER, key=lambda b: mevcut.count(b) - ORANLAR[b] * len(liste))
            atanan[t] = b
            mevcut.append(b)
        if not all(b in mevcut for b in BOLUMLER):
            raise RuntimeError(f"bir biçim listesinin her bölümde biçimi yok: {liste}")
    return {k.ad: {b: [i for i, t in enumerate(k.bicimler) if atanan[t] == b] for b in BOLUMLER}
            for k in KALIPLAR}


# ---------------------------------------------------------------- yazım bozulması (yalnız eğitim)

def _bozuk_dolgu(sozcuk: str, rng) -> str:
    if len(sozcuk) < 4:
        return sozcuk
    i = rng.randrange(1, len(sozcuk) - 2)
    if rng.random() < 0.5:
        return sozcuk[:i] + sozcuk[i + 1] + sozcuk[i] + sozcuk[i + 2:]  # yer değiştirme
    return sozcuk[:i] + sozcuk[i + 1:]  # harf düşmesi


def yuzey(cekirdek: str, bicim: tuple, nokta: str) -> str:
    on, son = bicim
    s = on + cekirdek + son
    if s.startswith("\x01"):  # işaretli: ilk görünür harfi büyüt
        i = s.index("\x02") + 1
        return s[:i] + c.ilk_buyuk(s[i:]) + nokta
    return c.ilk_buyuk(s) + nokta


def uret(tohum: int = 20261209, toplam_cift: int = 2000) -> dict:
    rng = random.Random(tohum)
    yerler = yer_bolmesi(rng)
    sablonlar = sablon_bolmesi(rng)
    gorulen = set()
    sonuc = {b: [] for b in BOLUMLER}
    sayac = 0
    kat_hedef = {k: toplam_cift // len(KATEGORILER) for k in KATEGORILER}
    for k in KATEGORILER[: toplam_cift % len(KATEGORILER)]:
        kat_hedef[k] += 1

    for bolum in BOLUMLER:
        bag = Baglam(rng=rng, bolum=bolum, yerler=yerler[bolum])
        for kat in KATEGORILER:
            n_kat = kat_hedef[kat]
            n = round(n_kat * ORANLAR[bolum]) if bolum != "test" else \
                n_kat - round(n_kat * ORANLAR["egitim"]) - round(n_kat * ORANLAR["gelistirme"])
            n_den = round(n * DENETIM_ORANI)
            kaliplar = [k for k in KALIPLAR if k.kategori == kat]
            for j in range(n):
                denetim = j < n_den
                aday = [k for k in kaliplar if k.denetim == denetim]
                for _ in range(500):
                    kalip = rng.choice(aday)
                    bi = rng.choice(sablonlar[kalip.ad][bolum])
                    p = kalip.islev(bag)
                    a = yuzey(p["a"], kalip.bicimler[bi], p["nokta"][0])
                    b_ = yuzey(p["b"], kalip.bicimler[bi], p["nokta"][1])
                    ka, kb = sade(a), sade(b_)
                    if ka == kb or ka in gorulen or kb in gorulen:
                        continue
                    break
                else:
                    raise RuntimeError(f"benzersiz çift üretilemedi: {bolum} {kat}")
                gorulen.update((ka, kb))
                yazim = "temiz"
                if bolum == "egitim":
                    r = rng.random()
                    if r < 0.05:
                        a, b_, yazim = c.ascii_katla(a), c.ascii_katla(b_), "ascii"
                    elif r < 0.10:
                        on_, son_ = kalip.bicimler[bi]
                        dolgu = [w.strip(",") for w in (on_ + son_).split()
                                 if len(w.strip(",")) >= 4]
                        if dolgu:
                            # yalnız önek/sonek sözcüğü bozulur; kök ve ayırıcı ek korunur
                            w = rng.choice(dolgu)
                            wb = _bozuk_dolgu(w, rng)
                            bb = (on_.replace(w, wb, 1), son_.replace(w, wb, 1))
                            a2 = yuzey(p["a"], bb, p["nokta"][0])
                            b2 = yuzey(p["b"], bb, p["nokta"][1])
                            ka2, kb2 = sade(a2), sade(b2)
                            if a2 != a and b2 != b_ and ka2 not in gorulen and kb2 not in gorulen:
                                a, b_, yazim = a2, b2, "hata"
                                gorulen.update((ka2, kb2))
                sayac += 1
                cid = f"TDE-P{sayac:05d}"
                ortak = {
                    "cift_id": cid,
                    "kategori": kat,
                    "alt_kategori": p["alt_kategori"],
                    "ikincil_kategori": "hal" if kalip.ad == "SAY-gm" else None,
                    "fark_turu": p["fark_turu"],
                    "ayrim_eki": p["ayrim_eki"],
                    "denetim_cifti": p["denetim"],
                    "guvenlik_kritik": p["guvenlik_kritik"],
                    "zorluk": p["zorluk"],
                    "baslangic_durumu": p["baslangic"],
                    "sablon_id": f"{kalip.ad}-{bi:02d}",
                    "sozcukler": p["sozcukler"],
                    "yazim": yazim,
                    "kaynak": "sentetik",
                    "dogrulama": {"isaretci_sayisi": 0, "uzlasi": None},
                    "bolum": bolum,
                }
                for uye, metin, altin in (("a", a, p["altin_a"]), ("b", b_, p["altin_b"])):
                    oge = {"id": f"{cid}-{uye}", "cift_id": cid, "uye": uye, "metin": metin,
                           "altin": altin}
                    oge.update({k: v for k, v in ortak.items() if k != "cift_id"})
                    sonuc[bolum].append(oge)
    return {"ogeler": sonuc, "yerler": yerler, "sablonlar": sablonlar}


def yaz(ogeler: list, yol: Path) -> None:
    yol.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler),
                   encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikis", default="veri/pilot")
    ap.add_argument("--tohum", type=int, default=20261209)
    ap.add_argument("--cift", type=int, default=2000)
    a = ap.parse_args(argv)
    out = Path(a.cikis)
    out.mkdir(parents=True, exist_ok=True)
    s = uret(a.tohum, a.cift)
    for bolum in BOLUMLER:
        yaz(s["ogeler"][bolum], out / f"{bolum}.jsonl")
    meta = {"tohum": a.tohum, "cift": a.cift, "yer_bolmesi": s["yerler"],
            "test_esanlamlilari": TEST_ESANLAM,
            "sablon_sayisi": {b: sum(len(v[b]) for v in s["sablonlar"].values()) for b in BOLUMLER}}
    (out / "uretim_bilgisi.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
    print({b: len(s["ogeler"][b]) for b in BOLUMLER})


if __name__ == "__main__":
    main()
