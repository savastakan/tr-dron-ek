"""A5a: genişletilmiş eğitim verisi ve zor geliştirme kümesi (veri/egitim2/).

Kullanım: python -m trdronek.uret2 --cikis veri/egitim2
Biçim: docs/raporlar/A5a-veri.md §0. Etiketler üreticinin işaretli kipinden çıkar (A4a).
Test kümeleriyle (pilot test + veri/zor altındaki altı küme) cümle, sayı maskeli cümle, yer adı,
fiil eşanlamlısı ve çekirdek kalıp düzeyinde ayrıktır; üretim sırasında da denetlenir.
"""
import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

from . import cekim as c
from . import cozucu, etiket, uret, zor
from .sema import adim, plan, reddet
from .sizinti import maskeli, normal
from .uret import KALIPLAR, cift, eylem_ifadesi, isaret, sade, yuzey

TOHUM = 20261211
KATEGORILER = ("olumsuzluk", "hal", "kip", "zaman_kosul", "soru", "sayi_olcu")

# ================================================================ sözcükler

# Test kümelerinde geçmeyen, Zemberek'le beş hâlde denetlenmiş yer adları (A5a raporu §2).
_YER_METNI = """
market bakkal manav fırın pastane eczane berber kuaför kafe kafeterya lokanta restoran büfe
kantin kahvehane çayhane otel motel pansiyon kamp kampüs yurt lise kreş üniversite fakülte
enstitü akademi kolej dershane kütüphane müze galeri tiyatro sinema opera salon stüdyo atölye
laboratuvar rasathane planetaryum akvaryum klinik poliklinik revir dispanser sanatoryum
ambulans itfaiye karakol kışla garnizon karargâh cephanelik mevzi siper gümrük marina tersane
dok mendirek dalgakıran şamandıra sandal feribot vapur mavna römorkör kano bot yelkenli tanker
konteyner kamyonet minibüs midibüs dolmuş taksi otomobil araba cip karavan römork kepçe dozer
greyder ekskavatör forklift mikser pompa jeneratör pilon radar projektör bayrak pano levha ekran
şadırvan sebil fıskiye sarnıç bent tesis imalathane antrepo otogar gar peron platform viyadük
geçit üstgeçit altgeçit refüj kaldırım otoyol otoban bulvar cadde çarşı pasaj panayır lunapark
sirk hipodrom manej ağıl kafes arılık kovan mandıra bostan fidanlık harman mera otlak yayla
vadi kanyon dağ zirve yokuş bayır mağara çukur hendek tümsek höyük harabe sur hisar burç kule
kubbe teras balkon cumba saçak ocak tandır kemer duvar bariyer parmaklık korkuluk turnike
merdiven asansör tribün kort parkur hamam kaplıca ılıca şelale pınar bataklık sazlık kamışlık
çalılık fundalık zeytinlik fındıklık çeltik mesire körfez ada yarımada lagün delta kıyı köy
kasaba mahalle semt belde site yerleşke konut apartman villa yalı baraka gecekondu mescit türbe
şapel katedral manastır tekke medrese kervansaray han bedesten imaret sinagog havra belediye
valilik kaymakamlık muhtarlık adliye postane banka borsa meclis saray elçilik konsolosluk
rafineri maden mezbaha kesimhane çöplük hurdalık dökümhane inşaat lokal hal helikopter planör
balon zeplin bisiklet motosiklet çan pergola kameriye tente şemsiye dükkân mağaza süpermarket
hipermarket benzinlik kantar tabya kurgan dikilitaş obelisk sütun kabin kulvar taşlık çakıllık
gölgelik dağlık düzlük açıklık yarık boğaz otluk çimenlik malikâne blok rezidans gökdelen plaza
ofis kömürlük odunluk şarküteri heliport apron vana menfez rögar bunker poligon velodrom
kaydırak salıncak tahterevalli yalak biçerdöver adacık çıkmaz gişe afiş lamba pencere amfi
arena şerefe revak ören fuar sergi ardiye tepecik anıt bina cami depo direk durak hastane
kavşak kaya konak liman park pazar sokak tabela tepe terminal ırmak çiftlik şantiye çit obruk
çağlayan falez plato çöl vaha havza göze meyvelik kirazlık elmalık çamlık kavaklık söğütlük
meşelik arasta yazlık dam sundurma tramvay metrobüs teleferik füniküler yemlik üzümlük
"""
YER_HAVUZU = _YER_METNI.split()

# İniş hedefi olabilecekler (açık alan, düz çatı, platform).
_INIS_METNI = """
kamp kampüs kort parkur hipodrom manej mera otlak yayla vadi zirve bayır düzlük açıklık otluk
çimenlik taşlık çakıllık plato çöl teras dam platform apron heliport poligon velodrom arena
harman bostan fidanlık ada adacık yarımada kıyı mesire park pazar şantiye çiftlik tepe tepecik
sokak meyvelik kirazlık elmalık zeytinlik çeltik delta otoyol bulvar cadde
"""
INILEBILIR2 = set(_INIS_METNI.split())

# Eğitim eşanlamlıları. Pilotta yalnız teste ayrılanlar ve yeni_sozcuk fiilleri burada yok.
ESANLAM2 = {
    "IN": ["in", "iniş yap", "yere in", "inişe geç"],
    "IN_YER": ["in", "iniş yap"],
    "KALK": ["kalk", "havaya kalk", "uçuşa başla"],
    "EVE_DON": ["eve dön", "eve geri dön", "eve git"],
    "YAKLAS": ["yaklaş", "git", "yakınlaş", "ulaş"],
    "UZAKLAS": ["uzaklaş", "mesafe al"],
    "FOTO": ["fotoğraf çek", "foto çek", "fotoğraf al"],
    "BEKLE": ["bekle", "hareketsiz bekle"],
    "DEVAM": ["devam et", "yoluna devam et", "rotana devam et"],
    "VIDEO_BASLAT": ["video kaydını başlat", "kaydı başlat", "videoyu başlat", "video çek"],
    "VIDEO_DURDUR": ["video kaydını durdur", "kaydı durdur", "videoyu durdur", "kaydı sonlandır"],
    "HEDEFE_BAK": ["bak"],
    "yukari": ["yüksel", "çık"],
    "asagi": ["alçal"],
    "ileri": ["ileri git", "öne git"],
    "geri": ["geri git", "arkaya git"],
    "sol": ["sola git", "sola geç"],
    "sag": ["sağa git", "sağa geç"],
}
# Yalnız geliştirmede görülen eşanlamlılar.
ESANLAM_GEL = {
    "IN": ["alçalıp in"],
    "KALK": ["havaya çık"],
    "EVE_DON": ["eve geri git"],
    "YAKLAS": ["sokul"],
    "FOTO": ["bir fotoğraf çek"],
}

# Bu veride hiç geçmemesi gereken fiil eşanlamlıları (pilot test-özel + yeni_sozcuk).
YASAK_FIILLER = sorted({f for v in uret.TEST_ESANLAM.values() for f in v} | set(zor.YENI_FIILLER))

OZNELER = ["dron", "araç", "hava aracı"]


class Baglam2:
    """uret.Baglam ile aynı arayüz; yer ve eşanlamlı havuzu ayrı."""

    def __init__(self, rng, yerler, gel=False):
        self.rng, self.yerler, self.gel = rng, list(yerler), gel
        self.bolum = "gelistirme2" if gel else "egitim2"
        self.inilebilir = [y for y in self.yerler if y in INILEBILIR2]

    def es(self, anahtar):
        if self.gel and anahtar in ESANLAM_GEL and self.rng.random() < 0.5:
            return self.rng.choice(ESANLAM_GEL[anahtar])
        return self.rng.choice(ESANLAM2[anahtar])

    def yer(self):
        return self.rng.choice(self.yerler)

    def iki_yer(self):
        return self.rng.sample(self.yerler, 2)

    def inis_yeri(self):
        return self.rng.choice(self.inilebilir)

    def sayi(self, n):
        if self.rng.random() < 0.5:
            return c.sayi_sozcuk(n), "sozcuk"
        return c.sayi_rakam(n), "rakam"


# ================================================================ yardımcılar

def H(y, hal_adi):
    return isaret("hedef", y, c.hal(y, hal_adi))


def T(y):
    """Tamlayan (ilgi) hâli: kulenin."""
    return isaret("hedef", y, c.hal(y, "tamlayan"))


def NS(b, n):
    s, bic = b.sayi(n)
    return isaret("sayi", n, s), bic


def BR(n, w):
    return isaret("birim", n, w)


def yer_ifadesi(b, izinli=("YAKLAS", "IN_YER", "HEDEFE_BAK")):
    """(ön ek, fiil, adım, hedef) — dative yer adıyla tek eylem."""
    e = b.rng.choice(izinli)
    if e == "IN_YER":
        y = b.inis_yeri()
        return H(y, "yonelme") + " ", b.es("IN_YER"), adim("IN", hedef=y), y
    y = b.yer()
    return H(y, "yonelme") + " ", b.es(e), adim(e, hedef=y), y


def _ikinci(b):
    e = b.rng.choice(["FOTO", "VIDEO_BASLAT", "FOTO"])
    return b.es(e), adim(e)


def _bekle():
    return plan(adim("BEKLE"))


# ================================================================ yeni eğitim kalıpları
# Her işlev uret.cift ile aynı sözlüğü döndürür; argüman taşıyan parçalar isaret() ile sarılı.

# ---------- olumsuzluk

def e_o_siz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.emir_siz(f), on + c.emir_siz(f, True), plan(*ad), _bekle(),
                alt="emir_siz", fark="tek_ek", ayrim=("-(y)In", "-mAyIn"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv)


