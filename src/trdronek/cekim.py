"""Türkçe çekim modülü (docs/parcalar/01-veri.md §1.4.2).

Ekler küçük bir kalıp diliyle yazılır ve soldan sağa eklenir:
  A    iki yollu ünlü (a/e)
  I    dört yollu ünlü (ı/i/u/ü)
  D    d/t (sert ünsüzden sonra t)
  (y)  kaynaştırma: gövde ünlüyle bitiyorsa y
  (n)  kaynaştırma: gövde ünlüyle bitiyorsa n
  (s)  kaynaştırma: gövde ünlüyle bitiyorsa s
  küçük harfler olduğu gibi yazılır.
Ünlüyle başlayan ek, yumuşayan bir gövdeye gelince son ünsüz yumuşar
(p→b, ç→c, t→d, k→ğ; nk→ng).
"""

UNLULER = "aâeıioöuüîû"
KALIN = "aâıouû"
YUVARLAK = "oöuüû"
SERT = "çfhkpsşt"

# Kalın ünlülü olduğu hâlde ince ek alan sözcükler: sözcük -> ekin uyacağı ünlü.
INCE_EK_ALAN = {
    "saat": "e", "harf": "e", "kalp": "e", "rol": "ö", "gol": "ö",
    "kontrol": "ö", "petrol": "ö", "alkol": "ö", "terminal": "e",
    "santral": "e", "sinyal": "e", "hal": "e", "hâl": "e",
    "katedral": "e", "lokal": "e",
}

# Ad gövdelerinde yumuşama istisnaları (varsayılanı ezer).
# Varsayılan: çok heceli ve p/ç/t/k ile biten ad yumuşar, tek heceli yumuşamaz.
AD_YUMUSAMA = {
    "otopark": False, "anıt": False, "saat": False, "hayat": False,
    "vinç": True, "renk": True, "kap": True, "dip": True, "uç": True,
    "ağaç": True,
    # A5a: alıntı sözcükler yumuşamaz; bazı tek heceliler yumuşar (Zemberek'le denetlendi)
    "market": False, "süpermarket": False, "hipermarket": False, "feribot": False,
    "kamyonet": False, "forklift": False, "römork": False, "lunapark": False,
    "obelisk": False, "konut": False, "inşaat": False, "bisiklet": False,
    "motosiklet": False, "imaret": False, "heliport": False,
    "yurt": True, "burç": True, "bent": True,
}

# Fiiller: geniş zaman ünlüsü ve yumuşama.
# Tek heceli fiillerin çoğu -Ar alır; -Ir alan tek heceliler:
TEK_HECE_IR = {"al", "bil", "bul", "dur", "gel", "gör", "kal", "ol", "öl",
               "san", "var", "ver", "vur", "dal"}
FIIL_YUMUSAR = {"git", "et", "tat", "güt", "kaybet", "seyret", "terket"}
# Çok heceli olduğu hâlde geniş zamanda -Ar alanlar ("et" birleşikleri).
COK_HECE_AR = {"kaybet", "seyret", "terket"}


def son_unlu(s: str) -> str:
    """Sözcüğün ek uyumunu belirleyen ünlüsü (istisnalar dahil)."""
    son = s.split()[-1] if s.strip() else s
    if son in INCE_EK_ALAN:
        return INCE_EK_ALAN[son]
    for h in reversed(s):
        if h in UNLULER:
            return h
    return "e"


def unluyle_biter(s: str) -> bool:
    return bool(s) and s[-1] in UNLULER


def hece_sayisi(s: str) -> int:
    return sum(1 for h in s if h in UNLULER)


def _iki(u: str) -> str:
    return "a" if u in KALIN else "e"


def _dort(u: str) -> str:
    if u in KALIN:
        return "u" if u in YUVARLAK else "ı"
    return "ü" if u in YUVARLAK else "i"


def iki_yollu(s: str) -> str:
    return _iki(son_unlu(s))


