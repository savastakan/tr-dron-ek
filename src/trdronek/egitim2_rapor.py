"""veri/egitim2 için sızıntı denetimi ve istatistikler (A5a raporu).

Kullanım: python -m trdronek.egitim2_rapor  (proje kökünden)
Çıktı: veri/egitim2/sizinti.json ve ekrana Markdown tabloları.
serbest.jsonl yalnız programla okunur; cümleleri ekrana basılmaz, yalnız sayılar raporlanır.
"""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from . import uret, uret2, zor
from .sizinti import maskeli, normal


def oku(yol: Path) -> list:
    return uret2._oku(yol)


def _bicimler(f: str) -> set:
    return {_tr(x) for x in uret2.fiil_bicimleri_ham(f)}


def yasak_fiil_bicimleri() -> dict:
    """fiil -> çekimli biçimler (test-özel ve yeni_sozcuk eşanlamlıları)."""
    return {f: _bicimler(f) for f in uret2.YASAK_FIILLER}


def _tr(s: str) -> str:
    """Küçük harf, noktalamasız; ASCII'ye katlamaz ("üç" ile "uç" karışmasın)."""
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def fiil_bulgulari(ogeler, bicimler: dict) -> Counter:
    """Yalnız yazımı temiz (katlanmamış) öğelerde arar."""
    say = Counter()
    for o in ogeler:
        if o["yazim"] != "temiz":
            continue
        n = " " + _tr(o["metin"]) + " "
        for f, fs in bicimler.items():
            if any(" " + b + " " in n for b in fs):
                say[f] += 1
    return say


def denetle(kok: Path) -> dict:
    t = uret2.Testler(kok)
    d = {k: oku(kok / f"veri/egitim2/{k}.jsonl") for k in ("egitim", "gelistirme")}
    kalip_ayrik_adlari = {k[0] for k in zor.YENI_KALIPLAR}
    pilot_kalip = {k.ad for k in uret.KALIPLAR}
    fb = yasak_fiil_bicimleri()
    gel_fiil = {f: _bicimler(f) for v in uret2.ESANLAM_GEL.values() for f in v}
    rapor = {}
    for ad, ogeler in d.items():
        metin = {o["metin"] for o in ogeler}
        nrm = {normal(m) for m in metin}
        msk = {maskeli(m) for m in metin}
        r = {}
        for kume, test in t.kume.items():
            tm = {o["metin"] for o in test}
            r[kume] = {
                "birebir": len(metin & tm),
                "normal": len(nrm & {normal(m) for m in tm}),
                "sayi_maskeli": len(msk & {maskeli(m) for m in tm}),
                "ortak_yer_alan": len(set().union(*(uret2._hedefler(o) for o in ogeler))
                                      & set().union(*(uret2._hedefler(o) for o in test))),
            }
        tok = Counter(w for m in nrm for w in m.split())
        r["metinde_test_yer_adi_bicimi"] = sorted(set(tok) & t.yer_bicim)
        r["yer_sozlugunde_test_yer_adi"] = sorted({y for o in ogeler for y in o["yer_sozlugu"]} & t.yasak_yer)
        r["yasak_fiil"] = dict(fiil_bulgulari(ogeler, fb))
        kaliplar = {o["sablon_id"].rsplit("-", 1)[0] for o in ogeler}
        r["kalip_ayrik_kalibi"] = sorted(kaliplar & kalip_ayrik_adlari)
        r["pilot_kalibi_sayisi"] = len(kaliplar & pilot_kalip)
        if ad == "egitim":
            r["gelistirme_fiili_egitimde"] = dict(fiil_bulgulari(ogeler, gel_fiil))
        rapor[ad] = r
    eg, ge = d["egitim"], d["gelistirme"]
    rapor["egitim_gelistirme"] = {
        "birebir": len({o["metin"] for o in eg} & {o["metin"] for o in ge}),
        "normal": len({normal(o["metin"]) for o in eg} & {normal(o["metin"]) for o in ge}),
        "sayi_maskeli": len({maskeli(o["metin"]) for o in eg} & {maskeli(o["metin"]) for o in ge}),
        "ortak_hedef": len(set().union(*(uret2._hedefler(o) for o in eg))
                           & set().union(*(uret2._hedefler(o) for o in ge))),
        "ortak_kalip": len({o["sablon_id"].rsplit("-", 1)[0] for o in eg if not o["sablon_id"].startswith("R-")}
                           & {o["sablon_id"].rsplit("-", 1)[0] for o in ge if not o["sablon_id"].startswith("R-")}),
    }
    return rapor


