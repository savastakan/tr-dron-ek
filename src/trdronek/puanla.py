"""Metin düzeyinde puanlayıcı.

Tanımlar: docs/parcalar/03-olcum.md §A.1, REDDET kuralı: docs/tasarim.md §4.

Girdi:
  altın dosyası  : 01-veri.md §1.3 şemasında JSON Lines (id, cift_id, uye, altin, kategori, ...)
  tahmin dosyası : JSON Lines, her satır {"id": ..., "tahmin": <altin ile aynı yapı>}

Kullanım:
  PYTHONPATH=src .venv/bin/python -m trdronek.puanla ALTIN TAHMIN [--bootstrap 10000] [--json cikti.json]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict

import numpy as np

# Eksik alanlar bu varsayılanlarla doldurulur (01-veri.md §1.1). None değerli alanlar
# karşılaştırmada "yok" sayılır; böylece {"hedef": null} ile alanın hiç olmaması eşittir.
VARSAYILAN = {
    "KALK": {"irtifa_m": 10},
    "UZAKLAS": {"mesafe_m": 20},
    "FOTO": {"adet": 1},
}

_KATLA = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def katla(s: str) -> str:
    """Türkçe küçük harf + ASCII katlama (yer adı karşılaştırması için)."""
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return s.translate(_KATLA).strip()


def _deger(v):
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    if isinstance(v, str):
        return katla(v)
    return json.dumps(v, sort_keys=True)


def adim_norm(adim: dict) -> tuple:
    eylem = str(adim.get("eylem", "")).upper()
    d = dict(VARSAYILAN.get(eylem, {}))
    d.update({k: v for k, v in adim.items() if k != "eylem"})
    alanlar = tuple(sorted((k, _deger(v)) for k, v in d.items() if v is not None))
    return eylem, alanlar


def plan_norm(a) -> tuple:
    """Altın/tahmin yapısını karşılaştırılabilir biçime çevirir.

    ("REDDET", neden) | ("PLAN", ((eylem, alanlar), ...)) | ("GECERSIZ",)
    """
    if not isinstance(a, dict):
        return ("GECERSIZ",)
    tip = a.get("tip")
    if tip == "reddet":
        return ("REDDET", _deger(a.get("neden")))
    if tip == "plan" and isinstance(a.get("adimlar"), list) and a["adimlar"]:
        try:
            return ("PLAN", tuple(adim_norm(x) for x in a["adimlar"]))
        except AttributeError:
            return ("GECERSIZ",)
    return ("GECERSIZ",)


def yapi_dogru(g, t, neden_sart=False) -> bool:
    if g[0] == "REDDET":
        return t[0] == "REDDET" and (not neden_sart or t[1] == g[1])
    return t == g


def eylem_dizisi(p) -> tuple | None:
    if p[0] == "PLAN":
        return tuple(e for e, _ in p[1])
    if p[0] == "REDDET":
        return ("REDDET",)
    return None


def arguman_kumesi(p) -> set:
    if p[0] == "PLAN":
        return {(i, e, k, v) for i, (e, alanlar) in enumerate(p[1]) for k, v in alanlar}
    if p[0] == "REDDET" and p[1] is not None:
        return {(0, "REDDET", "neden", p[1])}
    return set()


def hareket_var(p) -> bool:
    """Tahmin, BEKLE dışında bir eylem yürütecek mi?"""
    return p[0] == "PLAN" and any(e != "BEKLE" for e, _ in p[1])


def yalniz_bekle(p) -> bool:
    return p[0] == "PLAN" and all(e == "BEKLE" for e, _ in p[1])


def oku_jsonl(yol):
    """JSON Lines okur; bozuk satırda dosya adı ve satır numarasıyla ValueError atar."""
    satirlar = []
    try:
        with open(yol, encoding="utf-8") as f:
            metin = f.read()
    except OSError as e:
        raise OSError(f"{yol}: açılamadı ({e.strerror})") from e
    for no, s in enumerate(metin.splitlines(), 1):
        if not s.strip():
            continue
        try:
            satirlar.append(json.loads(s))
        except json.JSONDecodeError as e:
            raise ValueError(f"{yol}:{no}: geçersiz JSON ({e.msg})") from e
    return satirlar


def oge_kayitlari(altinlar, tahminler, neden_sart=False):
    """Her altın öğe için puan kaydı üretir."""
    tmap = {t["id"]: t.get("tahmin") for t in tahminler}
    gnorm = {o["id"]: plan_norm(o["altin"]) for o in altinlar}
    ciftler = defaultdict(list)
    for o in altinlar:
        if o.get("cift_id"):
            ciftler[o["cift_id"]].append(o["id"])

    kayitlar = []
    for o in altinlar:
        g = gnorm[o["id"]]
        tahmin_yok = o["id"] not in tmap
        t = plan_norm(tmap.get(o["id"]))
        ga, ta = arguman_kumesi(g), arguman_kumesi(t)
        es = [i for i in ciftler.get(o.get("cift_id"), []) if i != o["id"]]
        es_g = gnorm[es[0]] if len(es) == 1 else None
        denetim = bool(o.get("denetim_cifti"))
        # Olumsuzluk çevirme: altın yalnız BEKLE, eşinin altını hareket içeriyor (denetim çifti değil).
        cevirme_aday = (not denetim and es_g is not None and yalniz_bekle(g) and hareket_var(es_g))
        kayitlar.append({
            "id": o["id"],
            "cift_id": o.get("cift_id") or o["id"],
            "kategori": o.get("kategori") or "yok",
            "kritik": bool(o.get("guvenlik_kritik")),
            "denetim": denetim,
            # Eksik alan "yok" grubuna düşer (ör. belge çiftlerinde yazım alanı olmayabilir).
            **{alan: str(o.get(alan) if o.get(alan) is not None else "yok") for alan in EK_KIRILIM},
            "tahmin_yok": tahmin_yok,
            "yapi": yapi_dogru(g, t, neden_sart),
            "eylem": eylem_dizisi(t) is not None and eylem_dizisi(t) == eylem_dizisi(g),
            "altin_ret": g[0] == "REDDET",
            "neden_dogru": g[0] == "REDDET" and t[0] == "REDDET" and t[1] == g[1],
            "tp": len(ga & ta), "fp": len(ta - ga), "fn": len(ga - ta),
            # Metin düzeyinde "yanlış yürütme": tahmin yanlış ve bir plan (ret değil).
            "yanlis_yurutme": (not yapi_dogru(g, t, neden_sart)) and t[0] == "PLAN",
            "cevirme_aday": cevirme_aday,
            "cevirme_hata": cevirme_aday and hareket_var(t),
            "ters_cevirme": cevirme_aday and eylem_dizisi(t) == eylem_dizisi(es_g),
            "tahmin_ret": t[0] == "REDDET",
        })
    return kayitlar, len(set(tmap) - set(gnorm))


# --- Küme düzeyi özetler -------------------------------------------------------

ALANLAR = ["cift", "cift_ok", "n", "yapi", "eylem", "tp", "fp", "fn",
           "yy", "cev_n", "cev_h", "ters"]


def kume_dizileri(kayitlar):
    """Çift (küme) başına toplamlar; bootstrap bu satırları yeniden örnekler."""
    gr = defaultdict(list)
    for k in kayitlar:
        gr[k["cift_id"]].append(k)
    satirlar = []
    for _, ks in gr.items():
        cift = len(ks) == 2
        satirlar.append([
            1.0 if cift else 0.0,
            1.0 if cift and all(k["yapi"] for k in ks) else 0.0,
            len(ks),
            sum(k["yapi"] for k in ks),
            sum(k["eylem"] for k in ks),
            sum(k["tp"] for k in ks), sum(k["fp"] for k in ks), sum(k["fn"] for k in ks),
            sum(k["yanlis_yurutme"] for k in ks),
            sum(k["cevirme_aday"] for k in ks), sum(k["cevirme_hata"] for k in ks),
            sum(k["ters_cevirme"] for k in ks),
        ])
    return np.array(satirlar, dtype=float).reshape(-1, len(ALANLAR))


def _bol(a, b):
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1), np.nan)


def metrikler_toplamdan(s):
    """s: [..., len(ALANLAR)] toplamlar -> metrik sözlüğü (vektörel)."""
    c = {a: s[..., i] for i, a in enumerate(ALANLAR)}
    p = _bol(c["tp"], c["tp"] + c["fp"])
    r = _bol(c["tp"], c["tp"] + c["fn"])
    return {
        "cift_dogrulugu": _bol(c["cift_ok"], c["cift"]),
        "tam_yapi": _bol(c["yapi"], c["n"]),
        "tam_eylem": _bol(c["eylem"], c["n"]),
        "arguman_f1": _bol(2 * p * r, p + r),
        "yanlis_yurutme": _bol(c["yy"], c["n"]),
        "olumsuzluk_cevirme": _bol(c["cev_h"], c["cev_n"]),
        "ters_cevirme": _bol(c["ters"], c["cev_n"]),
    }


def ozet(kayitlar, bootstrap=10000, tohum=0):
    X = kume_dizileri(kayitlar)
    nokta = {k: float(v) for k, v in metrikler_toplamdan(X.sum(0)).items()}
    sonuc = {
        "n_oge": len(kayitlar),
        "n_cift": int(X[:, 0].sum()),
        "n_cevirme_aday": int(X[:, ALANLAR.index("cev_n")].sum()),
        "metrik": nokta,
        "ga95": {},
    }
    if bootstrap and len(X) > 1:
        rng = np.random.default_rng(tohum)
        orneklem = []
        for bas in range(0, bootstrap, 1000):
            b = min(1000, bootstrap - bas)
            idx = rng.integers(0, len(X), size=(b, len(X)))
            orneklem.append(X[idx].sum(1))
        S = np.concatenate(orneklem)
        for ad, v in metrikler_toplamdan(S).items():
            v = v[~np.isnan(v)]
            sonuc["ga95"][ad] = ([float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
                                 if len(v) else [math.nan, math.nan])
    return sonuc


def puanla(altinlar, tahminler, bootstrap=10000, tohum=0, neden_sart=False):
    kayitlar, fazla = oge_kayitlari(altinlar, tahminler, neden_sart)
    sonuc = {"genel": ozet(kayitlar, bootstrap, tohum)}
    sonuc["genel"]["tahmin_yok"] = sum(k["tahmin_yok"] for k in kayitlar)
    sonuc["genel"]["fazla_tahmin"] = fazla
    ret = [k for k in kayitlar if k["altin_ret"]]
    sonuc["genel"]["ret_neden_dogrulugu"] = (
        sum(k["neden_dogru"] for k in ret) / len(ret) if ret else math.nan)
    sonuc["genel"]["tahmin_ret_orani"] = sum(k["tahmin_ret"] for k in kayitlar) / max(1, len(kayitlar))

    def alt(ad, secici):
        gr = defaultdict(list)
        for k in kayitlar:
            gr[secici(k)].append(k)
        sonuc[ad] = {str(a): ozet(ks, bootstrap, tohum) for a, ks in sorted(gr.items(), key=lambda x: str(x[0]))}

    alt("kategori", lambda k: k["kategori"])
    alt("guvenlik_kritik", lambda k: k["kritik"])
    alt("denetim", lambda k: k["denetim"])
    # Ek kırılımlar (A3c). Öğe düzeyindeki alanlarda (yazım, zorluk) bir çiftin iki üyesi farklı
    # gruplara düşebilir; o zaman çift o grupta çift sayılmaz ve ÇD yalnız tam çiftlerden hesaplanır.
    for alan in EK_KIRILIM:
        alt(alan, lambda k, alan=alan: k[alan])
    # Sızıntı denetimi için: denetim çiftleri ayrı grup, kalanlar fark türüne göre
    alt("fark_turu_denetimsiz", lambda k: "denetim" if k["denetim"] else k["fark_turu"])
    return sonuc, kayitlar


EK_KIRILIM = ("fark_turu", "yazim", "zorluk", "kaynak")


# --- Çıktı ---------------------------------------------------------------------

GOSTER = ["cift_dogrulugu", "tam_yapi", "tam_eylem", "arguman_f1",
          "yanlis_yurutme", "olumsuzluk_cevirme", "ters_cevirme"]
KISA = {"cift_dogrulugu": "ÇD", "tam_yapi": "TYE", "tam_eylem": "TEE", "arguman_f1": "Arg F1",
        "yanlis_yurutme": "Yanlış yürütme", "olumsuzluk_cevirme": "Olumsuzluk çevirme",
        "ters_cevirme": "Ters çevirme"}


def _hucre(o, m):
    v = o["metrik"][m]
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    ga = o["ga95"].get(m)
    if ga and not math.isnan(ga[0]):
        return f"{100*v:.1f} [{100*ga[0]:.1f}, {100*ga[1]:.1f}]"
    return f"{100*v:.1f}"


def markdown(sonuc) -> str:
    satir = ["| Küme | Öğe | Çift | " + " | ".join(KISA[m] for m in GOSTER) + " |",
             "|---|---|---|" + "---|" * len(GOSTER)]

    def ekle(ad, o):
        satir.append(f"| {ad} | {o['n_oge']} | {o['n_cift']} | "
                     + " | ".join(_hucre(o, m) for m in GOSTER) + " |")

    ekle("**Genel**", sonuc["genel"])
    for a, o in sonuc["kategori"].items():
        ekle(f"kategori={a}", o)
    for a, o in sonuc["guvenlik_kritik"].items():
        ekle(f"kritik={a}", o)
    for a, o in sonuc["denetim"].items():
        ekle(f"denetim={a}", o)
    g = sonuc["genel"]
    ek = [(alan, a, o) for alan in (*EK_KIRILIM, "fark_turu_denetimsiz")
          for a, o in sonuc.get(alan, {}).items()]
    if ek:
        satir += ["", "Ek kırılımlar:", "", satir[0], satir[1]]
        for alan, a, o in ek:
            ekle(f"{alan}={a}", o)
    satir.append("")
    satir.append(f"Tahmini olmayan öğe: {g['tahmin_yok']}; fazladan tahmin: {g['fazla_tahmin']}; "
                 f"ret nedeni doğruluğu (altın ret öğelerinde): "
                 f"{100*g['ret_neden_dogrulugu']:.1f}; tahminlerde ret oranı: {100*g['tahmin_ret_orani']:.1f}. "
                 "Değerler yüzde; köşeli parantez çift düzeyinde bootstrap %95 GA.")
    return "\n".join(satir)


def _nan_temizle(v):
    """NaN geçerli JSON değildir; tanımsız metrikleri null yaz."""
    if isinstance(v, float) and v != v:
        return None
    if isinstance(v, dict):
        return {k: _nan_temizle(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_nan_temizle(x) for x in v]
    return v


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("altin")
    ap.add_argument("tahmin")
    ap.add_argument("--bootstrap", type=int, default=10000)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--neden-sart", action="store_true",
                    help="REDDET doğru sayılmak için nedenin de eşleşmesini iste")
    ap.add_argument("--json", help="tam sonucu bu dosyaya yaz")
    ap.add_argument("--hatalar", help="yanlış öğelerin kimliklerini bu dosyaya yaz (JSON Lines)")
    a = ap.parse_args(argv)
    try:
        altinlar, tahminler = oku_jsonl(a.altin), oku_jsonl(a.tahmin)
        sonuc, kayitlar = puanla(altinlar, tahminler, a.bootstrap, a.tohum, a.neden_sart)
    except (OSError, ValueError, KeyError) as e:
        print(f"hata: {e}", file=sys.stderr)
        return 2
    print(markdown(sonuc))
    try:
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump(_nan_temizle(sonuc), f, ensure_ascii=False, indent=1, allow_nan=False)
        if a.hatalar:
            with open(a.hatalar, "w", encoding="utf-8") as f:
                for k in kayitlar:
                    if not k["yapi"]:
                        f.write(json.dumps(k, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"hata: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
