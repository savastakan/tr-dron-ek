"""Tur 3: genişletilmiş doğal Türkçe eğitim ve kalibre geliştirme verisi (veri/egitim3/).

`uret2.py` üzerine kurulur (eski dosyalara dokunmaz). Yenilikler:
  1. Genişletilmiş doğal Türkçe dron fiil/ifade sözlüğü (havalan, kon, yanaş, sokul,
     tırman, ayrıl, açıl, doğrult, aç/kapat, kare/resim çek, sürdür, durakla vb.).
  2. 36 yeni doğal Türkçe dilbilgisi kalıbı:
     - İsim-fiil + yardımcı yüklem: -mAk zorunda / zorunda değil, -mAn gerek/lazım,
       -mAsI gerekiyor, -mAnI istiyorum, -mAyI unutma/unut, -mAyA çalış, -sAn fena olmaz.
     - Zaman/kip: -dIğIndA / -mAdAn, -dIktAn sonra, -Ip, -Iyoruz (1. çoğul buyruk) vs soru.
     - Devrik cümleler (tüm kategorilerde), kısa günlük/tek sözcüklü komutlar,
       "yakın dur / uzak dur", "irtifayı X metre(ye) yükselt", "saniyede X metre",
       "kamerayı X'e doğrult", "üç kare çek", 2- ve 3-adımlı birleşimler, denetim çiftleri.
  3. 5 farklı gerçekçi bozulma ailesiyle zenginleştirilmiş ret örnekleri (eksiltme,
     yer değiştirme, harf ekleme, ünlü ikileşmesi, sözlük dışı yer adı çekimleri,
     günlük soru/teyit, kapsam dışı ve çelişki).
  4. Gerçekçi ve kalibre geliştirme kümesi (~2.100 öğe: ayrı yerler + ayrı kalıplar + karma ret).

Kullanım:
  PYTHONPATH=src .venv/bin/python -m trdronek.uret3 --kok . --cikis veri/egitim3
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

from . import cekim as c
from . import cozucu, etiket, uret, uret2, zor
from .sema import adim, plan, reddet
from .sizinti import maskeli, normal
from .uret import cift, eylem_ifadesi, isaret, sade, yuzey

TOHUM = 20261212
KATEGORILER = ("olumsuzluk", "hal", "kip", "zaman_kosul", "soru", "sayi_olcu")

# --- Zenginleştirilmiş doğal Türkçe eşanlamlı havuzu ---------------------------------

ESANLAM3 = {
    "IN": ["in", "iniş yap", "yere in", "inişe geç", "kon", "iniş gerçekleştir"],
    "IN_YER": ["in", "iniş yap", "kon", "inişe geç"],
    "KALK": ["kalk", "havaya kalk", "uçuşa başla", "havalan", "kalkış yap", "yerden kesil"],
    "EVE_DON": ["eve dön", "eve geri dön", "eve git", "kalkış noktasına dön",
                "başlangıç noktasına dön", "kalkış yerine dön"],
    "YAKLAS": ["yaklaş", "git", "yakınlaş", "ulaş", "yanaş", "sokul", "uç"],
    "UZAKLAS": ["uzaklaş", "mesafe al", "açıl", "ayrıl", "geri çekil"],
    "FOTO": ["fotoğraf çek", "foto çek", "fotoğraf al", "resim çek", "kare çek", "bir kare al"],
    "FOTO_ADET": ["fotoğraf çek", "foto çek", "resim çek", "kare çek", "poz çek", "kare al"],
    "BEKLE": ["bekle", "hareketsiz bekle", "dur", "sabit kal", "havada kal", "durakla"],
    "DEVAM": ["devam et", "yoluna devam et", "rotana devam et", "sürdür", "uçuşa devam et"],
    "VIDEO_BASLAT": ["video kaydını başlat", "kaydı başlat", "videoyu başlat", "video çek",
                     "video kaydını aç", "kaydı aç", "çekimi başlat"],
    "VIDEO_DURDUR": ["video kaydını durdur", "kaydı durdur", "videoyu durdur", "kaydı sonlandır",
                     "video kaydını kapat", "kaydı kapat", "çekimi durdur"],
    "HEDEFE_BAK": ["bak", "yönel", "odaklan"],
    "yukari": ["yüksel", "çık", "tırman"],
    "asagi": ["alçal"],
    "ileri": ["ileri git", "öne git", "ilerle"],
    "geri": ["geri git", "arkaya git"],
    "sol": ["sola git", "sola geç", "sola kay"],
    "sag": ["sağa git", "sağa geç", "sağa kay"],
}

ESANLAM3_GEL = {
    "IN": ["alçalıp in", "yere kon"],
    "KALK": ["havaya çık", "yukarı havalan"],
    "EVE_DON": ["eve geri git", "başlangıca geri dön"],
    "YAKLAS": ["sokul", "yanaş"],
    "UZAKLAS": ["açıl", "ayrıl"],
    "FOTO": ["bir fotoğraf çek", "bir kare çek"],
    "VIDEO_BASLAT": ["kaydetmeye başla", "video çekimine başla"],
    "VIDEO_DURDUR": ["video çekimini bitir", "kayda son ver"],
}

# Eğitim + geliştirme için geniş doğal yüzey biçimleri: (ön ek, son ek) ikilileri
BICIM_EMIR3 = [
    ("", ""), ("lütfen ", ""), ("hemen ", ""), ("şimdi ", ""), ("dron, ", ""), ("tamam, ", ""),
    ("kaptan, ", ""), ("hocam, ", ""), ("dostum, ", ""), ("abi, ", ""), ("hadi ", ""), ("artık ", ""),
    ("", ", lütfen"), ("", ", hemen"), ("", ", şimdi"), ("", ", kaptan"), ("", " bakalım"),
    ("bak dron, ", ""), ("dinle, ", ""), ("batarya yeterli, ", ""), ("görüş iyi, ", ""),
    ("hava açık, ", ""), ("her şey yolunda, ", ""), ("mümkünse ", ""), ("zahmet olmazsa ", ""),
]
BICIM_SORU3 = [
    ("", ""), ("lütfen ", ""), ("dron, ", ""), ("kaptan, ", ""), ("hocam, ", ""), ("şimdi ", ""),
    ("mümkünse ", ""), ("zahmet olmazsa ", ""), ("acaba ", ""), ("bir zahmet ", ""),
]

# Sözlük dışı gerçek Türkçe yer adları (sozlukte_yok ret örnekleri için ayrı havuz)
DIS_YERLER = [
    "müze", "kütüphane", "otogar", "marina", "şelale", "lunapark", "plaj", "bostan",
    "akvaryum", "rasathane", "stadyum", "fabrika", "şantiye", "hastane", "havalimanı",
    "belediye", "üniversite", "hipodrom", "tersane", "barınak", "korsan", "çarşı",
    "pazar", "liman", "iskele", "fener", "tünel", "köprü", "viyadük", "baraj",
    "gölet", "havuz", "çeşme", "hamam", "kale", "hisar", "saray", "konak", "köşk",
    "kulübe", "çadır", "sera", "ahır", "ağıl", "ambar", "silo", "trafo", "santral",
    "istasyon", "terminal", "garaj", "otopark", "meydan", "kavşak", "bulvar", "cadde",
]


def H(y, hal_adi):
    return isaret("hedef", y, c.hal(y, hal_adi))


def T(y):
    return isaret("hedef", y, c.hal(y, "tamlayan"))


def NS(b, n):
    s, bic = b.sayi(n)
    return isaret("sayi", n, s), bic


def BR(n, w):
    return isaret("birim", n, w)


def _bekle():
    return plan(adim("BEKLE"))


def _isim_fiil_mAn(f: str, olumsuz: bool = False) -> str:
    """fiil -> gelmen / gelmemen."""
    kok = c.olumsuz(f) if olumsuz else f
    return c.ekle(kok, "mAn")


def _isim_fiil_mAsI(f: str, olumsuz: bool = False) -> str:
    """fiil -> gelmesi / gelmemesi."""
    kok = c.olumsuz(f) if olumsuz else f
    return c.ekle(kok, "mAsI")


def _isim_fiil_mAnI(f: str, olumsuz: bool = False) -> str:
    """fiil -> gelmeni / gelmemeni."""
    kok = c.olumsuz(f) if olumsuz else f
    return c.ekle(kok, "mAnI")


def _isim_fiil_mAyI(f: str, olumsuz: bool = False) -> str:
    kok = c.olumsuz(f) if olumsuz else f
    return c.isim_fiil(kok, ek="(y)I")


def _isim_fiil_mAyA(f: str, olumsuz: bool = False) -> str:
    kok = c.olumsuz(f) if olumsuz else f
    return c.isim_fiil(kok, ek="(y)A")


def _dIgIndA(f: str) -> str:
    return c.digi(f, "ndA")


def _simdiki_1c(f: str) -> str:
    return c.simdiki_biz(f)


class Baglam3(uret2.Baglam2):
    def es(self, anahtar):
        if self.gel and anahtar in ESANLAM3_GEL and self.rng.random() < 0.45:
            return self.rng.choice(ESANLAM3_GEL[anahtar])
        if anahtar in ESANLAM3:
            return self.rng.choice(ESANLAM3[anahtar])
        return super().es(anahtar)


# ================================================================ 36 yeni kalıp

# ---------- Olumsuzluk (yeni)

def e3_o_unutma(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO", "YUKSEL"))
    return cift(f"{on}{_isim_fiil_mAyI(f)} unutma", f"{on}{_isim_fiil_mAyI(f)} unut",
                plan(*ad), _bekle(), alt="e3_unutma_unut", fark="tek_ek",
                ayrim=("-mAyI unutma", "-mAyI unut"), kritik=kr, zorluk=3, sozcukler=soz, havada=hv)


def e3_o_calis(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "YUKSEL"))
    return cift(f"{on}{_isim_fiil_mAyA(f)} çalış", f"{on}{_isim_fiil_mAyA(f, True)} çalış",
                plan(*ad), _bekle(), alt="e3_calis", fark="tek_ek",
                ayrim=("-mAyA çalış", "-mAmAyA çalış"), kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e3_o_devrik(b):
    y = b.yer()
    e = b.rng.choice(["YAKLAS", "IN_YER"])
    if e == "IN_YER":
        y = b.inis_yeri()
        ey = "IN"
    else:
        ey = "YAKLAS"
    f = b.es(e)
    return cift(f"{f} {H(y, 'yonelme')}", f"{c.olumsuz(f)} {H(y, 'yonelme')}",
                plan(adim(ey, hedef=y)), _bekle(), alt="e3_devrik_olumsuz", fark="tek_ek",
                ayrim=("Ø (devrik)", "-mA (devrik)"), kritik=True, zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True)


def e3_o_don_devrik(b):
    aci = b.rng.choice([30, 45, 60, 90, 120, 180])
    s, _ = NS(b, aci)
    yon_tr, yon_id = b.rng.choice([("sağa", "saat"), ("sola", "saat_tersi")])
    f = b.rng.choice(["dön", "çevir"])
    kuyruk = " burnu" if f == "çevir" else ""
    return cift(f"{yon_tr} {s} {BR(aci, 'derece')} {f}{kuyruk}",
                f"{yon_tr} {s} {BR(aci, 'derece')} {c.olumsuz(f)}{kuyruk}",
                plan(adim("DON", aci_derece=aci, goreli=True, yon=yon_id)), _bekle(),
                alt="e3_don_olumsuz", fark="tek_ek", ayrim=("Ø", "-mA"), kritik=True,
                zorluk=2, sozcukler={"fiil": f}, havada=True)


def e3_o_hiz_olumsuz(b):
    h = b.rng.choice([2, 3, 4, 5, 6, 8, 10])
    s, _ = NS(b, h)
    kalip_t = b.rng.choice([
        (f"hızını saniyede {s} metreye çıkar", f"hızını saniyede {s} metreye çıkarma"),
        (f"hızı {s} metreye düşür", f"hızı {s} metreye düşürme"),
        (f"hızını {s} metre yap", f"hızını {s} metre yapma"),
    ])
    return cift(kalip_t[0], kalip_t[1], plan(adim("HIZ", hiz_mps=h)), _bekle(),
                alt="e3_hiz_olumsuz", fark="tek_ek", ayrim=("Ø", "-mA"), kritik=False,
                zorluk=2, sozcukler={"fiil": "hiz"}, havada=True)


def e3_o_kamera_dogrult(b):
    y = b.yer()
    f = b.rng.choice(["doğrult", "çevir", "yönelt"])
    return cift(f"kamerayı {H(y, 'yonelme')} {f}", f"kamerayı {H(y, 'yonelme')} {c.olumsuz(f)}",
                plan(adim("HEDEFE_BAK", hedef=y)), _bekle(), alt="e3_kamera_dogrult",
                fark="tek_ek", ayrim=("Ø", "-mA"), kritik=False, zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True)


def e3_o_kare_cek(b):
    n = b.rng.choice([2, 3, 4, 5])
    s, _ = NS(b, n)
    f = b.es("FOTO_ADET")
    return cift(f"{s} {f}", f"{s} {c.olumsuz(f)}", plan(adim("FOTO", adet=n)), _bekle(),
                alt="e3_kare_cek", fark="tek_ek", ayrim=("Ø", "-mA"), kritik=False,
                zorluk=2, sozcukler={"fiil": f}, havada=True)


def e3_o_iki_adim_kapsam(b):
    y = b.yer()
    f1 = b.es("YAKLAS")
    f2 = b.rng.choice(["fotoğraf çek", "bir kare al", "video kaydını aç"])
    a2 = adim("VIDEO_BASLAT") if "video" in f2 else adim("FOTO")
    return cift(f"{H(y, 'yonelme')} {c.olumsuz(f1)}, {f2}", f"{H(y, 'yonelme')} {f1}, {c.olumsuz(f2)}",
                plan(a2), plan(adim("YAKLAS", hedef=y)), alt="e3_iki_adim_kapsam",
                fark="kapsam", ayrim=("-mA (1.)", "-mA (2.)"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"{f1}|{f2}"}, havada=True)


def e3_o_denetim_isimfiil(b):
    y = b.inis_yeri()
    p = plan(adim("IN", hedef=y))
    return cift(f"{H(y, 'yonelme')} inmeye başla", f"{H(y, 'yonelme')} inişe başla", p, p,
                alt="e3_denetim_inmeye", fark="tek_ek", ayrim=("-mAyA", "-IşA"), kritik=True,
                zorluk=2, sozcukler={"hedef": y, "fiil": "in"}, havada=True, denetim=True)


def e3_o_denetim_video(b):
    p = plan(adim("VIDEO_DURDUR"))
    return cift("video çekmeyi durdur", "video çekimini durdur", p, p,
                alt="e3_denetim_video", fark="tek_ek", ayrim=("-mAyI", "-ImI"), kritik=False,
                zorluk=2, sozcukler={"fiil": "durdur"}, havada=True, denetim=True)


# ---------- Kip (yeni)

def e3_k_zorunda(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(f"{on}{c.mastar(f)} zorundasın", f"{on}{c.mastar(f)} zorunda değilsin",
                plan(*ad), _bekle(), alt="e3_zorunda", fark="ek_yuklem",
                ayrim=("zorundasın", "zorunda değilsin"), kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e3_k_gerek_lazim(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO", "YUKSEL"))
    yard = b.rng.choice(["gerek", "lazım", "gerekiyor"])
    return cift(f"{on}{_isim_fiil_mAn(f)} {yard}", f"{on}{_isim_fiil_mAn(f, True)} {yard}",
                plan(*ad), _bekle(), alt="e3_gerek_lazim", fark="tek_ek",
                ayrim=(f"-mAn {yard}", f"-mAmAn {yard}"), kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e3_k_masi_gerekiyor(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS"))
    ozne = b.rng.choice(["aracın", "hava aracının", "dronun"])
    return cift(f"{ozne} {on}{_isim_fiil_mAsI(f)} gerekiyor",
                f"{ozne} {on}{_isim_fiil_mAsI(f, True)} gerekiyor",
                plan(*ad), _bekle(), alt="e3_masi_gerekiyor", fark="tek_ek",
                ayrim=("-mAsI gerekiyor", "-mAmAsI gerekiyor"), kritik=kr, zorluk=3, sozcukler=soz, havada=hv)


def e3_k_istiyorum(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(f"{on}{_isim_fiil_mAnI(f)} istiyorum", f"{on}{_isim_fiil_mAnI(f, True)} istiyorum",
                plan(*ad), _bekle(), alt="e3_istiyorum", fark="tek_ek",
                ayrim=("-mAnI istiyorum", "-mAmAnI istiyorum"), kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e3_k_devrik_meli(b):
    f = b.es("EVE_DON")
    return cift("dönmelisin artık eve", "dönmemelisin artık eve", plan(adim("EVE_DON")), _bekle(),
                alt="e3_devrik_meli", fark="tek_ek", ayrim=("-mAlIsIn", "-mAmAlIsIn"),
                kritik=True, zorluk=2, sozcukler={"fiil": f}, havada=True)


def e3_k_denetim_meli_lazim(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "KALK", "EVE_DON", "YAKLAS"))
    p = plan(*ad)
    return cift(f"{on}{c.gereklilik(f)}", f"{on}{_isim_fiil_mAn(f)} gerek", p, p,
                alt="e3_denetim_kip", fark="ek_yuklem", ayrim=("-mAlIsIn", "-mAn gerek"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv, denetim=True)


# ---------- Hâl (yeni)

def e3_h_devrik_mesafe(b):
    y = b.yer()
    m = b.rng.choice([5, 8, 10, 15, 20, 25])
    s, _ = NS(b, m)
    fy, fu = b.es("YAKLAS"), b.es("UZAKLAS")
    return cift(f"{s} {BR(m, 'metre')} {fy} {H(y, 'yonelme')}",
                f"{s} {BR(m, 'metre')} {fu} {H(y, 'ayrilma')}",
                plan(adim("YAKLAS", hedef=y, mesafe_m=m)),
                plan(adim("UZAKLAS", hedef=y, mesafe_m=m)),
                alt="e3_devrik_mesafe", fark="ek_yuklem", ayrim=("-(y)A (devrik)", "-DAn (devrik)"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": f"{fy}|{fu}"}, havada=True)


def e3_h_yakin_uzak_dur(b):
    y = b.yer()
    return cift(f"{H(y, 'yonelme')} yakın dur", f"{H(y, 'ayrilma')} uzak dur",
                plan(adim("YAKLAS", hedef=y), adim("BEKLE")),
                plan(adim("UZAKLAS", hedef=y, mesafe_m=20)),
                alt="e3_yakin_uzak_dur", fark="ek_yuklem", ayrim=("-(y)A yakın dur", "-DAn uzak dur"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "dur"}, havada=True)


def e3_h_ortasi(b):
    y = b.yer()
    il = b.rng.choice(["orta", "yan", "ön", "arka", "kenar"])
    k = c.iyelik3(il)
    return cift(f"{T(y)} {c.hal(k, 'yonelme', iyelikli=True)} git",
                f"{T(y)} {c.hal(k, 'ayrilma', iyelikli=True)} uzaklaş",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)),
                alt="e3_iliski_hal", fark="ek_yuklem", ayrim=("-(n)A", "-(n)DAn"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "git|uzaklaş"}, havada=True)


def e3_h_yaklas_devrik(b):
    y = b.yer()
    fy = b.rng.choice(["yaklaş", "yanaş", "git"])
    fu = b.rng.choice(["uzaklaş", "ayrıl", "açıl"])
    return cift(f"{fy} {H(y, 'yonelme')}", f"{fu} {H(y, 'ayrilma')}",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)),
                alt="e3_yaklas_devrik", fark="ek_yuklem", ayrim=("-(y)A", "-DAn"),
                kritik=True, zorluk=2, sozcukler={"hedef": y, "fiil": f"{fy}|{fu}"}, havada=True)


def e3_h_denetim_iliski(b):
    y = b.yer()
    p = plan(adim("YAKLAS", hedef=y))
    return cift(f"{H(y, 'yonelme')} yaklaş", f"{T(y)} yanına yaklaş", p, p,
                alt="e3_denetim_iliski", fark="ek_yuklem", ayrim=("-(y)A", "-In yanına"),
                kritik=True, zorluk=2, sozcukler={"hedef": y, "fiil": "yaklaş"}, havada=True, denetim=True)


# ---------- Zaman ve koşul (yeni)

def e3_z_diginda(b):
    tur = b.rng.choice(["kalk", "var", "in"])
    if tur == "kalk":
        f1, a1, on, soz, hv = "kalk", adim("KALK"), "", {}, False
        f2, a2 = b.es("VIDEO_BASLAT"), adim("VIDEO_BASLAT")
    elif tur == "var":
        y = b.yer()
        f1, a1, on, soz, hv = "var", adim("YAKLAS", hedef=y), H(y, "yonelme") + " ", {"hedef": y}, True
        f2, a2 = b.es("IN"), adim("IN")
    else:
        f1, a1, on, soz, hv = "in", adim("IN"), "", {}, True
        f2, a2 = b.es("FOTO"), adim("FOTO")
    soz["fiil"] = f"{f1}|{f2}"
    return cift(f"{on}{_dIgIndA(f1)} {f2}", f"{on}{c.meden(f1)} {f2}",
                plan(a1, a2), plan(a2), alt="e3_diginda_madan", fark="tek_ek",
                ayrim=("-dIğIndA", "-mAdAn"), kritik=True, zorluk=3, sozcukler=soz, havada=hv)


def e3_z_diktan_sonra(b):
    y = b.yer()
    f1 = b.rng.choice(["yaklaş", "yanaş"])
    f2 = b.rng.choice(["fotoğraf çek", "video kaydını başlat", "bekle"])
    a2 = adim("FOTO") if "foto" in f2 else (adim("VIDEO_BASLAT") if "video" in f2 else adim("BEKLE"))
    t1 = c.dikten(f1) + " sonra"
    return cift(f"{H(y, 'yonelme')} {t1} {f2}", f"{H(y, 'yonelme')} {c.meden(f1)} {f2}",
                plan(adim("YAKLAS", hedef=y), a2), plan(a2), alt="e3_diktan_sonra", fark="tek_ek",
                ayrim=("-DIktAn sonra", "-mAdAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"{f1}|{f2}"}, havada=True)


def e3_z_fena_olmaz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "FOTO", "YAKLAS"))
    kuyruk = b.rng.choice(["iyi olur", "fena olmaz", "güzel olur"])
    return cift(f"{on}{c.dilek(f)} {kuyruk}", f"{on}{c.dilek(f, True)} {kuyruk}",
                plan(*ad), _bekle(), alt="e3_kosul_kuyruk", fark="tek_ek",
                ayrim=(f"-sAn {kuyruk}", f"-mAsAn {kuyruk}"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv)


def e3_z_uc_adim(b):
    y = b.yer()
    f2 = b.rng.choice(["fotoğraf çek", "üç saniye bekle"])
    a2 = adim("FOTO") if "foto" in f2 else adim("BEKLE", sure_s=3)
    f2_t = f2 if "foto" in f2 else f"{isaret('sayi', 3, 'üç')} {BR(3, 'saniye')} bekle"
    return cift(f"{H(y, 'yonelme')} yaklaşıp {f2_t}, sonra eve dön",
                f"{H(y, 'yonelme')} yaklaşmadan {f2_t}, sonra eve dön",
                plan(adim("YAKLAS", hedef=y), a2, adim("EVE_DON")),
                plan(a2, adim("EVE_DON")), alt="e3_uc_adim", fark="tek_ek",
                ayrim=("-(y)Ip", "-mAdAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": "yaklaş|dön"}, havada=True)


def e3_z_denetim_ip_ince(b):
    y = b.yer()
    p = plan(adim("YAKLAS", hedef=y), adim("FOTO"))
    return cift(f"{H(y, 'yonelme')} yaklaşınca fotoğraf çek",
                f"{H(y, 'yonelme')} yaklaşıp fotoğraf çek", p, p,
                alt="e3_denetim_ip_ince", fark="tek_ek", ayrim=("-(y)IncA", "-(y)Ip"),
                kritik=False, zorluk=2, sozcukler={"hedef": y, "fiil": "yaklaş|çek"},
                havada=True, denetim=True)


# ---------- Soru (yeni)

def e3_s_iyoruz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS"))
    sim1 = _simdiki_1c(f)
    return cift(f"{on}{sim1}", f"{on}{c.soru(sim1)}", plan(*ad), reddet("teyit"),
                alt="e3_iyoruz_mu", fark="tek_ek", ayrim=("-Iyoruz", "-Iyoruz mu"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv, nokta=(".", "?"))


def e3_s_genis_simdiki(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO", "YUKSEL"))
    return cift(f"{on}{c.soru(c.genis_zaman(f), 'sen')}",
                f"{on}{c.soru(c.simdiki(f), 'sen')}",
                plan(*ad), reddet("soru"), alt="e3_genis_simdiki", fark="tek_ek",
                ayrim=("-Ar mIsIn", "-Iyor mUsUn"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv, nokta=("?", "?"))


def e3_s_abil_gecmis(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(f"{on}{c.soru(c.yeterlilik(f, 'o'), 'sen')}",
                f"{on}{c.soru(c.gecmis(f, 'sen'))}",
                plan(*ad), reddet("soru"), alt="e3_abil_gecmis", fark="tek_ek",
                ayrim=("-(y)Abilir mIsIn", "-dIn mI"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv, nokta=("?", "?"))


def e3_s_denetim_misin_mezmisin(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "KALK", "EVE_DON", "FOTO"))
    p = plan(*ad)
    return cift(f"{on}{c.soru(c.genis_zaman(f), 'sen')}",
                f"{on}{c.soru(c.olumsuz_genis(f), 'sen')}",
                p, p, alt="e3_denetim_rica", fark="tek_ek",
                ayrim=("-Ar mIsIn", "-mAz mIsIn"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv, denetim=True, nokta=("?", "?"))


# ---------- Sayı ve ölçü (yeni)

def e3_n_irtifa_yukselt(b):
    m = b.rng.choice([5, 10, 15, 20, 25, 30])
    s, _ = NS(b, m)
    f = b.rng.choice(["yükselt", "çıkar"])
    return cift(f"irtifayı {s} {BR(m, 'metre')} {f}",
                f"irtifayı {s} {BR(m, 'metreye')} {f}",
                plan(adim("HAREKET", yon="yukari", mesafe_m=m)),
                plan(adim("IRTIFA", irtifa_m=m)),
                alt="e3_irtifa_yukselt", fark="tek_ek", ayrim=("metre Ø", "metreye -(y)A"),
                kritik=True, zorluk=3, sozcukler={"fiil": f}, havada=True)


def e3_n_tirman_metre(b):
    m = b.rng.choice([3, 5, 8, 10, 15, 20, 25, 30])
    s, _ = NS(b, m)
    f = b.es("yukari")
    return cift(f"{s} {BR(m, 'metre')} {f}", f"{s} {BR(m, 'metreye')} {f}",
                plan(adim("HAREKET", yon="yukari", mesafe_m=m)),
                plan(adim("IRTIFA", irtifa_m=m)),
                alt="e3_tirman_metre", fark="tek_ek", ayrim=("metre Ø", "metreye -(y)A"),
                kritik=True, zorluk=2, sozcukler={"fiil": f}, havada=True)


def e3_n_aralikli_foto(b):
    adet = b.rng.choice([2, 3, 4, 5])
    aralik = b.rng.choice([x for x in [2, 3, 5, 10] if x != adet])
    sa_t, _ = b.sayi(adet)
    sr_t, _ = b.sayi(aralik)
    sa = isaret("sayi", adet, sa_t)
    sr_sn = isaret("sayi", aralik, sr_t)
    sr_dk = isaret("sayi", aralik * 60, sr_t)
    f = b.rng.choice(["fotoğraf çek", "kare çek", "foto çek"])
    return cift(f"{sr_sn} {BR(aralik, 'saniye')} arayla {sa} {f}",
                f"{sr_dk} {BR(aralik * 60, 'dakika')} arayla {sa} {f}",
                plan(adim("FOTO", adet=adet, aralik_s=aralik)),
                plan(adim("FOTO", adet=adet, aralik_s=aralik * 60)),
                alt="e3_aralikli_foto", fark="birim", ayrim=("saniye", "dakika"),
                kritik=False, zorluk=3, sozcukler={"fiil": f}, havada=True)


def e3_n_don_yonlu_mutlak(b):
    aci = b.rng.choice([45, 60, 90, 120, 180])
    s, _ = NS(b, aci)
    yon_tr, yon_id = b.rng.choice([("sağa", "saat"), ("sola", "saat_tersi"),
                                   ("saat yönünde", "saat"), ("saat yönünün tersine", "saat_tersi")])
    return cift(f"{yon_tr} {s} {BR(aci, 'derece')} dön",
                f"{yon_tr} {s} {BR(aci, 'dereceye')} dön",
                plan(adim("DON", aci_derece=aci, goreli=True, yon=yon_id)),
                plan(adim("DON", aci_derece=aci, goreli=False, yon=yon_id)),
                alt="e3_don_yonlu_mutlak", fark="tek_ek", ayrim=("derece Ø", "dereceye -(y)A"),
                kritik=True, zorluk=3, sozcukler={"fiil": "dön"}, havada=True)


def e3_n_denetim_yon_zarfi(b):
    m = b.rng.choice([3, 5, 8, 10, 15])
    s, _ = NS(b, m)
    yon_id, y1, y2, f = b.rng.choice([
        ("yukari", "yukarı", "yukarıya", "çık"),
        ("asagi", "aşağı", "aşağıya", "in"),
        ("ileri", "ileri", "ileriye", "git"),
        ("geri", "geri", "geriye", "git"),
    ])
    p = plan(adim("HAREKET", yon=yon_id, mesafe_m=m))
    return cift(f"{s} {BR(m, 'metre')} {y1} {f}", f"{s} {BR(m, 'metre')} {y2} {f}", p, p,
                alt="e3_denetim_yon_zarfi", fark="tek_ek", ayrim=(y1, y2),
                kritik=False, zorluk=2, sozcukler={"fiil": f}, havada=True, denetim=True)


def e3_n_bekle_sn_dk(b):
    n = b.rng.choice([2, 3, 5, 10, 15])
    s_t, _ = b.sayi(n)
    s_sn = isaret("sayi", n, s_t)
    s_dk = isaret("sayi", n * 60, s_t)
    f = b.rng.choice(["bekle", "havada bekle", "dur"])
    return cift(f"{s_sn} {BR(n, 'saniye')} {f}", f"{s_dk} {BR(n * 60, 'dakika')} {f}",
                plan(adim("BEKLE", sure_s=n)), plan(adim("BEKLE", sure_s=n * 60)),
                alt="e3_bekle_sn_dk", fark="birim", ayrim=("saniye", "dakika"),
                kritik=False, zorluk=2, sozcukler={"fiil": f}, havada=True)


YENI_EGITIM_KALIPLARI3 = [
    ("E3-OLU-01", "olumsuzluk", e3_o_unutma, BICIM_EMIR3),
    ("E3-OLU-02", "olumsuzluk", e3_o_calis, BICIM_EMIR3),
    ("E3-OLU-03", "olumsuzluk", e3_o_devrik, BICIM_EMIR3),
    ("E3-OLU-04", "olumsuzluk", e3_o_don_devrik, BICIM_EMIR3),
    ("E3-OLU-05", "olumsuzluk", e3_o_hiz_olumsuz, BICIM_EMIR3),
    ("E3-OLU-06", "olumsuzluk", e3_o_kamera_dogrult, BICIM_EMIR3),
    ("E3-OLU-07", "olumsuzluk", e3_o_kare_cek, BICIM_EMIR3),
    ("E3-OLU-08", "olumsuzluk", e3_o_iki_adim_kapsam, BICIM_EMIR3),
    ("E3-OLU-09", "olumsuzluk", e3_o_denetim_isimfiil, BICIM_EMIR3),
    ("E3-OLU-10", "olumsuzluk", e3_o_denetim_video, BICIM_EMIR3),
    ("E3-KIP-01", "kip", e3_k_zorunda, BICIM_EMIR3),
    ("E3-KIP-02", "kip", e3_k_gerek_lazim, BICIM_EMIR3),
    ("E3-KIP-03", "kip", e3_k_masi_gerekiyor, BICIM_EMIR3),
    ("E3-KIP-04", "kip", e3_k_istiyorum, BICIM_EMIR3),
    ("E3-KIP-05", "kip", e3_k_devrik_meli, BICIM_EMIR3),
    ("E3-KIP-06", "kip", e3_k_denetim_meli_lazim, BICIM_EMIR3),
    ("E3-HAL-01", "hal", e3_h_devrik_mesafe, BICIM_EMIR3),
    ("E3-HAL-02", "hal", e3_h_yakin_uzak_dur, BICIM_EMIR3),
    ("E3-HAL-03", "hal", e3_h_ortasi, BICIM_EMIR3),
    ("E3-HAL-04", "hal", e3_h_yaklas_devrik, BICIM_EMIR3),
    ("E3-HAL-05", "hal", e3_h_denetim_iliski, BICIM_EMIR3),
    ("E3-ZAM-01", "zaman_kosul", e3_z_diginda, BICIM_EMIR3),
    ("E3-ZAM-02", "zaman_kosul", e3_z_diktan_sonra, BICIM_EMIR3),
    ("E3-ZAM-03", "zaman_kosul", e3_z_fena_olmaz, BICIM_EMIR3),
    ("E3-ZAM-04", "zaman_kosul", e3_z_uc_adim, BICIM_EMIR3),
    ("E3-ZAM-05", "zaman_kosul", e3_z_denetim_ip_ince, BICIM_EMIR3),
    ("E3-SOR-01", "soru", e3_s_iyoruz, BICIM_EMIR3),
    ("E3-SOR-02", "soru", e3_s_genis_simdiki, BICIM_SORU3),
    ("E3-SOR-03", "soru", e3_s_abil_gecmis, BICIM_SORU3),
    ("E3-SOR-04", "soru", e3_s_denetim_misin_mezmisin, BICIM_SORU3),
    ("E3-SAY-01", "sayi_olcu", e3_n_irtifa_yukselt, BICIM_EMIR3),
    ("E3-SAY-02", "sayi_olcu", e3_n_tirman_metre, BICIM_EMIR3),
    ("E3-SAY-03", "sayi_olcu", e3_n_aralikli_foto, BICIM_EMIR3),
    ("E3-SAY-04", "sayi_olcu", e3_n_don_yonlu_mutlak, BICIM_EMIR3),
    ("E3-SAY-05", "sayi_olcu", e3_n_denetim_yon_zarfi, BICIM_EMIR3),
    ("E3-SAY-06", "sayi_olcu", e3_n_bekle_sn_dk, BICIM_EMIR3),
]


# --- Çok-biçimli gerçekçi bozulma (ret çeşitliliği) -----------------------------------

_HARFLER = "abcçdefgğhıijklmnoöprsştuüvyz"


def _boz_cesitli(soz: str, rng: random.Random, mod: str) -> str | None:
    """Farklı gerçekçi yazım/ek bozulmaları üretir."""
    temiz = re.sub(r"[^\w]", "", soz)
    if len(temiz) < 3:
        return None
    if mod == "kirp":
        # Sondan 1-2 harf kes ("inme" -> "inm", "iskelede" -> "iskeled", "metreye" -> "metry")
        if len(temiz) < 4:
            return None
        return temiz[:-1] if rng.random() < 0.7 else temiz[:-2] + temiz[-1]
    if mod == "ikile_unlu":
        # Kaynaştırmasız ünlü ikileşmesi ("metreye" -> "metree", "dereceye" -> "derecee")
        if temiz.endswith(("ye", "ya")):
            return temiz[:-2] + temiz[-1]
        return temiz[:-1] + rng.choice("wqx")
    if mod == "takas_ek":
        # Son 3 harf içinde komşu takas ("inmeli" -> "inmeil", "kalkınca" -> "kalkınac")
        if len(temiz) < 4:
            return None
        p = len(temiz) - rng.choice([2, 3])
        if temiz[p] == temiz[p + 1]:
            return temiz[:p] + rng.choice(_HARFLER) + temiz[p + 1:]
        return temiz[:p] + temiz[p + 1] + temiz[p] + temiz[p + 2:]
    if mod == "sil_ic":
        # Ek veya kök içinden harf sil ("inemezsin" -> "inemrsin", "yaklaş" -> "yaklş")
        if len(temiz) < 4:
            return None
        p = rng.randrange(1, len(temiz) - 1)
        return temiz[:p] + temiz[p + 1:]
    if mod == "ekle":
        p = rng.randrange(1, len(temiz))
        return temiz[:p] + rng.choice(_HARFLER) + temiz[p:]
    return None


class Uretici3(uret2.Uretici):
    """uret2.Uretici üzerine genişletilmiş doğal kalıplar + çok-biçimli ret üreticisi."""

    def __init__(self, kok: Path, tohum: int = TOHUM, morf=None):
        super().__init__(kok, tohum, morf)
        # Baglam3 ile değiştir
        self.b_eg = Baglam3(self.rng, self.eg_yer, gel=False)
        self.b_gel = Baglam3(self.rng, self.gel_yer, gel=True)

    def _bicim(self, b, soru=False):
        return b.rng.choice(BICIM_SORU3 if soru else BICIM_EMIR3)

    def _r_eksik(self, b, kaliplar):
        r = b.rng
        n = r.choice([1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 45, 60, 90, 120])
        s, _ = b.sayi(n)
        secenek = [
            "yaklaş", "uzaklaş", "yanaş", "sokul", "ayrıl", "açıl",
            "oraya git", "şuraya in", "oraya bak", "ona yaklaş", "şuraya yaklaş",
            "buradan uzaklaş", "oradan ayrıl", "şuradan açıl", "oraya kon", "şuraya yanaş",
            "yüksel", "alçal", "biraz yüksel", "biraz alçal", "biraz tırman", "biraz in",
            "ileri git", "geri git", "sağa git", "sola git", "ileriye git", "geriye git",
            "sağa kay", "sola kay", "öne ilerle", "arkaya çekil", "biraz ilerle",
            f"{s} metre git", f"{s} metre ilerle", f"{s} metre kay", f"{s} derece çevir",
            f"{s} derece dön", f"{s} derece döndür", f"{s} metre uzaklaş", f"{s} metre yaklaş",
            "sağa dön", "sola dön", "dön", "çevir", "burnu çevir", "kamerayı doğrult",
            "kamerayı çevir", "hızını ayarla", "hızı değiştir", "hızı artır", "hızı düşür",
            "irtifayı ayarla", "irtifanı değiştir", "yüksekliği değiştir", "orada bekle",
            "şurada dur", "bir yere in", "hedefe git", "hedefe bak", "şunun yanına git",
            "onun üstüne in", "şuraya doğru git", f"{s} metre öteye git", f"{s} metre ötede bekle",
            "yönünü değiştir", "biraz yaklaş", "bir miktar uzaklaş", "biraz hızlan", "biraz yavaşla",
        ]
        cumle = r.choice(secenek)
        m = yuzey(cumle, self._bicim(b), ".")
        meta = self._tek_meta("ret", "eksik_arguman", "eksik_arguman", "R-eksik3")
        return m, reddet("eksik_arguman"), meta, self._sozluk([], b.yerler)

    def _r_kapsam(self, b, kaliplar):
        if self.rng.random() < 0.5:
            return super()._r_kapsam(b, kaliplar)
        r = b.rng
        ekstra_kapsam = [
            "motorları durdur", "motoru kapat", "acil motor kes", "pervaneyi kapat",
            "yükü aşağı bırak", "paketi bırak", "kargoyu teslim et", "kancayı aç",
            "farları aç", "led ışıkları yak", "lazer işaretçiyi aç", "sireni çal",
            "zoom yap", "kamerayı yakınlaştır", "kamerayı uzaklaştır", "gimbalı sıfırla",
            "beni takip etmeye başla", "hedefin etrafında çember çiz", "tur at", "daire çiz",
            "manuel moda geç", "spor moduna geç", "otomatik pilotu devreden çıkar",
            "pusulayı kalibre et", "hafıza kartını formatla", "tüm videoları sil",
            "alarmı etkinleştir", "hoparlörden anons yap", "gece görüşünü aç",
        ]
        cumle = r.choice(ekstra_kapsam)
        m = yuzey(cumle, self._bicim(b), ".")
        meta = self._tek_meta("ret", "kapsam_disi_eylem", "kapsam_disi", "R-kapsam3")
        return m, reddet("kapsam_disi"), meta, self._sozluk([], b.yerler)

    def _r_bozuk_ek_cesitli(self, b, kaliplar):
        """Hem uret2'nin uzaklık-tabanlı bozmasını hem de 5 gerçekçi bozma kipini üretir."""
        if self.rng.random() < 0.35:
            return super()._r_bozuk_ek(b, kaliplar)
        k = self.rng.choice(kaliplar)
        p = k[2](b)
        if p["denetim"] or p["fark_turu"] not in ("tek_ek", "ek_yuklem"):
            return None
        ta, tb = sade(p["a"]).split(" "), sade(p["b"]).split(" ")
        if len(ta) != len(tb):
            return None
        fark = [i for i in range(len(ta)) if ta[i] != tb[i]]
        if len(fark) != 1:
            return None
        idx = fark[0]
        hedef_soz = ta[idx] if self.rng.random() < 0.5 else tb[idx]
        mod = self.rng.choice(["kirp", "ikile_unlu", "takas_ek", "sil_ic", "ekle"])
        z = _boz_cesitli(hedef_soz, self.rng, mod)
        if not z or z.lower() in (ta[idx].lower(), tb[idx].lower()):
            return None
        if self.morf is not None and self.morf.analyze(z).analysis_results:
            return None
        tz = list(ta)
        tz[idx] = z
        bi = self.rng.randrange(len(k[3]))
        m = yuzey(" ".join(tz), k[3][bi], p["nokta"][0])
        meta = self._tek_meta(k[1], f"bozuk_ek_{mod}", "bozuk_ek", f"{k[0]}-{bi:02d}",
                              {**p["sozcukler"], "bozuk": z, "mod": mod}, kritik=p["guvenlik_kritik"])
        adlar = [h for h in str(p["sozcukler"].get("hedef", "")).split("|") if h]
        return m, reddet("anlasilmadi"), meta, self._sozluk(adlar, b.yerler)

    def _r_sozlukte_yok_dis(self, b, kaliplar):
        """Hem mevcut kalıplardan sözlük dışı yer hem de DIS_YERLER havuzundan doğal cümle üretir."""
        if self.rng.random() < 0.5:
            return super()._r_sozlukte_yok(b, kaliplar)
        # DIS_YERLER'den b.yerler içinde olmayan gerçek bir yer adı seç
        adaylar = [y for y in DIS_YERLER if y not in b.yerler]
        if not adaylar:
            return super()._r_sozlukte_yok(b, kaliplar)
        y = self.rng.choice(adaylar)
        ey = self.rng.choice([
            f"{c.hal(y, 'yonelme')} yaklaş",
            f"{c.hal(y, 'yonelme')} yanaş",
            f"{c.hal(y, 'yonelme')} in",
            f"{c.hal(y, 'ayrilma')} uzaklaş",
            f"{c.hal(y, 'belirtme')} fotoğrafla",
            f"{c.hal(y, 'yonelme')} bak",
            f"{c.hal(y, 'bulunma')} bekle",
        ])
        m = yuzey(ey, self.rng.choice(BICIM_EMIR3), ".")
        meta = self._tek_meta("hal", "sozlukte_olmayan_dis_yer", "sozlukte_yok", "R-dis-yer",
                              {"hedef": y}, kritik=True)
        return m, reddet("eksik_arguman"), meta, self._sozluk([], b.yerler, cikar=[y])

    def ret_ogeleri(self, bolum, b, kaliplar, dagilim, on_ek):
        # _r_bozuk_ek ve _r_sozlukte_yok yerine zenginleştirilmiş sürümleri kullan
        eski_ek = self._r_bozuk_ek
        eski_yok = self._r_sozlukte_yok
        self._r_bozuk_ek = self._r_bozuk_ek_cesitli
        self._r_sozlukte_yok = self._r_sozlukte_yok_dis
        try:
            return super().ret_ogeleri(bolum, b, kaliplar, dagilim, on_ek)
        finally:
            self._r_bozuk_ek = eski_ek
            self._r_sozlukte_yok = eski_yok