def istatistik(kok: Path) -> str:
    out = []
    d = {k: oku(kok / f"veri/egitim2/{k}.jsonl") for k in ("egitim", "gelistirme")}
    for ad, ogeler in d.items():
        ciftler = Counter()
        tek = [o for o in ogeler if o["cift_id"] == o["id"]]
        for o in ogeler:
            if o["cift_id"] != o["id"] and o["uye"] == "a":
                ciftler[o["kategori"]] += 1
        out.append(f"\n### {ad}: {len(ogeler)} öğe, {sum(ciftler.values())} çift, {len(tek)} tekil ret\n")
        out.append("| Kategori | Çift |\n|---|---|")
        for k in uret2.KATEGORILER:
            out.append(f"| {k} | {ciftler[k]} |")
        ret = Counter(o["altin"]["neden"] for o in ogeler if o["altin"]["tip"] == "reddet")
        ret_tek = Counter(o["fark_turu"] for o in tek)
        out.append(f"\n- Altını ret olan öğe (çift üyeleri dahil): {dict(ret.most_common())}")
        out.append(f"- Tekil ret öğeleri türe göre: {dict(ret_tek.most_common())}")
        yaz = Counter(o["yazim"] for o in ogeler if o["cift_id"] != o["id"] and o["uye"] == "a")
        n = sum(yaz.values())
        out.append("- Çiftlerde gürültü (çift başına): " + ", ".join(
            f"{k} {v} (%{100 * v / n:.1f})" for k, v in yaz.most_common()))
        soru = sum(1 for o in ogeler if o["uye"] == "a" and o["cift_id"] != o["id"] and o["yazim"] == "soru_isaretsiz")
        soru_n = sum(1 for o in ogeler if o["uye"] == "a" and o["cift_id"] != o["id"] and
                     o["sablon_id"] and ("?" in o["metin"] or o["yazim"] == "soru_isaretsiz"))
        out.append(f"- Soru işaretsiz: soru içeren {soru_n} çiftin {soru}'ü")
        kal = Counter(o["sablon_id"].rsplit("-", 1)[0] for o in ogeler if o["cift_id"] != o["id"] and o["uye"] == "a")
        out.append(f"- Kalıp sayısı: {len(kal)}; kalıp başına çift en az {min(kal.values())}, en çok {max(kal.values())}")
        adim2 = sum(1 for o in ogeler if o["altin"]["tip"] == "plan" and len(o["altin"]["adimlar"]) > 1)
        out.append(f"- İki adımlı plan: {adim2} öğe")
        ys = [len(o["yer_sozlugu"]) for o in ogeler]
        out.append(f"- `yer_sozlugu` uzunluğu: ortalama {sum(ys) / len(ys):.1f}, en az {min(ys)}, en çok {max(ys)}")
    return "\n".join(out)


def kalip_ornekleri(kok: Path) -> str:
    rng = random.Random(5)
    out = ["| Kalıp | Kategori | Çift | Örnek (A / B) |", "|---|---|---|---|"]
    for ad in ("egitim", "gelistirme"):
        ogeler = oku(kok / f"veri/egitim2/{ad}.jsonl")
        by = {}
        for o in ogeler:
            if o["cift_id"] == o["id"]:
                continue
            by.setdefault(o["sablon_id"].rsplit("-", 1)[0], {}).setdefault(o["cift_id"], {})[o["uye"]] = o
        for k in sorted(by):
            cid = rng.choice(sorted(by[k]))
            a, b = by[k][cid]["a"], by[k][cid]["b"]
            out.append(f"| {k} | {a['kategori']} | {len(by[k])} | {a['metin']} / {b['metin']} |")
    return "\n".join(out)


def main():
    kok = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    r = denetle(kok)
    (kok / "veri/egitim2/sizinti.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print(istatistik(kok))
    print(kalip_ornekleri(kok))


if __name__ == "__main__":
    main()
