"""Kural tabanı v3: KuralV2 üzerine 4 genel dilbilgisi ve güvenlik kilidi iyileştirmesi.

Dondurulmuş `kural.py`, `kural_sozluk.py` ve `kural_v2.py` dosyalarına dokunmaz.
Genel iyileştirmeler:
  1. Zıt yön / zıt dönüş / aynı eylem ailesi çelişki denetimi ("hem sola hem sağa",
     "hem saat yönünde hem tersine", "fotoğrafla ama fotoğraf çekme", "hem 20 metreye çık hem 5 metrede kal").
  2. Genişletilmiş sözlük dışı yer adı ve gösterim sözcüğü kilidi (yalın -a/-e/-ı/-i/-u/-ü/-ın/-in
     durum ekleri, ilişki adı öncesi bilinmeyen tamlayan ve "şurayı/orayı/burayı").
  3. Olumsuz günlük emir eki (-mAsAnA / -mAsAnIzA: "gitmesene", "inmesene").
  4. "çıkar mısın" geniş zaman önceliği, hızda santim/saniye (cm/s -> m/s) dönüşümü ve
     ASCII "uc" ("üç") sayı bağlamı ayrımı.

Kullanım:
  PYTHONPATH=src python -m trdronek.taban.kural_v3 --yerler YERLER.txt GIRDI.jsonl CIKTI.jsonl
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import kural_v2 as kv2
from .kural_sozluk import VARSAYILAN_YERLER, yer_sozlugu_oku
from .sozluk import DEIKTIK, SAYI, UA, UI, belirtecler, hal, sayi_birlestir

# Olumsuz -mAsAnA / -mAsAnIzA eki eklenmiş fiil ek deseni
EK_DESEN3 = list(kv2.EK_DESEN2) + [
    ("emir", True, re.compile(f"m{UA}s{UA}n{UA}|m{UA}s{UA}n{UI}z{UA}")),
]

DEIKTIK3 = set(DEIKTIK) | {
    "orayi", "surayi", "burayi", "oraya", "suraya", "buraya",
    "oradan", "suradan", "buradan", "orada", "surada", "burada",
    "sunu", "onu", "bunu", "sunun", "onun", "bunun",
}

ZIT_YONLER = ({"sol", "sag"}, {"ileri", "geri"}, {"yukari", "asagi"})
ZIT_AILELER = (
    {"KALK", "IN"},
    {"YAKLAS", "UZAKLAS"},
    {"BEKLE", "DEVAM"},
    {"VIDEO_BASLAT", "VIDEO_DURDUR"},
)

# Sözlük dışı yer adı güvenlik kilidinde yanlış alarm vermemesi gereken genel Türkçe ad/zarflar
GENEL_AD_HARIC = kv2.DOLGU2 | kv2.TOLERANS_DOLGU | set(kv2.HAFIF2) | set(kv2.KAPSAM_NESNE) | {
    "mesafe", "uzaklik", "yukseklik", "irtifa", "hiz", "aci", "derece", "metre", "santim",
    "saniye", "dakika", "saat", "kare", "poz", "foto", "fotograf", "resim", "video",
    "kayit", "cekim", "kamera", "burun", "govde", "yon", "rota", "yol", "ucus", "inis",
    "kalkis", "baslangic", "nokta", "ev", "yer", "hava", "zemin", "ekran", "sinyal",
    "batarya", "pil", "ruzgar", "yagmur", "firtina", "alan", "bolge", "etraf", "cevre",
    "yan", "ust", "uzer", "on", "arka", "ic", "alt", "kenar", "orta", "tepe", "hiza",
    "taraf", "karsi", "dip", "uc", "bas", "sure", "aralik", "sefer", "defa", "kere", "kez",
    "tane", "adet", "tur", "cember", "daire", "kisi", "insan", "kus", "engel", "ses",
    "isik", "far", "feneri", "motor", "pervane", "yuk", "paket", "kargo", "nesne",
    "harita", "telefon", "uyari", "alarm", "ayar", "mod", "kip", "pilot", "suru",
    "goruntu", "gorus", "durum", "sey", "tarafina", "tarafindan", "dogrultusunda",
    "soyle", "boyle", "oyle", "kendi", "kendini", "kendine", "usta", "ustam", "reis",
    "arkadas", "kardes", "efendi", "beyler", "gencler", "ekip",
    "uzaga", "yakina", "oteye", "beriye", "iceri", "iceriye", "disari", "disariya",
    "yukarida", "asagida", "yakinina", "uzagina", "ortaya", "ortasina",
}


def ek_coz3(kalan: str):
    for kip, olumsuz, desen in EK_DESEN3:
        if desen.fullmatch(kalan):
            return {"kip": kip, "olumsuz": olumsuz, "soru": False}
    m = re.fullmatch(f"(.+?)({kv2.SORU_EKI.pattern})", kalan)
    if m:
        for kip, olumsuz, desen in EK_DESEN3:
            if desen.fullmatch(m.group(1)) and kip in ("genis", "abil", "simdiki", "simdiki_1c", "gecmis", "gelecek"):
                return {"kip": kip, "olumsuz": olumsuz, "soru": True}
    return None


def _fiil_bul3(o: str, k: str, sonraki_soru: bool = False):
    """Genişletilmiş fiil çözücü: -mAsAnA + 'çıkar mısın' geniş zaman önceliği."""
    # "çıkar mısın?" / "çıkarmısın" -> çık + ar (geniş zaman), ettirgen "çıkar" (emir) değil
    if k == "cikar" and sonraki_soru:
        return "cik", "cik", {"kip": "genis", "olumsuz": False, "soru": False}
    if re.fullmatch(r"cikarm[iu]s[iu]n(?:[iu]z)?", k):
        return "cik", "cik", {"kip": "genis", "olumsuz": False, "soru": True}

    adaylar = [k]
    if "iyor" in k or "uyor" in k:
        for ek in ("iyor", "uyor"):
            pos = k.find(ek)
            if pos >= 2:
                adaylar.append(k[:pos] + "e" + k[pos + 1:])
                adaylar.append(k[:pos] + "a" + k[pos + 1:])

    for k_den in adaylar:
        for govde in kv2.FIIL2_GOVDE:
            if k_den.startswith(govde):
                ek = ek_coz3(k_den[len(govde):])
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
                    continue
                return govde, kv2.FIIL2[govde], ek
    return None


def _sayi_sozcugu3(o: str, k: str, ham, idx: int):
    """ASCII 'uc' (üç) bağlam destekli sayı çözücü."""
    res = kv2._sayi_sozcugu(o, k)
    if res is not None:
        return res
    # ASCII "uc" + hemen ardından birim / bucuk / foto / kere / kare gelirse 3 sayısıdır ("uc bucuk metre")
    if k == "uc" and idx + 1 < len(ham):
        sonraki = ham[idx + 1][1]
        if (kv2._birim_bul(sonraki) is not None
                or sonraki in ("bucuk", "tane", "adet", "kere", "kez", "kare", "poz", "foto", "fotograf", "resim")):
            return 3, "yalin", None
    return None


def _eylem_ailesi(anahtar: str, oz: dict, s) -> str:
    """Çelişki denetimi için kaba anlamsal eylem ailesi."""
    if isinstance(s, list) and s:
        e = s[-1]["eylem"]
        return e
    if anahtar in ("fotografla", "cek"):
        return "VIDEO_BASLAT" if (oz["video"] and not oz["foto"]) else "FOTO"
    if anahtar in ("in",):
        return "IN"
    if anahtar in ("kalk",):
        return "KALK"
    if anahtar in ("yaklas", "var"):
        return "YAKLAS"
    if anahtar in ("uzaklas",):
        return "UZAKLAS"
    if anahtar in ("bekle",):
        return "BEKLE"
    if anahtar in ("devam",):
        return "DEVAM"
    if anahtar in ("basla", "ac", "kaydet"):
        return "VIDEO_BASLAT"
    if anahtar in ("durdur", "kapat"):
        return "VIDEO_DURDUR" if oz["video"] else "BEKLE"
    return anahtar.upper()


class KuralV3(kv2.KuralV2):
    """KuralV2 üzerine çelişki, sözlük dışı yer/deiktik, -mAsAnA, cm/s hız ve ASCII üç iyileştirmeleri."""

    def _bilinmeyen_yer_adayi_mi(self, k: str, sonraki_iliski: bool = False,
                                 virgul_oncesi: bool = False, yer_fiili_var: bool = False) -> bool:
        """Sözlükte olmayan ama Türkçe ad çekimi taşıyan ya da ilişki adı öncesi gelen bilinmeyen sözcük."""
        if len(k) < 4 or kv2._dolgu_toleransli_mi(k) or kv2._basla(k, kv2.AD_ONEK) or kv2._basla(k, kv2.KAPSAM_ONEK2):
            return False
        if k in GENEL_AD_HARIC:
            return False
        # Türkçe fiil / zarf-fiil eklerini (geçmiş zaman -dI/-tI, -mAksIzIn, -Ip, -ArAk) yer sanma
        if re.search(r"(?:m[ae]ks[iu]z[iu]n|[dt][iu]k?|yor|c[ae][kg])$", k):
            return False
        # İlişki adından hemen önce gelen tamlayan/ad (örn. "muzenin onunde", "stadyumun yanında")
        if sonraki_iliski:
            return True
        # Virgül/iki nokta hemen öncesindeki hitap veya durum yüklemini yer adı sanma
        if virgul_oncesi:
            return False
        # Açık yönelme/ayrılma/bulunma/iyelik ekleri (şelaleye, barajdan, müzede, parkına...)
        if re.search(r"(?:y[ae]|d[ae]n?|t[ae]n?|n[ae]|nd[ae]n?|s[iu]n[ae]|s[iu]nd[ae]n?)$", k):
            return True
        # Yalın ünsüz sonrası yönelme (-a/-e), belirtme (-ı/-i/-u/-ü), ilgi (-ın/-in) — yalnız yer alan fiil varsa
        if yer_fiili_var and len(k) >= 5 and re.search(r"(?:n?[iu]n|[bcdfghjklmnprstvyz][aeiu])$", k):
            if not any(k.startswith(g) for g in kv2.FIIL2_GOVDE if len(g) >= 3):
                return True
        return False

    def _bozuk_fiil_mi(self, k: str) -> bool:
        if ek_coz3(k) is not None:
            return False
        # EK_DESEN3 ile tanınan fiilleri bozuk sayma
        for g in kv2.FIIL2_GOVDE:
            if k.startswith(g) and ek_coz3(k[len(g):]) is not None:
                return False
        return super()._bozuk_fiil_mi(k)

    def _hiz(self, oz):
        """Hız hesaplama: santim/saniye -> m/s (0.01 çarpanı) doğru uygulanır."""
        s = self._sayi(oz, "m") or self._sayi(oz, None)
        if s is None:
            return kv2.EKSIK
        if s["km"] and oz["km_saat"]:
            v = s["ham"] * 1000 / 3600
        else:
            v = s["v"]
        return [{"eylem": "HIZ", "hiz_mps": round(v, 3)}]

    def pencere(self, toks):
        oz = super().pencere(toks)
        # "saat yönünde" ve "saat yönünün tersine" aynı pencerede birlikte geçerse çelişki işaretle
        saat_say = sum(1 for t in toks if t["k"].startswith("saat"))
        ters_say = sum(1 for t in toks if t["k"].startswith("ters"))
        oz["saat_celiski"] = (saat_say >= 2 and ters_say >= 1)
        return oz

    def sinifla(self, metin: str):
        ham = belirtecler(metin)
        out = []
        for i, (o, k) in enumerate(ham):
            t = {"o": o, "k": k, "tur": "diger"}
            sonraki_k = ham[i + 1][1] if i + 1 < len(ham) else ""
            sonraki_soru = bool(kv2.SORU_EKI.fullmatch(sonraki_k))

            if k in ",;.!?:":
                t["tur"] = "nokta"
            elif kv2.SORU_EKI.fullmatch(k):
                t["tur"] = "soru"
            elif k in ("bakalim", "bakayim"):
                t["tur"] = "dolgu"
            elif k in ("bak", "bakin", "baksana") and i == 0 and len(ham) > 2:
                t["tur"] = "dolgu"
            elif k in ("bak", "bakin") and sonraki_k in ("dron", "drone", "arac", ",", "simdi", "hocam", "kaptan"):
                t["tur"] = "dolgu"
            elif (k == "acil" and "ç" not in o) or k in kv2.DOLGU2:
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
                         "once", "sonra", "ardindan", "metre", "metrede", "derece", "saniye", "saniyede", "saatte",
                         "tane", "adet", "bir", "bi", "kalkis", "baslangic", "yere", "yerden", "yerde",
                         "asili", "sabit", "hareketsiz", "beklemede", "ama", "fakat", "ancak", "hem"):
                    pass
                elif self.yer_bul(k) is not None or _fiil_bul3(o, k, sonraki_soru) is not None:
                    pass
                else:
                    t["tur"] = "dolgu"

            if t["tur"] == "diger":
                if (y := self.yer_bul(k)) and not (y[0] == "kale" and k.startswith("kalk")):
                    t.update(tur="yer", ad=y[0], hal=y[1])
                    r = kv2._iliski_bul(k)
                    if r and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
                        t.update(tur="iliski", hal=r[1])
                elif (r := kv2._iliski_bul(k)) and out and out[-1]["tur"] == "yer" and out[-1]["hal"] == "ilgi":
                    t.update(tur="iliski", hal=r[1])
                elif (s := _sayi_sozcugu3(o, k, ham, i)) and s[1] in ("yalin", "yonelme", "bulunma", "ayrilma"):
                    if k in ("bir", "bi") and not kv2._sayi_baglami(ham, i):
                        t["tur"] = "dolgu"
                    else:
                        t.update(tur="sayi", deger=s[0], hal=s[1], birim_ek=s[2])
                elif (b := kv2._birim_bul(k)) and out and out[-1]["tur"] == "sayi":
                    if k == "saat" and sonraki_k.startswith(("yon", "ters")):
                        t["tur"] = "dolgu"
                    else:
                        t.update(tur="birim", birim=b[0], carpan=b[1], hal=b[2])
                elif k in DEIKTIK3 or (k.startswith(("ora", "bura", "sura")) and len(k) <= 7):
                    t["tur"] = "deiktik"
                elif (yon := kv2._yon_bul(k)):
                    t.update(tur="yon", yon=yon)
                elif k == "devam" and not (sonraki_k.startswith(("et", "ed"))):
                    t.update(tur="fiil", govde="devam", anahtar="devam", kip="emir", olumsuz=False, soru=False)
                elif (f := _fiil_bul3(o, k, sonraki_soru)) and not (kv2._basla(k, kv2.AD_ONEK) and f[0] not in ("fotografla", "hizlan", "kaydet", "kayded")):
                    t.update(tur="fiil", govde=f[0], anahtar=f[1], **f[2])
                elif k in kv2.DOLGU2:
                    t["tur"] = "dolgu"
            out.append(t)

        # İsim-fiil + yardımcı yüklem ve hafif fiil katlaması (KuralV2 ile aynı genel mantık)
        i = 0
        while i < len(out):
            t = out[i]
            if t["tur"] == "fiil" and t["kip"] in kv2._ISIM_FIIL_KIP:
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
                elif t["kip"] == "man" and sk.startswith(("gerek", "lazim")):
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
                    t["kip"] = "emir"
                    t["olumsuz"] = (not sonraki["olumsuz"]) ^ t["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "maya" and sonraki and sonraki.get("anahtar") in ("ust_calis", "basla"):
                    t["kip"] = "emir"
                    t["olumsuz"] = t["olumsuz"] or sonraki["olumsuz"]
                    sonraki["tur"] = "dolgu"
                elif t["kip"] == "mayi" and sonraki and sonraki.get("anahtar") in ("durdur", "kapat", "ust_birak"):
                    if any(kv2._basla(x["k"], kv2.VIDEO_SOZ) for x in out[max(0, i - 3):i + 1]) or t["anahtar"] == "kaydet":
                        t["anahtar"] = "durdur"
                        t["kip"] = "emir"
                        t["olumsuz"] = False
                    else:
                        t["kip"] = "emir"
                        t["olumsuz"] = not sonraki["olumsuz"]
                    sonraki["tur"] = "dolgu"
                else:
                    t["tur"] = "diger"
            i += 1

        for i, t in enumerate(out):
            if t["tur"] != "fiil":
                continue
            ana = t["anahtar"]
            onceki = out[i - 1]["k"] if i else ""
            if ana == "hafif":
                hedef = next((v for ad, v in kv2.HAFIF2.items() if onceki.startswith(ad)), "YOK")
                if hedef == "YOK" and any(kv2._basla(x["k"], kv2.HIZ_SOZ + kv2.IRTIFA_SOZ) for x in out[:i]):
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
                if any(kv2._basla(x["k"], kv2.IRTIFA_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "yuksel"
                elif any(kv2._basla(x["k"], kv2.HIZ_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "hiz"
                else:
                    t["tur"] = "diger"
            elif ana == "kaybet":
                if any(kv2._basla(x["k"], kv2.IRTIFA_SOZ) for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "alcal"
                else:
                    t["tur"] = "diger"
            elif ana in ("ust_unut", "ust_calis", "ust_iste", "ust_birak"):
                if ana == "ust_birak" and any(x["k"] in kv2.KAPSAM_NESNE for x in out[max(0, i - 4):i]):
                    t["anahtar"] = "KAPSAM"
                else:
                    t["tur"] = "diger"

        for i in range(1, len(out)):
            if out[i - 1]["k"] == "yerden" and out[i]["k"].startswith("kesil"):
                ek = ek_coz3(out[i]["k"][5:])
                if ek is not None:
                    out[i].update(tur="fiil", govde="kesil", anahtar="kalk", **ek)

        return out

    def coz_ayrintili(self, metin: str) -> tuple[dict, dict]:
        toks = self.sinifla(metin)
        soru_isareti = any(t["k"] == "?" for t in toks)

        # Kapsam dışı anahtar sözcükler
        if any(t["tur"] in ("diger", "dolgu") and (kv2._basla(t["k"], kv2.KAPSAM_ONEK2) or t["k"] in kv2.KAPSAM_NESNE)
               for t in toks):
            return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kapsam_sozcuk"}

        # --- Güvenlik kilidi: tanınmayan token + gösterimsel nesne denetimi ---
        yer_fiili_var = any(
            t["tur"] == "fiil" and t["anahtar"] in ("in", "yaklas", "uzaklas", "git", "ilerle", "var", "gel", "fotografla", "cek", "bak", "bekle")
            for t in toks
        )
        bozuk_birim, bozuk_yer, bozuk_fiil, bilinmeyen_yer = [], [], [], []
        for idx_t, t in enumerate(toks):
            if t["tur"] != "diger":
                continue
            k = t["k"]
            sonraki_il = (idx_t + 1 < len(toks) and kv2._iliski_bul(toks[idx_t + 1]["k"]) is not None)
            virgul_onc = (idx_t + 1 < len(toks) and toks[idx_t + 1]["k"] in (",", ":", ";"))
            if self._bozuk_birim_mi(k):
                bozuk_birim.append(k)
            elif self._bozuk_yer_mi(k):
                bozuk_yer.append(k)
            elif self._bozuk_fiil_mi(k):
                bozuk_fiil.append(k)
            elif self._bilinmeyen_yer_adayi_mi(k, sonraki_iliski=sonraki_il, virgul_oncesi=virgul_onc, yer_fiili_var=yer_fiili_var):
                bilinmeyen_yer.append(k)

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

        # Gösterimsel hedef nesnesi ("Şurayı fotoğrafla", "Orayı izle") -> eksik argüman kilidi
        deiktik_hedef = [t["k"] for t in toks if t["tur"] == "deiktik" and not t["k"].startswith(("bura",))]
        if deiktik_hedef and any(t["tur"] == "fiil" and t["anahtar"] in ("fotografla", "cek", "bak", "in", "git", "yaklas", "uzaklas", "bekle") for t in toks):
            return {"tip": "reddet", "neden": "eksik_arguman"}, {
                "guvenlik_kilidi": True, "sebep": "deiktik_hedef", "tokenlar": deiktik_hedef
            }

        kosul = any(
            t["tur"] != "fiil" and (
                t["k"] == "eger" or (
                    kv2._KOSUL.fullmatch(t["k"]) and not t["k"].startswith("ister")
                    and not any(x["k"] in kv2.DOLGU_SONRA for x in toks[i + 1:i + 3])
                )
            )
            for i, t in enumerate(toks)
        )

        fiiller = [i for i, t in enumerate(toks) if t["tur"] == "fiil"]
        if not fiiller:
            if kosul:
                return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kosul"}
            return {"tip": "reddet", "neden": "anlasilmadi"}, {"guvenlik_kilidi": False, "sebep": "fiil_yok"}

        hem_sayisi = sum(1 for t in toks if t["k"] == "hem")
        ayni_anda = ("ayni" in {t["k"] for t in toks} and "anda" in {t["k"] for t in toks})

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
                    bitis = len(toks)
                    for k_idx in range(i + 1, len(toks)):
                        if toks[k_idx]["tur"] == "fiil":
                            bitis = k_idx
                            break
                        if toks[k_idx]["tur"] == "nokta" and toks[k_idx]["k"] in ",;." and k_idx > i + 1:
                            if any(fiiller[j] > k_idx and fiil_roller[j] == "bilgi" for j in range(idx_f + 1, len(fiiller))):
                                bitis = k_idx
                                break
                    kuyruk = [x for x in toks[i + 1:bitis] if x["tur"] in ("yer", "iliski", "sayi", "birim", "yon", "deiktik", "dolgu", "diger")]
                    pencere_toks.extend(kuyruk)
            oz = self.pencere(pencere_toks)
            eylem_sonuc = self.eylem_kur(toks[i]["anahtar"], oz)
            aile = _eylem_ailesi(toks[i]["anahtar"], oz, eylem_sonuc)
            roller.append((r, toks[i]["anahtar"], eylem_sonuc, oz, aile))

        adlar = [r for r, _, _, _, _ in roller]
        if kosul or "kosul" in adlar or any(s == kv2.KAPSAM for r, _, s, _, _ in roller if r == "poz"):
            return {"tip": "reddet", "neden": "kapsam_disi"}, {"guvenlik_kilidi": True, "sebep": "kosul_kapsam"}
        if "soru" in adlar:
            return {"tip": "reddet", "neden": "soru"}, {"guvenlik_kilidi": True, "sebep": "soru"}
        if "teyit" in adlar:
            return {"tip": "reddet", "neden": "teyit"}, {"guvenlik_kilidi": True, "sebep": "teyit"}

        # --- Çelişki denetimleri (genel fizik & eylem ailesi) ---
        poz_ana = {a for r, a, _, _, _ in roller if r == "poz"}
        neg_ana = {a for r, a, _, _, _ in roller if r == "neg"}
        poz_aile = {ai for r, _, _, _, ai in roller if r == "poz"}
        neg_aile = {ai for r, _, _, _, ai in roller if r == "neg"}

        if (poz_ana & neg_ana) or (poz_aile & neg_aile):
            return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_olumlu_olumsuz"}

        # Aynı pencerede zıt yönler ("hem sola hem sağa", "ileri ve geri") veya zıt dönüş yönleri
        for r, _, _, oz, _ in roller:
            if r == "poz":
                yset = set(oz["yonler"])
                if any(z.issubset(yset) for z in ZIT_YONLER):
                    return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_yon"}
                if oz.get("saat_celiski"):
                    return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_donus"}

        # "hem ... hem ..." veya "aynı anda" ile zıt eylem aileleri ya da çakışan iki irtifa/yön
        if hem_sayisi >= 2 or ayni_anda:
            tum_yon = {y for r, _, _, oz, _ in roller if r == "poz" for y in oz["yonler"]}
            if any(z.issubset(tum_yon) for z in ZIT_YONLER):
                return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_hem_yon"}
            if any(z.issubset(poz_aile) for z in ZIT_AILELER):
                return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_hem_eylem"}
            # "Hem 20 metreye çık hem de 5 metrede kal" -> IRTIFA/yuksel + başka yükseklikte kal/bekle
            if ("IRTIFA" in poz_aile or "HAREKET" in poz_aile) and "BEKLE" in poz_aile:
                if any(self._sayi(oz, "m") is not None for r, _, _, oz, ai in roller if r == "poz" and ai == "BEKLE"):
                    return {"tip": "reddet", "neden": "celiski"}, {"guvenlik_kilidi": True, "sebep": "celiski_irtifa"}

        plan, bekleyen = [], []
        for r, _, s, _, _ in roller:
            if r not in ("poz", "once"):
                continue
            if isinstance(s, tuple):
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
            if neg_ana:
                return {"tip": "plan", "adimlar": [{"eylem": "BEKLE", "sure_s": None}]}, {
                    "guvenlik_kilidi": False, "sebep": "olumsuz_bekle"
                }
            return {"tip": "reddet", "neden": "anlasilmadi"}, {"guvenlik_kilidi": False, "sebep": "plan_bos"}
        return {"tip": "plan", "adimlar": plan[:3]}, {"guvenlik_kilidi": False, "sebep": "plan"}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    yerler_yolu = VARSAYILAN_YERLER
    if len(argv) >= 2 and argv[0] == "--yerler":
        yerler_yolu = Path(argv[1])
        argv = argv[2:]
    if len(argv) != 2:
        print("kullanım: python -m trdronek.taban.kural_v3 [--yerler DOSYA] GIRDI.jsonl CIKTI.jsonl", file=sys.stderr)
        return 2
    try:
        cozucu = KuralV3(yer_sozlugu_oku(yerler_yolu))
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