def dort_yollu(s: str) -> str:
    u = son_unlu(s)
    if u in KALIN:
        return "u" if u in YUVARLAK else "ı"
    return "ü" if u in YUVARLAK else "i"


def yumusat(s: str) -> str:
    if s.endswith("nk"):
        return s[:-1] + "g"
    tablo = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}
    if s and s[-1] in tablo:
        return s[:-1] + tablo[s[-1]]
    return s


def ad_yumusar_mi(kok: str) -> bool:
    son = kok.split()[-1]
    if son in AD_YUMUSAMA:
        return AD_YUMUSAMA[son]
    return son[-1] in "pçtk" and hece_sayisi(son) > 1


def ekle(govde: str, kalip: str, yumusar: bool = False) -> str:
    """Gövdeye bir ek kalıbı ekler. `yumusar`: gövde yumuşayabilir mi."""
    s = govde
    uyum = son_unlu(govde)  # istisna sözlüğü burada devreye girer
    eklemede = True  # henüz gövde sınırındayız (yumuşama yalnız burada)
    i = 0
    while i < len(kalip):
        h = kalip[i]
        if h == "(":
            if unluyle_biter(s):
                s += kalip[i + 1]
                eklemede = False
            i += 3
            continue
        unlu = h in "AI" or h in UNLULER
        if eklemede and unlu and yumusar and not unluyle_biter(s):
            s = yumusat(s)
        eklemede = False
        if h == "A":
            h = _iki(uyum)
        elif h == "I":
            h = _dort(uyum)
        elif h == "D":
            h = "t" if s[-1] in SERT else "d"
        if h in UNLULER:
            uyum = h
        s += h
        i += 1
    return s


def _son_kelime(ifade: str):
    """'iniş yap' -> ('iniş ', 'yap'). Çekim son sözcüğe uygulanır."""
    if " " in ifade:
        on, son = ifade.rsplit(" ", 1)
        return on + " ", son
    return "", ifade


# ---------------------------------------------------------------- adlar

HALLER = ("yalin", "yonelme", "belirtme", "bulunma", "ayrilma", "tamlayan")
_HAL_EKI = {"yonelme": "A", "belirtme": "I", "bulunma": "DA",
            "ayrilma": "DAn", "tamlayan": "In"}


def hal(kok: str, hal_adi: str, iyelikli: bool = False) -> str:
    """Ad hâl eki. `iyelikli`: gövde 3. kişi iyelik almış (yanı, kulesi);
    o zaman ünlüyle başlayan ekten ve -DA/-DAn'dan önce n kaynaşır."""
    if hal_adi == "yalin":
        return kok
    on, son = _son_kelime(kok)
    ek = _HAL_EKI[hal_adi]
    if iyelikli:
        return on + ekle(son, "(n)" + ek if ek[0] in "AI" else "n" + ek)
    if ek[0] in "AI":
        tampon = "(n)" if hal_adi == "tamlayan" else "(y)"
        return on + ekle(son, tampon + ek, ad_yumusar_mi(son))
    return on + ekle(son, ek)


def iyelik3(kok: str) -> str:
    """3. tekil iyelik: yan -> yanı, kule -> kulesi, ağaç -> ağacı."""
    on, son = _son_kelime(kok)
    return on + ekle(son, "(s)I", ad_yumusar_mi(son))


# ---------------------------------------------------------------- fiiller

def _fiil_yumusar(kok: str) -> bool:
    return _son_kelime(kok)[1] in FIIL_YUMUSAR


def _f(kok: str, kalip: str) -> str:
    on, son = _son_kelime(kok)
    return on + ekle(son, kalip, son in FIIL_YUMUSAR)


def olumsuz(kok: str) -> str:
    """in -> inme, kalk -> kalkma (olumsuz gövde ve 2. tekil emir)."""
    return _f(kok, "mA")


