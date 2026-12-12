"""Eğitim/geliştirme ile test arasında sızıntı denetimi (01-veri.md §1.5).

Kullanım: python -m trdronek.sizinti veri/pilot
Denetimler: birebir cümle örtüşmesi, sayı maskeli örtüşme, şablon ayrıklığı,
yer adı ayrıklığı (alan ve metin taraması), test-özel eşanlamlılar,
karakter 4-gram Jaccard > 0,8 olan cümle çiftleri.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from . import cekim as c

_SAYI_SOZ = set(c._BIRLER[1:] + c._ONLAR[1:] + ["yüz", "buçuk", "yarım"])


def oku(yol: Path) -> list:
    try:
        return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines()
                if s.strip()]
    except (OSError, json.JSONDecodeError) as h:
        raise SystemExit(f"okunamadı: {yol}: {h}") from h


def normal(m: str) -> str:
    m = c.ascii_katla(m.replace("İ", "i").replace("I", "ı").lower())
    return " ".join(re.sub(r"[^\w\s,]", " ", m).replace(",", " ").split())


def maskeli(m: str) -> str:
    m = m.replace("İ", "i").replace("I", "ı").lower()
    m = re.sub(r"\d+(,\d+)?", " <SAYI> ", m)
    toks = []
    for t in re.sub(r"[^\w<>\s]", " ", m).split():
        t = "<SAYI>" if t in _SAYI_SOZ else t
        if t == "<SAYI>" and toks and toks[-1] == "<SAYI>":
            continue
        toks.append(t)
    return c.ascii_katla(" ".join(toks))


def dortgram(m: str) -> set:
    s = f"  {m}  "
    return {s[i:i + 4] for i in range(len(s) - 3)}


def denetle(dizin: Path, jaccard_esik: float = 0.8) -> dict:
    bol = {b: oku(dizin / f"{b}.jsonl") for b in ("egitim", "gelistirme", "test")}
    rapor = {}
    for diger in ("egitim", "gelistirme"):
        a, t = bol[diger], bol["test"]
        anahtar = f"{diger}-test"
        r = {}
        r["birebir"] = sorted({o["metin"] for o in a} & {o["metin"] for o in t})
        r["normal_birebir"] = sorted({normal(o["metin"]) for o in a} & {normal(o["metin"]) for o in t})
        r["sayi_maskeli"] = sorted({maskeli(o["metin"]) for o in a} & {maskeli(o["metin"]) for o in t})
        r["ortak_sablon"] = sorted({o["sablon_id"] for o in a} & {o["sablon_id"] for o in t})
        ya = {o["sozcukler"].get("hedef") for o in a} - {None}
        yt = {o["sozcukler"].get("hedef") for o in t} - {None}
        r["ortak_yer_alan"] = sorted(ya & yt)
        # metin taraması: testte, yalnız diğer bölümde bulunan bir yer adının çekimli biçimi var mı
        govdeler = {y: (y, c.yumusat(y)) for y in ya - yt}
        bulunan = defaultdict(list)
        for o in t:
            for tok in normal(o["metin"]).split():
                for y, gs in govdeler.items():
                    if any(tok.startswith(c.ascii_katla(g)) and len(tok) - len(g) <= 7 for g in gs):
                        bulunan[y].append(o["metin"])
        r["metinde_yer_adi"] = {y: sorted(set(v))[:5] for y, v in bulunan.items()}
        # test-özel eşanlamlılar diğer bölümde geçmesin
        from .uret import TEST_ESANLAM
        ozel = {f for v in TEST_ESANLAM.values() for f in v}
        fiiller = {f for o in a for f in o["sozcukler"].get("fiil", "").split("|")}
        r["test_ozel_esanlam_sizan"] = sorted(ozel & fiiller)
        # 4-gram Jaccard
        ma = sorted({maskeli(o["metin"]) for o in a})
        mt = sorted({maskeli(o["metin"]) for o in t})
        ga = [dortgram(x) for x in ma]
        yakin = []
        for x in mt:
            gx = dortgram(x)
            for y, gy in zip(ma, ga, strict=True):
                j = len(gx & gy) / len(gx | gy)
                if j > jaccard_esik:
                    yakin.append((round(j, 3), x, y))
        yakin.sort(reverse=True)
        r["jaccard_ustu_sayi"] = len(yakin)
        r["jaccard_ornek"] = yakin[:15]
        rapor[anahtar] = r
    # ayrıca eğitim-geliştirme şablon ve yer ayrıklığı
    e, g = bol["egitim"], bol["gelistirme"]
    rapor["egitim-gelistirme"] = {
        "birebir": sorted({o["metin"] for o in e} & {o["metin"] for o in g}),
        "ortak_sablon": sorted({o["sablon_id"] for o in e} & {o["sablon_id"] for o in g}),
        "ortak_yer_alan": sorted(({o["sozcukler"].get("hedef") for o in e} - {None})
                                 & ({o["sozcukler"].get("hedef") for o in g} - {None})),
    }
    # çiftler bölünmemiş mi
    cift_bolum = defaultdict(set)
    for b, ogeler in bol.items():
        for o in ogeler:
            cift_bolum[o["cift_id"]].add(b)
    rapor["bolunmus_cift"] = sorted(k for k, v in cift_bolum.items() if len(v) > 1)
    return rapor


def denetle_kume(pilot_dizin: Path, kume_yolu: Path, jaccard_esik: float = 0.8) -> dict:
    """Tek bir test kümesini (ör. veri/zor/*.jsonl) pilot eğitime karşı denetler."""
    from .uret import KALIPLAR
    a = oku(pilot_dizin / "egitim.jsonl")
    t = oku(kume_yolu)
    r = {}
    r["birebir"] = sorted({o["metin"] for o in a} & {o["metin"] for o in t})
    r["normal_birebir"] = sorted({normal(o["metin"]) for o in a} & {normal(o["metin"]) for o in t})
    r["sayi_maskeli"] = sorted({maskeli(o["metin"]) for o in a} & {maskeli(o["metin"]) for o in t})
    ya = {o["sozcukler"].get("hedef") for o in a} - {None}
    yt = {o["sozcukler"].get("hedef") for o in t} - {None}
    r["ortak_yer_alan"] = sorted(ya & yt)
    govdeler = {y: (y, c.yumusat(y)) for y in ya}
    bulunan = defaultdict(list)
    for o in t:
        for tok in normal(o["metin"]).split():
            for y, gs in govdeler.items():
                if any(tok.startswith(c.ascii_katla(g)) and len(tok) - len(g) <= 7 for g in gs):
                    bulunan[y].append(o["metin"])
    r["metinde_yer_adi"] = {y: sorted(set(v))[:5] for y, v in bulunan.items()}
    pilot_kalip = {k.ad for k in KALIPLAR}
    r["pilot_kalibini_kullanan_oge"] = sum(
        o["sablon_id"].rsplit("-", 1)[0] in pilot_kalip or o["sablon_id"].startswith("ZY-")
        for o in t)
    r["kume_ici_tekrar"] = len(t) - len({o["metin"] for o in t})
    uyeler = defaultdict(set)
    for o in t:
        uyeler[o["cift_id"]].add(o["uye"])
    r["tek_uyeli_cift"] = sum(len(v) != 2 for v in uyeler.values())
    ma = sorted({maskeli(o["metin"]) for o in a})
    ga = [dortgram(x) for x in ma]
    yakin = []
    for x in sorted({maskeli(o["metin"]) for o in t}):
        gx = dortgram(x)
        for y, gy in zip(ma, ga, strict=True):
            j = len(gx & gy) / len(gx | gy)
            if j > jaccard_esik:
                yakin.append((round(j, 3), x, y))
    yakin.sort(reverse=True)
    r["jaccard_ustu_sayi"] = len(yakin)
    r["jaccard_ornek"] = yakin[:10]
    return r


def ozet(r: dict) -> dict:
    out = {}
    for k, v in r.items():
        if isinstance(v, dict):
            out[k] = {kk: (len(vv) if isinstance(vv, (list, dict)) else vv)
                      for kk, vv in v.items() if kk != "jaccard_ornek"}
        else:
            out[k] = len(v)
    return out


if __name__ == "__main__":
    dizin = Path(sys.argv[1] if len(sys.argv) > 1 else "veri/pilot")
    if len(sys.argv) > 2:  # python -m trdronek.sizinti veri/pilot veri/zor/*.jsonl
        tum = {Path(y).stem: denetle_kume(dizin, Path(y)) for y in sys.argv[2:]}
        cikti = Path(sys.argv[2]).parent / "sizinti.json"
        cikti.write_text(json.dumps(tum, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(ozet(tum), ensure_ascii=False, indent=1))
        sys.exit(0)
    r = denetle(dizin)
    (dizin / "sizinti.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(json.dumps(ozet(r), ensure_ascii=False, indent=1))