EGITIM3_RET = {
    "bozuk_ek": 1500, "bozuk_kok": 1200, "bozuk_yer": 1200, "sozlukte_yok": 1400,
    "eksik_arguman": 600, "celiski": 700, "kapsam_disi": 900, "soru": 800, "teyit": 700,
}  # toplam 9.000 ret öğesi
GEL3_RET = {
    "bozuk_ek": 80, "bozuk_kok": 70, "bozuk_yer": 70, "sozlukte_yok": 80,
    "eksik_arguman": 40, "celiski": 40, "kapsam_disi": 40, "soru": 40, "teyit": 40,
}  # toplam 500 ret öğesi
EGITIM3_GURULTU = {"soru_isaretsiz": 0.35, "ascii": 0.08, "kucuk_noktasiz": 0.08, "hata": 0.06}
GEL3_GURULTU = {"soru_isaretsiz": 0.40, "ascii": 0.10, "kucuk_noktasiz": 0.10, "hata": 0.07}


def egitim3_kaliplari():
    return uret2.egitim_kaliplari() + YENI_EGITIM_KALIPLARI3


def gelistirme3_kaliplari():
    # uret2'nin 12 geliştirme kalıbı + yeni kalıpların bir alt kümesi (çeşitli ama yerleri ve metinleri ayrı)
    return list(uret2.GELISTIRME_KALIPLARI)