def genis_zaman(kok: str) -> str:
    """in -> iner, var -> varır, yaklaş -> yaklaşır, bekle -> bekler, git -> gider."""
    on, son = _son_kelime(kok)
    if unluyle_biter(son):
        return on + son + "r"
    if (hece_sayisi(son) == 1 and son not in TEK_HECE_IR) or son in COK_HECE_AR:
        return on + ekle(son, "Ar", son in FIIL_YUMUSAR)
    return on + ekle(son, "Ir", son in FIIL_YUMUSAR)


def olumsuz_genis(kok: str) -> str:
    """in -> inmez."""
    return _f(kok, "mAz")


def simdiki(kok: str) -> str:
    """in -> iniyor, bekle -> bekliyor, git -> gidiyor."""
    on, son = _son_kelime(kok)
    if unluyle_biter(son):
        son = son[:-1]
    return on + ekle(son, "Iyor", son in FIIL_YUMUSAR)


def gecmis(kok: str, kisi: str = "o") -> str:
    """art -> arttı; çek, sen -> çektin."""
    s = _f(kok, "DI")
    return s + ("n" if kisi == "sen" else "")


def soru(kelime: str, kisi: str = "o") -> str:
    """Soru eki ayrı yazılır: 'iner' -> 'iner mi', kisi=sen -> 'iner misin'."""
    mi = "m" + dort_yollu(kelime)
    if kisi == "sen":
        mi = ekle(mi, "sIn")
    elif kisi == "biz":
        mi = ekle(mi, "(y)Iz")
    elif kisi == "siz":
        mi = ekle(mi, "sInIz")
    return kelime + " " + mi


def yeterlilik(kok: str, kisi: str = "sen") -> str:
    """in -> inebilirsin."""
    s = _f(kok, "(y)Abilir")
    return ekle(s, "sIn") if kisi == "sen" else s


def yetersizlik(kok: str, kisi: str = "sen") -> str:
    """in -> inemezsin, kalk -> kalkamazsın."""
    s = _f(kok, "(y)AmAz")
    return ekle(s, "sIn") if kisi == "sen" else s


def gereklilik(kok: str, kisi: str = "sen", olumsuz_mu: bool = False) -> str:
    """in -> inmelisin; olumsuz -> inmemelisin; kisi=o -> inmeli."""
    s = _f(kok, "mAmAlI" if olumsuz_mu else "mAlI")
    return ekle(s, "sIn") if kisi == "sen" else s


def istek3(kok: str, olumsuz_mu: bool = False) -> str:
    """3. kişi emir: in -> insin, inmesin; dön -> dönsün."""
    return _f(kok, "mAsIn" if olumsuz_mu else "sIn")


def istek1c(kok: str) -> str:
    """1. çoğul istek: kalk -> kalkalım, bekle -> bekleyelim."""
    return _f(kok, "(y)AlIm")


def ince(kok: str) -> str:
    """-(y)IncA zarf-fiili: in -> inince, var -> varınca, git -> gidince."""
    return _f(kok, "(y)IncA")


def meden(kok: str) -> str:
    """-mAdAn: in -> inmeden."""
    return _f(kok, "mAdAn")


def dikten(kok: str) -> str:
    """-DIktAn: in -> indikten (ardından 'sonra' yazılır)."""
    return _f(kok, "DIktAn")


def dilek(kok: str, olumsuz_mu: bool = False) -> str:
    """Dilek-şart 2. tekil: in -> insen; olumsuz -> inmesen."""
    return _f(kok, "mAsAn" if olumsuz_mu else "sAn")


def kosul_genis(kok: str) -> str:
    """Geniş zaman koşulu: art -> artarsa, azal -> azalırsa."""
    s = genis_zaman(kok)
    return ekle(s, "sA")


def gelecek_olumsuz(kok: str, kisi: str = "sen") -> str:
    """in -> inmeyeceksin."""
    s = _f(kok, "mA(y)AcAk")
    return ekle(s, "sIn") if kisi == "sen" else s


# ---------------------------------------------------------------- A3a: ek fiilimsiler ve kipler

def mastar(kok: str) -> str:
    """in -> inmek, kalk -> kalkmak."""
    return _f(kok, "mAk")


