"""Kural tabanı v2: genişletilmiş Türkçe biçimbilim/sözdizimi + güvenlik kilidi.

Dondurulmuş `kural.py` ve `kural_sozluk.py` dosyalarına dokunmaz.
Genel Türkçe dilbilgisi iyileştirmeleri:
  1. Genişletilmiş genel dron fiil, hafif fiil ve ilişki adı sözlüğü.
  2. İsim-fiil + yardımcı yüklem kalıpları (-mAk zorunda, -mAn gerek/lazım, -mAnI istiyorum,
     -mAyI unutma/unut, -mAyA çalış, -mAyA başla, -mAyI bırak/durdur/kes).
  3. Eksik zaman/kip ekleri (-dIğIndA, -Iyoruz, -sInIz vb.) ve söylem "bak/bakın" ayrımı.
  4. Devrik cümle desteği (son fiilden sonra gelen argümanların pencereye bağlanması).
  5. Güvenlik kilidi: görev yer sözlüğüne ya da fiil gövdelerine bozuk ek/kök ile yaklaşan
     veya sözlük dışı yer adı gibi çekimlenmiş tanınmayan içerik sözcüklerinde sert ret.
  6. `coz_ayrintili`: melez sistem için sert güvenlik reddi ile kapsam (bilinmeyen fiil)
     reddini ayıran üstveri döndürür.

Kullanım:
  PYTHONPATH=src python -m trdronek.taban.kural_v2 --yerler YERLER.txt GIRDI.jsonl CIKTI.jsonl
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .kural_sozluk import AYRILMIS, VARSAYILAN_YERLER, cekimler, yer_sozlugu_oku
from .sozluk import BIRIM, DEIKTIK, SAYI, UA, UD, UI, YON, belirtecler, hal, katla, kucuk, sayi_birlestir

# --- Sözlükler (genel Türkçe dron dili) ----------------------------------------------

ILISKI2 = {
    "yan": "yan", "ust": "ust", "uzer": "ust", "on": "on", "onu": "on", "arka": "arka",
    "etraf": "etraf", "cevre": "etraf", "ic": "ic", "alt": "alt", "kenar": "yan",
    "tepe": "ust", "yakin": "yan", "civar": "yan", "orta": "ust", "hiza": "yan",
    "taraf": "yan", "karsi": "on", "uc": "yan", "bas": "yan", "dogrultu": "yan",
    "dip": "yan", "bolge": "yan",
}

BIRIM2 = {
    **BIRIM,
    "saniyelik": ("s", 1.0),
    "dakikalik": ("s", 60.0),
    "derecelik": ("derece", 1.0),
    "saat": ("s", 3600.0),
    "tur": ("derece", 360.0),
    "m/s": ("mps", 1.0),
    "km/s": ("kmh", 1.0),
    "km/sa": ("kmh", 1.0),
    "km/saat": ("kmh", 1.0),
}

FIIL2 = {
    # Dikey / iniş / kalkış
    "in": "in", "indir": "in", "kon": "in", "kondur": "in",
    "kalk": "kalk", "havalan": "kalk", "havalandir": "kalk",
    "yuksel": "yuksel", "yukselt": "yuksel", "cik": "cik", "cikar": "cik", "tirman": "yuksel",
    "alcal": "alcal", "alcalt": "alcal",
    # Dönüş / yönelme
    "don": "don", "cevir": "cevir", "dondur": "cevir", "dogrult": "bak", "yonelt": "bak",
    "yonlen": "bak", "hedefle": "bak", "odakla": "bak", "odaklan": "bak", "bak": "bak",
    "izle": "bak", "gozetle": "bak",
    # Yatay hareket / yaklaşma / uzaklaşma
    "git": "git", "gid": "git", "uc": "git", "ilerle": "ilerle", "kay": "git", "gel": "gel",
    "var": "var", "ulas": "yaklas", "yaklas": "yaklas", "yakinlas": "yaklas",
    "yanas": "yaklas", "sokul": "yaklas", "yana": "yaklas", "gec": "gec",
    "uzaklas": "uzaklas", "acil": "uzaklas", "cekil": "uzaklas", "ayril": "uzaklas",
    "kac": "uzaklas", "uzak": "uzak_dur_aday",
    # Bekle / devam
    "bekle": "bekle", "dur": "bekle", "kal": "bekle", "durakla": "bekle", "sabitlen": "bekle",
    "asili": "bekle",
    "surdur": "devam", "ilerlet": "devam",
    # Foto / video
    "cek": "cek", "fotografla": "fotografla", "goruntule": "fotografla", "kaydet": "kaydet",
    "kayded": "kaydet",
    "basla": "basla", "baslat": "basla", "ac": "ac",
    "durdur": "durdur", "bitir": "kapat", "kes": "kapat", "kapat": "kapat",
    "sonlandir": "kapat", "durdurt": "durdur",
    # Hız / ayar
    "hizlan": "hiz", "hizlandir": "hiz", "yavasla": "hiz", "yavaslat": "hiz",
    "ayarla": "ayarla", "getir": "ayarla", "dusur": "ayarla", "artir": "ayarla",
    "arttir": "ayarla", "azalt": "ayarla", "sabitle": "ayarla", "tut": "ayarla",
    # Hafif ve yardımcı fiiller
    "et": "hafif", "ed": "hafif", "yap": "hafif", "al": "hafif",
    "gerceklestir": "hafif", "ver": "ver", "kazan": "kazan", "kaybet": "kaybet",
    "kaybed": "kaybet",
    # Üst-yüklem (isim-fiil yardımcıları)
    "unut": "ust_unut", "calis": "ust_calis", "iste": "ust_iste", "birak": "ust_birak",
    "vazgec": "ust_birak",
}
# "uzak" ve "asili" ve "yana" normal fiil gövdesi listesine girmesin
FIIL2.pop("uzak", None)
FIIL2.pop("asili", None)
FIIL2.pop("yana", None)
FIIL2_GOVDE = sorted(FIIL2, key=len, reverse=True)

HAFIF2 = {
    "inis": "in", "kalkis": "kalk", "devam": "devam", "donus": "don", "hareket": "git",
    "kayit": "basla", "kayd": "basla", "cekim": "basla", "bekleme": "bekle",
    "fotograf": "fotografla", "foto": "fotografla", "resim": "fotografla", "resm": "fotografla",
    "kare": "fotografla", "poz": "fotografla",
    "mesafe": "uzaklas", "uzaklik": "uzaklas", "nisan": "bak",
    "takip": "KAPSAM", "rica": None, "ates": "KAPSAM", "tur": "KAPSAM", "daire": "KAPSAM",
    "manevra": "KAPSAM", "akrobasi": "KAPSAM", "fren": "bekle",
}

KAPSAM_ONEK2 = (
    "motor", "pervane", "disarm", "silahsiz", "tutucu", "kanca", "firlat",
    "isig", "isik", "far", "led", "zoom", "yakinlastir", "uzaklastir", "takip", "cember",
    "kilitle", "kamikaze", "carp", "kipine", "kipini", "moduna", "modunu", "alarm",
    "feneri", "lazer", "siren", "hoparlor", "gimbal",
    "kalibrasyon", "format", "sil", "sifirla",
)
# Not: "birak" tek başına kapsam dışı değil (isim-fiil yardımcısı: "yaklaşmayı bırak"),
# ama "yükü bırak" / "paketi bırak" gibi nesnelerle kapsam dışı.
KAPSAM_NESNE = ("yuk", "yuku", "yukunu", "paket", "paketi", "paketi", "kargo", "kargoyu", "nesne", "nesneyi")

FOTO_SOZ = ("fotograf", "foto", "resim", "resm", "kare", "poz", "goruntu")
VIDEO_SOZ = ("video", "kayit", "kayd", "cekim", "kamera")
HIZ_SOZ = ("hiz",)
IRTIFA_SOZ = ("irtifa", "yukseklig", "yukseklik")
EV_SOZ = ("kalkis", "baslangic", "cikis")
AD_ONEK = FOTO_SOZ + VIDEO_SOZ + HIZ_SOZ + IRTIFA_SOZ

# Genel dil/dolgu/hitap/bağlaç/zarf sözcükleri (güvenlik kilidinde yanlış alarm vermemeli)
DOLGU2 = {
    "bakalim", "bakayim", "lutfen", "hadi", "haydi", "abi", "abla", "kardesim", "simdi",
    "hemen", "tamam", "peki", "olur", "artik", "once", "sonra", "ardindan", "hemen",
    "dron", "drone", "dronun", "drona", "arac", "araci", "aracin", "aracinin", "hava", "kaptan", "hocam", "dostum", "ustad",
    "ustadim", "komutan", "komutanim", "pilot", "sevgili", "merhaba", "selam", "hey",
    "alan", "alani", "gorunuyor", "fena", "olmaz", "azaldi", "artti", "dustu", "bitti",
    "bence", "sanirim", "galiba", "mumkunse", "zahmet", "olmazsa", "rica", "ediyorum",
    "ederim", "dinle", "beni", "dikkat", "dikkatli", "dikkatlice", "yavas", "yavasca",
    "hizli", "hizlica", "sakin", "sakince", "duzgun", "duzgunce", "guvenli", "guvenlice",
    "acilen", "derhal", "cabuk", "su", "an", "anda", "o", "zaman", "bu", "sira", "sirada",
    "ve", "veya", "ya", "da", "de", "ama", "fakat", "ancak", "lakin", "hem", "ile", "icin",
    "gibi", "kadar", "dogru", "uzere", "gore", "olarak", "icinde", "uzerinde", "altinda",
    "bir", "bi", "biraz", "cok", "az", "tam", "yaklasik", "sadece", "yalniz", "yalnizca",
    "yine", "tekrar", "yeniden", "birinci", "ikinci", "ilk", "son", "kisa", "sure", "boyunca",
    "havada", "yere", "yerden", "yerde", "asili", "sabit", "hareketsiz", "beklemede",
    "yakin", "uzak", "yakinda", "uzakta", "burnu", "burnunu", "govde", "govdeyi", "govdesini",
    "kamerayi", "kamera", "kamerani", "kameran", "yonunu", "yonu", "yon", "rotana", "rotani",
    "yoluna", "yolunu", "ucusa", "ucusu", "ucusun", "inise", "inisi", "kalkisa", "kalkisi",
    "saniyede", "saatte", "metrede", "metre", "derece", "arayla", "aralikla", "aralik", "her",
    "sefer", "defa", "kere", "kez", "tane", "adet", "kare", "poz",
    "iyi", "guzel", "harika", "sevinirim", "memnun", "olacak", "olur", "olsun", "olmasin",
    "degil", "degilsin", "degilsiniz", "degilse", "zorunda", "zorundasin", "zorundasiniz",
    "zorundayiz", "gerek", "gerekir", "gerekiyor", "gerekmez", "gerekmiyor", "lazim",
    "istiyorum", "istiyoruz", "isterim", "istemiyorum", "istemiyoruz", "istemem",
    "her", "sey", "yolunda", "gorus", "sinyal", "guclu", "yeterli", "ekrandan", "seni",
    "goruyorum", "hazir", "haziriz", "hazirsin", "durum", "normal", "temiz", "acik",
    "mesafe", "uzaklik", "irtifa", "irtifayi", "irtifani", "irtifaya", "yukseklik",
    "yuksekligi", "yuksekligini", "yukseklige", "hiz", "hizi", "hizini", "hizina", "hizla",
    "nokta", "noktaya", "noktasina", "noktasindan", "yeri", "yerine", "yerinden",
    "ev", "eve", "evden", "baslangic", "baslangica", "kalkis",
    "saat", "yonunde", "yonunun", "tersi", "tersine", "tersinde",
    "kuzey", "kuzeye", "guney", "guneye", "dogu", "doguya", "bati", "batiya",
    "ileri", "ileriye", "geri", "geriye", "sol", "sola", "sag", "saga", "yukari", "yukariya",
    "asagi", "asagiya", "one", "arkaya", "daha", "en", "kesinlikle", "asla", "hic", "sakin",
    "sakın", "ne", "olursa", "olsun", "kesin", "mutlaka", "lutfen", "kardes", "arkadas",
    "arkadasim", "efendim", "bey", "hanim", "canim", "haydi", "eyvallah", "tesekkur",
    "tesekkurler", "sagol", "eline", "saglik", "basarili", "mukemmel",
    "ruzgar", "yagmur", "firtina", "hava", "sicaklik", "engel", "kus", "insan", "kisi",
    "batarya", "pil", "sarj", "sinyal", "gps", "baglanti", "kar", "sis", "bulut",
    "gokyuzu", "zemin", "toprak", "cimen", "asflat", "yer",
}
DOLGU2 = {katla(x) for x in DOLGU2}

# Dolgu/hitap yazım hatası toleransı için bilinen dolgu/hitap kökleri (altını değiştirmeyenler)
TOLERANS_DOLGU = {
    "lutfen", "hocam", "kaptan", "hemen", "zahmet", "simdi", "dostum", "bakalim",
    "haydi", "hadi", "ustadim", "mumkunse", "artik", "hava", "tamam", "peki",
    "dron", "arac", "araci", "bence", "kardesim", "abi", "abla", "sakin", "dikkat",
    "efendim", "komutanim", "pilot", "merhaba", "selam", "sanirim", "galiba",
    "tekrar", "yine", "acilen", "cabuk", "derhal", "once", "sonra", "ardindan",
    "lutfen", "bi", "biraz", "cok", "sadece",
}

DOLGU_SONRA = ("iyi", "olur", "guzel", "sevinirim", "memnun", "harika", "olacak", "fena", "olmaz")
YON_ACI = {"sag": "saat", "sol": "saat_tersi"}
PUSULA = {"kuzey": 0.0, "dogu": 90.0, "guney": 180.0, "bati": 270.0}

# --- Fiil ekleri -----------------------------------------------------------------------

Y = "y?"
P = f"(?:s{UI}n(?:{UI}z)?|y?{UI}[mz]|l{UA}r)?"
K = f"(?:n|m|k|n{UI}z)?"

# (kip, olumsuz, desen)
EK_DESEN2 = [(k, n, re.compile(d)) for k, n, d in [
    # İsim-fiiller (yardımcı yüklemlerle birleşir: -mAk zorunda, -mAn gerek, -mAyI unutma, -mAyA çalış/başla)
    ("mak", False, f"m{UA}k"),
    ("mak", True, f"m{UA}m{UA}k"),
    ("man", False, f"m{UA}n(?:{UI}z)?|m{UA}s{UI}"),
    ("man", True, f"m{UA}m{UA}n(?:{UI}z)?|m{UA}m{UA}s{UI}"),
    ("mani", False, f"m{UA}n(?:{UI}z)?{UI}"),
    ("mani", True, f"m{UA}m{UA}n(?:{UI}z)?{UI}"),
    ("mayi", False, f"m{UA}y{UI}"),
    ("mayi", True, f"m{UA}m{UA}y{UI}"),
    ("maya", False, f"m{UA}y{UA}"),
    ("maya", True, f"m{UA}m{UA}y{UA}"),
    # Ulaçlar ve zaman ekleri
    ("alim", False, f"{Y}{UA}l{UI}m"),
    ("alim", True, f"m{UA}y{UA}l{UI}m"),
    ("madan", False, f"m{UA}d{UA}n"),
    ("ince", False, f"{Y}{UI}nc{UA}"),
    ("ince", True, f"m{UA}y{UI}nc{UA}"),
    ("ince", False, f"{UD}{UI}kt{UA}n"),
    ("ince", False, f"{UD}{UI}(?:g|k){UI}nd{UA}"),
    ("ince", True, f"m{UA}d{UI}(?:g|k){UI}nd{UA}"),
    ("ince", False, f"{Y}{UI}p"),
    ("ince", True, f"m{UA}y{UI}p"),
    ("ince", False, f"{Y}{UA}r{UA}k"),
    # Kipler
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
    ("simdiki_1c", False, f"{UI}?yor{UI}z"),
    ("simdiki_1c", True, f"m{UI}yor{UI}z"),
    ("simdiki", False, f"{UI}?yor{P}"),
    ("simdiki", True, f"m{UI}yor{P}"),
    ("gecmis", False, f"{UD}{UI}(?:n|m|k|n{UI}z|l{UA}r)?"),
    ("gecmis", True, f"m{UA}{UD}{UI}(?:n|m|k|n{UI}z|l{UA}r)?"),
    ("gelecek", False, f"{Y}{UA}c{UA}(?:k|g){P}"),
    ("gelecek", True, f"m{UA}y{UA}c{UA}(?:k|g){P}"),
    ("emir", False, f"|{Y}{UI}n|{Y}{UI}n{UI}z"),
    ("emir", True, f"m{UA}|m{UA}y{UI}n|m{UA}y{UI}n{UI}z"),
]]

SORU_EKI = re.compile(f"m{UI}(?:s{UI}n(?:{UI}z)?|y{UI}[mz])?")
_KOSUL = re.compile(f".{{2,}}(?:(?:{UA}|{UI})?r|m{UA}z|{UD}{UI}y)s{UA}{K}")
_ISIM_FIIL_KIP = {"mak", "man", "mani", "mayi", "maya"}

# --- Yardımcılar ----------------------------------------------------------------------


def _basla(k: str, onekler) -> bool:
    return any(k.startswith(x) for x in onekler)


def _ed1_veya_transpoz(a: str, b: str) -> bool:
    """Damerau-Levenshtein mesafesi <= 1 (1 silme, ekleme, değiştirme veya komşu yer değiştirme)."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        fark = [i for i in range(la) if a[i] != b[i]]
        if len(fark) == 1:
            return True
        if len(fark) == 2 and fark[1] == fark[0] + 1:
            return a[fark[0]] == b[fark[1]] and a[fark[1]] == b[fark[0]]
        return False
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = diff = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diff += 1
            if diff > 1:
                return False
            j += 1
    return True


