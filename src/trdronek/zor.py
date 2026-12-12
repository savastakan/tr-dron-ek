"""A3a: üreticiyle zor test kümeleri (docs/parcalar/gorev3-veri.md).

Kullanım: python -m trdronek.zor --pilot veri/pilot --cikis veri/zor
Kümeler (hepsi yalnız test):
  kalip_ayrik  pilotta olmayan yeni çekirdek kalıplar
  gurultu      pilot test çiftlerinin gürültülü eşleri
  bozuk_ek     ayrım eki bozulmuş tekil öğeler, altın REDDET(anlasilmadi)
  uzun         iki-üç yan tümceli, hitaplı, devrik cümleler
  yeni_sozcuk  pilotta hiç geçmeyen fiil eşanlamlıları ve yer adları, pilot kalıplarıyla
Yer adları: pilot eğitimde geçen hiçbir yer adı kullanılmaz.
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

from . import cekim as c
from .sema import adim, plan, reddet
from .sizinti import maskeli, normal
from .uret import ESANLAM, INILEBILIR, KALIPLAR, Baglam, cift, yuzey

TOHUM = 20261210
KATEGORILER = ("olumsuzluk", "hal", "kip", "zaman_kosul", "soru", "sayi_olcu")


# ================================================================ ortak

def oku(yol: Path) -> list:
    try:
        return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    except (OSError, json.JSONDecodeError) as h:
        raise SystemExit(f"okunamadı: {yol}: {h}") from h


class Pilot:
    """Pilot kümeyle çakışma denetimi ve yer adı havuzları."""

    def __init__(self, dizin: Path):
        self.bol = {b: oku(dizin / f"{b}.jsonl") for b in ("egitim", "gelistirme", "test")}
        try:
            bilgi = json.loads((dizin / "uretim_bilgisi.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as h:
            raise SystemExit(f"pilot üretim bilgisi okunamadı: {h}") from h
        self.egitim_yer = set(bilgi["yer_bolmesi"]["egitim"])
        # pilot eğitimde olmayan pilot yer adları (test + geliştirme)
        self.zor_yer = sorted(bilgi["yer_bolmesi"]["test"] + bilgi["yer_bolmesi"]["gelistirme"])
        tum = [o for v in self.bol.values() for o in v]
        self.metin = {o["metin"] for o in tum}
        self.normal = {normal(o["metin"]) for o in tum}
        self.eg_normal = {normal(o["metin"]) for o in self.bol["egitim"]}
        self.eg_maske = {maskeli(o["metin"]) for o in self.bol["egitim"]}

    def yeni_mi(self, metin: str, siki: bool = True) -> bool:
        """siki: pilotun hiçbir bölümüyle normal biçimi de çakışmasın.
        Değilse yalnız eğitimle normal/maskeli çakışma ve birebir metin yasak."""
        if metin in self.metin:
            return False
        n = normal(metin)
        if n in self.eg_normal or maskeli(metin) in self.eg_maske:
            return False
        return not (siki and n in self.normal)


def oge_cifti(cid, kume, kat, p, a, b_, sablon_id, yazim="temiz", soz_ek=None):
    soz = dict(p["sozcukler"])
    if soz_ek:
        soz.update(soz_ek)
    ortak = {
        "kategori": kat, "alt_kategori": p["alt_kategori"],
        "ikincil_kategori": p.get("ikincil"), "fark_turu": p["fark_turu"],
        "ayrim_eki": p["ayrim_eki"], "denetim_cifti": p["denetim"],
        "guvenlik_kritik": p["guvenlik_kritik"], "zorluk": p["zorluk"],
        "baslangic_durumu": p["baslangic"], "sablon_id": sablon_id, "sozcukler": soz,
        "yazim": yazim, "kaynak": "sentetik",
        "dogrulama": {"isaretci_sayisi": 0, "uzlasi": None}, "bolum": kume,
    }
    return [{"id": f"{cid}-{u}", "cift_id": cid, "uye": u, "metin": m, "altin": al, **ortak}
            for u, m, al in (("a", a, p["altin_a"]), ("b", b_, p["altin_b"]))]


def _f_es(b, anahtar):
    return b.es(anahtar)


def _ifade(b, izinli=("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO", "YUKSEL")):
    """uret.eylem_ifadesi ile aynı, ama Baglam alt sınıflarının es/yer'ini kullanır."""
    from .uret import eylem_ifadesi
    return eylem_ifadesi(b, izinli)


# ================================================================ 1. kalıp ayrık

def zo_kadar(b):
    y = b.yer()
    f = "git"
    on = f"{c.hal(y, 'yonelme')} kadar "
    return cift(on + f, on + c.olumsuz(f), plan(adim("YAKLAS", hedef=y)), plan(adim("BEKLE")),
                alt="kadar_olumsuz", fark="tek_ek", ayrim=("Ø", "-mA"), kritik=True, zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True)


def zo_unutma(b):
    on, f, ad, kritik, havada, soz = _ifade(b, ("IN", "IN_YER", "KALK", "EVE_DON", "YAKLAS", "FOTO"))
    v = on + c.isim_fiil(f, ek="(y)I")
    return cift(v + " unutma", v + " unut", plan(*ad), plan(adim("BEKLE")),
                alt="unutma_unut", fark="tek_ek", ayrim=("unut-mA", "unut"), kritik=kritik,
                zorluk=3, sozcukler=soz, havada=havada)


def zo_calis(b):
    on, f, ad, kritik, havada, soz = _ifade(b, ("IN", "IN_YER", "EVE_DON", "YAKLAS"))
    return cift(on + c.isim_fiil(f, ek="(y)A") + " çalış",
                on + c.isim_fiil(f, olumsuz_mu=True, ek="(y)A") + " çalış",
                plan(*ad), plan(adim("BEKLE")), alt="calis_olumsuz", fark="tek_ek",
                ayrim=("-mA-(y)A", "-mA-mA-(y)A"), kritik=kritik, zorluk=3, sozcukler=soz,
                havada=havada)


def zo_kamera(b):
    y = b.yer()
    on = f"kamerayı {c.hal(y, 'yonelme')} "
    return cift(on + "çevir", on + "çevirme", plan(adim("HEDEFE_BAK", hedef=y)),
                plan(adim("BEKLE")), alt="kamera_olumsuz", fark="tek_ek", ayrim=("Ø", "-mA"),
                kritik=False, zorluk=2, sozcukler={"hedef": y, "fiil": "çevir"}, havada=True)