def isim_fiil(kok: str, olumsuz_mu: bool = False, ek: str = "") -> str:
    """-mA ad-eylemi ve ardından gelen ek kalıbı.
    ek="(y)I": inmeyi; ek="n": inmen; ek="nI": inmeni; ek="sI": inmesi.
    olumsuz: inmemen, inmemeni, inmemesi."""
    return _f(kok, ("mAmA" if olumsuz_mu else "mA") + ek)


def digi(kok: str, ek: str = "ndA") -> str:
    """-DIk + 3. kişi iyelik: var -> vardığında (ek="ndA"), art -> arttığı (ek="")."""
    return _f(kok, "DIğI" + ek)


def dilek_biz(kok: str, olumsuz_mu: bool = False) -> str:
    """1. çoğul dilek-şart: in -> insek, inmesek."""
    return _f(kok, "mAsAk" if olumsuz_mu else "sAk")


def gelecek(kok: str, kisi: str = "sen") -> str:
    """in -> ineceksin, git -> gideceksin; kisi=o -> inecek."""
    s = _f(kok, "(y)AcAk")
    return ekle(s, "sIn") if kisi == "sen" else s


def simdiki_biz(kok: str) -> str:
    """in -> iniyoruz."""
    return simdiki(kok) + "uz"


def emir_sana(kok: str) -> str:
    """Sıkıştırma emri -sAnA: in -> insene, kalk -> kalksana."""
    return _f(kok, "sAnA")


def ar_maz(kok: str) -> str:
    """'-Ar -mAz' (yapar yapmaz): in -> iner inmez."""
    on, son = _son_kelime(kok)
    return on + genis_zaman(son) + " " + olumsuz_genis(son)


def emir_siz(kok: str, olumsuz_mu: bool = False) -> str:
    """2. çoğul emir: in -> inin, inmeyin; bekle -> bekleyin."""
    return _f(kok, "mAyIn" if olumsuz_mu else "(y)In")


def gereklilik_biz(kok: str, olumsuz_mu: bool = False) -> str:
    """in -> inmeliyiz, inmemeliyiz."""
    return _f(kok, "mAmAlIyIz" if olumsuz_mu else "mAlIyIz")


def yeterlilik_gecmis(kok: str) -> str:
    """in -> inebildin (2. tekil)."""
    return _f(kok, "(y)AbildIn")


def ip(kok: str) -> str:
    """-(y)Ip bağ-fiili: yaklaş -> yaklaşıp, bekle -> bekleyip."""
    return _f(kok, "(y)Ip")


# ---------------------------------------------------------------- sayılar

_BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def sayi_sozcuk(n: float) -> str:
    """0 < n < 1000; .5 kesirleri 'buçuk', 0.5 'yarım'."""
    if n == 0.5:
        return "yarım"
    tam = int(n)
    kesir = round(n - tam, 3)
    if kesir not in (0, 0.5) or not 0 < tam < 1000:
        raise ValueError(f"desteklenmeyen sayı: {n}")
    parca = []
    yuz, kalan = divmod(tam, 100)
    if yuz:
        parca.append("yüz" if yuz == 1 else _BIRLER[yuz] + " yüz")
    on, bir = divmod(kalan, 10)
    if on:
        parca.append(_ONLAR[on])
    if bir:
        parca.append(_BIRLER[bir])
    s = " ".join(parca)
    return s + " buçuk" if kesir else s


def sayi_rakam(n: float) -> str:
    """Türkçe ondalık virgülü: 1.5 -> '1,5'."""
    if n == int(n):
        return str(int(n))
    return str(n).replace(".", ",")


# ---------------------------------------------------------------- yazım

def ilk_buyuk(s: str) -> str:
    if not s:
        return s
    ilk = {"i": "İ", "ı": "I"}.get(s[0], s[0].upper())
    return ilk + s[1:]


_ASCII = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")


def ascii_katla(s: str) -> str:
    return s.translate(_ASCII)