def _dolgu_toleransli_mi(k: str) -> bool:
    if k in DOLGU2:
        return True
    if len(k) < 4:
        return False
    return any(_ed1_veya_transpoz(k, d) for d in TOLERANS_DOLGU if abs(len(d) - len(k)) <= 1)


def ek_coz2(kalan: str):
    for kip, olumsuz, desen in EK_DESEN2:
        if desen.fullmatch(kalan):
            return {"kip": kip, "olumsuz": olumsuz, "soru": False}
    m = re.fullmatch(f"(.+?)({SORU_EKI.pattern})", kalan)
    if m:
        for kip, olumsuz, desen in EK_DESEN2:
            if desen.fullmatch(m.group(1)) and kip in ("genis", "abil", "simdiki", "simdiki_1c", "gecmis", "gelecek"):
                return {"kip": kip, "olumsuz": olumsuz, "soru": True}
    return None


def _fiil_bul(o: str, k: str):
    # Ünlü daralması (bekliyor, başlıyor, ilerliyor, duraklıyor, hızlanıyor, yavaşlıyor...)
    adaylar = [(k, 0)]
    if "iyor" in k or "uyor" in k:
        for ek in ("iyor", "uyor"):
            pos = k.find(ek)
            if pos >= 2:
                adaylar.append((k[:pos] + "e" + k[pos + 1:], 1))
                adaylar.append((k[:pos] + "a" + k[pos + 1:], 1))
    for k_den, _ in adaylar:
        for govde in FIIL2_GOVDE:
            if k_den.startswith(govde):
                # Ünsüz yumuşaması: git->gid, et->ed, kaybet->kaybed, kaydet->kayded zaten sözlükte
                ek = ek_coz2(k_den[len(govde):])
                if ek is None:
                    continue
                if govde == "uc" and "ü" in o[:2]:
                    continue
                if govde == "ac" and k_den in ("aci", "aciya", "acisi", "aciyi", "acidan"):
                    continue
                if govde == "in" and k_den in ("inise", "inisi", "inisten", "iniste", "inis"):
                    continue
                if govde == "al" and k_den in ("alt", "alta", "altina", "altinda", "altindan", "alti", "altmis"):
                    continue
                if govde == "ver" and k_den in ("veri", "veriyi", "verisi"):
                    continue
                if govde == "kal" and k_den.startswith(("kalk", "kale", "kalibr")):
                    continue
                if govde == "dur" and k_den in ("durum", "durumu", "durumda", "durak", "duraga"):
                    continue
                if govde == "cek" and k_den in ("cekim", "cekimi", "cekime", "cekimden"):
                    continue
                if govde == "don" and k_den in ("donus", "donusu", "donuse", "donuste"):
                    continue
                if govde == "gec" and k_den in ("gecit", "gecide", "gecitten", "gecidi"):
                    continue
                if govde == "var" and k_den == "var":
                    continue  # varoluş bildiren "var"
                return govde, FIIL2[govde], ek
    return None