def e_o_alim(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.istek1c(f), on + c.istek1c(c.olumsuz(f)), plan(*ad), _bekle(),
                alt="istek_biz_olumsuz", fark="tek_ek", ayrim=("-(y)AlIm", "-mA-(y)AlIm"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e_o_degil(b):
    e = b.rng.choice(["YAKLAS", "IN_YER"])
    if e == "IN_YER":
        y1, y2 = b.rng.sample(b.inilebilir, 2)
        ey = "IN"
    else:
        y1, y2 = b.iki_yer()
        ey = "YAKLAS"
    f = b.es(e)
    return cift(f"{H(y1, 'yonelme')} değil, {H(y2, 'yonelme')} {f}",
                f"{H(y2, 'yonelme')} değil, {H(y1, 'yonelme')} {f}",
                plan(adim(ey, hedef=y2)), plan(adim(ey, hedef=y1)), alt="degil_hedef",
                fark="kapsam", ayrim=("değil (1. ad)", "değil (2. ad)"), kritik=True, zorluk=3,
                sozcukler={"hedef": f"{y1}|{y2}", "fiil": f}, havada=True)


def e_o_iki_yer(b):
    y1, y2 = b.iki_yer()
    f = b.es("YAKLAS")
    return cift(f"{H(y1, 'yonelme')} {c.olumsuz(f)}, {H(y2, 'yonelme')} {f}",
                f"{H(y1, 'yonelme')} {f}, {H(y2, 'yonelme')} {c.olumsuz(f)}",
                plan(adim("YAKLAS", hedef=y2)), plan(adim("YAKLAS", hedef=y1)), alt="iki_yer",
                fark="kapsam", ayrim=("-mA (1. yüklem)", "-mA (2. yüklem)"), kritik=True,
                zorluk=3, sozcukler={"hedef": f"{y1}|{y2}", "fiil": f}, havada=True)


def e_o_birak_basla(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "YAKLAS", "YUKSEL"))
    return cift(f"{on}{c.isim_fiil(f, ek='(y)A')} başla", f"{on}{c.isim_fiil(f, ek='(y)I')} bırak",
                plan(*ad), _bekle(), alt="basla_birak", fark="ek_yuklem",
                ayrim=("-mA-(y)A başla", "-mA-(y)I bırak"), kritik=kr, zorluk=3, sozcukler=soz,
                havada=hv)


def _eylem_ad(b, e, y=None):
    """yerine kalıbı için: (mastar ifadesi, emir ifadesi, adım)."""
    if e == "YAKLAS":
        f = b.es("YAKLAS")
        on = H(y, "yonelme") + " "
        return on + c.mastar(f), on + f, adim("YAKLAS", hedef=y), f
    f = b.es(e)
    return c.mastar(f), f, adim(e), f


def e_o_yerine(b):
    x, z = b.rng.sample(["IN", "BEKLE", "EVE_DON", "FOTO", "YAKLAS"], 2)
    y = b.yer()
    mx, fx, ax, fxx = _eylem_ad(b, x, y)
    mz, fz, az, fzz = _eylem_ad(b, z, y)
    soz = {"fiil": f"{fxx}|{fzz}"}
    if "YAKLAS" in (x, z):
        soz["hedef"] = y
    return cift(f"{mx} yerine {fz}", f"{mz} yerine {fx}", plan(az), plan(ax), alt="yerine",
                fark="kapsam", ayrim=("-mAk yerine (1.)", "-mAk yerine (2.)"),
                kritik=bool({x, z} & {"IN", "EVE_DON", "YAKLAS"}), zorluk=3, sozcukler=soz,
                havada=True)


def e_o_ama(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "HEDEFE_BAK"))
    f2, a2 = _ikinci(b)
    return cift(f"{on}{f} ama {c.olumsuz(f2)}", f"{on}{c.olumsuz(f)} ama {f2}", plan(a1), plan(a2),
                alt="ama_olumsuz", fark="kapsam", ayrim=("-mA (2. yüklem)", "-mA (1. yüklem)"),
                kritik=a1["eylem"] == "YAKLAS", zorluk=3, sozcukler={"hedef": y, "fiil": f"{f}|{f2}"},
                havada=True)


def e_o_asla(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b, ("IN", "IN_YER", "YAKLAS", "EVE_DON", "FOTO"))
    return cift(f"{on}hemen {f}", f"{on}asla {c.olumsuz(f)}", plan(*ad), _bekle(),
                alt="hemen_asla", fark="ek_yuklem", ayrim=("hemen Ø", "asla -mA"), kritik=kr,
                zorluk=2, sozcukler=soz, havada=hv)


def e_o_ve_ama(b):
    e1 = b.rng.choice(["IN", "KALK", "YAKLAS"])
    if e1 == "YAKLAS":
        y = b.yer()
        f1 = b.es("YAKLAS")
        on, a1, soz = H(y, "yonelme") + " ", adim("YAKLAS", hedef=y), {"hedef": y}
    else:
        f1 = b.es(e1)
        on, a1, soz = "", adim(e1), {}
    f2, a2 = _ikinci(b)
    soz["fiil"] = f"{f1}|{f2}"
    return cift(f"{on}{f1} ve {f2}", f"{on}{f1} ama {c.olumsuz(f2)}", plan(a1, a2), plan(a1),
                alt="ve_ama_olumsuz", fark="kapsam", ayrim=("ve Ø", "ama -mA"), kritik=False,
                zorluk=2, sozcukler=soz, havada=e1 != "KALK")


# ---------- hal

def e_h_aradan(b):
    y1, y2 = b.iki_yer()
    f = b.rng.choice(["git", "ulaş"])
    return cift(f"{H(y1, 'ayrilma')} {H(y2, 'yonelme')} {f}", f"{H(y2, 'ayrilma')} {H(y1, 'yonelme')} {f}",
                plan(adim("YAKLAS", hedef=y2)), plan(adim("YAKLAS", hedef=y1)), alt="ayrilma_yonelme_takas",
                fark="tek_ek", ayrim=("-DAn ... -(y)A", "-(y)A ... -DAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": f"{y1}|{y2}", "fiil": f}, havada=True)


def e_h_in_bekle(b):
    y = b.inis_yeri()
    fi, fb = b.es("IN_YER"), b.es("BEKLE")
    return cift(f"{H(y, 'yonelme')} {fi}", f"{H(y, 'bulunma')} {fb}", plan(adim("IN", hedef=y)),
                plan(adim("YAKLAS", hedef=y), adim("BEKLE")), alt="yonelme_in_bulunma_bekle",
                fark="ek_yuklem", ayrim=("-(y)A", "-DA"), kritik=True, zorluk=2,
                sozcukler={"hedef": y, "fiil": f"{fi}|{fb}"}, havada=True)


def _konum(b, ad, y):
    k = c.iyelik3(ad)
    return T(y), k