def uret_hepsi(kok: Path, tohum: int = TOHUM, cift_kat: int = 4500, gel_kat: int = 135, morf=None) -> dict:
    eski = uret.ISARETLE
    uret.ISARETLE = True
    uret._ISARETLER.clear()
    try:
        u = Uretici3(kok, tohum, morf)
        eg_k = egitim3_kaliplari()
        gel_k = gelistirme3_kaliplari()
        eg_o, eg_e = u.ciftler("egitim3", u.b_eg, eg_k, cift_kat, EGITIM3_GURULTU, "TDE-E3")
        r_o, r_e = u.ret_ogeleri("egitim3", u.b_eg, eg_k, EGITIM3_RET, "TDE-E3")
        u.egitim_maske = {maskeli(o["metin"]) for o in eg_o + r_o}
        u.maske_denetimi = True
        g_o, g_e = u.ciftler("gelistirme3", u.b_gel, gel_k, gel_kat, GEL3_GURULTU, "TDE-G3")
        gr_o, gr_e = u.ret_ogeleri("gelistirme3", u.b_gel, gel_k, GEL3_RET, "TDE-G3")
    finally:
        uret.ISARETLE = eski
        uret._ISARETLER.clear()
    return {
        "egitim": (eg_o + r_o, eg_e + r_e),
        "gelistirme": (g_o + gr_o, g_e + gr_e),
        "uretici": u,
        "egitim_kaliplari": [k[0] for k in eg_k],
        "gelistirme_kaliplari": [k[0] for k in gel_k],
    }