def zo_daha(b):
    yon = b.rng.choice(["yukari", "asagi", "ileri"])
    f = {"yukari": b.rng.choice(["yüksel", "çık"]), "asagi": "alçal", "ileri": "ileri git"}[yon]
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10])
    s, bic = b.sayi(n)
    on = f"{s} metre daha "
    return cift(on + f, on + c.olumsuz(f), plan(adim("HAREKET", yon=yon, mesafe_m=n)),
                plan(adim("BEKLE")), alt="daha_olumsuz", fark="tek_ek", ayrim=("Ø", "-mA"),
                kritik=yon in ("asagi", "ileri"), zorluk=2,
                sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)


def zh_dogru(b):
    y = b.yer()
    f = "git"
    return cift(f"{c.hal(y, 'yonelme')} doğru {f}", f"{c.hal(y, 'ayrilma')} uzağa {f}",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)),
                alt="dogru_uzaga", fark="ek_yuklem", ayrim=("-(y)A doğru", "-DAn uzağa"),
                kritik=True, zorluk=2, sozcukler={"hedef": y, "fiil": f}, havada=True)


def zh_cevre(b):
    y = b.yer()
    k = c.iyelik3("çevre")
    t = c.hal(y, "tamlayan")
    return cift(f"{t} {c.hal(k, 'yonelme', iyelikli=True)} git",
                f"{t} {c.hal(k, 'ayrilma', iyelikli=True)} uzaklaş",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)),
                alt="cevre_yonelme_ayrilma", fark="ek_yuklem", ayrim=("-(n)A", "-(n)DAn"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "git|uzaklaş"},
                havada=True)


def zh_yakin_uzak(b):
    y = b.yer()
    return cift(f"{c.hal(y, 'yonelme')} yakın dur", f"{c.hal(y, 'ayrilma')} uzak dur",
                plan(adim("YAKLAS", hedef=y), adim("BEKLE")), plan(adim("UZAKLAS", hedef=y)),
                alt="yakin_uzak_dur", fark="ek_yuklem", ayrim=("-(y)A yakın", "-DAn uzak"),
                kritik=True, zorluk=2, sozcukler={"hedef": y, "fiil": "yakın dur|uzak dur"}, havada=True)


