"""Koşulların tahminlerini puanlar, tablo ve grafik üretir (CPU, giriş düğümünde).

Kullanım: PYTHONPATH=src .venv/bin/python egitim/olc.py bpe_on ek_on bpe_sifir
Çıktı: calisma/olcum.json, calisma/olcum.md, calisma/egriler.png, calisma/kapsama_risk.png
"""
import json
import sys
from pathlib import Path

import numpy as np

from trdronek import puanla

KOK = Path(__file__).resolve().parents[1]
C = KOK / "calisma"
KUMELER = {"pilot_test": "veri/pilot/test.jsonl", "kalip_ayrik": "veri/zor/kalip_ayrik.jsonl",
           "gurultu": "veri/zor/gurultu.jsonl", "bozuk_ek": "veri/zor/bozuk_ek.jsonl",
           "uzun": "veri/zor/uzun.jsonl", "yeni_sozcuk": "veri/zor/yeni_sozcuk.jsonl",
           "serbest": "veri/zor/serbest.jsonl"}


def ret_ga(kayitlar, B=10000, tohum=0):
    """Tahmin ret oranı; çift düzeyinde bootstrap %95 GA."""
    gr = {}
    for k in kayitlar:
        gr.setdefault(k["cift_id"], []).append(k["tahmin_ret"])
    X = np.array([[sum(v), len(v)] for v in gr.values()], dtype=float)
    rng = np.random.default_rng(tohum)
    idx = rng.integers(0, len(X), size=(B, len(X)))
    S = X[idx].sum(1)
    o = S[:, 0] / S[:, 1]
    return float(X[:, 0].sum() / X[:, 1].sum()), [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))]


def kosul_olc(kosul):
    out = {}
    for ad, dosya in KUMELER.items():
        altin = puanla.oku_jsonl(KOK / dosya)
        tahmin = puanla.oku_jsonl(C / kosul / f"tahmin_{ad}.jsonl")
        s, kay = puanla.puanla(altin, tahmin, bootstrap=10000)
        g = s["genel"]
        r, rga = ret_ga(kay)
        out[ad] = {"n_oge": g["n_oge"], "n_cift": g["n_cift"],
                   "cd": g["metrik"]["cift_dogrulugu"], "cd_ga": g["ga95"].get("cift_dogrulugu"),
                   "tam_yapi": g["metrik"]["tam_yapi"], "tam_yapi_ga": g["ga95"].get("tam_yapi"),
                   "yy": g["metrik"]["yanlis_yurutme"], "yy_ga": g["ga95"].get("yanlis_yurutme"),
                   "ret": r, "ret_ga": rga,
                   "olumsuzluk_cevirme": g["metrik"]["olumsuzluk_cevirme"],
                   "kategori_cd": {k: v["metrik"]["cift_dogrulugu"] for k, v in s["kategori"].items()},
                   "yazim_cd": {k: v["metrik"]["cift_dogrulugu"] for k, v in s.get("yazim", {}).items()},
                   "fark_turu_cd": {k: v["metrik"]["cift_dogrulugu"] for k, v in s.get("fark_turu", {}).items()}}
    return out


def nan_yok(v):
    """JSON'da NaN geçersiz: None'a çevir."""
    if isinstance(v, dict):
        return {k: nan_yok(x) for k, x in v.items()}
    if isinstance(v, list):
        return [nan_yok(x) for x in v]
    if isinstance(v, float) and np.isnan(v):
        return None
    return v


def yuzde(v, ga=None):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    if ga and not any(np.isnan(x) for x in ga):
        return f"{100*v:.1f} [{100*ga[0]:.1f}, {100*ga[1]:.1f}]"
    return f"{100*v:.1f}"


def grafikler(kosullar):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    for t in ("bpe", "ek"):
        yol = C / f"onegitim_{t}" / "gunluk.json"
        if yol.exists():
            g = json.loads(yol.read_text())
            d = np.array(g["dogrulama"])
            ax[0].plot(d[:, 0], d[:, 1], label=f"{t} doğrulama MLM")
    ax[0].set(title="Ön eğitim (MLM kaybı; tokenizer'lar arası kıyaslanamaz)", xlabel="adım", ylabel="kayıp")
    ax[0].legend()
    for k in kosullar:
        g = json.loads((C / k / "gunluk.json").read_text())
        d = g["donemler"]
        ax[1].plot([x["donem"] for x in d], [x["dev_kayip"] for x in d], label=f"{k} dev")
        ax[1].plot([x["donem"] for x in d], [x["egitim_kayip"] for x in d], "--", label=f"{k} eğitim")
        ax[2].plot([x["donem"] for x in d], [x["dev_cd"] for x in d], label=k)
    ax[1].set(title="İnce ayar kaybı", xlabel="dönem", ylim=(0, 2))
    ax[1].legend(fontsize=7)
    ax[2].set(title="Geliştirme çift doğruluğu", xlabel="dönem", ylim=(0, 1))
    ax[2].legend()
    fig.tight_layout()
    fig.savefig(C / "egriler.png", dpi=110)
    fig, ax = plt.subplots(figsize=(5, 4))
    for k in kosullar:
        e = json.loads((C / k / "kapsama_risk_gelistirme.json").read_text())
        ax.plot([x["kapsama"] for x in e], [x["risk"] for x in e], label=k)
    ax.set(title="Geliştirme: kapsama-risk (1. adım en yüksek olasılık)", xlabel="kapsama", ylabel="öğe hata oranı")
    ax.legend()
    fig.tight_layout()
    fig.savefig(C / "kapsama_risk.png", dpi=110)


def main(kosullar):
    sonuc = {k: kosul_olc(k) for k in kosullar}
    (C / "olcum.json").write_text(json.dumps(nan_yok(sonuc), indent=1, ensure_ascii=False))
    satir = ["| Koşul | Küme | Öğe | Çift | ÇD [%95 GA] | Yanlış yürütme [%95 GA] | Ret oranı [%95 GA] | Tam yapı |",
             "|---|---|---|---|---|---|---|---|"]
    for k, kumeler in sonuc.items():
        for ad, m in kumeler.items():
            satir.append(f"| {k} | {ad} | {m['n_oge']} | {m['n_cift']} | {yuzde(m['cd'], m['cd_ga'])} | "
                         f"{yuzde(m['yy'], m['yy_ga'])} | {yuzde(m['ret'], m['ret_ga'])} | {yuzde(m['tam_yapi'])} |")
    (C / "olcum.md").write_text("\n".join(satir) + "\n")
    print("\n".join(satir))
    grafikler(kosullar)


if __name__ == "__main__":
    try:
        main(sys.argv[1:] or ["bpe_on", "ek_on", "bpe_sifir"])
    except (OSError, ValueError) as e:
        raise SystemExit(f"ölçüm başarısız: {e}") from e