def _iliski_bul(k: str):
    for govde in sorted(ILISKI2, key=len, reverse=True):
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h in ("yonelme", "bulunma", "ayrilma", "belirtme"):
                return ILISKI2[govde], h
    return None


def _sayi_sozcugu(o: str, k: str):
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(.*)", k)
    if m:
        ek = m.group(2)
        h = hal(ek)
        if h is None and ek in BIRIM2:
            return float(m.group(1).replace(",", ".")), "yalin", ek
        return (float(m.group(1).replace(",", ".")), h, None) if h is not None else None
    for govde in sorted(SAYI, key=len, reverse=True):
        if k.startswith(govde):
            h = hal(k[len(govde):])
            if h is None:
                continue
            ozgun = o[:len(govde)]
            if govde == "on" and "ö" in ozgun:
                return None
            if govde == "uc" and "u" in ozgun:
                return None
            if govde == "alti" and h != "yalin":
                return None
            return SAYI[govde], h, None
    return None


def _birim_bul(k: str):
    for govde in sorted(BIRIM2, key=len, reverse=True):
        if k.startswith(govde):
            kalan = k[len(govde):]
            # Ünlüyle biten birim gövdesine (metre, derece, saniye, dakika, kare) kaynaştırmasız ünlü gelmez ("metree", "derecee" bozuktur)
            if govde[-1] in "aeiu" and kalan and kalan[0] in "aeiu":
                continue
            h = hal(kalan)
            if h is not None:
                return BIRIM2[govde][0], BIRIM2[govde][1], h
    return None


def _yon_bul(k: str):
    for govde in sorted(YON, key=len, reverse=True):
        if k.startswith(govde) and hal(k[len(govde):]) in ("yalin", "yonelme", "ilgi"):
            if govde == "sol" and k.startswith("solu"):
                continue
            return YON[govde]
    # "öne" / "arkaya" yön adları
    if k in ("on", "one", "onune"):
        return "ileri"
    if k in ("arka", "arkaya", "arkasina"):
        return "geri"
    return None


