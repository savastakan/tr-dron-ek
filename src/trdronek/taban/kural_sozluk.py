"""Kural tabanı, yer adı sözlüğü dışarıdan (kural-sozluk).

`kural.py` (dondurulmuş kural-v1) ile aynı kuralları kullanır; tek fark yer adı tanımadır.
Yer adları görev yapılandırmasından gelen kapalı bir sözlüktür (01-veri.md §1.1); bu taban o
sözlüğü bir dosyadan okur (satır başına bir yalın ad) ve çekimli biçimleri kendisi üretir:
büyük ve küçük ünlü uyumu, ünsüz benzeşmesi (-DA/-DAn), ünsüz yumuşaması, y/n kaynaştırması,
3. kişi iyelik ve çoğul. Fiil sözlüğü v1'deki gibidir.

kural.py değiştirilmez: modülün ayrı bir kopyası yüklenir ve yalnız o kopyanın `yer_bul`
işlevi değiştirilir. Böylece kural-v1 aynı süreçte de değişmeden çalışır.

Kullanım:
  # sözlüğü üretim bilgisinden çıkar (yalnız yer bölmesi okunur)
  PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk --cikar veri/pilot/uretim_bilgisi.json \
      src/trdronek/taban/yerler_pilot.txt
  # tahmin
  PYTHONPATH=src .venv/bin/python -m trdronek.taban.kural_sozluk [--yerler DOSYA] GIRDI.jsonl CIKTI.jsonl
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from .sozluk import calistir, hal, katla, kucuk

VARSAYILAN_YERLER = Path(__file__).with_name("yerler_pilot.txt")
# "ev" ve "nokta" yer değil, EVE_DON kuralının sözcükleri (v1'de de böyle); her sözlüğe eklenir.
AYRILMIS = ("ev", "nokta")

_UNLU = "aeıioöuü"
_KALIN = "aıou"
_YUVARLAK = "oöuü"
_SERT = "fstkçşhp"
_YUMUSAMA = {"k": "ğ", "ç": "c", "p": "b"}
# Son hecesi kalın olduğu hâlde ince ek alan alıntılar (genel Türkçe bilgisi; tam değil)
INCE_EK_ALAN = {"saat", "terminal", "santral", "kontrol", "metal", "lokal", "petrol", "alkol",
                "hal", "rol", "gol", "kalp", "harf", "dikkat", "seyahat", "sual", "meal"}
# Çok heceli ama yumuşamayan (birleşik ya da alıntı) sözcükler
YUMUSAMAZ = {"otopark", "anıt", "bisiklet"}


def _hece(s):
    return sum(c in _UNLU for c in s)


def cekimler(ad: str) -> dict:
    """Yalın ad -> {katlanmış çekimli biçim: hâl}. Hâl adları sozluk.hal() ile aynı."""
    ad = kucuk(ad.strip())
    son_unlu = next((c for c in reversed(ad) if c in _UNLU), "e")
    kalin = son_unlu in _KALIN and ad not in INCE_EK_ALAN
    yuv = son_unlu in _YUVARLAK
    ua = "a" if kalin else "e"
    ui = ("u" if yuv else "ı") if kalin else ("ü" if yuv else "i")
    unlu_son = ad[-1] in _UNLU
    sert = ad[-1] in _SERT
    yum = ad
    if not unlu_son and ad[-1] in _YUMUSAMA and _hece(ad) > 1 and ad not in YUMUSAMAZ:
        yum = ad[:-1] + ("g" if ad[-1] == "k" and ad[-2:-1] == "n" else _YUMUSAMA[ad[-1]])
    ud = "t" if sert else "d"

    def unluyle(ek, kaynastirma="y"):
        return (ad + kaynastirma + ek) if unlu_son else (yum + ek)

    b = {
        ad: "yalin",
        unluyle(ua): "yonelme",
        ad + ud + ua: "bulunma",
        ad + ud + ua + "n": "ayrilma",
        ad + ud + ua + "ki": "bulunma",
        unluyle(ui): "belirtme",
        unluyle(ui + "n", "n"): "ilgi",
        unluyle("l" + ua, "y") if unlu_son else ad + "l" + ua: "vasita",
    }
    iyelik = unluyle(ui, "s")  # binası, direği
    b[iyelik] = "belirtme"
    b[iyelik + "n" + ua] = "yonelme"
    b[iyelik + "nd" + ua] = "bulunma"
    b[iyelik + "nd" + ua + "n"] = "ayrilma"
    b[iyelik + "n" + ui] = "belirtme"
    b[iyelik + "n" + ui + "n"] = "ilgi"
    cogul = ad + "l" + ua + "r"
    ui2 = "ı" if kalin else "i"
    b.update({cogul: "yalin", cogul + ua: "yonelme", cogul + "d" + ua: "bulunma",
              cogul + "d" + ua + "n": "ayrilma", cogul + ui2: "belirtme", cogul + ui2 + "n": "ilgi"})
    return {katla(k): v for k, v in b.items()}


def yer_sozlugu_oku(yol) -> list[str]:
    try:
        with open(yol, encoding="utf-8") as f:
            metin = f.read()
    except OSError as e:
        raise OSError(f"{yol}: yer sözlüğü okunamadı ({e.strerror})") from e
    return [s.strip() for s in metin.splitlines() if s.strip() and not s.startswith("#")]


class KuralSozluk:
    """kural-v1 kuralları + dışarıdan yer sözlüğü."""

    def __init__(self, yerler):
        self.yerler = list(dict.fromkeys([*yerler, *AYRILMIS]))
        self.bicim = {}
        for ad in self.yerler:
            for k, h in cekimler(ad).items():
                self.bicim.setdefault(k, (ad, h))
        # Yedek: üretilmeyen bir biçim için v1'deki gibi gövde önekine + hâl ekine bak.
        govdeler = {}
        for ad in self.yerler:
            govdeler[katla(ad)] = ad
            if ad[-1] in "pçtk" and _hece(kucuk(ad)) > 1:
                govdeler[katla(ad[:-1] + {"p": "b", "ç": "c", "t": "d", "k": "ğ"}[ad[-1]])] = ad
        self.govdeler = sorted(govdeler.items(), key=lambda x: -len(x[0]))
        self.yedek_sayisi = 0
        self._mod = _kural_kopyasi()
        vars(self._mod)["yer_bul"] = self.yer_bul  # yalnız kopyanın global'i değişir

    def yer_bul(self, k: str):
        if k in self.bicim:
            return self.bicim[k]
        for govde, ad in self.govdeler:
            if k.startswith(govde):
                h = hal(k[len(govde):])
                if h is not None:
                    self.yedek_sayisi += 1
                    return ad, h
        return None

    def coz(self, metin: str) -> dict:
        return self._mod.coz(metin)


def _kural_kopyasi():
    """kural.py'yi ayrı bir modül adıyla yeniden yükler (v1'in kendi global'lerine dokunmadan)."""
    yol = Path(__file__).with_name("kural.py")
    ad = f"{__package__}._kural_sozluk_kopya_{id(object())}"
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"{yol} yüklenemedi")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def yerleri_cikar(bilgi_yolu, cikti_yolu) -> list[str]:
    """uretim_bilgisi.json içindeki yer bölmesinden (tüm bölümler) sözlük dosyası yazar."""
    try:
        with open(bilgi_yolu, encoding="utf-8") as f:
            bolme = json.load(f)["yer_bolmesi"]
    except (OSError, ValueError, KeyError) as e:
        raise ValueError(f"{bilgi_yolu}: yer bölmesi okunamadı ({e})") from e
    yerler = sorted({y for liste in bolme.values() for y in liste})
    ozet = ", ".join(f"{b}:{len(v)}" for b, v in bolme.items())
    try:
        with open(cikti_yolu, "w", encoding="utf-8") as f:
            f.write(f"# {bilgi_yolu} yer_bolmesi ({ozet})\n" + "\n".join(yerler) + "\n")
    except OSError as e:
        raise OSError(f"{cikti_yolu}: yazılamadı ({e.strerror})") from e
    return yerler


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        if argv[:1] == ["--cikar"] and len(argv) == 3:
            yerler = yerleri_cikar(argv[1], argv[2])
            print(f"{len(yerler)} yer adı -> {argv[2]}")
            return 0
        yol = VARSAYILAN_YERLER
        if argv[:1] == ["--yerler"]:
            yol, argv = Path(argv[1]), argv[2:]
        taban = KuralSozluk(yer_sozlugu_oku(yol))
    except (OSError, ValueError, KeyError, IndexError) as e:
        print(f"hata: {e}", file=sys.stderr)
        return 2
    sonuc = calistir(taban.coz, argv)
    print(f"yedek (önek) eşleşmesi: {taban.yedek_sayisi}", file=sys.stderr)
    return sonuc


if __name__ == "__main__":
    sys.exit(main())