def main(argv=None):
    import logging
    ap = argparse.ArgumentParser()
    ap.add_argument("--kok", default=".")
    ap.add_argument("--cikis", default="veri/egitim3")
    ap.add_argument("--tohum", type=int, default=TOHUM)
    ap.add_argument("--cift-kat", type=int, default=4500)
    ap.add_argument("--gel-kat", type=int, default=135)
    ap.add_argument("--zemberek-yok", action="store_true")
    a = ap.parse_args(argv)
    logging.disable(logging.WARNING)
    morf = None
    if not a.zemberek_yok:
        try:
            from zemberek import TurkishMorphology  # pyright: ignore[reportMissingImports]
            morf = TurkishMorphology.create_with_defaults()
        except Exception as e:
            print("uyarı: Zemberek yüklenemedi, morfsüz devam:", e)
    kok = Path(a.kok)
    s = uret_hepsi(kok, a.tohum, a.cift_kat, a.gel_kat, morf=morf)
    out = kok / a.cikis
    out.mkdir(parents=True, exist_ok=True)
    for ad in ("egitim", "gelistirme"):
        ogeler, etiketler = s[ad]
        r = uret2.gidis_donus(ogeler, etiketler)
        print(f"{ad}: {len(ogeler)} öğe; gidiş-dönüş {r['basari']}/{r['oge']}", r["hatalar"][:3])
        if r["basari"] != r["oge"]:
            raise RuntimeError(f"{ad} gidiş-dönüş hatası: {r['hatalar'][:5]}")
        (out / f"{ad}.jsonl").write_text(
            "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler), encoding="utf-8"
        )
        (out / f"{ad}_etiket.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in etiketler), encoding="utf-8"
        )
    u = s["uretici"]
    bilgi = {
        "tohum": a.tohum,
        "egitim_oge": len(s["egitim"][0]),
        "gelistirme_oge": len(s["gelistirme"][0]),
        "egitim_kalip_sayisi": len(s["egitim_kaliplari"]),
        "gelistirme_kalip_sayisi": len(s["gelistirme_kaliplari"]),
        "egitim_yer": u.eg_yer,
        "gelistirme_yer": u.gel_yer,
        "esanlam_egitim": ESANLAM3,
        "esanlam_gelistirme": ESANLAM3_GEL,
        "sayac": {"|".join(k): v for k, v in sorted(u.say.items())},
    }
    (out / "uretim_bilgisi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")
    print("yazıldı:", out)


if __name__ == "__main__":
    main()