def _sayi_baglami(ham, i: int) -> bool:
    if i + 1 >= len(ham):
        return False
    k = ham[i + 1][1]
    return bool(_birim_bul(k)) or k.startswith(("bucuk", "fotograf", "foto", "resim", "kare", "tane", "poz"))


# --- Ana Çözümleyici Sınıfı -----------------------------------------------------------

EKSIK = ("RET", "eksik_arguman")
ANLASILMADI = ("RET", "anlasilmadi")
KAPSAM = ("RET", "kapsam_disi")


class KuralV2:
    """Genişletilmiş kural tabanı + güvenlik kilidi."""

    def __init__(self, yerler):
        self.yerler = list(dict.fromkeys([*yerler, *AYRILMIS]))
        self.gercek_yerler = [y for y in self.yerler if y not in AYRILMIS]
        self.bicim: dict[str, tuple[str, str]] = {}
        for ad in self.yerler:
            for k, h in cekimler(ad).items():
                self.bicim.setdefault(k, (ad, h))
        # Çekilmiş yer gövdeleri (en uzun önce)
        govdeler = {}
        for ad in self.yerler:
            govdeler[katla(ad)] = ad
            if ad[-1] in "pçtk" and sum(c in "aeıioöuü" for c in kucuk(ad)) > 1:
                govdeler[katla(ad[:-1] + {"p": "b", "ç": "c", "t": "d", "k": "ğ"}[ad[-1]])] = ad
        self.govdeler = sorted(govdeler.items(), key=lambda x: -len(x[0]))
        # Güvenlik kilidi için hızlı indeks: uzunluğa göre tüm geçerli yer çekimleri
        self._yer_bicim_by_len: dict[int, list[str]] = {}
        for bk in self.bicim:
            if len(bk) >= 4:
                self._yer_bicim_by_len.setdefault(len(bk), []).append(bk)
        self._yer_govde_set = [katla(y) for y in self.gercek_yerler if len(katla(y)) >= 3]
        self._fiil_govde_uzun = [g for g in FIIL2_GOVDE if len(g) >= 3]

    def yer_bul(self, k: str):
        v = self.bicim.get(k)
        if v is not None:
            return v
        for g, ad in self.govdeler:
            if k.startswith(g):
                h = hal(k[len(g):])
                if h is not None:
                    return ad, h
        return None

    # --- Güvenlik kilidi denetimi ---

    def _bozuk_yer_mi(self, k: str) -> bool:
        """Token bir yer adının bozuk köklü ya da bozuk ekli biçimi mi?"""
        if len(k) < 4 or k in self.bicim or _dolgu_toleransli_mi(k):
            return False
        # 1. Geçerli bir yer çekimine Damerau-Levenshtein <= 1 mesafede (örn. istsyona, oula, kökşün)
        for L in (len(k) - 1, len(k), len(k) + 1):
            for bk in self._yer_bicim_by_len.get(L, ()):
                if _ed1_veya_transpoz(k, bk):
                    return True
        # 2. Geçerli bir yer gövdesiyle başlayıp bozuk/yarım ek taşıyor (örn. iskeled, kapıd, bahçed)
        for g in self._yer_govde_set:
            if len(g) >= 4 and k.startswith(g) and len(k) > len(g):
                kalan = k[len(g):]
                if hal(kalan) is None and len(kalan) <= 5:
                    return True
            # Ünlü/son harf düşmesi + bozuk ek (kayıan, mezarlıan, vincien)
            if len(g) >= 4 and k.startswith(g[:-1]) and len(k) >= len(g) and hal(k[len(g):]) is None:
                if _ed1_veya_transpoz(k[:len(g)], g) or k.startswith(g[:max(4, len(g) - 1)]):
                    return True
        return False

    def _bozuk_fiil_mi(self, k: str) -> bool:
        """Token bilinen bir fiil gövdesinin bozuk köklü ya da bozuk ekli biçimi mi?"""
        if len(k) < 3 or _dolgu_toleransli_mi(k):
            return False
        # 1. Bilinen fiil gövdesi + geçersiz ek (örn. kalkından, inmw, inm, inemrsin, inmce)
        for g in FIIL2_GOVDE:
            if len(g) >= 2 and k.startswith(g) and len(k) > len(g):
                kalan = k[len(g):]
                if len(g) >= 3 and ek_coz2(kalan) is None and len(kalan) <= 6:
                    # Bilinen ad türevlerini ele (iniş, kalkış, dönüş, çekim vb.)
                    if k not in HAFIF2 and not _basla(k, AD_ONEK):
                        return True
                # Kısa kök (in/uc/ac) için yalnız açıkça bozuk/sessiz yığılmalı ekler
                if len(g) == 2 and g == "in" and len(kalan) in (1, 2, 3, 4, 5):
                    if any(kalan.startswith(p) for p in ("m", "eb", "em", "ym", "yc", "d", "c")):
                        if ek_coz2(kalan) is None and not k.startswith(("inis", "insan", "ince", "indeks")):
                            return True
        # 2. Bilinen fiil gövdesine (uzunluk >= 4) ed1 mesafede (örn. bkele, başlt, yaklş, uzaklş)
        for g in self._fiil_govde_uzun:
            if len(g) >= 4 and abs(len(k) - len(g)) <= 1 and _ed1_veya_transpoz(k, g):
                return True
            # Gövde ed1 + kısa ek (örn. başltma, yaklşma, indrme)
            if len(g) >= 4 and len(k) > len(g):
                for cut in (len(g) - 1, len(g), len(g) + 1):
                    if 3 <= cut < len(k) and _ed1_veya_transpoz(k[:cut], g):
                        if ek_coz2(k[cut:]) is not None:
                            return True
        return False

    def _bozuk_birim_mi(self, k: str) -> bool:
        """Ünlüyle biten birimde bozuk ek (metree, derecee, metry, derecy vb.)."""
        if len(k) < 5 or _dolgu_toleransli_mi(k):
            return False
        for g in ("metre", "santimetre", "kilometre", "derece", "saniye", "dakika"):
            if k.startswith(g) and len(k) > len(g):
                if _birim_bul(k) is None and len(k) - len(g) <= 5:
                    return True
            if k.startswith(g[:-1]) and len(k) in (len(g), len(g) + 1) and _birim_bul(k) is None:
                return True
        return False
    def _bilinmeyen_yer_adayi_mi(self, k: str) -> bool:
        """Sözlükte olmayan ama açıkça yer adı çekimi taşıyan bilinmeyen sözcük (örn. şelaleye, barajdan)."""
        if len(k) < 5 or _dolgu_toleransli_mi(k) or _basla(k, AD_ONEK) or _basla(k, KAPSAM_ONEK2):
            return False
        if k in HAFIF2 or k in KAPSAM_NESNE:
            return False
        # Yönelme / ayrılma / bulunma / belirtme eki taşıyan ve fiil olmayan sözcük
        return bool(re.search(r"(?:y[ae]|d[ae]n?|t[ae]n?|n[ae]|nd[ae]n?|s[iu]n[ae]|s[iu]nd[ae]n?)$", k))

    # --- Sınıflama ---

    def sinifla(self, metin: str):
        ham = belirtecler(metin)
        out = []
        for i, (o, k) in enumerate(ham):
            t = {"o": o, "k": k, "tur": "diger"}
            if k in ",;.!?:":
                t["tur"] = "nokta"
            elif SORU_EKI.fullmatch(k):
                t["tur"] = "soru"
            elif k in ("bakalim", "bakayim"):
                t["tur"] = "dolgu"
            elif k in ("bak", "bakin", "baksana") and i == 0 and len(ham) > 2:
                # "Bak dron, ...", "Bakın, ..." söylem başlatıcısı (HEDEFE_BAK değil)
                t["tur"] = "dolgu"
            elif k in ("bak", "bakin") and i + 1 < len(ham) and ham[i + 1][1] in ("dron", "drone", "arac", ",", "simdi", "hocam", "kaptan"):
                t["tur"] = "dolgu"
            elif (k == "acil" and "ç" not in o) or k in DOLGU2:
                # "acil" (ç'siz) = urgent filler; "açıl" (ç'li) = UZAKLAS fiili
                # Ancak "devam" veya bilinen yer/sayı/yön/fiil ise aşağıya düşsün
                if k in ("devam", "ev", "eve", "nokta", "noktasina", "ileri", "ileriye", "geri", "geriye",
                         "sol", "sola", "sag", "saga", "yukari", "yukariya", "asagi", "asagiya", "one", "arkaya",
                         "kuzeye", "guneye", "doguya", "batiya", "her", "arayla", "aralikla", "aralik",
                         "saat", "tersi", "tersine", "tersinde", "hiz", "hizi", "hizini", "hizina",
                         "irtifa", "irtifayi", "irtifani", "irtifaya", "yukseklik", "yuksekligi", "yuksekligini",
                         "kamera", "kamerayi", "kamerani", "fotograf", "foto", "video", "kayit", "kaydi",
                         "kare", "poz", "yakin", "uzak", "degil", "degilsin", "degilsiniz",
                         "zorunda", "zorundasin", "zorundasiniz", "zorundayiz",
                         "gerek", "gerekir", "gerekiyor", "gerekmez", "gerekmiyor", "lazim",
                         "istiyorum", "istiyoruz", "isterim", "istemiyorum", "istemiyoruz",
                         "once", "sonra", "ardindan", "metre", "derece", "saniye", "saniyede", "saatte",
                         "tane", "adet", "bir", "bi", "kalkis", "baslangic", "yere", "yerden", "yerde",
                         "asili", "sabit", "hareketsiz", "beklemede", "ama", "fakat", "ancak", "hem"):
                    pass
                elif self.yer_bul(k) is not None or _fiil_bul(o, k) is not None:
                    pass
                else:
                    t["tur"] = "dolgu"
            if t["tur"] == "diger":
                if (y := self.yer_bul(k)) and not (y[0] == "kale" and k.startswith("kalk")):
                    t.update(tur="yer", ad=y[0], hal=y[1])
                    r = _iliski_bul(k)
                    if r and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
                        t.update(tur="iliski", hal=r[1])
                elif (r := _iliski_bul(k)) and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
                    t.update(tur="iliski", hal=r[1])
                elif (s := _sayi_sozcugu(o, k)) and s[1] in ("yalin", "yonelme", "bulunma", "ayrilma"):
                    if k in ("bir", "bi") and not _sayi_baglami(ham, i):
                        t["tur"] = "dolgu"
                    else:
                        t.update(tur="sayi", deger=s[0], hal=s[1], birim_ek=s[2])
                elif (b := _birim_bul(k)) and out and out[-1]["tur"] == "sayi":
                    # "saat yönünde" tamlamasında "saat" birim değil yön belirtecidir
                    sonraki_k = ham[i + 1][1] if i + 1 < len(ham) else ""
                    if k == "saat" and sonraki_k.startswith(("yon", "ters")):
                        t["tur"] = "dolgu"
                    else:
                        t.update(tur="birim", birim=b[0], carpan=b[1], hal=b[2])
                elif k in DEIKTIK or (k.startswith(("ora", "bura", "sura")) and len(k) <= 7):
                    t["tur"] = "deiktik"
                elif (yon := _yon_bul(k)):
                    t.update(tur="yon", yon=yon)
                elif k == "devam" and not (i + 1 < len(ham) and ham[i + 1][1].startswith(("et", "ed"))):
                    t.update(tur="fiil", govde="devam", anahtar="devam", kip="emir", olumsuz=False, soru=False)
                elif (f := _fiil_bul(o, k)) and not (_basla(k, AD_ONEK) and f[0] not in ("fotografla", "hizlan", "kaydet", "kayded")):
                    t.update(tur="fiil", govde=f[0], anahtar=f[1], **f[2])
                elif k in DOLGU2:
                    t["tur"] = "dolgu"
            out.append(t)

        # Birleşik isim-fiil + yardımcı yüklem katlama (ör. "kalkmak zorundasın", "yaklaşman gerek", "dönmeyi unutma")
        i = 0
        while i < len(out):
            t = out[i]
            if t["tur"] == "fiil" and t["kip"] in _ISIM_FIIL_KIP:
                sonraki = out[i + 1] if i + 1 < len(out) else None
                sonraki2 = out[i + 2] if i + 2 < len(out) else None
                sk = sonraki["k"] if sonraki else ""
                sk2 = sonraki2["k"] if sonraki2 else ""
                if t["kip"] == "mak" and sk.startswith("zorunda"):
                    if sk2.startswith("degil"):
                        t["kip"], t["olumsuz"] = "meli", not t["olumsuz"]
                        sonraki["tur"] = "dolgu"
                        sonraki2["tur"] = "dolgu"
                    else:
                        t["kip"] = "meli"
                        sonraki["tur"] = "dolgu"
                elif t["kip"] == "man" and (sk.startswith(("gerek", "lazim"))):
                    neg_yard = sk.startswith(("gerekmez", "gerekmiyor")) or sk2.startswith("degil")
                    t["kip"] = "meli"
                    t["olumsuz"] = (not t["olumsuz"]) if neg_yard else t["olumsuz"]
                    sonraki["tur"] = "dolgu"
                    if sk2.startswith("degil"):
                        sonraki2["tur"] = "dolgu"
                elif t["kip"] == "mani" and (sk.startswith("iste") or (sonraki and sonraki.get("anahtar") == "ust_iste")):
                    neg_yard = sk.startswith("istem") or bool(sonraki and sonraki.get("olumsuz"))
                    t["kip"] = "meli"
                    t["olumsuz"] = (not t["olumsuz"]) if neg_yard else t["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "mayi" and sonraki and sonraki.get("anahtar") == "ust_unut":
                    # "dönmeyi unutma" = pozitif! "dönmeyi unut" = negatif (BEKLE)!
                    t["kip"] = "emir"
                    t["olumsuz"] = (not sonraki["olumsuz"]) ^ t["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "maya" and sonraki and sonraki.get("anahtar") == "ust_calis":
                    t["kip"] = "emir"
                    t["olumsuz"] = t["olumsuz"] or sonraki["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "maya" and sonraki and sonraki.get("anahtar") == "basla":
                    # "Piste inmeye başla" -> IN(pist); "Video kaydetmeye başla" -> VIDEO_BASLAT
                    t["kip"] = "emir"
                    t["olumsuz"] = t["olumsuz"] or sonraki["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "mayi" and sonraki and sonraki.get("anahtar") in ("durdur", "kapat", "ust_birak"):
                    # "Video çekmeyi durdur" -> VIDEO_DURDUR; "Yaklaşmayı bırak" -> BEKLE
                    if any(_basla(x["k"], VIDEO_SOZ) for x in out[max(0, i - 3):i + 1]) or t["anahtar"] == "kaydet":
                        t["anahtar"] = "durdur"
                        t["kip"] = "emir"
                        t["olumsuz"] = False
                    else:
                        t["kip"] = "emir"
                        t["olumsuz"] = not sonraki["olumsuz"]
                    sonraki["tur"] = "dolgu"
                else:
                    # Yardımcı yüklemsiz tek başına isim-fiil ("inme" değil, "inmek/inmeyi" tek kalırsa)
                    t["tur"] = "diger"
            i += 1

        # Hafif fiiller (et/yap/al/gerçekleştir/geç/ver/kazan/kaybet)
        for i, t in enumerate(out):
            if t["tur"] != "fiil":
                continue
            ana = t["anahtar"]
            onceki = out[i - 1]["k"] if i else ""
            if ana == "hafif":
                hedef = next((v for ad, v in HAFIF2.items() if onceki.startswith(ad)), "YOK")
                if hedef == "YOK" and any(_basla(x["k"], HIZ_SOZ + IRTIFA_SOZ) for x in out[:i]):
                    hedef = "ayarla"
                if hedef in ("YOK", None):
                    t["tur"] = "diger"
                else:
                    t["anahtar"] = hedef
            elif ana == "gec":
                if onceki.startswith("inis"):
                    t["anahtar"] = "in"
                elif onceki.startswith("bekleme"):
                    t["anahtar"] = "bekle"
                elif onceki.startswith(("kayd", "kayit", "cekim")):
                    t["anahtar"] = "basla"
                elif onceki.startswith(("sol", "sag", "ileri", "geri", "on", "arka")):
                    t["anahtar"] = "git"
                else:
                    t["anahtar"] = "git"
            elif ana == "ver":
                if onceki == "son":
                    t["anahtar"] = "durdur"
                elif onceki == "ara":
                    t["anahtar"] = "bekle"
                else:
                    t["tur"] = "diger"
            elif ana == "kazan":
                if any(_basla(x["k"], IRTIFA_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "yuksel"
                elif any(_basla(x["k"], HIZ_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "hiz"
                else:
                    t["tur"] = "diger"
            elif ana == "kaybet":
                if any(_basla(x["k"], IRTIFA_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "alcal"
                else:
                    t["tur"] = "diger"
            elif ana in ("ust_unut", "ust_calis", "ust_iste", "ust_birak"):
                if ana == "ust_birak" and any(x["k"] in KAPSAM_NESNE for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "KAPSAM"
                else:
                    t["tur"] = "diger"

        # "yerden kesil" -> KALK
        for i in range(1, len(out)):
            if out[i - 1]["k"] == "yerden" and out[i]["k"].startswith("kesil"):
                ek = ek_coz2(out[i]["k"][5:])
                if ek is not None:
                    out[i].update(tur="fiil", govde="kesil", anahtar="kalk", **ek)

        return out

    # --- Argüman penceresi ---

    def pencere(self, toks):
        ozet = {
            "yerler": [], "sayilar": [], "yonler": [], "deiktik": False, "foto": False,
            "video": False, "hiz": False, "irtifa": False, "ev": False, "her": False,
            "ara": False, "saat_yon": None, "pusula": None, "km_saat": False,
            "kapsam": False, "yakin": False, "uzak": False,
        }
        i = 0
        while i < len(toks):
            t = toks[i]
            k = t["k"]
            if t["tur"] == "yer":
                h = t["hal"]
                if i + 1 < len(toks) and toks[i + 1]["tur"] == "iliski":
                    h = toks[i + 1]["hal"]
                if t["ad"] == "ev":
                    ozet["ev"] = ozet["ev"] or h in ("yonelme", "yalin")
                elif t["ad"] == "nokta" and i and _basla(toks[i - 1]["k"], EV_SOZ):
                    ozet["ev"] = True
                else:
                    ozet["yerler"].append((t["ad"], h))
            elif t["tur"] == "sayi":
                degerler, h, j = [], t["hal"], i
                while j < len(toks) and toks[j]["tur"] == "sayi":
                    degerler.append(toks[j]["deger"])
                    h = toks[j]["hal"]
                    j += 1
                v = sayi_birlestir(degerler)
                birim, carpan = None, 1.0
                if toks[j - 1].get("birim_ek"):
                    birim, carpan = BIRIM2[toks[j - 1]["birim_ek"]]
                if j < len(toks) and toks[j]["tur"] == "birim":
                    birim, carpan, h = toks[j]["birim"], toks[j]["carpan"], toks[j]["hal"]
                    if toks[j]["k"].startswith(("kare", "poz")):
                        ozet["foto"] = True
                    j += 1
                if birim == "s" and j < len(toks) and toks[j]["k"] in ("bir", "bi"):
                    j += 1
                if birim == "kmh":
                    ozet["km_saat"] = True
                    birim, carpan = "m", 1000.0
                elif birim == "mps":
                    birim, carpan = "m", 1.0
                ozet["sayilar"].append({"v": v * carpan, "birim": birim, "hal": h, "ham": v,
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
                if k in ("yakin", "yakinda", "yakininda"):
                    ozet["yakin"] = True
                if k in ("uzak", "uzakta", "uzaginda"):
                    ozet["uzak"] = True
                if k == "her":
                    ozet["her"] = True
                if k.startswith(("arayla", "aralikla", "aralik")):
                    ozet["ara"] = True
                if k.startswith("saat"):
                    ozet["km_saat"] = True
                    ozet["saat_yon"] = ozet["saat_yon"] or "saat"
                if k.startswith("ters") and ozet["saat_yon"]:
                    ozet["saat_yon"] = "saat_tersi"
                if k in ("yerine", "yerinden") and i and _basla(toks[i - 1]["k"], EV_SOZ):
                    ozet["ev"] = True
                for p, aci in PUSULA.items():
                    if k.startswith(p) and k[len(p):] in ("ya", "ye", "a", "e"):
                        ozet["pusula"] = aci
                if _basla(k, KAPSAM_ONEK2) or k in KAPSAM_NESNE:
                    ozet["kapsam"] = True
            i += 1
        return ozet

    @staticmethod
    def _sayi(oz, birim=None, h=None, haric_hal=None):
        for s in oz["sayilar"]:
            if birim is not None and s["birim"] != birim:
                continue
            if h is not None and s["hal"] != h:
                continue
            if haric_hal is not None and s["hal"] == haric_hal:
                continue
            return s
        return None

    @staticmethod
    def _yer(oz, *haller):
        for ad, h in oz["yerler"]:
            if h in haller:
                return ad
        return None

    def _dikey(self, oz, yon: str):
        s = self._sayi(oz, "m") or (self._sayi(oz, None) if oz["irtifa"] else None)
        if s is None:
            return None
        # Yalnız yönelme eki ("metreye") mutlak IRTIFA verir; "irtifayı 25 metre yükselt" görelidir!
        if s["hal"] == "yonelme":
            return [{"eylem": "IRTIFA", "irtifa_m": s["v"]}]
        if oz["irtifa"] and s["birim"] is None:
            return [{"eylem": "IRTIFA", "irtifa_m": s["v"]}]
        return [{"eylem": "HAREKET", "yon": yon, "mesafe_m": s["v"]}]

    def _hiz(self, oz):
        s = self._sayi(oz, "m") or self._sayi(oz, None)
        if s is None:
            return EKSIK
        v = s["ham"] * 1000 / 3600 if (s["km"] and oz["km_saat"]) else s["ham"]
        return [{"eylem": "HIZ", "hiz_mps": round(v, 3)}]

    def _foto(self, oz):
        adet, aralik = 1, None
        for s in oz["sayilar"]:
            if s["birim"] == "s" and (s["hal"] == "bulunma" or oz["her"] or oz["ara"]):
                aralik = s["v"]
            elif s["birim"] in (None, "adet"):
                adet = int(s["v"]) if float(s["v"]).is_integer() else s["v"]
        adimlar = []
        if (y := self._yer(oz, "belirtme", "ilgi", "yonelme")):
            adimlar.append({"eylem": "HEDEFE_BAK", "hedef": y})
        elif (y := self._yer(oz, "ayrilma", "bulunma")):
            adimlar.append({"eylem": "YAKLAS", "hedef": y, "mesafe_m": None})
        adimlar.append({"eylem": "FOTO", "adet": adet, "aralik_s": aralik})
        return adimlar

    def eylem_kur(self, anahtar: str, oz):
        if oz["kapsam"] or anahtar == "KAPSAM":
            return KAPSAM
        if oz["hiz"] and anahtar in ("git", "ilerle", "cik", "ayarla", "hiz", "alcal", "hafif", "yuksel"):
            return self._hiz(oz)
        if anahtar == "hiz":
            return self._hiz(oz)
        if anahtar == "kalk":
            s = self._sayi(oz, "m") or self._sayi(oz, None)
            return [{"eylem": "KALK", "irtifa_m": s["v"] if s else 10}]
        if anahtar == "in":
            if (d := self._dikey(oz, "asagi")):
                return d
            if (y := self._yer(oz, "yonelme", "bulunma")):
                return [{"eylem": "IN", "hedef": y}]
            if oz["deiktik"] and not oz["deiktik"].startswith("bura"):
                return EKSIK
            return [{"eylem": "IN", "hedef": None}]
        if anahtar in ("yuksel", "cik", "alcal"):
            yon = "asagi" if anahtar == "alcal" else "yukari"
            if (d := self._dikey(oz, yon)):
                return d
            if anahtar == "yuksel" and not oz["sayilar"]:
                return [{"eylem": "KALK", "irtifa_m": 10}]
            return EKSIK
        if anahtar == "ayarla":
            if oz["hiz"]:
                return self._hiz(oz)
            if oz["irtifa"] and (s := self._sayi(oz)):
                return [{"eylem": "IRTIFA", "irtifa_m": s["v"]}]
            return ANLASILMADI
        if anahtar in ("don", "cevir"):
            if oz["ev"] or ("geri" in oz["yonler"] and not oz["sayilar"] and not oz["yerler"]):
                return [{"eylem": "EVE_DON"}] if anahtar == "don" else EKSIK
            if (y := self._yer(oz, "yonelme")):
                return [{"eylem": "HEDEFE_BAK", "hedef": y}]
            s = self._sayi(oz, "derece") or self._sayi(oz, None)
            if s is None:
                if oz["pusula"] is not None:
                    return [{"eylem": "DON", "aci_derece": oz["pusula"], "goreli": False, "yon": None}]
                return EKSIK
            if s["hal"] == "yonelme":
                yon = oz["saat_yon"] or next((YON_ACI[y] for y in oz["yonler"] if y in YON_ACI), None)
                return [{"eylem": "DON", "aci_derece": s["v"], "goreli": False, "yon": yon}]
            yon = oz["saat_yon"] or next((YON_ACI[y] for y in oz["yonler"] if y in YON_ACI), None)
            if yon is None:
                return EKSIK
            return [{"eylem": "DON", "aci_derece": s["v"], "goreli": True, "yon": yon}]
        if anahtar in ("git", "ilerle", "gel", "var", "yaklas"):
            mesafe = self._sayi(oz, "m", haric_hal="yonelme")
            if oz["ev"] and anahtar in ("git", "gel", "var", "ulas"):
                return [{"eylem": "EVE_DON"}]
            if anahtar == "gel" and "geri" in oz["yonler"]:
                return [{"eylem": "EVE_DON"}]
            if (y := self._yer(oz, "yonelme")):
                return [{"eylem": "YAKLAS", "hedef": y, "mesafe_m": mesafe["v"] if mesafe else None}]
            if anahtar in ("git", "ilerle") and (y := self._yer(oz, "ayrilma")):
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
            mesafe = self._sayi(oz, "m")
            if (y := self._yer(oz, "ayrilma")):
                return [{"eylem": "UZAKLAS", "hedef": y, "mesafe_m": mesafe["v"] if mesafe else 20}]
            if mesafe and "geri" in oz["yonler"]:
                return [{"eylem": "HAREKET", "yon": "geri", "mesafe_m": mesafe["v"]}]
            return EKSIK
        if anahtar == "bekle":
            s = self._sayi(oz, "s")
            bekle = {"eylem": "BEKLE", "sure_s": s["v"] if s else None}
            if oz["uzak"] and (y := self._yer(oz, "ayrilma")):
                return [{"eylem": "UZAKLAS", "hedef": y, "mesafe_m": 20}]
            if (oz["yakin"] and (y := self._yer(oz, "yonelme", "bulunma"))) or (y := self._yer(oz, "bulunma")):
                return [{"eylem": "YAKLAS", "hedef": y, "mesafe_m": None}, bekle]
            return [bekle]
        if anahtar == "devam":
            return [{"eylem": "DEVAM"}]
        if anahtar == "cek":
            if oz["video"] and not oz["foto"]:
                return [{"eylem": "VIDEO_BASLAT"}]
            if oz["foto"]:
                return self._foto(oz)
            return ANLASILMADI
        if anahtar == "fotografla":
            return self._foto(oz)
        if anahtar == "kaydet":
            return [{"eylem": "VIDEO_BASLAT"}]
        if anahtar == "bak":
            if (y := self._yer(oz, "yonelme", "belirtme")):
                return [{"eylem": "HEDEFE_BAK", "hedef": y}]
            return EKSIK
        if anahtar in ("basla", "ac"):
            if oz["video"] or (anahtar == "basla" and oz["foto"] is False):
                return [{"eylem": "VIDEO_BASLAT"}]
            return ANLASILMADI
        if anahtar in ("durdur", "kapat"):
            if oz["video"]:
                return [{"eylem": "VIDEO_DURDUR"}]
            return [{"eylem": "BEKLE", "sure_s": None}] if anahtar == "durdur" else KAPSAM
        return ANLASILMADI

    @staticmethod
    def _sonraki(toks, i: int):
        j = i + 1
        while j < len(toks) and toks[j]["tur"] == "nokta" and toks[j]["k"] != "?":
            j += 1
        return toks[j] if j < len(toks) else None

    def _rol(self, toks, i: int, soru_isareti: bool) -> str:
        t = toks[i]
        sonra = self._sonraki(toks, i)
        soru = t["soru"] or (sonra is not None and sonra["tur"] == "soru")
        kip, olumsuz = t["kip"], t["olumsuz"]
        if not soru and soru_isareti and kip in ("simdiki", "gecmis", "gelecek"):
            soru = True
        if soru:
            if kip in ("genis", "abil"):
                return "poz"
            if kip in ("simdiki", "gecmis", "gelecek"):
                return "soru"
            if kip in ("alim", "sin", "se", "meli", "emir", "simdiki_1c"):
                return "teyit"
            return "soru"
        if kip == "madan":
            return "once" if sonra is not None and sonra["k"] == "once" else "atla"
        if kip == "se":
            devam = [x["k"] for x in toks[i + 1:i + 3]]
            if not any(d in DOLGU_SONRA for d in devam):
                return "kosul"
        if kip in ("simdiki", "gecmis"):
            return "bilgi"
        if kip == "simdiki_1c":
            return "neg" if olumsuz else "poz"
        return "neg" if olumsuz else "poz"

    def coz_ayrintili(self, metin: str) -> tuple[dict, dict]:
        """(tahmin, meta) döndürür.

        meta["guvenlik_kilidi"] == True ise kural tabanı bozuk kök/ek, bilinmeyen yer adı,
        çelişki, kapsam dışı, soru veya teyit tespit etmiştir; melez sistem modele düşmemelidir.
        """
        toks = self.sinifla(metin)
        soru_isareti = any(t["k"] == "?" for t in toks)

        # Kapsam dışı anahtar sözcükler
        if any(t["tur"] in ("diger", "dolgu") and (_basla(t["k"], KAPSAM_ONEK2) or t["k"] in KAPSAM_NESNE)
               for t in toks):
            return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kapsam_sozcuk"}

        # --- Güvenlik kilidi: tanınmayan token denetimi ---
        digerler = [t for t in toks if t["tur"] == "diger"]
        bozuk_birim = [t["k"] for t in digerler if self._bozuk_birim_mi(t["k"])]
        bozuk_yer = [t["k"] for t in digerler if t["k"] not in bozuk_birim and self._bozuk_yer_mi(t["k"])]
        bozuk_fiil = [t["k"] for t in digerler if t["k"] not in bozuk_birim and t["k"] not in bozuk_yer and self._bozuk_fiil_mi(t["k"])]
        bilinmeyen_yer = [t["k"] for t in digerler
                          if t["k"] not in bozuk_birim and t["k"] not in bozuk_yer and t["k"] not in bozuk_fiil
                          and self._bilinmeyen_yer_adayi_mi(t["k"])]

        if bozuk_birim:
            return {"tip": "reddet", "neden": "anlasilmadi"}, {
                "guvenlik_kilidi": True, "sebep": "bozuk_birim", "tokenlar": bozuk_birim
            }
        if bozuk_yer:
            return {"tip": "reddet", "neden": "eksik_arguman"}, {
                "guvenlik_kilidi": True, "sebep": "bozuk_yer", "tokenlar": bozuk_yer
            }
        if bozuk_fiil:
            return {"tip": "reddet", "neden": "anlasilmadi"}, {
                "guvenlik_kilidi": True, "sebep": "bozuk_fiil", "tokenlar": bozuk_fiil
            }
        if bilinmeyen_yer:
            return {"tip": "reddet", "neden": "eksik_arguman"}, {
                "guvenlik_kilidi": True, "sebep": "bilinmeyen_yer", "tokenlar": bilinmeyen_yer
            }

        kosul = any(
            t["tur"] != "fiil" and (
                t["k"] == "eger" or (
                    _KOSUL.fullmatch(t["k"]) and not t["k"].startswith("ister")
                    and not any(x["k"] in DOLGU_SONRA for x in toks[i + 1:i + 3])
                )
            )
            for i, t in enumerate(toks)
        )

        fiiller = [i for i, t in enumerate(toks) if t["tur"] == "fiil"]
        if not fiiller:
            if kosul:
                return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kosul"}
            # Temiz cümle ama fiil tanınmadı -> melez için yumuşak ret (modele düşebilir)
            return {"tip": "reddet", "neden": "anlasilmadi"}, {"guvenlik_kilidi": False, "sebep": "fiil_yok"}

        # Devrik cümle desteği: fiilden sonra gelen ve bir sonraki noktalama/eylem fiilinden önce duran argümanları bağla
        roller = []
        bas = 0
        fiil_roller = [self._rol(toks, i, soru_isareti) for i in fiiller]
        for idx_f, i in enumerate(fiiller):
            r = fiil_roller[idx_f]
            pencere_toks = list(toks[bas:i])
            bas = i + 1
            if r in ("poz", "neg", "once"):
                sonraki_eylem = next(
                    (fiiller[j] for j in range(idx_f + 1, len(fiiller)) if fiil_roller[j] not in ("bilgi",)),
                    None,
                )
                if sonraki_eylem is None and i + 1 < len(toks):
                    # Son eylem fiilinden sonra (ör. "yaklaş köşke, seni buradan izliyorum") ilk virgüle/noktalamaya kadar ya da sonuna kadar argümanları al
                    bitis = len(toks)
                    for k_idx in range(i + 1, len(toks)):
                        if toks[k_idx]["tur"] == "fiil":
                            bitis = k_idx
                            break
                        if toks[k_idx]["tur"] == "nokta" and toks[k_idx]["k"] in ",;." and k_idx > i + 1:
                            # Sonraki bölümde bilgi fiili varsa burada kes
                            if any(fiiller[j] > k_idx and fiil_roller[j] == "bilgi" for j in range(idx_f + 1, len(fiiller))):
                                bitis = k_idx
                                break
                    kuyruk = [x for x in toks[i + 1:bitis] if x["tur"] in ("yer", "iliski", "sayi", "birim", "yon", "deiktik", "dolgu", "diger")]
                    pencere_toks.extend(kuyruk)
            oz = self.pencere(pencere_toks)
            roller.append((r, toks[i]["anahtar"], self.eylem_kur(toks[i]["anahtar"], oz)))

        adlar = [r for r, _, _ in roller]
        if kosul or "kosul" in adlar or any(s == KAPSAM for r, _, s in roller if r == "poz"):
            return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kosul_kapsam"}
        if "soru" in adlar:
            return {"tip": "reddet", "neden": "soru"}, {"guvenlik_kilidi": True, "sebep": "soru"}
        if "teyit" in adlar:
            return {"tip": "reddet", "neden": "teyit"}, {"guvenlik_kilidi": True, "sebep": "teyit"}
        poz = {a for r, a, _ in roller if r == "poz"}
        neg = {a for r, a, _ in roller if r == "neg"}
        if poz & neg:
            return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski"}

        plan, bekleyen = [], []
        for r, _, s in roller:
            if r not in ("poz", "once"):
                continue
            if isinstance(s, tuple):
                # Deiktik ("oraya in") ise gerçek eksik argüman -> güvenlik kilidi
                kilit = s[1] == "kapsam_disi" or any(t["tur"] == "deiktik" for t in toks)
                return {"tip": "reddet", "neden": s[1]}, {"guvenlik_kilidi": kilit, "sebep": f"eylem_{s[1]}"}
            if r == "once":
                bekleyen.extend(s)
                continue
            plan.extend(s)
            plan.extend(bekleyen)
            bekleyen = []
        plan.extend(bekleyen)
        if not plan:
            if neg:
                return {"tip": "plan", "adimlar": [{"eylem": "BEKLE", "sure_s": None}]}, {
                    "guvenlik_kilidi": False, "sebep": "olumsuz_bekle"
                }
            return {"tip": "reddet", "neden": "anlasilmadi"}, {"guvenlik_kilidi": False, "sebep": "plan_bos"}
        return {"tip": "plan", "adimlar": plan[:3]}, {"guvenlik_kilidi": False, "sebep": "plan"}

    def coz(self, metin: str) -> dict:
        tahmin, _ = self.coz_ayrintili(metin)
        return tahmin


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    yerler_yolu = VARSAYILAN_YERLER
    if len(argv) >= 2 and argv[0] == "--yerler":
        yerler_yolu = Path(argv[1])
        argv = argv[2:]
    if len(argv) != 2:
        print("kullanım: python -m trdronek.taban.kural_v2 [--yerler DOSYA] GIRDI.jsonl CIKTI.jsonl", file=sys.stderr)
        return 2
    try:
        cozucu = KuralV2(yer_sozlugu_oku(yerler_yolu))
        with open(argv[0], encoding="utf-8") as f:
            ogeler = [json.loads(s) for s in f if s.strip()]
        with open(argv[1], "w", encoding="utf-8") as f:
            for o in ogeler:
                tahmin, meta = cozucu.coz_ayrintili(o["metin"])
                f.write(json.dumps({"id": o["id"], "tahmin": tahmin, "meta": meta}, ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError) as e:
        print(f"hata: {e}", file=sys.stderr)
        return 2
    print(f"{len(ogeler)} öğe -> {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