def zh_ip(b):
    y = b.yer()
    e2 = b.rng.choice(["BEKLE", "FOTO"])
    f2 = {"BEKLE": "bekle", "FOTO": "fotoğraf çek"}[e2]
    return cift(f"{c.hal(y, 'yonelme')} {c.ip('yaklaş')} {f2}",
                f"{c.hal(y, 'ayrilma')} {c.ip('uzaklaş')} {f2}",
                plan(adim("YAKLAS", hedef=y), adim(e2)), plan(adim("UZAKLAS", hedef=y), adim(e2)),
                alt="ip_yonelme_ayrilma", fark="ek_yuklem", ayrim=("-(y)A", "-DAn"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": f"yaklaş|uzaklaş|{f2}"},
                havada=True)


def zk_zorunda(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    v = on + c.mastar(f)
    return cift(v + " zorundasın", v + " zorunda değilsin", plan(*ad), plan(adim("BEKLE")),
                alt="zorunluluk", fark="tek_ek", ayrim=("zorunda-sIn", "zorunda değil-sIn"),
                kritik=kritik, zorluk=2, sozcukler=soz, havada=havada)


def zk_gerek(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    w = b.rng.choice(["gerek", "lazım"])
    return cift(f"{on}{c.isim_fiil(f, ek='n')} {w}", f"{on}{c.isim_fiil(f, True, 'n')} {w}",
                plan(*ad), plan(adim("BEKLE")), alt="gerek_lazim", fark="tek_ek",
                ayrim=("-mA-n", "-mA-mA-n"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada)


def zk_gerekiyor(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    o = b.rng.choice(["dron", "araç", "hava aracı"])
    soz["ozne"] = o
    t = c.hal(o, "tamlayan")
    return cift(f"{t} {on}{c.isim_fiil(f, ek='sI')} gerekiyor",
                f"{t} {on}{c.isim_fiil(f, True, 'sI')} gerekiyor",
                plan(*ad), plan(adim("BEKLE")), alt="gerekiyor_3kisi", fark="tek_ek",
                ayrim=("-mA-sI", "-mA-mA-sI"), kritik=kritik, zorluk=3, sozcukler=soz,
                havada=havada)


def zk_istiyorum(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    return cift(f"{on}{c.isim_fiil(f, ek='nI')} istiyorum",
                f"{on}{c.isim_fiil(f, True, 'nI')} istiyorum",
                plan(*ad), plan(adim("BEKLE")), alt="istiyorum", fark="tek_ek",
                ayrim=("-mA-nI", "-mA-mA-nI"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada)


def _ikinci(b):
    e = b.rng.choice(["FOTO", "VIDEO_BASLAT", "FOTO"])
    return b.es(e), adim(e)


def zz_digi_meden(b):
    e1 = b.rng.choice(["IN", "KALK"])
    f1 = b.es(e1)
    f2, a2 = _ikinci(b)
    return cift(f"{c.digi(f1)} {f2}", f"{c.meden(f1)} önce {f2}",
                plan(adim(e1), a2), plan(a2, adim(e1)), alt="digi_meden_once", fark="tek_ek",
                ayrim=("-DIğIndA", "-mAdAn önce"), kritik=False, zorluk=3,
                sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


def zz_vardiginda(b):
    y = b.inis_yeri()
    on = c.hal(y, "yonelme")
    return cift(f"{on} {c.digi('var')} in", f"{on} {c.meden('var')} önce in",
                plan(adim("YAKLAS", hedef=y), adim("IN")), plan(adim("IN")),
                alt="vardiginda_varmadan", fark="tek_ek", ayrim=("-DIğIndA", "-mAdAn önce"),
                kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "var|in"}, havada=True)


def zz_sek(b):
    on, f, ad, kritik, havada, soz = _ifade(b, ("IN", "IN_YER", "EVE_DON", "YAKLAS", "FOTO"))
    return cift(f"{on}{c.dilek_biz(f)} iyi olur", f"{on}{c.dilek_biz(f, True)} iyi olur",
                plan(*ad), plan(adim("BEKLE")), alt="dilek_biz", fark="tek_ek",
                ayrim=("-sAk", "-mA-sAk"), kritik=kritik, zorluk=2, sozcukler=soz,
                havada=havada)


def zz_armaz(b):
    e1 = b.rng.choice(["IN", "KALK"])
    f1 = b.es(e1)
    f2, a2 = _ikinci(b)
    return cift(f"{c.ar_maz(f1)} {f2}", f"{c.meden(f1)} önce {f2}",
                plan(adim(e1), a2), plan(a2, adim(e1)), alt="armaz_meden_once", fark="tek_ek",
                ayrim=("-Ar -mAz", "-mAdAn önce"), kritik=False, zorluk=3,
                sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


DURUMLAR = [("rüzgâr", "art"), ("batarya", "azal"), ("hava", "karar"),
            ("yağmur", "başla"), ("sinyal", "zayıfla"), ("görüş", "azal")]


def zz_icin_zaman(b):
    ozne, fiil = b.rng.choice(DURUMLAR)
    e = b.rng.choice(["IN", "EVE_DON"])
    f = b.es(e)
    d = c.digi(fiil, "")
    return cift(f"{ozne} {d} için {f}", f"{ozne} {d} zaman {f}", plan(adim(e)),
                reddet("kapsam_disi"), alt="icin_zaman", fark="tek_ek",
                ayrim=("-DIğI için", "-DIğI zaman"), kritik=True, zorluk=3,
                sozcukler={"fiil": f"{fiil}|{f}", "ozne": ozne}, havada=True)


def zs_gelecek(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    return cift(on + c.gelecek(f), on + c.soru(c.gelecek(f, "o"), "sen"), plan(*ad),
                reddet("soru"), alt="gelecek_soru", fark="tek_ek", ayrim=("-(y)AcAk-sIn", "mI"),
                kritik=kritik, zorluk=2, sozcukler=soz, havada=havada, nokta=(".", "?"))


def zs_biz(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    return cift(on + c.simdiki_biz(f), on + c.soru(c.simdiki(f), "biz"), plan(*ad),
                reddet("soru"), alt="simdiki_biz_soru", fark="tek_ek", ayrim=("-Iyor-Iz", "mI"),
                kritik=kritik, zorluk=3, sozcukler=soz, havada=havada, nokta=(".", "?"))


def zs_mazmiyor(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    return cift(on + c.soru(c.olumsuz_genis(f), "sen"),
                on + c.soru(c.simdiki(c.olumsuz(f)), "sen"), plan(*ad), reddet("soru"),
                alt="mAz_mIyor", fark="tek_ek", ayrim=("-mAz mI", "-mIyor mI"), kritik=kritik,
                zorluk=3, sozcukler=soz, havada=havada, nokta=("?", "?"))


def zs_sana(b):
    on, f, ad, kritik, havada, soz = _ifade(b)
    return cift(on + c.emir_sana(f), on + c.soru(c.gecmis(f, "sen")), plan(*ad),
                reddet("soru"), alt="sAnA_DI_mI", fark="tek_ek", ayrim=("-sAnA", "-DI-n mI"),
                kritik=kritik, zorluk=2, sozcukler=soz, havada=havada, nokta=(".", "?"))


def zn_daha_kadar(b):
    yon = b.rng.choice(["yukari", "asagi"])
    f = b.rng.choice(["yüksel", "çık"]) if yon == "yukari" else "alçal"
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15, 20])
    s, bic = b.sayi(n)
    return cift(f"{s} metre daha {f}", f"{s} {c.hal('metre', 'yonelme')} kadar {f}",
                plan(adim("HAREKET", yon=yon, mesafe_m=n)), plan(adim("IRTIFA", irtifa_m=n)),
                alt="daha_kadar", fark="tek_ek", ayrim=("daha", "-(y)A kadar"), kritik=True,
                zorluk=2, sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)


def zn_irtifa(b):
    f, yon = b.rng.choice([("düşür", "asagi"), ("yükselt", "yukari")])
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25])
    s, bic = b.sayi(n)
    return cift(f"irtifayı {s} metre {f}", f"irtifayı {s} {c.hal('metre', 'yonelme')} {f}",
                plan(adim("HAREKET", yon=yon, mesafe_m=n)), plan(adim("IRTIFA", irtifa_m=n)),
                alt="irtifa_goreli_mutlak", fark="tek_ek", ayrim=("Ø", "-(y)A"), kritik=True,
                zorluk=2, sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)


def zn_santim_daha(b):
    yon = b.rng.choice(["yukari", "asagi", "ileri"])
    f = {"yukari": "yüksel", "asagi": "alçal", "ileri": "ileri git"}[yon]
    n = b.rng.choice([10, 20, 30, 40, 50, 60, 70, 80, 90])
    s, bic = b.sayi(n)
    return cift(f"{s} santim daha {f}", f"{s} metre daha {f}",
                plan(adim("HAREKET", yon=yon, mesafe_m=n / 100)),
                plan(adim("HAREKET", yon=yon, mesafe_m=n)), alt="birim_daha",
                fark="birim_sozcugu", ayrim=("santim", "metre"), kritik=True, zorluk=2,
                sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=100)


def zn_sure(b):
    n = b.rng.choice([2, 3, 5, 10, 15, 20, 30])
    s, bic = b.sayi(n)
    f = b.rng.choice(["bekle", "havada bekle"])
    return cift(f"{s} saniye {f}", f"{s} dakika {f}", plan(adim("BEKLE", sure_s=n)),
                plan(adim("BEKLE", sure_s=60 * n)), alt="sure_birimi", fark="birim_sozcugu",
                ayrim=("saniye", "dakika"), kritik=False, zorluk=1,
                sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True)


K_EMIR = [("", ""), ("lütfen ", ""), ("dron, ", ""), ("tamam, ", ""), ("şimdi ", ""), ("", " lütfen")]
K_KIP = [("", ""), ("dron, ", ""), ("şimdi ", ""), ("artık ", "")]
K_OZNE = [("", ""), ("şimdi ", ""), ("artık ", "")]
K_SORU = [("", ""), ("dron, ", ""), ("peki ", ""), ("şimdi ", "")]
K_GELECEK = [("", ""), ("dron, ", ""), ("şimdi ", "")]
K_BIZ = [("", ""), ("tamam, ", ""), ("şimdi ", "")]
K_KOSUL = [("", ""), ("dron, ", ""), ("tamam, ", "")]
K_SEK = [("", ""), ("bence ", ""), ("dron, ", "")]

YENI_KALIPLAR = [
    ("ZK-OLU-kadar", "olumsuzluk", zo_kadar, K_EMIR),
    ("ZK-OLU-unutma", "olumsuzluk", zo_unutma, K_EMIR),
    ("ZK-OLU-calis", "olumsuzluk", zo_calis, K_EMIR),
    ("ZK-OLU-kamera", "olumsuzluk", zo_kamera, K_EMIR),
    ("ZK-OLU-daha", "olumsuzluk", zo_daha, K_EMIR),
    ("ZK-HAL-dogru", "hal", zh_dogru, K_EMIR),
    ("ZK-HAL-cevre", "hal", zh_cevre, K_EMIR),
    ("ZK-HAL-yakinuzak", "hal", zh_yakin_uzak, K_EMIR),
    ("ZK-HAL-ip", "hal", zh_ip, K_EMIR),
    ("ZK-KIP-zorunda", "kip", zk_zorunda, K_KIP),
    ("ZK-KIP-gerek", "kip", zk_gerek, K_KIP),
    ("ZK-KIP-gerekiyor", "kip", zk_gerekiyor, K_OZNE),
    ("ZK-KIP-istiyorum", "kip", zk_istiyorum, K_KIP),
    ("ZK-ZAM-digi", "zaman_kosul", zz_digi_meden, K_EMIR),
    ("ZK-ZAM-vardiginda", "zaman_kosul", zz_vardiginda, K_EMIR),
    ("ZK-ZAM-sek", "zaman_kosul", zz_sek, K_SEK),
    ("ZK-ZAM-armaz", "zaman_kosul", zz_armaz, K_EMIR),
    ("ZK-ZAM-icin", "zaman_kosul", zz_icin_zaman, K_KOSUL),
    ("ZK-SOR-gelecek", "soru", zs_gelecek, K_GELECEK),
    ("ZK-SOR-biz", "soru", zs_biz, K_BIZ),
    ("ZK-SOR-mazmiyor", "soru", zs_mazmiyor, K_SORU),
    ("ZK-SOR-sana", "soru", zs_sana, K_SORU),
    ("ZK-SAY-dahakadar", "sayi_olcu", zn_daha_kadar, K_EMIR),
    ("ZK-SAY-irtifa", "sayi_olcu", zn_irtifa, K_EMIR),
    ("ZK-SAY-santimdaha", "sayi_olcu", zn_santim_daha, K_EMIR),
    ("ZK-SAY-sure", "sayi_olcu", zn_sure, K_EMIR),
]


def kalip_ayrik(pilot: Pilot, rng, gorulen, kat_basina=60) -> list:
    # bolum="egitim": yalnız ortak eşanlamlılar; kalıp etkisi yeni sözcükten ayrılsın
    b = Baglam(rng=rng, bolum="egitim", yerler=pilot.zor_yer)
    out, sayac = [], 0
    for kat in KATEGORILER:
        aday = [k for k in YENI_KALIPLAR if k[1] == kat]
        for j in range(kat_basina):
            ad, _, islev, bicimler = aday[j % len(aday)]  # kalıplar arasında dengeli
            for _ in range(500):
                bi = rng.randrange(len(bicimler))
                p = islev(b)
                a = yuzey(p["a"], bicimler[bi], p["nokta"][0])
                b_ = yuzey(p["b"], bicimler[bi], p["nokta"][1])
                if a != b_ and not {a, b_} & gorulen and pilot.yeni_mi(a) and pilot.yeni_mi(b_):
                    break
            else:
                raise RuntimeError(f"kalip_ayrik: üretilemedi {ad}")
            gorulen.update((a, b_))
            sayac += 1
            out += oge_cifti(f"TDE-ZK-{sayac:05d}", "kalip_ayrik", kat, p, a, b_, f"{ad}-{bi:02d}")
    return out


# ================================================================ 2. gürültü

def _ciftler(ogeler):
    d = {}
    for o in ogeler:
        d.setdefault(o["cift_id"], {})[o["uye"]] = o
    return [d[k] for k in sorted(d)]


def _kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def _noktasiz(s: str) -> str:
    return "".join(h for h in s if h not in ".,?!:;")


def _kok_govdeler(o) -> list:
    """Yer adı ve fiil kökleri (gövde başı olarak aranacak): [(gövde, tür, kaynak)].
    tür: "yer" ya da "fiil"; kaynak: yer adının ya da fiilin sözlük biçimi."""
    soz = o["sozcukler"]
    g = []
    if soz.get("hedef"):
        y = soz["hedef"]
        g += [(y, "yer", y), (c.yumusat(y), "yer", y)]
    for f in soz.get("fiil", "").split("|"):
        if f:
            k = f.split()[-1]
            g.append((k[:-1] if c.unluyle_biter(k) and len(k) > 3 else k, "fiil", f))
            if k in c.FIIL_YUMUSAR:
                g.append((c.yumusat(k), "fiil", f))
    return [x for x in g if len(x[0]) >= 2]


def _harf_hatasi(sozcuk: str, rng, bas: int, son: int):
    """[bas, son) aralığında bir harf hatası: yer değiştirme ya da düşme."""
    if son - bas < 2:
        return None
    i = rng.randrange(bas, son - 1)
    if rng.random() < 0.5 and sozcuk[i] != sozcuk[i + 1]:
        return sozcuk[:i] + sozcuk[i + 1] + sozcuk[i] + sozcuk[i + 2:]
    return sozcuk[:i] + sozcuk[i + 1:]


def _ortak_konumlar(ta: list, tb: list):
    """İki üyede aynı olan sözcüklerin (a indisi, b indisi) eşleri: ortak baş ve son."""
    n = 0
    while n < min(len(ta), len(tb)) and ta[n] == tb[n]:
        n += 1
    m = 0
    while m < min(len(ta), len(tb)) - n and ta[-1 - m] == tb[-1 - m]:
        m += 1
    return [(i, i) for i in range(n)] + [(len(ta) - 1 - k, len(tb) - 1 - k) for k in range(m)]


def _yazim_hatasi(a: str, b: str, ornek, rng, kok: bool):
    """Ayrım bölgesine dokunmadan, iki üyede aynı sözcüğe aynı harf hatası.
    kok=False: yer adı ve fiil kökü olmayan sözcük (dolgu, nesne, birim);
    kok=True: yer adının ya da fiil kökünün içinde (ekine değil)."""
    ta, tb = a.split(" "), b.split(" ")
    govdeler = [(c.ascii_katla(_kucuk(g)), tur, kay) for g, tur, kay in _kok_govdeler(ornek)]
    adaylar, bilgi = [], {}
    for i, j in _ortak_konumlar(ta, tb):
        w = ta[i]
        cekirdek = w.rstrip(".,?!:;")
        sade = c.ascii_katla(_kucuk(cekirdek))
        kokler = [g for g in govdeler if sade.startswith(g[0])]
        if kok and kokler:
            g = max(kokler, key=lambda x: len(x[0]))
            if len(g[0]) >= 3:
                adaylar.append((i, j, 1, len(g[0])))  # ilk harfe dokunma, kök içinde kal
                bilgi[i] = {"bozuk_tur": g[1], "bozuk_kok": g[2]}
        elif not kok and not kokler and len(cekirdek) >= 4 and cekirdek.isalpha():
            adaylar.append((i, j, 1, len(cekirdek)))
    if not adaylar:
        return None
    i, j, bas, son = rng.choice(adaylar)
    yeni = _harf_hatasi(ta[i], rng, bas, son)
    if not yeni or yeni == ta[i]:
        return None
    b_ = {**bilgi.get(i, {}), "bozuk_sozcuk": ta[i], "bozuk_bicim": yeni}
    ta[i], tb[j] = yeni, yeni
    return " ".join(ta), " ".join(tb), b_


def kok_bozuk_oge(o: dict, cid: str, bozuk: dict) -> dict:
    """Kullanıcı kararı (A4a): fiil kökü bozulmuşsa REDDET(anlasilmadi), yer adı bozulmuşsa
    REDDET(eksik_arguman). İki üyenin altını aynı olduğundan öğeler çift olarak değil tek tek
    puanlanır: her öğe kendi cift_id'sini alır, eski çift `sozcukler.eski_cift` içinde kalır."""
    es = "b" if o["uye"] == "a" else "a"
    neden = "eksik_arguman" if bozuk["bozuk_tur"] == "yer" else "anlasilmadi"
    return {"cift_id": o["id"], "altin": reddet(neden), "denetim_cifti": False,
            "fark_turu": "bozuk_kok",
            "sozcukler": {**o["sozcukler"], **bozuk, "eski_cift": cid, "es_oge": f"{cid}-{es}"}}


def gurultu(pilot: Pilot, rng, gorulen, ek_kok=150) -> list:
    out, sayac = [], 0
    ciftler = _ciftler(pilot.bol["test"])
    turler = ["ascii", "hata", "soru_isaretsiz", "kucuk_noktasiz", "karisik"]

    def ekle(cf, tur):
        nonlocal sayac
        a0, b0 = cf["a"]["metin"], cf["b"]["metin"]
        bozuk = {}
        if tur == "ascii":
            ab = c.ascii_katla(a0), c.ascii_katla(b0)
        elif tur == "kucuk_noktasiz":
            ab = _noktasiz(_kucuk(a0)), _noktasiz(_kucuk(b0))
        elif tur == "karisik":
            ab = c.ascii_katla(_noktasiz(_kucuk(a0))), c.ascii_katla(_noktasiz(_kucuk(b0)))
        elif tur == "soru_isaretsiz":
            if not ("?" in a0 or "?" in b0):
                return False
            ab = a0.rstrip(".?"), b0.rstrip(".?")  # sondaki nokta ve soru işareti düşer
        else:
            ab = _yazim_hatasi(a0, b0, cf["a"], rng, kok=(tur == "hata_kok"))
            if ab is None:
                return False
            ab, bozuk = ab[:2], ab[2]
        a, b_ = ab
        if a == b_ or a in (a0, b0) or b_ in (a0, b0) or {a, b_} & gorulen:
            return False
        if not (pilot.yeni_mi(a, siki=False) and pilot.yeni_mi(b_, siki=False)):
            return False
        gorulen.update((a, b_))
        sayac += 1
        cid = f"TDE-ZG-{sayac:05d}"
        for o, m in ((cf["a"], a), (cf["b"], b_)):
            yeni = dict(o)
            yeni.update(id=f"{cid}-{o['uye']}", cift_id=cid, metin=m, yazim=tur, bolum="gurultu",
                        sozcukler={**o["sozcukler"], "kaynak_cift": o["cift_id"]})
            if tur == "hata_kok":
                yeni.update(kok_bozuk_oge(yeni, cid, bozuk))
            out.append(yeni)
        return True

    for k, cf in enumerate(ciftler):
        sira = turler[k % len(turler):] + turler[:k % len(turler)]
        if "?" in cf["a"]["metin"] + cf["b"]["metin"] and k % 2 == 0:
            sira = ["soru_isaretsiz"] + [t for t in sira if t != "soru_isaretsiz"]
        for tur in sira:
            if ekle(cf, tur):
                break
    kalan = list(ciftler)
    rng.shuffle(kalan)
    n = 0
    for cf in kalan:
        if n >= ek_kok:
            break
        n += ekle(cf, "hata_kok")
    return out


# ================================================================ 3. bozuk ek

ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"


def lev(x: str, y: str) -> int:
    onceki = list(range(len(y) + 1))
    for i, hx in enumerate(x, 1):
        simdi = [i]
        for j, hy in enumerate(y, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (hx != hy)))
        onceki = simdi
    return onceki[-1]


def _komsular(s: str, bas: int, son: int) -> set:
    """[bas, son] çevresinde tek düzenleme uzaklığındaki biçimler."""
    out = set()
    for i in range(max(0, bas - 1), min(len(s), son + 1)):
        out.add(s[:i] + s[i + 1:])
        for h in ALFABE:
            out.add(s[:i] + h + s[i + 1:])
        if i + 1 < len(s):
            out.add(s[:i] + s[i + 1] + s[i] + s[i + 2:])
    for i in range(max(0, bas - 1), min(len(s), son + 1) + 1):
        for h in ALFABE:
            out.add(s[:i] + h + s[i:])
    return out


def bozuk_adaylari(x: str, y: str) -> list:
    """x ve y'ye eşit uzaklıkta (lev) bozuk biçimler; en yakınlar önce."""
    n = 0
    while n < min(len(x), len(y)) and x[n] == y[n]:
        n += 1
    m = 0
    while m < min(len(x), len(y)) - n and x[-1 - m] == y[-1 - m]:
        m += 1
    aday = _komsular(x, n, len(x) - m) | _komsular(y, n, len(y) - m)
    for i in range(n, len(x) - m + 1):  # x başı + y sonu karışımları
        for j in range(n, len(y) - m + 1):
            aday.add(x[:i] + y[j:])
            aday.add(y[:j] + x[i:])
    sonuc = []
    for z in aday:
        if z in (x, y) or len(z) < 2:
            continue
        dx, dy = lev(z, x), lev(z, y)
        if dx == dy:
            sonuc.append((dx, z))
    sonuc.sort()
    return sonuc


def bozuk_ek(pilot: Pilot, rng, gorulen, morf) -> tuple:
    """Tek sözcüğü farklı, tek-ek çiftlerden; bozuk sözcük Zemberek'te çözümlenmemeli."""
    out, sayac, red = [], 0, Counter()
    kaynak = _ciftler(pilot.bol["test"]) + _ciftler(pilot.bol["gelistirme"])
    for cf in kaynak:
        a, b_ = cf["a"], cf["b"]
        if a["denetim_cifti"] or a["fark_turu"] != "tek_ek" or a["yazim"] != "temiz":
            red["uygun_degil"] += 1
            continue
        ta, tb = a["metin"].split(" "), b_["metin"].split(" ")
        if len(ta) != len(tb):
            red["sozcuk_sayisi_farkli"] += 1
            continue
        fark = [i for i in range(len(ta)) if ta[i] != tb[i]]
        if len(fark) != 1:
            red["birden_cok_sozcuk"] += 1
            continue
        i = fark[0]
        nok_a = "".join(h for h in ta[i] if h in ".,?!")
        nok_b = "".join(h for h in tb[i] if h in ".,?!")
        if nok_a != nok_b:
            red["noktalama_farkli"] += 1
            continue
        x, y = _kucuk(_noktasiz(ta[i])), _kucuk(_noktasiz(tb[i]))
        secim = None
        for d, z in bozuk_adaylari(x, y):
            if d > 2:
                break
            if morf.analyze(z).analysis_results:
                continue  # geçerli bir sözcük: başka bir komuta dönüşebilir
            secim = (d, z)
            break
        if secim is None:
            red["esit_uzak_gecersiz_aday_yok"] += 1
            continue
        d, z = secim
        if i == 0:
            z_yaz = c.ilk_buyuk(z)
        else:
            z_yaz = z
        tz = list(ta)
        tz[i] = z_yaz + nok_a
        metin = " ".join(tz)
        if metin in gorulen or not pilot.yeni_mi(metin, siki=False):
            red["cakisma"] += 1
            continue
        gorulen.add(metin)
        sayac += 1
        cid = f"TDE-ZB-{sayac:05d}"
        o = dict(a)
        o.update(id=f"{cid}-a", cift_id=cid, uye="a", metin=metin,
                 altin=reddet("anlasilmadi"), fark_turu="bozuk_ek", denetim_cifti=False,
                 ayrim_eki={"a": x, "b": y}, yazim="bozuk_ek", bolum="bozuk_ek",
                 sozcukler={**a["sozcukler"], "kaynak_cift": a["cift_id"], "bozuk": z,
                            "uzaklik": d})
        out.append(o)
    return out, dict(red)


# ================================================================ 4. uzun cümleler

HITAP = ["dron", "abi", "bak dron", "tamam dron", "dinle"]
BAGLAM = ["görüş iyi", "hava açık", "seni ekrandan görüyorum", "sinyal güçlü",
          "batarya yeterli", "kamera hazır", "her şey yolunda", "alan temiz görünüyor"]
DOLGU = ["şöyle yapalım", "dinle beni"]
SON = ["seni buradan izliyorum", "ben buradayım", "sağ ol", "ona göre"]


def _cekirdek(b, kat):
    """Uzun cümle çekirdeği: (arg_a, fiil_a, arg_b, fiil_b, p, devrik_olur)."""
    r = b.rng
    if kat == "olumsuzluk":
        on, f, ad, kr, hv, soz = _ifade(b, ("IN_YER", "YAKLAS", "FOTO", "EVE_DON", "YUKSEL"))
        p = cift("", "", plan(*ad), plan(adim("BEKLE")), alt="uzun_olumsuz", fark="tek_ek",
                 ayrim=("Ø", "-mA"), kritik=kr, zorluk=3, sozcukler=soz, havada=hv)
        return on.strip(), f, on.strip(), c.olumsuz(f), p
    if kat == "hal":
        y = b.yer()
        p = cift("", "", plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)),
                 alt="uzun_yonelme_ayrilma", fark="ek_yuklem", ayrim=("-(y)A", "-DAn"),
                 kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": "yaklaş|uzaklaş"},
                 havada=True)
        return c.hal(y, "yonelme"), "yaklaş", c.hal(y, "ayrilma"), "uzaklaş", p
    if kat == "kip":
        on, f, ad, kr, hv, soz = _ifade(b)
        if r.random() < 0.5:
            fa, fb, ay = c.yeterlilik(f), c.yetersizlik(f), ("-(y)Abil", "-(y)AmA")
        else:
            fa, fb, ay = c.gereklilik(f), c.gereklilik(f, olumsuz_mu=True), ("-mAlI", "-mA-mAlI")
        p = cift("", "", plan(*ad), plan(adim("BEKLE")), alt="uzun_kip", fark="tek_ek",
                 ayrim=ay, kritik=kr, zorluk=3, sozcukler=soz, havada=hv)
        return on.strip(), fa, on.strip(), fb, p
    if kat == "zaman_kosul":
        e1 = r.choice(["IN", "KALK"])
        f1 = b.es(e1)
        e2 = r.choice(["FOTO", "VIDEO_BASLAT"])
        f2 = b.es(e2)
        p = cift("", "", plan(adim(e1), adim(e2)), plan(adim(e2)), alt="uzun_ince_meden",
                 fark="tek_ek", ayrim=("-(y)IncA", "-mAdAn"), kritik=True, zorluk=3,
                 sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")
        return "", f"{c.ince(f1)} {f2}", "", f"{c.meden(f1)} {f2}", p
    if kat == "soru":
        on, f, ad, kr, hv, soz = _ifade(b)
        p = cift("", "", plan(*ad), reddet("soru"), alt="uzun_rica_durum", fark="tek_ek",
                 ayrim=("-Ar mI", "-Iyor mI"), kritik=kr, zorluk=3, sozcukler=soz, havada=hv,
                 nokta=("?", "?"))
        return on.strip(), c.soru(c.genis_zaman(f), "sen"), on.strip(), \
            c.soru(c.simdiki(f), "sen"), p
    yon = r.choice(["yukari", "asagi"])
    f = r.choice(["yüksel", "çık"]) if yon == "yukari" else "alçal"
    n = r.choice([2, 3, 4, 5, 6, 8, 10, 12, 15])
    s, bic = b.sayi(n)
    p = cift("", "", plan(adim("HAREKET", yon=yon, mesafe_m=n)), plan(adim("IRTIFA", irtifa_m=n)),
             alt="uzun_goreli_mutlak", fark="tek_ek", ayrim=("Ø", "-(y)A"), kritik=True,
             zorluk=3, sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, irtifa=30)
    return f"{s} metre", f, f"{s} {c.hal('metre', 'yonelme')}", f, p


def _sar(cekirdek: str, soru_mu: bool, rng):
    """Çekirdeği hitap, bağlam ve dolguyla sarar. (metin_gövdesi, kalıp_adı)."""
    h = rng.choice(HITAP)
    g1, g2 = rng.sample(BAGLAM, 2)
    secenek = ["T1", "T2", "T3"] + ([] if soru_mu else ["T4", "T5"])
    t = rng.choice(secenek)
    if t == "T1":
        return f"{h}, {g1}, {cekirdek}", t
    if t == "T2":
        dolgu = "şöyle yapalım" if h == "dinle" else rng.choice(DOLGU)
        return f"{h}, {dolgu}: {g1}, {cekirdek}", t
    if t == "T3":
        return f"{g1}, {g2}; {h}, {cekirdek}", t
    if t == "T4":
        return f"{h}, {cekirdek}, {rng.choice(SON)}", t
    return f"{h}, {g1}, {g2}, o zaman {cekirdek}", t


def uzun(pilot: Pilot, rng, gorulen, kat_basina=40) -> list:
    b = Baglam(rng=rng, bolum="egitim", yerler=pilot.zor_yer)
    out, sayac = [], 0
    for kat in KATEGORILER:
        for _ in range(kat_basina):
            for _ in range(500):
                arg_a, fa, arg_b, fb, p = _cekirdek(b, kat)
                # devrik yalnız argüman yer adıysa (ör. "yaklaş kuleye"); sayıda doğal değil
                devrik = bool(p["sozcukler"].get("hedef")) and bool(arg_a) \
                    and kat in ("olumsuzluk", "hal", "kip") and rng.random() < 0.5
                if devrik:
                    ca, cb = f"{fa} {arg_a}", f"{fb} {arg_b}"
                else:
                    ca = f"{arg_a} {fa}".strip()
                    cb = f"{arg_b} {fb}".strip()
                soru_mu = "?" in p["nokta"]
                govde, t = _sar("{}", soru_mu, rng)
                a = c.ilk_buyuk(govde.format(ca)) + p["nokta"][0]
                b_ = c.ilk_buyuk(govde.format(cb)) + p["nokta"][1]
                if a != b_ and not {a, b_} & gorulen and pilot.yeni_mi(a) and pilot.yeni_mi(b_):
                    break
            else:
                raise RuntimeError(f"uzun: üretilemedi {kat}")
            gorulen.update((a, b_))
            sayac += 1
            p["zorluk"] = 3
            sid = f"ZU-{kat}-{t}{'-devrik' if devrik else ''}"
            out += oge_cifti(f"TDE-ZU-{sayac:05d}", "uzun", kat, p, a, b_, sid,
                             soz_ek={"devrik": devrik})
    return out


# ================================================================ 5. yeni sözcük

YENI_YER = ["sahil", "plaj", "meydan", "avlu", "kumsal", "ova", "çayır", "yamaç", "baraj",
            "fener", "kale", "değirmen", "kilise", "heykel", "türbin", "kuyu", "sığınak",
            "çardak", "göl", "dere", "kanal", "rıhtım", "tekne", "gemi", "vagon", "traktör",
            "barınak", "orman", "samanlık", "tünel"]
YENI_INILEBILIR = {"sahil", "plaj", "meydan", "avlu", "kumsal", "ova", "çayır", "yamaç"}
# eylem anahtarı -> pilotta hiç geçmeyen eşanlamlılar
YENI_ESANLAM = {
    "IN": ["iniş gerçekleştir"],
    "IN_YER": ["iniş gerçekleştir"],
    "KALK": ["kalkış yap"],
    "EVE_DON": ["üsse dön", "başlangıç noktasına dön"],
    "YAKLAS": ["yanaş", "yönel"],
    "UZAKLAS": ["açıl", "ayrıl"],
    "FOTO": ["bir kare al"],
    "BEKLE": ["havada kal"],
    "DEVAM": ["görevi sürdür"],
    "VIDEO_BASLAT": ["kayda başla"],
    "VIDEO_DURDUR": ["kaydı bitir"],
    "HEDEFE_BAK": ["odaklan"],
    "yukari": ["irtifa kazan"],
    "asagi": ["irtifa kaybet"],
}
YENI_FIILLER = sorted({f for v in YENI_ESANLAM.values() for f in v})


class YeniBaglam(Baglam):
    """es/yer'i yeni sözcüklere yönlendirir ve kullanımı kaydeder."""

    def __init__(self, rng, eski_yerler, yeni_yer: bool, yeni_fiil: bool):
        super().__init__(rng=rng, bolum="test",
                         yerler=YENI_YER if yeni_yer else list(eski_yerler))
        self.yeni_yer_modu, self.yeni_fiil_modu = yeni_yer, yeni_fiil
        self.kullanilan_fiil, self.kullanilan_yer = [], []

    def sifirla(self):
        self.kullanilan_fiil, self.kullanilan_yer = [], []

    def es(self, anahtar):
        if self.yeni_fiil_modu and anahtar in YENI_ESANLAM:
            f = self.rng.choice(YENI_ESANLAM[anahtar])
            self.kullanilan_fiil.append(f)
            return f
        ortak, testte = ESANLAM[anahtar]
        return self.rng.choice(ortak + testte)

    def yer(self):
        y = self.rng.choice(self.yerler)
        self.kullanilan_yer.append(y)
        return y

    def inis_yeri(self):
        havuz = YENI_INILEBILIR if self.yeni_yer_modu else INILEBILIR
        y = self.rng.choice([x for x in self.yerler if x in havuz])
        self.kullanilan_yer.append(y)
        return y


YASAK_PARCALAR = ["metreye irtifa", "metre irtifa kazanalım"]


def yeni_sozcuk(pilot: Pilot, rng, gorulen, kat_basina=60) -> list:
    modlar = [("yer", True, False), ("fiil", False, True), ("ikisi", True, True)]
    baglamlar = {m: YeniBaglam(rng, pilot.zor_yer, yy, yf) for m, yy, yf in modlar}
    out, sayac = [], 0
    for kat in KATEGORILER:
        kaliplar = [k for k in KALIPLAR if k.kategori == kat]
        for j in range(kat_basina):
            mod = modlar[j % 3][0]
            b = baglamlar[mod]
            for _ in range(2000):
                kalip = rng.choice(kaliplar)
                b.sifirla()
                p = kalip.islev(b)
                bi = rng.randrange(len(kalip.bicimler))
                a = yuzey(p["a"], kalip.bicimler[bi], p["nokta"][0])
                b_ = yuzey(p["b"], kalip.bicimler[bi], p["nokta"][1])
                yer_tamam = (not b.yeni_yer_modu) or (p["sozcukler"].get("hedef") in YENI_YER)
                fiil_tamam = (not b.yeni_fiil_modu) or any(
                    f in p["sozcukler"].get("fiil", "").split("|") for f in YENI_FIILLER)
                if not (yer_tamam and fiil_tamam):
                    continue
                if any(y in (a + b_) for y in YASAK_PARCALAR):
                    continue
                if a != b_ and not {a, b_} & gorulen and pilot.yeni_mi(a) and pilot.yeni_mi(b_):
                    break
            else:
                # bu kategoride bu mod üretilemiyor (ör. sayı kalıplarında yer yok): fiil moduna geç
                if mod == "fiil":
                    raise RuntimeError(f"yeni_sozcuk: üretilemedi {kat} {mod}")
                b = baglamlar["fiil"]
                mod = "fiil"
                for _ in range(2000):
                    kalip = rng.choice(kaliplar)
                    b.sifirla()
                    p = kalip.islev(b)
                    bi = rng.randrange(len(kalip.bicimler))
                    a = yuzey(p["a"], kalip.bicimler[bi], p["nokta"][0])
                    b_ = yuzey(p["b"], kalip.bicimler[bi], p["nokta"][1])
                    if not any(f in p["sozcukler"].get("fiil", "").split("|") for f in YENI_FIILLER):
                        continue
                    if any(y in (a + b_) for y in YASAK_PARCALAR):
                        continue
                    if a != b_ and not {a, b_} & gorulen and pilot.yeni_mi(a) and pilot.yeni_mi(b_):
                        break
                else:
                    raise RuntimeError(f"yeni_sozcuk: üretilemedi {kat}")
            gorulen.update((a, b_))
            sayac += 1
            hedef = p["sozcukler"].get("hedef")
            fiiller = [f for f in p["sozcukler"].get("fiil", "").split("|") if f in YENI_FIILLER]
            ek = {"yeni_yer": hedef in YENI_YER, "yeni_fiil": bool(fiiller),
                  "yeni_fiiller": fiiller}
            out += oge_cifti(f"TDE-ZY-{sayac:05d}", "yeni_sozcuk", kat, p, a, b_,
                             f"ZY-{kalip.ad}-{bi:02d}", soz_ek=ek)
    return out


# ================================================================ ana

def uret_hepsi(pilot_dizin: Path, tohum: int = TOHUM, morf=None) -> dict:
    pilot = Pilot(pilot_dizin)
    rng = random.Random(tohum)
    gorulen = set()
    kumeler = {}
    kumeler["kalip_ayrik"] = kalip_ayrik(pilot, rng, gorulen)
    kumeler["gurultu"] = gurultu(pilot, rng, gorulen)
    if morf is None:
        import logging
        logging.disable(logging.WARNING)
        from zemberek import TurkishMorphology  # pyright: ignore[reportMissingImports]
        morf = TurkishMorphology.create_with_defaults()
    kumeler["bozuk_ek"], red = bozuk_ek(pilot, rng, gorulen, morf)
    kumeler["uzun"] = uzun(pilot, rng, gorulen)
    kumeler["yeni_sozcuk"] = yeni_sozcuk(pilot, rng, gorulen)
    return {"kumeler": kumeler, "bozuk_red": red}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="veri/pilot")
    ap.add_argument("--cikis", default="veri/zor")
    ap.add_argument("--tohum", type=int, default=TOHUM)
    a = ap.parse_args(argv)
    out = Path(a.cikis)
    out.mkdir(parents=True, exist_ok=True)
    s = uret_hepsi(Path(a.pilot), a.tohum)
    for ad, ogeler in s["kumeler"].items():
        (out / f"{ad}.jsonl").write_text(
            "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler), encoding="utf-8")
    bilgi = {"tohum": a.tohum, "bozuk_ek_elenen": s["bozuk_red"],
             "yeni_yer": YENI_YER, "yeni_fiiller": YENI_FIILLER,
             "oge_sayisi": {k: len(v) for k, v in s["kumeler"].items()}}
    (out / "uretim_bilgisi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
    print(bilgi["oge_sayisi"], s["bozuk_red"])


if __name__ == "__main__":
    main()
