"""Demo uçuşu: bir Türkçe komut dizisini Kural-v3 ile çözüp ArduCopter SITL'de tek uçuşta yürütür,
telemetri izini JSON'a yazar ve (matplotlib varsa) üstten görünüm + irtifa grafiği çizer.

canli.py ile aynı akış; farkları: hızlandırma desteği ve iz/grafik çıktısı.

Kullanım:
  PYTHONPATH=src python sitl/demo_ucus.py                                  # varsayılan 7 komutluk senaryo
  PYTHONPATH=src python sitl/demo_ucus.py --hizlandirma 5 --png docs/img/sitl_demo.png
  PYTHONPATH=src python sitl/demo_ucus.py --komut "10 metreye kalk" --komut "eve dön"
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canli  # noqa: E402
import yurutucu as Y  # noqa: E402
from trdronek.taban.kural_sozluk import VARSAYILAN_YERLER, yer_sozlugu_oku  # noqa: E402
from trdronek.taban.kural_v3 import KuralV3  # noqa: E402

SENARYO = [
    "10 metreye kalk",
    "kuleye 5 metre yaklaş",
    "binaya bak ve 3 fotoğraf çek",
    "sağa 20 metre git",
    "kuşa uç",                          # reddedilir: araç komut almaz
    "iskeleye inmeden fotoğraf çek",    # olumsuz ek: inmez, havada çeker
    "iskeleye inince fotoğraf çek",     # iskeleye gider, iner, çeker
]
ALANLAR = ("t", "x", "y", "alt", "bas", "foto", "kip", "silahli")


def ucur(komutlar, hizlandirma, ornek):
    Y.SAHNE = canli.sahne_kur(yer_sozlugu_oku(VARSAYILAN_YERLER))
    cozucu = KuralV3(list(Y.SAHNE))
    kayit = {"sahne": Y.SAHNE, "hizlandirma": hizlandirma, "komutlar": []}
    p = Y.sitl_baslat(hizlandirma, ornek)
    try:
        a = Y.Arac(ornek)
        if not Y.hazir_ol(a):
            raise SystemExit("SITL hazır olmadı")
        print(f"Hazır: {canli.durum(a)}", flush=True)
        for metin in komutlar:
            print(f"> {metin}", flush=True)
            plan, _ = cozucu.coz_ayrintili(metin)
            print(f"  plan: {json.dumps(plan, ensure_ascii=False)}", flush=True)
            oge = {"metin": metin, "plan": plan, "iz": [], "hatalar": []}
            if plan.get("tip") == "plan":
                k = Y.plani_yurut(a, plan)
                oge["iz"] = [{f: d[f] for f in ALANLAR} for d in k["iz"]]
                oge["hatalar"] = k["hatalar"]
                for h in k["hatalar"]:
                    print(f"  yürütme hatası: {h}", flush=True)
                print(f"  bitti ({k['sim_sure']:.1f} s sim): {canli.durum(a)}", flush=True)
            else:
                print(f"  reddedildi ({plan.get('neden')}), araç komut almadı", flush=True)
            kayit["komutlar"].append(oge)
    finally:
        p.terminate()
        p.wait(10)
    return kayit


def ciz(kayit, yol):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    izler = [p for k in kayit["komutlar"] for p in k["iz"]]
    if not izler:
        return
    xs, ys = [p["x"] for p in izler], [p["y"] for p in izler]
    pay = 20.0
    xlim = (min(ys + [0]) - pay, max(ys + [0]) + pay)
    ylim = (min(xs + [0]) - pay, max(xs + [0]) + pay)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 6.6), gridspec_kw={"width_ratios": [1.15, 1]})
    for ad, (x, y) in kayit["sahne"].items():
        if xlim[0] < y < xlim[1] and ylim[0] < x < ylim[1]:
            ax.plot(y, x, "s", color="#9aa3ad", ms=5)
            ax.annotate(ad, (y, x), xytext=(4, 3), textcoords="offset points", fontsize=8, color="#5b6570")
    ax.plot(0, 0, "^", color="k", ms=9)
    ax.annotate("ev", (0, 0), xytext=(4, -10), textcoords="offset points", fontsize=8)
    renk = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    t0 = izler[0]["t"]
    for i, k in enumerate(kayit["komutlar"]):
        if not k["iz"]:
            continue
        c = renk[i % len(renk)]
        ax.plot([p["y"] for p in k["iz"]], [p["x"] for p in k["iz"]], "-", color=c, lw=2.2,
                label=f"{i + 1}. {k['metin']}")
        ax.plot(k["iz"][-1]["y"], k["iz"][-1]["x"], "o", color=c, ms=5)
        ax2.plot([p["t"] - t0 for p in k["iz"]], [p["alt"] for p in k["iz"]], "-", color=c, lw=2.2)
    ax.set(xlabel="doğu (m)", ylabel="kuzey (m)", xlim=xlim, ylim=ylim, aspect="equal",
           title="Üstten görünüm (ArduCopter SITL, Kural-v3)")
    ax.grid(alpha=.3)
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, framealpha=.9)
    ax2.set(xlabel="simülasyon zamanı (s)", ylabel="irtifa (m)", title="İrtifa")
    ax2.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(yol, dpi=130, bbox_inches="tight")
    print(f"Grafik: {yol}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ikili", default=os.environ.get("TRDRONEK_SITL", Y.IKILI))
    ap.add_argument("--ornek", type=int, default=1)
    ap.add_argument("--hizlandirma", type=float, default=5)
    ap.add_argument("--komut", action="append", help="sırayla yürütülecek komut (tekrarlanabilir)")
    ap.add_argument("--json", default=os.path.join(Y.KOK, "calisma", "demo_iz.json"))
    ap.add_argument("--png", default=None, help="grafik yolu (matplotlib gerekir)")
    g = ap.parse_args()
    if not os.path.exists(g.ikili):
        raise SystemExit(f"SITL ikilisi bulunamadı: {g.ikili} (--ikili ya da TRDRONEK_SITL ile verin)")
    Y.IKILI = g.ikili
    kayit = ucur(g.komut or SENARYO, g.hizlandirma, g.ornek)
    os.makedirs(os.path.dirname(os.path.abspath(g.json)), exist_ok=True)
    with open(g.json, "w", encoding="utf-8") as f:
        json.dump(kayit, f, ensure_ascii=False)
    print(f"İz: {g.json}")
    if g.png:
        ciz(kayit, g.png)


if __name__ == "__main__":
    main()