def e_h_yakin(b):
    y = b.inis_yeri()
    t, k = _konum(b, "yakın", y)
    fu = b.es("UZAKLAS")
    return cift(f"{t} {c.hal(k, 'yonelme', iyelikli=True)} in", f"{t} {c.hal(k, 'ayrilma', iyelikli=True)} {fu}",
                plan(adim("IN", hedef=y)), plan(adim("UZAKLAS", hedef=y)), alt="yakinina_yakinindan",
                fark="ek_yuklem", ayrim=("-(n)A", "-(n)DAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"in|{fu}"}, havada=True)


def e_h_dada(b):
    y = b.yer()
    f = b.es("FOTO")
    alt = plan(adim("YAKLAS", hedef=y), adim("FOTO"))
    return cift(f"{H(y, 'bulunma')} {f}", f"{H(y, 'ayrilma')} {f}", alt, alt, alt="bulunma_ayrilma_foto",
                fark="tek_ek", ayrim=("-DA", "-DAn"), kritik=False, zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True, denetim=True)


def e_h_hiza(b):
    y = b.yer()
    t, k = _konum(b, "hiza", y)
    fu = b.es("UZAKLAS")
    return cift(f"{t} {c.hal(k, 'yonelme', iyelikli=True)} gel", f"{t} {c.hal(k, 'ayrilma', iyelikli=True)} {fu}",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)), alt="hizasina_hizasindan",
                fark="ek_yuklem", ayrim=("-(n)A", "-(n)DAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"gel|{fu}"}, havada=True)


def e_h_ustune(b):
    y = b.inis_yeri()
    t, k = _konum(b, "üst", y)
    fb = b.es("BEKLE")
    return cift(f"{t} {c.hal(k, 'yonelme', iyelikli=True)} in", f"{t} {c.hal(k, 'bulunma', iyelikli=True)} {fb}",
                plan(adim("IN", hedef=y)), plan(adim("YAKLAS", hedef=y), adim("BEKLE")),
                alt="ustune_ustunde", fark="ek_yuklem", ayrim=("-(n)A", "-(n)DA"), kritik=True,
                zorluk=3, sozcukler={"hedef": y, "fiil": f"in|{fb}"}, havada=True)


def e_h_izle(b):
    y = b.yer()
    f = b.rng.choice(["git", "yaklaş"])
    return cift(f"{H(y, 'belirtme')} izle", f"{H(y, 'yonelme')} {f}", plan(adim("HEDEFE_BAK", hedef=y)),
                plan(adim("YAKLAS", hedef=y)), alt="belirtme_izle_yonelme", fark="ek_yuklem",
                ayrim=("-(y)I izle", "-(y)A git"), kritik=True, zorluk=2,
                sozcukler={"hedef": y, "fiil": f"izle|{f}"}, havada=True)


# ---------- kip

def e_k_sart_yasak(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    v = on + c.isim_fiil(f, ek="n")
    return cift(v + " şart", v + " yasak", plan(*ad), _bekle(), alt="sart_yasak",
                fark="ek_yuklem", ayrim=("şart", "yasak"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv)


def e_k_serbest(b):
    tur = b.rng.choice(["IN", "IN_YER", "FOTO"])
    if tur == "IN_YER":
        y = b.inis_yeri()
        on, ad, soz = H(y, "yonelme") + " iniş", adim("IN", hedef=y), {"hedef": y, "fiil": "iniş"}
    elif tur == "IN":
        on, ad, soz = "iniş", adim("IN"), {"fiil": "iniş"}
    else:
        on, ad, soz = "fotoğraf çekimi", adim("FOTO"), {"fiil": "fotoğraf çekimi"}
    return cift(on + " serbest", on + " yasak", plan(ad), _bekle(), alt="serbest_yasak",
                fark="ek_yuklem", ayrim=("serbest", "yasak"), kritik=tur != "FOTO", zorluk=2,
                sozcukler=soz, havada=True)


def e_k_meliyiz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.gereklilik_biz(f), on + c.gereklilik_biz(f, True), plan(*ad), _bekle(),
                alt="gereklilik_biz", fark="tek_ek", ayrim=("-mAlI-yIz", "-mA-mAlI-yIz"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e_k_izin(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    v = on + c.isim_fiil(f, ek="nA")
    return cift(v + " izin veriyorum", v + " izin vermiyorum", plan(*ad), _bekle(),
                alt="izin_veriyorum", fark="tek_ek", ayrim=("ver-iyor", "ver-mi-yor"), kritik=kr,
                zorluk=2, sozcukler=soz, havada=hv)


def e_k_abilir3(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    return cift(f"{o} {on}{c.yeterlilik(f, 'o')}", f"{o} {on}{c.yetersizlik(f, 'o')}", plan(*ad),
                _bekle(), alt="yeterlilik_3kisi", fark="tek_ek", ayrim=("-(y)Abil-Ir", "-(y)AmA-z"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e_k_izin3(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    v = f"{c.hal(o, 'tamlayan')} {on}{c.isim_fiil(f, ek='sInA')} izin"
    return cift(v + " ver", v + " verme", plan(*ad), _bekle(), alt="izin_ver_3kisi",
                fark="tek_ek", ayrim=("ver", "ver-mA"), kritik=kr, zorluk=3, sozcukler=soz,
                havada=hv)


def e_k_acak3(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    return cift(f"{o} {on}{c.gelecek(f, 'o')}", f"{o} {on}{c.gelecek_olumsuz(f, 'o')}", plan(*ad),
                _bekle(), alt="gelecek_3kisi", fark="tek_ek", ayrim=("-(y)AcAk", "-mA-(y)AcAk"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e_k_uygun(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    v = on + c.isim_fiil(f, ek="n")
    return cift(v + " uygun olur", v + " uygun olmaz", plan(*ad), _bekle(), alt="uygun_olur",
                fark="tek_ek", ayrim=("ol-ur", "ol-maz"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv)


def e_k_daha_iyi(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(f"{on}{c.isim_fiil(f, ek='n')} daha iyi", f"{on}{c.isim_fiil(f, True, 'n')} daha iyi",
                plan(*ad), _bekle(), alt="daha_iyi", fark="tek_ek", ayrim=("-mA-n", "-mA-mA-n"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv)


def e_k_siniz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.ekle(c.yeterlilik(f, "o"), "sInIz"), on + c.ekle(c.yetersizlik(f, "o"), "sInIz"),
                plan(*ad), _bekle(), alt="yeterlilik_siz", fark="tek_ek",
                ayrim=("-(y)Abil-Ir-sInIz", "-(y)AmA-z-sInIz"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv)


def e_k_emir(b):
    tur = b.rng.choice(["IN", "IN_YER", "EVE_DON"])
    if tur == "IN_YER":
        y = b.inis_yeri()
        on, ad, soz = H(y, "yonelme") + " iniş", adim("IN", hedef=y), {"hedef": y, "fiil": "iniş"}
    elif tur == "IN":
        on, ad, soz = "iniş", adim("IN"), {"fiil": "iniş"}
    else:
        on, ad, soz = "eve dönüş", adim("EVE_DON"), {"fiil": "dönüş"}
    return cift(on + " emri verildi", on + " emri iptal edildi", plan(ad), _bekle(),
                alt="emir_verildi_iptal", fark="ek_yuklem", ayrim=("verildi", "iptal edildi"),
                kritik=True, zorluk=2, sozcukler=soz, havada=True)


# ---------- zaman ve koşul

def _iki_eylem(b):
    e1 = b.rng.choice(["IN", "KALK"])
    f1 = b.es(e1)
    f2, a2 = _ikinci(b)
    return e1, f1, adim(e1), f2, a2


def e_z_once_sonra(b):
    e1, f1, a1, f2, a2 = _iki_eylem(b)
    return cift(f"önce {f1}, sonra {f2}", f"önce {f2}, sonra {f1}", plan(a1, a2), plan(a2, a1),
                alt="once_sonra", fark="kapsam", ayrim=("önce V1", "önce V2"), kritik=False,
                zorluk=2, sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


def e_z_once_yer(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "HEDEFE_BAK"))
    f2, a2 = _ikinci(b)
    return cift(f"önce {on}{f}, sonra {f2}", f"önce {f2}, sonra {on}{f}", plan(a1, a2), plan(a2, a1),
                alt="once_sonra_yer", fark="kapsam", ayrim=("önce V1", "önce V2"), kritik=False,
                zorluk=3, sozcukler={"hedef": y, "fiil": f"{f}|{f2}"}, havada=True)


def e_z_ardindan(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "HEDEFE_BAK"))
    f2, a2 = _ikinci(b)
    return cift(f"{on}{f}, ardından {f2}", f"{f2}, ardından {on}{f}", plan(a1, a2), plan(a2, a1),
                alt="ardindan", fark="kapsam", ayrim=("V1, ardından V2", "V2, ardından V1"),
                kritik=False, zorluk=3, sozcukler={"hedef": y, "fiil": f"{f}|{f2}"}, havada=True)


def e_z_ip_meden(b):
    e1, f1, a1, f2, a2 = _iki_eylem(b)
    return cift(f"{c.ip(f1)} {f2}", f"{c.meden(f1)} {f2}", plan(a1, a2), plan(a2),
                alt="ip_meden", fark="tek_ek", ayrim=("-(y)Ip", "-mAdAn"), kritik=True, zorluk=3,
                sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


DURUM_OLUMSUZ = [("sinyal", "gel"), ("görüntü", "gel"), ("batarya", "dayan"),
                 ("kumanda", "cevap ver"), ("GPS", "bağlan")]
DURUM_SURER = [("batarya", "bit"), ("rüzgâr", "sertleş"), ("hava", "bozul"), ("sis", "yoğunlaş"),
               ("yağmur", "şiddetlen")]


def e_z_mazsa(b):
    ozne, fiil = b.rng.choice(DURUM_OLUMSUZ)
    e = b.rng.choice(["IN", "EVE_DON", "BEKLE"])
    f = b.es(e)
    return cift(f"{ozne} {c.gecmis(c.olumsuz(fiil))}, {f}", f"{ozne} {c.ekle(c.olumsuz_genis(fiil), 'sA')} {f}",
                plan(adim(e)), reddet("kapsam_disi"), alt="olumsuz_kosul", fark="tek_ek",
                ayrim=("-mA-DI", "-mAz-sA"), kritik=e != "BEKLE", zorluk=2,
                sozcukler={"fiil": f"{fiil}|{f}", "ozne": ozne}, havada=True)


def e_z_iyor(b):
    ozne, fiil = b.rng.choice(DURUM_SURER)
    e = b.rng.choice(["IN", "EVE_DON"])
    f = b.es(e)
    return cift(f"{ozne} {c.simdiki(fiil)}, {f}", f"{ozne} {c.kosul_genis(fiil)} {f}",
                plan(adim(e)), reddet("kapsam_disi"), alt="suren_kosul", fark="tek_ek",
                ayrim=("-Iyor", "-Ar-sA"), kritik=True, zorluk=2,
                sozcukler={"fiil": f"{fiil}|{f}", "ozne": ozne}, havada=True)


def e_z_devrik(b):
    e1, f1, a1, f2, a2 = _iki_eylem(b)
    return cift(f"{f2}, {c.ince(f1)}", f"{f2}, {c.meden(f1)}", plan(a1, a2), plan(a2),
                alt="devrik_ince_meden", fark="tek_ek", ayrim=("-(y)IncA", "-mAdAn"), kritik=True,
                zorluk=3, sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


# ---------- soru

def e_s_abildin(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.soru(c.yeterlilik(f, "o"), "sen"), on + c.soru(c.yeterlilik_gecmis(f)),
                plan(*ad), reddet("soru"), alt="abilir_abildin", fark="tek_ek",
                ayrim=("-(y)Abil-Ir mI", "-(y)Abil-DI mI"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv, nokta=("?", "?"))


def e_s_siniz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.soru(c.genis_zaman(f), "siz"), on + c.soru(c.simdiki(f), "siz"), plan(*ad),
                reddet("soru"), alt="rica_durum_siz", fark="tek_ek", ayrim=("-Ar mI-sInIz", "-Iyor mu-sunuz"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv, nokta=("?", "?"))


def e_s_malimiyiz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(on + c.gereklilik_biz(f), on + c.soru(c.gereklilik(f, "o"), "biz"), plan(*ad),
                reddet("teyit"), alt="mAlIyIz_soru", fark="tek_ek", ayrim=("-mAlI-yIz", "-mAlI mI-yIz"),
                kritik=kr, zorluk=2, sozcukler=soz, havada=hv, nokta=(".", "?"))


def e_s_di3(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    return cift(f"{o} {on}{c.istek3(f)}", f"{o} {on}{c.soru(c.gecmis(f))}", plan(*ad), reddet("soru"),
                alt="istek3_DI_mI", fark="tek_ek", ayrim=("-sIn", "-DI mI"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv, nokta=(".", "?"))


def e_s_iyor3(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    return cift(f"{o} {on}{c.istek3(f)}", f"{o} {on}{c.soru(c.simdiki(f))}", plan(*ad), reddet("soru"),
                alt="istek3_Iyor_mu", fark="tek_ek", ayrim=("-sIn", "-Iyor mu"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv, nokta=(".", "?"))


def e_s_denetim(b):
    on, f, ad, _, hv, soz = eylem_ifadesi(b)
    alt = plan(*ad)
    return cift(on + c.yeterlilik(f), on + c.soru(c.yeterlilik(f, "o"), "sen"), alt, alt,
                alt="abilirsin_abilir_misin", fark="tek_ek", ayrim=("-(y)Abil-Ir-sIn", "-(y)Abil-Ir mI-sIn"),
                kritik=False, zorluk=2, sozcukler=soz, havada=hv, nokta=(".", "?"), denetim=True)


def e_s_kac(b):
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15, 20])
    ns, bic = NS(b, n)
    f = b.es("yukari")
    return cift(f"{ns} {BR(n, 'metre')} {f}", f"{ns} metre mi {c.gecmis(f, 'sen')}",
                plan(adim("HAREKET", yon="yukari", mesafe_m=n)), reddet("soru"), alt="sayi_odak_soru",
                fark="ek_yuklem", ayrim=("N metre V", "N metre mi V-DI-n"), kritik=False, zorluk=2,
                sozcukler={"fiil": f, "sayi_bicimi": bic}, havada=True, nokta=(".", "?"))


def e_s_odak(b):
    y = b.yer()
    f = b.rng.choice(["git", "yaklaş"])
    return cift(f"{H(y, 'yonelme')} {f}", f"{H(y, 'yonelme')} mi {c.ekle(c.simdiki(f), 'sIn')}",
                plan(adim("YAKLAS", hedef=y)), reddet("soru"), alt="odak_mi", fark="ek_yuklem",
                ayrim=("Ø", "mI ... -Iyor-sIn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f}, havada=True, nokta=(".", "?"))


def e_s_nereye(b):
    y = b.inis_yeri()
    f = b.es("IN_YER")
    return cift(f"{H(y, 'yonelme')} {f}", f"nereye {c.ekle(c.simdiki(f), 'sIn')}",
                plan(adim("IN", hedef=y)), reddet("soru"), alt="nereye", fark="ek_yuklem",
                ayrim=("Y-A V", "nereye V-Iyor-sIn"), kritik=True, zorluk=2,
                sozcukler={"hedef": y, "fiil": f}, havada=True, nokta=(".", "?"))


# ---------- sayı ve ölçü

def e_n_yukari_asagi(b):
    n = b.rng.choice([1, 2, 3, 4, 5, 6, 8, 10])
    ns, bic = NS(b, n)
    fy, fa = b.rng.choice([("yukarı çık", "aşağı in"), ("yukarı git", "aşağı git")])
    m = BR(n, "metre")
    return cift(f"{ns} {m} {fy}", f"{ns} {m} {fa}", plan(adim("HAREKET", yon="yukari", mesafe_m=n)),
                plan(adim("HAREKET", yon="asagi", mesafe_m=n)), alt="yukari_asagi",
                fark="ek_yuklem", ayrim=("yukarı", "aşağı"), kritik=True, zorluk=2,
                sozcukler={"fiil": f"{fy}|{fa}", "sayi_bicimi": bic}, havada=True, irtifa=30)


def e_n_yukseklik(b):
    n = b.rng.choice([3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30])
    ns, bic = NS(b, n)
    m = BR(n, "metre")
    return cift(f"{ns} {m} yüksekliğe çık", f"{ns} {m} yüksel", plan(adim("IRTIFA", irtifa_m=n)),
                plan(adim("HAREKET", yon="yukari", mesafe_m=n)), alt="yukseklige_yuksel",
                fark="ek_yuklem", ayrim=("yükseklik-e çık", "yüksel"), kritik=True, zorluk=2,
                sozcukler={"fiil": "çık|yüksel", "sayi_bicimi": bic}, havada=True)


def e_n_hiz(b):
    n = b.rng.choice([1, 2, 3, 4, 5, 6, 8, 10, 12])
    ns, bic = NS(b, n)
    m = BR(n, c.hal("metre", "yonelme"))
    alt = plan(adim("HIZ", hiz_mps=n))
    return cift(f"hızını saniyede {ns} {m} çıkar", f"hızını saniyede {ns} {m} düşür", alt, alt,
                alt="hiz_cikar_dusur", fark="ek_yuklem", ayrim=("çıkar", "düşür"), kritik=False,
                zorluk=2, sozcukler={"fiil": "çıkar|düşür", "sayi_bicimi": bic}, havada=True, denetim=True)


DERECELER = [15, 20, 30, 45, 60, 90, 120, 135, 150, 180]


def e_n_saga_sola(b):
    n = b.rng.choice(DERECELER)
    ns, bic = NS(b, n)
    d = BR(n, "derece")
    return cift(f"sağa {ns} {d} dön", f"sola {ns} {d} dön",
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat")),
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat_tersi")), alt="saga_sola_derece",
                fark="ek_yuklem", ayrim=("sağa", "sola"), kritik=False, zorluk=2,
                sozcukler={"fiil": "dön", "sayi_bicimi": bic}, havada=True)


def e_n_saat_yonu(b):
    n = b.rng.choice(DERECELER)
    ns, bic = NS(b, n)
    d = BR(n, "derece")
    return cift(f"saat yönünde {ns} {d} dön", f"saat yönünün tersine {ns} {d} dön",
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat")),
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat_tersi")), alt="saat_yonu",
                fark="ek_yuklem", ayrim=("saat yönünde", "saat yönünün tersine"), kritik=False,
                zorluk=3, sozcukler={"fiil": "dön", "sayi_bicimi": bic}, havada=True)


def e_n_burun(b):
    n = b.rng.choice([30, 45, 60, 90, 120, 180, 200, 240, 270, 300, 330])
    ns, bic = NS(b, n)
    return cift(f"burnunu {ns} {BR(n, c.hal('derece', 'yonelme'))} çevir", f"burnunu {ns} {BR(n, 'derece')} çevir",
                plan(adim("DON", aci_derece=n, goreli=False)), reddet("eksik_arguman"),
                alt="burun_mutlak_goreli", fark="tek_ek", ayrim=("-(y)A", "Ø"), kritik=False,
                zorluk=3, sozcukler={"fiil": "çevir", "sayi_bicimi": bic}, havada=True)


def e_n_foto_adet(b):
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10])
    f = b.rng.choice(["fotoğraf çek", "fotoğraf al"])
    alt = plan(adim("FOTO", adet=n))
    return cift(f"{isaret('sayi', n, c.sayi_sozcuk(n))} {f}", f"{isaret('sayi', n, c.sayi_rakam(n))} {f}",
                alt, alt, alt="foto_adet_yazim", fark="yazim", ayrim=("sözcük", "rakam"), kritik=False,
                zorluk=1, sozcukler={"fiil": f, "sayi_bicimi": "sozcuk|rakam"}, havada=True, denetim=True)


YON_FIIL = {"ileri": "ileri git", "geri": "geri git", "sol": "sola git", "sag": "sağa git",
            "yukari": "yüksel", "asagi": "alçal"}


def e_n_iki_hareket(b):
    d1, d2 = b.rng.sample(list(YON_FIIL), 2)
    n1, n2 = b.rng.sample([2, 3, 4, 5, 6, 8, 10, 12], 2)
    s1, bic = NS(b, n1)
    s2, _ = NS(b, n2)
    p1 = f"{s1} {BR(n1, 'metre')} {YON_FIIL[d1]}"
    p2 = f"{s2} {BR(n2, 'metre')} {YON_FIIL[d2]}"
    h1, h2 = adim("HAREKET", yon=d1, mesafe_m=n1), adim("HAREKET", yon=d2, mesafe_m=n2)
    return cift(f"{p1}, sonra {p2}", f"{p2}, sonra {p1}", plan(h1, h2), plan(h2, h1),
                alt="iki_hareket_sira", fark="kapsam", ayrim=("sıra 1-2", "sıra 2-1"), kritik=False,
                zorluk=3, sozcukler={"fiil": f"{YON_FIIL[d1]}|{YON_FIIL[d2]}", "sayi_bicimi": bic},
                havada=True, irtifa=40)


def e_n_hareket_don(b):
    n = b.rng.choice([2, 3, 4, 5, 6, 8, 10])
    d = b.rng.choice(DERECELER)
    s1, bic = NS(b, n)
    s2, _ = NS(b, d)
    yon, yf = b.rng.choice([("saat", "sağa"), ("saat_tersi", "sola")])
    p1 = f"{s1} {BR(n, 'metre')} yüksel"
    p2 = f"{yf} {s2} {BR(d, 'derece')} dön"
    h1 = adim("HAREKET", yon="yukari", mesafe_m=n)
    h2 = adim("DON", aci_derece=d, goreli=True, yon=yon)
    return cift(f"{p1}, sonra {p2}", f"{p2}, sonra {p1}", plan(h1, h2), plan(h2, h1),
                alt="hareket_don_sira", fark="kapsam", ayrim=("sıra 1-2", "sıra 2-1"), kritik=False,
                zorluk=3, sozcukler={"fiil": "yüksel|dön", "sayi_bicimi": bic}, havada=True)


def e_n_hareket_foto(b):
    n = b.rng.choice([3, 4, 5, 6, 8, 10, 12, 15, 20])
    ns, bic = NS(b, n)
    f = b.es("yukari")
    f2, a2 = _ikinci(b)
    return cift(f"{ns} {BR(n, 'metre')} {f} ve {f2}", f"{ns} {BR(n, c.hal('metre', 'yonelme'))} {f} ve {f2}",
                plan(adim("HAREKET", yon="yukari", mesafe_m=n), a2), plan(adim("IRTIFA", irtifa_m=n), a2),
                alt="goreli_mutlak_iki_adim", fark="tek_ek", ayrim=("Ø", "-(y)A"), kritik=True, zorluk=3,
                sozcukler={"fiil": f"{f}|{f2}", "sayi_bicimi": bic}, havada=True, irtifa=30)


# ---------- devrik

def dv_olu(b):
    on, f, a1, y = yer_ifadesi(b)
    arg = on.strip()
    return cift(f"{f} {arg}", f"{c.olumsuz(f)} {arg}", plan(a1), _bekle(), alt="devrik_olumsuz",
                fark="tek_ek", ayrim=("Ø", "-mA"), kritik=a1["eylem"] != "HEDEFE_BAK", zorluk=3,
                sozcukler={"hedef": y, "fiil": f}, havada=True)


def dv_hal(b):
    y = b.yer()
    fy, fu = b.es("YAKLAS"), b.es("UZAKLAS")
    return cift(f"{fy} {H(y, 'yonelme')}", f"{fu} {H(y, 'ayrilma')}", plan(adim("YAKLAS", hedef=y)),
                plan(adim("UZAKLAS", hedef=y)), alt="devrik_yonelme_ayrilma", fark="ek_yuklem",
                ayrim=("-(y)A", "-DAn"), kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": f"{fy}|{fu}"},
                havada=True)


def dv_kip(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "IN_YER"))
    arg = on.strip()
    return cift(f"{c.yeterlilik(f)} {arg}", f"{c.yetersizlik(f)} {arg}", plan(a1), _bekle(),
                alt="devrik_yeterlilik", fark="tek_ek", ayrim=("-(y)Abil", "-(y)AmA"), kritik=True,
                zorluk=3, sozcukler={"hedef": y, "fiil": f}, havada=True)


def dv_soru(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "IN_YER"))
    arg = on.strip()
    return cift(f"{c.soru(c.genis_zaman(f), 'sen')} {arg}", f"{c.soru(c.simdiki(f), 'sen')} {arg}",
                plan(a1), reddet("soru"), alt="devrik_rica_durum", fark="tek_ek",
                ayrim=("-Ar mI", "-Iyor mI"), kritik=True, zorluk=3, sozcukler={"hedef": y, "fiil": f},
                havada=True, nokta=("?", "?"))


# ---------- sarmal (sarılmış) cümleler: pilot çekirdeği + yeni sarmallar

SAR_HITAP = ["merkezden drona", "dikkat dron", "operatör konuşuyor", "bana bak dron"]
SAR_DURUM = ["rota açık", "rüzgâr sakin", "ışık yeterli", "trafik yok", "konum sabit", "pil dolu",
             "ekran net", "hedef görünür durumda"]
SAR_SON = ["teşekkürler", "kolay gelsin", "ben izliyorum"]


def _sarmal(kat):
    # -sA iyi olur kalıbı soneksiz eksik kalır; sarmal çekirdeği olamaz
    cekirdekler = [k for k in KALIPLAR if k.kategori == kat and not k.denetim and k.ad != "ZAM-se"]

    def islev(b):
        k = b.rng.choice(cekirdekler)
        p = k.islev(b)
        soru_mu = "?" in p["nokta"]
        h = b.rng.choice(SAR_HITAP)
        d1, d2 = b.rng.sample(SAR_DURUM, 2)
        bicim = b.rng.choice(["S1", "S2"] if soru_mu else ["S1", "S2", "S3"])
        if bicim == "S1":
            sar = f"{h}: {d1}, {{}}"
        elif bicim == "S2":
            sar = f"{h}: {d1} ve {d2}; {{}}"
        else:
            sar = f"{h}, {{}}, {b.rng.choice(SAR_SON)}"
        p = dict(p)
        p["a"], p["b"] = sar.format(p["a"]), sar.format(p["b"])
        p["alt_kategori"] = f"sarmal_{p['alt_kategori']}"
        p["zorluk"] = 3
        return p
    return islev


# ================================================================ geliştirmeye özgü kalıplar (G2)

def g_o_neolursa(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(f"ne olursa olsun {on}{f}", f"ne olursa olsun {on}{c.olumsuz(f)}", plan(*ad), _bekle(),
                alt="ne_olursa_olsun", fark="tek_ek", ayrim=("Ø", "-mA"), kritik=kr, zorluk=2,
                sozcukler=soz, havada=hv)


def g_o_henuz(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    return cift(f"artık {on}{f}", f"henüz {on}{c.olumsuz(f)}", plan(*ad), _bekle(), alt="artik_henuz",
                fark="ek_yuklem", ayrim=("artık Ø", "henüz -mA"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv)


def _g_konum(b, ad):
    y = b.yer()
    k = c.iyelik3(ad)
    fy = "geç" if ad == "karşı" else "git"
    return cift(f"{T(y)} {c.hal(k, 'yonelme', iyelikli=True)} {fy}",
                f"{T(y)} {c.hal(k, 'ayrilma', iyelikli=True)} uzaklaş",
                plan(adim("YAKLAS", hedef=y)), plan(adim("UZAKLAS", hedef=y)), alt=f"{ad}_yonelme_ayrilma",
                fark="ek_yuklem", ayrim=("-(n)A", "-(n)DAn"), kritik=True, zorluk=3,
                sozcukler={"hedef": y, "fiil": f"{fy}|uzaklaş"}, havada=True)


def g_h_karsi(b):
    return _g_konum(b, "karşı")


def g_h_arka(b):
    return _g_konum(b, "arka")


def g_k_mumkun(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    v = on + c.isim_fiil(f, ek="n")
    return cift(v + " mümkün", v + " mümkün değil", plan(*ad), _bekle(), alt="mumkun",
                fark="tek_ek", ayrim=("mümkün", "mümkün değil"), kritik=kr, zorluk=2, sozcukler=soz,
                havada=hv)


def g_k_uygun_goruldu(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    o = b.rng.choice(OZNELER)
    soz["ozne"] = o
    v = f"{c.hal(o, 'tamlayan')} {on}{c.isim_fiil(f, ek='sI')} uygun"
    return cift(v + " görüldü", v + " görülmedi", plan(*ad), _bekle(), alt="uygun_goruldu",
                fark="tek_ek", ayrim=("gör-ül-DI", "gör-ül-mA-DI"), kritik=kr, zorluk=3, sozcukler=soz,
                havada=hv)


def g_z_ilk(b):
    e1, f1, a1, f2, a2 = _iki_eylem(b)
    return cift(f"ilk olarak {f1}, ikinci olarak {f2}", f"ilk olarak {f2}, ikinci olarak {f1}",
                plan(a1, a2), plan(a2, a1), alt="ilk_ikinci", fark="kapsam", ayrim=("V1 önce", "V2 önce"),
                kritik=False, zorluk=2, sozcukler={"fiil": f"{f1}|{f2}"}, havada=e1 != "KALK")


def g_z_akabinde(b):
    on, f, a1, y = yer_ifadesi(b, ("YAKLAS", "HEDEFE_BAK"))
    f2, a2 = _ikinci(b)
    return cift(f"{on}{f}, akabinde {f2}", f"{f2}, akabinde {on}{f}", plan(a1, a2), plan(a2, a1),
                alt="akabinde", fark="kapsam", ayrim=("V1, akabinde V2", "V2, akabinde V1"),
                kritik=False, zorluk=3, sozcukler={"hedef": y, "fiil": f"{f}|{f2}"}, havada=True)


def g_s_dene(b):
    on, f, ad, kr, hv, soz = eylem_ifadesi(b)
    v = on + c.isim_fiil(f, ek="(y)I")
    return cift(v + " dener misin", v + " denedin mi", plan(*ad), reddet("soru"), alt="dener_denedin",
                fark="tek_ek", ayrim=("dene-r mI-sIn", "dene-DI-n mI"), kritik=kr, zorluk=3,
                sozcukler=soz, havada=hv, nokta=("?", "?"))


def g_s_goruyor(b):
    y = b.yer()
    return cift(f"{H(y, 'belirtme')} gözetle", f"{H(y, 'belirtme')} görüyor musun",
                plan(adim("HEDEFE_BAK", hedef=y)), reddet("soru"), alt="gozetle_goruyor",
                fark="ek_yuklem", ayrim=("gözetle", "gör-üyor mu-sun"), kritik=False, zorluk=2,
                sozcukler={"hedef": y, "fiil": "gözetle|gör"}, havada=True, nokta=(".", "?"))


def g_n_sagdan(b):
    n = b.rng.choice([10, 25, 40, 70, 100, 110, 160])
    ns, bic = NS(b, n)
    d = BR(n, "derece")
    return cift(f"{ns} {d} sağdan dön", f"{ns} {d} soldan dön",
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat")),
                plan(adim("DON", aci_derece=n, goreli=True, yon="saat_tersi")), alt="sagdan_soldan",
                fark="tek_ek", ayrim=("sağ-dAn", "sol-dAn"), kritik=False, zorluk=2,
                sozcukler={"fiil": "dön", "sayi_bicimi": bic}, havada=True)


def g_n_ileriye(b):
    n = b.rng.choice([1.5, 2.5, 7, 9, 11, 14, 16, 18])
    ns, bic = NS(b, n)
    m = BR(n, "metre")
    return cift(f"{ns} {m} ileriye git", f"{ns} {m} geriye git",
                plan(adim("HAREKET", yon="ileri", mesafe_m=n)), plan(adim("HAREKET", yon="geri", mesafe_m=n)),
                alt="ileriye_geriye", fark="tek_ek", ayrim=("ileri-(y)A", "geri-(y)A"), kritik=True,
                zorluk=2, sozcukler={"fiil": "ileriye git|geriye git", "sayi_bicimi": bic}, havada=True,
                irtifa=30)


# ================================================================ kalıp listeleri

E_EMIR = [("", ""), ("lütfen ", ""), ("dron, ", ""), ("tamam, ", ""), ("şimdi ", ""),
          ("", " lütfen"), ("hemen ", ""), ("haydi ", "")]
E_KIP = [("", ""), ("dron, ", ""), ("şimdi ", ""), ("artık ", ""), ("bence ", "")]
E_OZNE = [("", ""), ("şimdi ", ""), ("artık ", ""), ("tamam, ", "")]
E_SORU = [("", ""), ("dron, ", ""), ("peki ", ""), ("şimdi ", "")]
E_BIZ = [("", ""), ("şimdi ", ""), ("artık ", ""), ("tamam, ", "")]
E_SORU_BIZ = [("", ""), ("şimdi ", ""), ("peki ", "")]
E_ASLA = [("", ""), ("lütfen ", ""), ("dron, ", ""), ("tamam, ", ""), ("şimdi ", "")]
E_DURUM = [("", ""), ("dron, ", ""), ("dikkat, ", "")]
E_YALIN = [("", "")]

YENI = [
    ("E2-OLU-siz", "olumsuzluk", e_o_siz, E_EMIR), ("E2-OLU-alim", "olumsuzluk", e_o_alim, E_BIZ),
    ("E2-OLU-degil", "olumsuzluk", e_o_degil, E_EMIR), ("E2-OLU-ikiyer", "olumsuzluk", e_o_iki_yer, E_EMIR),
    ("E2-OLU-birak", "olumsuzluk", e_o_birak_basla, E_EMIR), ("E2-OLU-yerine", "olumsuzluk", e_o_yerine, E_EMIR),
    ("E2-OLU-ama", "olumsuzluk", e_o_ama, E_EMIR), ("E2-OLU-asla", "olumsuzluk", e_o_asla, E_ASLA),
    ("E2-OLU-veama", "olumsuzluk", e_o_ve_ama, E_EMIR),
    ("E2-HAL-aradan", "hal", e_h_aradan, E_EMIR), ("E2-HAL-inbekle", "hal", e_h_in_bekle, E_EMIR),
    ("E2-HAL-yakin", "hal", e_h_yakin, E_EMIR), ("E2-HAL-dada", "hal", e_h_dada, E_EMIR),
    ("E2-HAL-hiza", "hal", e_h_hiza, E_EMIR), ("E2-HAL-ustune", "hal", e_h_ustune, E_EMIR),
    ("E2-HAL-izle", "hal", e_h_izle, E_EMIR),
    ("E2-KIP-sart", "kip", e_k_sart_yasak, E_KIP), ("E2-KIP-serbest", "kip", e_k_serbest, E_KIP),
    ("E2-KIP-meliyiz", "kip", e_k_meliyiz, E_BIZ), ("E2-KIP-izin", "kip", e_k_izin, E_KIP),
    ("E2-KIP-abilir3", "kip", e_k_abilir3, E_OZNE), ("E2-KIP-izin3", "kip", e_k_izin3, E_OZNE),
    ("E2-KIP-acak3", "kip", e_k_acak3, E_OZNE), ("E2-KIP-uygun", "kip", e_k_uygun, E_KIP),
    ("E2-KIP-dahaiyi", "kip", e_k_daha_iyi, E_KIP), ("E2-KIP-siniz", "kip", e_k_siniz, E_KIP),
    ("E2-KIP-emir", "kip", e_k_emir, E_DURUM),
    ("E2-ZAM-oncesonra", "zaman_kosul", e_z_once_sonra, E_EMIR),
    ("E2-ZAM-onceyer", "zaman_kosul", e_z_once_yer, E_EMIR),
    ("E2-ZAM-ardindan", "zaman_kosul", e_z_ardindan, E_EMIR),
    ("E2-ZAM-ipmeden", "zaman_kosul", e_z_ip_meden, E_EMIR),
    ("E2-ZAM-mazsa", "zaman_kosul", e_z_mazsa, E_DURUM),
    ("E2-ZAM-iyor", "zaman_kosul", e_z_iyor, E_DURUM),
    ("E2-ZAM-devrik", "zaman_kosul", e_z_devrik, E_EMIR),
    ("E2-SOR-abildin", "soru", e_s_abildin, E_SORU), ("E2-SOR-siniz", "soru", e_s_siniz, E_SORU),
    ("E2-SOR-malimiyiz", "soru", e_s_malimiyiz, E_SORU_BIZ), ("E2-SOR-di3", "soru", e_s_di3, E_OZNE),
    ("E2-SOR-iyor3", "soru", e_s_iyor3, E_OZNE), ("E2-SOR-denetim", "soru", e_s_denetim, E_SORU),
    ("E2-SOR-kac", "soru", e_s_kac, E_SORU), ("E2-SOR-odak", "soru", e_s_odak, E_SORU),
    ("E2-SOR-nereye", "soru", e_s_nereye, E_SORU),
    ("E2-SAY-yukariasagi", "sayi_olcu", e_n_yukari_asagi, E_EMIR),
    ("E2-SAY-yukseklik", "sayi_olcu", e_n_yukseklik, E_EMIR),
    ("E2-SAY-hiz", "sayi_olcu", e_n_hiz, E_EMIR), ("E2-SAY-sagasola", "sayi_olcu", e_n_saga_sola, E_EMIR),
    ("E2-SAY-saatyonu", "sayi_olcu", e_n_saat_yonu, E_EMIR), ("E2-SAY-burun", "sayi_olcu", e_n_burun, E_EMIR),
    ("E2-SAY-fotoadet", "sayi_olcu", e_n_foto_adet, E_EMIR),
    ("E2-SAY-ikihareket", "sayi_olcu", e_n_iki_hareket, E_EMIR),
    ("E2-SAY-hareketdon", "sayi_olcu", e_n_hareket_don, E_EMIR),
    ("E2-SAY-hareketfoto", "sayi_olcu", e_n_hareket_foto, E_EMIR),
    ("E2-OLU-devrik", "olumsuzluk", dv_olu, E_EMIR), ("E2-HAL-devrik", "hal", dv_hal, E_EMIR),
    ("E2-KIP-devrik", "kip", dv_kip, E_KIP), ("E2-SOR-devrik", "soru", dv_soru, E_SORU),
] + [(f"E2-{k[:3].upper()}-sarmal", k, _sarmal(k), E_YALIN) for k in KATEGORILER]

GELISTIRME_KALIPLARI = [
    ("G2-OLU-neolursa", "olumsuzluk", g_o_neolursa, E_EMIR), ("G2-OLU-henuz", "olumsuzluk", g_o_henuz, E_EMIR),
    ("G2-HAL-karsi", "hal", g_h_karsi, E_EMIR), ("G2-HAL-arka", "hal", g_h_arka, E_EMIR),
    ("G2-KIP-mumkun", "kip", g_k_mumkun, E_KIP), ("G2-KIP-uygungoruldu", "kip", g_k_uygun_goruldu, E_OZNE),
    ("G2-ZAM-ilk", "zaman_kosul", g_z_ilk, E_EMIR), ("G2-ZAM-akabinde", "zaman_kosul", g_z_akabinde, E_EMIR),
    ("G2-SOR-dene", "soru", g_s_dene, E_SORU), ("G2-SOR-goruyor", "soru", g_s_goruyor, E_SORU),
    ("G2-SAY-sagdan", "sayi_olcu", g_n_sagdan, E_EMIR), ("G2-SAY-ileriye", "sayi_olcu", g_n_ileriye, E_EMIR),
]


def egitim_kaliplari():
    """Pilotun 29 kalıbı + yeni eğitim kalıpları: (ad, kategori, işlev, biçimler)."""
    return [(k.ad, k.kategori, k.islev, k.bicimler) for k in KALIPLAR] + YENI


# ================================================================ test kümeleri (sızıntı yasağı)

ZOR_KUMELER = ("kalip_ayrik", "gurultu", "bozuk_ek", "uzun", "yeni_sozcuk", "serbest")


def _oku(yol: Path) -> list:
    try:
        return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    except (OSError, json.JSONDecodeError) as h:
        raise SystemExit(f"okunamadı: {yol}: {h}") from h


def test_dosyalari(kok: Path) -> dict:
    d = {"pilot_test": kok / "veri/pilot/test.jsonl"}
    d.update({k: kok / f"veri/zor/{k}.jsonl" for k in ZOR_KUMELER})
    return d


def _hedefler(o) -> set:
    out = set()
    h = (o.get("sozcukler") or {}).get("hedef") if isinstance(o.get("sozcukler"), dict) else None
    if h:
        out |= set(str(h).split("|"))
    for a in (o.get("altin") or {}).get("adimlar") or []:
        if a.get("hedef"):
            out.add(a["hedef"])
    return out


def _bicimler(y: str) -> set:
    s = {c.hal(y, h) for h in c.HALLER} | {c.iyelik3(y)}
    return {normal(x) for x in s}


def fiil_bicimleri(f: str) -> set:
    """Bir fiil ifadesinin sık çekimli biçimleri (normalleştirilmiş, ASCII katlanmış)."""
    return {normal(x) for x in fiil_bicimleri_ham(f)}


def fiil_bicimleri_ham(f: str) -> list:
    """Bir fiil ifadesinin sık çekimli biçimleri (olduğu gibi)."""
    return [f, c.olumsuz(f), c.genis_zaman(f), c.olumsuz_genis(f), c.simdiki(f), c.gecmis(f),
          c.gecmis(f, "sen"), c.yeterlilik(f), c.yetersizlik(f), c.gereklilik(f),
          c.gereklilik(f, olumsuz_mu=True), c.istek3(f), c.istek3(f, True), c.istek1c(f), c.ince(f),
          c.meden(f), c.dikten(f), c.dilek(f), c.dilek(f, True), c.mastar(f), c.emir_siz(f),
          c.isim_fiil(f, ek="(y)I"), c.isim_fiil(f, ek="(y)A"), c.gelecek(f), c.ip(f)]


class Testler:
    def __init__(self, kok: Path):
        self.dosyalar = test_dosyalari(kok)
        self.kume = {k: _oku(v) for k, v in self.dosyalar.items()}
        tum = [o for v in self.kume.values() for o in v]
        self.metin = {o["metin"] for o in tum}
        self.normal = {normal(o["metin"]) for o in tum}
        self.maske = {maskeli(o["metin"]) for o in tum}
        yer = set().union(*(_hedefler(o) for o in tum))
        for dosya in ("veri/zor/serbest_yerler.txt", "veri/zor/yeni_sozcuk_yerler.txt"):
            p = kok / dosya
            if p.exists():
                yer |= {w.strip() for w in p.read_text(encoding="utf-8").splitlines()
                        if w.strip() and not w.startswith("#")}
        try:
            b = json.loads((kok / "veri/pilot/uretim_bilgisi.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as h:
            raise SystemExit(f"pilot üretim bilgisi okunamadı: {h}") from h
        # yeni_sozcuk_yerler.txt bütün pilot adlarını da içeriyor; yasak yer: test kümelerinde geçenler
        self.yasak_yer = set().union(*(_hedefler(o) for o in tum)) | set(b["yer_bolmesi"]["test"]) \
            | set(b["yer_bolmesi"]["gelistirme"]) | set(zor.YENI_YER) | {
                w.strip() for w in (kok / "veri/zor/serbest_yerler.txt").read_text(encoding="utf-8").splitlines()
                if w.strip() and not w.startswith("#")}
        self.yer_bicim = set().union(*(_bicimler(y) for y in self.yasak_yer))

    def temiz_mi(self, metin: str) -> bool:
        return metin not in self.metin and normal(metin) not in self.normal \
            and maskeli(metin) not in self.maske


# ================================================================ üretici

def _noktasiz(s: str) -> str:
    """Noktalamayı siler; ondalık virgülü ("2,5") korur."""
    s = re.sub(r"(?<!\d),|,(?!\d)", "", s)
    return "".join(h for h in s if h not in ".?!:;")


def _isaret_yerleri(isaretli: str) -> list:
    """İşaretli metindeki hedef türü işaretlerin yer adları (sırayla)."""
    out = []
    i = 0
    while True:
        i = isaretli.find("\x01", i)
        if i < 0:
            return out
        j = isaretli.index("\x02", i)
        tur, deger = uret._ISARETLER[int(isaretli[i + 1:j])]
        if tur == "hedef":
            out.append(deger)
        i = j


def _cakisir(a: str, b: str) -> bool:
    """İki yer adının biri ötekinin (yumuşamış) önekiyse çözücü karıştırabilir."""
    ka, kb = c.ascii_katla(a), c.ascii_katla(b)
    ya, yb = c.ascii_katla(c.yumusat(a)), c.ascii_katla(c.yumusat(b))
    return any(x.startswith(y) or y.startswith(x) for x in (ka, ya) for y in (kb, yb))


class Uretici:
    def __init__(self, kok: Path, tohum: int = TOHUM, morf=None):
        self.kok = kok
        self.rng = random.Random(tohum)
        self.testler = Testler(kok)
        havuz = [y for y in YER_HAVUZU if y not in self.testler.yasak_yer]
        self.elenen_yer = sorted(set(YER_HAVUZU) - set(havuz))
        # geliştirme yerleri: 52 ad, iniş yeri olanlardan en az 10
        inis = sorted(y for y in havuz if y in INILEBILIR2)
        diger = sorted(y for y in havuz if y not in INILEBILIR2)
        self.rng.shuffle(inis)
        self.rng.shuffle(diger)
        self.gel_yer = sorted(inis[:10] + diger[:42])
        self.eg_yer = sorted(inis[10:] + diger[42:])
        self.b_eg = Baglam2(self.rng, self.eg_yer)
        self.b_gel = Baglam2(self.rng, self.gel_yer, gel=True)
        self.morf = morf
        self.gorulen = set()
        self.egitim_maske = set()  # geliştirme üretilirken eğitimin sayı maskeli biçimleri yasak
        self.maske_denetimi = False
        self.sayac = Counter()
        self.say = Counter()

    # ---------------------------------------------------------- ortak

    def _yeni(self, *metinler) -> bool:
        ks = [sade(m) for m in metinler]
        if len(set(ks)) != len(ks):
            return False
        if self.maske_denetimi and any(maskeli(k) in self.egitim_maske for k in ks):
            return False
        return all(k not in self.gorulen and self.testler.temiz_mi(k) for k in ks)

    def _sozluk(self, adlar, havuz, cikar=()):
        sozluk = [y for y in dict.fromkeys(adlar) if y not in cikar]
        k = self.rng.randint(3, 12)
        aday = [y for y in havuz if y not in sozluk and y not in cikar
                and not any(_cakisir(y, z) for z in list(adlar))]
        sozluk += self.rng.sample(aday, min(k, len(aday)))
        self.rng.shuffle(sozluk)
        return sozluk

    def _oge(self, bolum, cid, uye, isaretli, altin, meta, sozluk, yazim):
        if altin["tip"] == "reddet":
            metin = sade(isaretli)
            sozcukler, etiketler = metin.split(" "), ["O"] * len(metin.split(" "))
        else:
            metin, sozcukler, etiketler = etiket.etiketle(isaretli, altin, uret._ISARETLER)
        o = {"id": f"{cid}-{uye}" if uye != "tek" else cid, "cift_id": cid,
             "uye": "a" if uye == "tek" else uye, "metin": metin, "altin": altin}
        o.update({"kategori": meta["kategori"], "alt_kategori": meta["alt_kategori"],
                  "ikincil_kategori": None, "fark_turu": meta["fark_turu"],
                  "ayrim_eki": meta["ayrim_eki"], "denetim_cifti": meta["denetim"],
                  "guvenlik_kritik": meta["guvenlik_kritik"], "zorluk": meta["zorluk"],
                  "baslangic_durumu": meta["baslangic"], "sablon_id": meta["sablon_id"],
                  "sozcukler": meta["sozcukler"], "yazim": yazim, "kaynak": "sentetik",
                  "dogrulama": {"isaretci_sayisi": 0, "uzlasi": None}, "bolum": bolum,
                  "yer_sozlugu": sozluk})
        e = {"id": o["id"], "sozcukler": sozcukler, "etiketler": etiketler,
             "adim_siniflari": cozucu.adim_siniflari(altin)}
        self.gorulen.add(metin)
        return o, e

    def _gurultu(self, a, b_, bicim, p, oran):
        """Altını değiştirmeyen gürültü; (a, b, tür)."""
        r = self.rng.random()
        soru = "?" in a + b_
        if soru and r < oran["soru_isaretsiz"]:
            return a.rstrip(".?"), b_.rstrip(".?"), "soru_isaretsiz"
        r = self.rng.random()
        if r < oran["ascii"]:
            return c.ascii_katla(a), c.ascii_katla(b_), "ascii"
        r -= oran["ascii"]
        if r < oran["kucuk_noktasiz"]:
            return _noktasiz(zor._kucuk(a)), _noktasiz(zor._kucuk(b_)), "kucuk_noktasiz"
        r -= oran["kucuk_noktasiz"]
        if r < oran["hata"]:
            on_, son_ = bicim
            dolgu = [w.strip(",") for w in (on_ + son_).split() if len(w.strip(",")) >= 4]
            if dolgu:
                w = self.rng.choice(dolgu)
                wb = uret._bozuk_dolgu(w, self.rng)
                bb = (on_.replace(w, wb, 1), son_.replace(w, wb, 1))
                return yuzey(p["a"], bb, p["nokta"][0]), yuzey(p["b"], bb, p["nokta"][1]), "hata"
        return a, b_, "temiz"

    def _cift_uret(self, b, kalip, deneme=300):
        ad, kat, islev, bicimler = kalip
        for _ in range(deneme):
            p = islev(b)
            bi = self.rng.randrange(len(bicimler))
            a = yuzey(p["a"], bicimler[bi], p["nokta"][0])
            b_ = yuzey(p["b"], bicimler[bi], p["nokta"][1])
            if self._yeni(a, b_):
                return p, bi, a, b_
        return None

    def _meta(self, p, kat, sablon):
        return {"kategori": kat, "alt_kategori": p["alt_kategori"], "fark_turu": p["fark_turu"],
                "ayrim_eki": p["ayrim_eki"], "denetim": p["denetim"],
                "guvenlik_kritik": p["guvenlik_kritik"], "zorluk": p["zorluk"],
                "baslangic": p["baslangic"], "sablon_id": sablon, "sozcukler": p["sozcukler"]}

    def ciftler(self, bolum, b, kaliplar, n_kat, oran, onek):
        ogeler, etiketler = [], []
        for kat in KATEGORILER:
            aday = [k for k in kaliplar if k[1] == kat]
            tukenen = set()
            for j in range(n_kat):
                kalip = aday[j % len(aday)]
                r = None if kalip[0] in tukenen else self._cift_uret(b, kalip)
                while r is None:  # kalıp tükendiyse aynı kategoriden başka bir kalıp
                    tukenen.add(kalip[0])
                    kalan = [k for k in aday if k[0] not in tukenen]
                    if not kalan:
                        raise RuntimeError(f"üretilemedi: {kat}")
                    kalip = self.rng.choice(kalan)
                    r = self._cift_uret(b, kalip)
                p, bi, a, b_ = r
                a2, b2, tur = self._gurultu(a, b_, kalip[3][bi], p, oran)
                if tur != "temiz" and not self._yeni(a2, b2):
                    a2, b2, tur = a, b_, "temiz"
                self.say[(bolum, "yazim", tur)] += 1
                sozluk = self._sozluk(_isaret_yerleri(a + b_), b.yerler)
                self.sayac[onek] += 1
                cid = f"{onek}-{self.sayac[onek]:05d}"
                meta = self._meta(p, kat, f"{kalip[0]}-{bi:02d}")
                for uye, m, al in (("a", a2, p["altin_a"]), ("b", b2, p["altin_b"])):
                    o, e = self._oge(bolum, cid, uye, m, al, meta, sozluk, tur)
                    ogeler.append(o)
                    etiketler.append(e)
        return ogeler, etiketler

    # ---------------------------------------------------------- tekil ret öğeleri

    def _tek(self, bolum, onek, metin, altin, meta, sozluk, yazim, ogeler, etiketler):
        self.sayac[onek] += 1
        cid = f"{onek}-R{self.sayac[onek]:05d}"
        o, e = self._oge(bolum, cid, "tek", metin, altin, meta, sozluk, yazim)
        ogeler.append(o)
        etiketler.append(e)
        self.say[(bolum, "ret", meta["fark_turu"])] += 1

    def _tek_meta(self, kat, alt, fark, sablon, soz=None, kritik=False, havada=True):
        return {"kategori": kat, "alt_kategori": alt, "fark_turu": fark, "ayrim_eki": {"a": "", "b": ""},
                "denetim": False, "guvenlik_kritik": kritik, "zorluk": 3,
                "baslangic": {"havada": havada, "irtifa_m": 15 if havada else 0},
                "sablon_id": sablon, "sozcukler": soz or {}}

    def ret_ogeleri(self, bolum, b, kaliplar, adet, onek):
        ogeler, etiketler = [], []
        uretim = {
            "sozlukte_yok": self._r_sozlukte_yok, "bozuk_kok": self._r_bozuk_kok,
            "bozuk_yer": self._r_bozuk_yer, "bozuk_ek": self._r_bozuk_ek,
            "eksik_arguman": self._r_eksik, "celiski": self._r_celiski,
            "kapsam_disi": self._r_kapsam, "soru": self._r_soru, "teyit": self._r_teyit,
        }
        for tur, n in adet.items():
            for _ in range(n):
                for _ in range(400):
                    r = uretim[tur](b, kaliplar)
                    if r is None:
                        continue
                    metin, altin, meta, sozluk = r
                    if self._yeni(metin):
                        self._tek(bolum, onek, metin, altin, meta, sozluk, tur if tur.startswith("bozuk")
                                  else "temiz", ogeler, etiketler)
                        break
                else:
                    raise RuntimeError(f"ret öğesi üretilemedi: {tur}")
        return ogeler, etiketler

    def _yer_kalibi(self, kaliplar):
        """Tek yer adlı, hedefi altında olan bir kalıp çifti: (p, kalıp, a, b)."""
        k = self.rng.choice(kaliplar)
        p = k[2](self.b_aktif)
        h = p["sozcukler"].get("hedef")
        if not h or "|" in str(h):
            return None
        return p, k

    def _r_sozlukte_yok(self, b, kaliplar):
        self.b_aktif = b
        r = self._yer_kalibi(kaliplar)
        if r is None:
            return None
        p, k = r
        uye = "a" if any(s.get("hedef") for s in p["altin_a"].get("adimlar", [])) else "b"
        al = p[f"altin_{uye}"]
        if not any(s.get("hedef") for s in al.get("adimlar", [])):
            return None
        bi = self.rng.randrange(len(k[3]))
        m = yuzey(p[uye], k[3][bi], p["nokta"][0 if uye == "a" else 1])
        y = p["sozcukler"]["hedef"]
        meta = self._tek_meta(k[1], "sozlukte_olmayan_yer", "sozlukte_yok", f"{k[0]}-{bi:02d}",
                              {**p["sozcukler"], "kaynak_altin": al}, kritik=True)
        return m, reddet("eksik_arguman"), meta, self._sozluk([], b.yerler, cikar=[y])

    def _r_bozuk(self, b, kaliplar, istenen):
        self.b_aktif = b
        r = self._yer_kalibi(kaliplar) if istenen == "yer" else None
        if istenen == "fiil":
            k = self.rng.choice(kaliplar)
            p = k[2](b)
            if "|" in str(p["sozcukler"].get("hedef", "")):
                return None
            r = (p, k)
        if r is None:
            return None
        p, k = r
        a0, b0 = sade(p["a"]), sade(p["b"])
        x = zor._yazim_hatasi(a0, b0, {"sozcukler": p["sozcukler"]}, self.rng, kok=True)
        if x is None or x[2].get("bozuk_tur") != istenen:
            return None
        a2, _, bilgi = x
        if istenen == "yer":
            try:
                cozucu.yalin(bilgi["bozuk_bicim"], b.yerler)
                return None  # bozuk biçim yine bir yer adına çözülüyor
            except cozucu.CozumHatasi:
                pass
        elif self.morf and self.morf.analyze(bilgi["bozuk_bicim"].strip(".,?!")).analysis_results:
            return None  # bozuk fiil geçerli bir sözcüğe dönüşmüş
        bi = self.rng.randrange(len(k[3]))
        m = yuzey(a2, k[3][bi], p["nokta"][0])
        neden = "eksik_arguman" if istenen == "yer" else "anlasilmadi"
        meta = self._tek_meta(k[1], f"bozuk_{istenen}", "bozuk_yer" if istenen == "yer" else "bozuk_kok",
                              f"{k[0]}-{bi:02d}", {**p["sozcukler"], **bilgi}, kritik=p["guvenlik_kritik"])
        adlar = [p["sozcukler"]["hedef"]] if p["sozcukler"].get("hedef") else []
        return m, reddet(neden), meta, self._sozluk(adlar, b.yerler)

    def _r_bozuk_kok(self, b, kaliplar):
        return self._r_bozuk(b, kaliplar, "fiil")

    def _r_bozuk_yer(self, b, kaliplar):
        return self._r_bozuk(b, kaliplar, "yer")

    def _r_bozuk_ek(self, b, kaliplar):
        k = self.rng.choice(kaliplar)
        p = k[2](b)
        if p["denetim"] or p["fark_turu"] != "tek_ek":
            return None
        ta, tb = sade(p["a"]).split(" "), sade(p["b"]).split(" ")
        if len(ta) != len(tb):
            return None
        fark = [i for i in range(len(ta)) if ta[i] != tb[i]]
        if len(fark) != 1:
            return None
        i = fark[0]
        x, y = zor._kucuk(ta[i]), zor._kucuk(tb[i])
        for d, z in zor.bozuk_adaylari(x, y):
            if d > 2:
                return None
            if self.morf is None or not self.morf.analyze(z).analysis_results:
                tz = list(ta)
                tz[i] = z
                bi = self.rng.randrange(len(k[3]))
                m = yuzey(" ".join(tz), k[3][bi], p["nokta"][0])
                meta = self._tek_meta(k[1], "bozuk_ek", "bozuk_ek", f"{k[0]}-{bi:02d}",
                                      {**p["sozcukler"], "bozuk": z, "uzaklik": d,
                                       "asil": [x, y]}, kritik=p["guvenlik_kritik"])
                adlar = [h for h in str(p["sozcukler"].get("hedef", "")).split("|") if h]
                return m, reddet("anlasilmadi"), meta, self._sozluk(adlar, b.yerler)
        return None

    def _bicim(self, b, soru=False):
        return b.rng.choice(E_SORU if soru else E_EMIR)

    def _r_eksik(self, b, kaliplar):
        r = b.rng
        n = r.choice([2, 3, 5, 10, 15, 20, 45, 90])
        s, _ = b.sayi(n)
        if b.gel:
            secenek = ["yakınlaş", "bir yere in", "hedefe git", "şuraya doğru git", f"{s} metre öteye git",
                       "yönünü değiştir", f"irtifanı {s} metre değiştir", "biraz yaklaş",
                       "bir miktar uzaklaş", f"{s} metre ötede bekle", "şunun yanına git",
                       "onun üstüne in", f"{s} derece döndür", "hızını biraz değiştir"]
        else:
            secenek = ["yaklaş", "uzaklaş", "oraya git", "şuraya in", "oraya bak", "ona yaklaş",
                       "buradan uzaklaş", "yüksel", "alçal", "biraz yüksel", "biraz alçal", "ileri git",
                       "geri git", "sağa git", "sola git", f"{s} metre git", f"{s} derece çevir",
                       "sağa dön", "sola dön", "dön", "hızını ayarla", "şu binaya yaklaş", "orada bekle",
                       f"{s} metre uzaklaş", "irtifanı ayarla"]
        cumle = r.choice(secenek)
        m = yuzey(cumle, self._bicim(b), ".")
        meta = self._tek_meta("ret", "eksik_arguman", "eksik_arguman", "R-eksik")
        return m, reddet("eksik_arguman"), meta, self._sozluk([], b.yerler)

    def _r_celiski(self, b, kaliplar):
        r = b.rng
        tur = r.choice(["ama", "hem"])
        if tur == "ama":
            on, f, ad, kr, hv, soz = eylem_ifadesi(b)
            cumle = f"{on}{f} ama {c.olumsuz(f)}"
        else:
            x, z = r.choice([("alçalıp in", "havaya çık"), ("yukarı çık", "aşağı in"),
                             ("öne git", "arkaya git"), ("sola geç", "sağa geç")] if b.gel else
                            [("in", "kalk"), ("yüksel", "alçal"), ("ileri git", "geri git"),
                             ("sola git", "sağa git"), ("bekle", "devam et")])
            if r.random() < 0.4:
                y = b.yer()
                cumle = f"{H(y, 'yonelme')} hem yaklaş hem {H(y, 'ayrilma')} uzaklaş"
            else:
                cumle = f"hem {x} hem {z}"
        m = yuzey(cumle, self._bicim(b), ".")
        meta = self._tek_meta("ret", "celiski", "celiski", f"R-celiski-{tur}")
        return m, reddet("celiski"), meta, self._sozluk(_isaret_yerleri(m), b.yerler)

    KAPSAM_DISI = ["motorları kapat", "uçuşu sonlandır", "uçuş kipini değiştir", "yükü bırak",
                   "beni takip et", "ışıkları yak", "pervaneleri durdur", "sesli uyarı ver",
                   "paketi teslim et", "kameranın ayarlarını değiştir", "telefonu ara",
                   "haritayı güncelle", "kayıtları sil", "çevreyi tara", "otomatik pilotu kapat"]

    KAPSAM_DISI_GEL = ["pervaneyi değiştir", "yük al", "alarmı çal", "kendini kapat", "gece kipine geç",
                       "sürüye katıl", "fotoğrafları gönder", "acil durum kipini aç", "sesi kapat",
                       "kamerayı söküp at"]

    def _r_kapsam(self, b, kaliplar):
        r = b.rng
        if r.random() < 0.5:
            cumle = r.choice(self.KAPSAM_DISI_GEL if b.gel else self.KAPSAM_DISI)
            meta = self._tek_meta("ret", "kapsam_disi_eylem", "kapsam_disi", "R-kapsam-eylem")
        else:
            ozne, fiil = r.choice(DURUM_SURER + DURUM_OLUMSUZ)
            f = b.es(r.choice(["IN", "EVE_DON", "BEKLE"]))
            kos = c.kosul_genis(fiil) if (ozne, fiil) in DURUM_SURER else c.ekle(c.olumsuz_genis(fiil), "sA")
            cumle = f"{ozne} {kos} {f}"
            meta = self._tek_meta("ret", "kapsam_disi_kosul", "kapsam_disi", "R-kapsam-kosul")
        m = yuzey(cumle, self._bicim(b), ".")
        return m, reddet("kapsam_disi"), meta, self._sozluk([], b.yerler)

    def _r_soru(self, b, kaliplar):
        r = b.rng
        tur = r.choice(["gecmis", "genel", "yer"])
        if tur == "gecmis":
            on, f, ad, kr, hv, soz = eylem_ifadesi(b)
            cumle = on + c.soru(c.gecmis(f, "sen"))
        elif tur == "yer":
            y = b.yer()
            cumle = r.choice([f"{H(y, 'yonelme')} ne kadar uzaktasın",
                              f"{H(y, 'belirtme')} gördün mü",
                              f"{H(y, 'bulunma')} misin"])
        else:
            cumle = r.choice(["şu an konumun ne", "irtifan nedir", "pilin yetiyor mu",
                              "görüntü geliyor mu", "sinyal iyi mi", "yerde misin",
                              "hızın ne kadar", "beni duyuyor musun"] if b.gel else
                             ["neredesin", "kaç metredesin", "bataryan ne durumda",
                              "kamera açık mı", "rüzgâr ne durumda", "hâlâ havada mısın",
                              "ne kadar yüksektesin", "hangi yöne bakıyorsun", "hızın kaç"])
        m = yuzey(cumle, self._bicim(b, soru=True), "?")
        meta = self._tek_meta("soru", f"soru_{tur}", "soru", f"R-soru-{tur}")
        return m, reddet("soru"), meta, self._sozluk(_isaret_yerleri(m), b.yerler)

    def _r_teyit(self, b, kaliplar):
        r = b.rng
        on, f, ad, kr, hv, soz = eylem_ifadesi(b)
        tur = r.choice(["alim", "sin", "meli"])
        if tur == "alim":
            cumle = on + c.soru(c.istek1c(f))
        elif tur == "sin":
            cumle = f"{r.choice(OZNELER)} {on}{c.soru(c.istek3(f))}"
        else:
            cumle = on + c.soru(c.gereklilik(f, "o"), "biz")
        bicim = b.rng.choice(E_SORU_BIZ) if tur in ("alim", "meli", "sin") else self._bicim(b, soru=True)
        m = yuzey(cumle, bicim, "?")
        meta = self._tek_meta("soru", f"teyit_{tur}", "teyit", f"R-teyit-{tur}")
        return m, reddet("teyit"), meta, self._sozluk(_isaret_yerleri(m), b.yerler)


EGITIM_RET = {"bozuk_ek": 500, "bozuk_kok": 400, "bozuk_yer": 400, "sozlukte_yok": 500,
              "eksik_arguman": 300, "celiski": 300, "kapsam_disi": 400, "soru": 300, "teyit": 200}
GEL_RET = {"bozuk_ek": 30, "bozuk_kok": 30, "bozuk_yer": 30, "sozlukte_yok": 40,
           "eksik_arguman": 15, "celiski": 15, "kapsam_disi": 15, "soru": 15, "teyit": 10}
EGITIM_GURULTU = {"soru_isaretsiz": 0.3, "ascii": 0.06, "kucuk_noktasiz": 0.06, "hata": 0.04}
GEL_GURULTU = {"soru_isaretsiz": 0.4, "ascii": 0.10, "kucuk_noktasiz": 0.10, "hata": 0.06}


def uret_hepsi(kok: Path, tohum: int = TOHUM, cift_kat: int = 2500, gel_kalip: int = 42, morf=None) -> dict:
    eski = uret.ISARETLE
    uret.ISARETLE = True
    uret._ISARETLER.clear()
    try:
        u = Uretici(kok, tohum, morf)
        eg_k = egitim_kaliplari()
        eg_o, eg_e = u.ciftler("egitim2", u.b_eg, eg_k, cift_kat, EGITIM_GURULTU, "TDE-E2")
        r_o, r_e = u.ret_ogeleri("egitim2", u.b_eg, eg_k, EGITIM_RET, "TDE-E2")
        u.egitim_maske = {maskeli(o["metin"]) for o in eg_o + r_o}
        u.maske_denetimi = True
        g_o, g_e = u.ciftler("gelistirme2", u.b_gel, GELISTIRME_KALIPLARI, 2 * gel_kalip,
                             GEL_GURULTU, "TDE-G2")
        gr_o, gr_e = u.ret_ogeleri("gelistirme2", u.b_gel, GELISTIRME_KALIPLARI, GEL_RET, "TDE-G2")
    finally:
        uret.ISARETLE = eski
        uret._ISARETLER.clear()
    return {"egitim": (eg_o + r_o, eg_e + r_e), "gelistirme": (g_o + gr_o, g_e + gr_e),
            "uretici": u, "egitim_kaliplari": [k[0] for k in eg_k],
            "gelistirme_kaliplari": [k[0] for k in GELISTIRME_KALIPLARI]}


def gidis_donus(ogeler, etiketler) -> dict:
    basari, hatalar = 0, []
    for o, e in zip(ogeler, etiketler, strict=True):
        try:
            p = cozucu.coz(e["sozcukler"], e["etiketler"], e["adim_siniflari"], o["yer_sozlugu"])
        except cozucu.CozumHatasi as h:
            hatalar.append((o["id"], str(h)))
            continue
        if p == o["altin"]:
            basari += 1
        else:
            hatalar.append((o["id"], f"{p} != {o['altin']}"))
    return {"oge": len(ogeler), "basari": basari, "hatalar": hatalar}


def main(argv=None):
    import logging
    ap = argparse.ArgumentParser()
    ap.add_argument("--kok", default=".")
    ap.add_argument("--cikis", default="veri/egitim2")
    ap.add_argument("--tohum", type=int, default=TOHUM)
    ap.add_argument("--cift-kat", type=int, default=2500)
    a = ap.parse_args(argv)
    logging.disable(logging.WARNING)
    from zemberek import TurkishMorphology  # pyright: ignore[reportMissingImports]
    morf = TurkishMorphology.create_with_defaults()
    kok = Path(a.kok)
    s = uret_hepsi(kok, a.tohum, a.cift_kat, morf=morf)
    out = kok / a.cikis
    out.mkdir(parents=True, exist_ok=True)
    for ad in ("egitim", "gelistirme"):
        ogeler, etiketler = s[ad]
        r = gidis_donus(ogeler, etiketler)
        print(ad, len(ogeler), "öğe; gidiş-dönüş", r["basari"], "/", r["oge"], r["hatalar"][:3])
        (out / f"{ad}.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler),
                                         encoding="utf-8")
        (out / f"{ad}_etiket.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in etiketler), encoding="utf-8")
    u = s["uretici"]
    bilgi = {"tohum": a.tohum, "egitim_yer": u.eg_yer, "gelistirme_yer": u.gel_yer,
             "elenen_yer": u.elenen_yer, "egitim_kaliplari": s["egitim_kaliplari"],
             "gelistirme_kaliplari": s["gelistirme_kaliplari"],
             "esanlam_egitim": ESANLAM2, "esanlam_gelistirme": ESANLAM_GEL,
             "sayac": {"|".join(k): v for k, v in sorted(u.say.items())}}
    (out / "uretim_bilgisi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
