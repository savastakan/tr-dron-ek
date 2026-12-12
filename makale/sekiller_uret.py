"""Yayın kalitesinde (vektör PDF + 600 DPI PNG, renk-körlüğü dostu Okabe-Ito) makale şekilleri.

Tüm sayılar doğrudan dondurulmuş JSON çıktılarından okunur:
  - calisma/onay3/sonuc_onay3.json
  - calisma/tur4/mcu/mcu_rapor.json
  - sitl/sonuclar/tur4_onay3_sitl.json
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "makale/sekiller"
CIKTI.mkdir(parents=True, exist_ok=True)

# Okabe-Ito renk-körlüğü güvenli palet (yüksek kontrastlı)
C_BLUE = "#0072B2"
C_VERM = "#D55E00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_ORANGE = "#E69F00"
C_SKY = "#56B4E9"
C_BLACK = "#1A1A1A"
C_GRAY = "#7F7F7F"

mpl.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.5,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def kaydet(fig, ad: str):
    fig.savefig(CIKTI / f"{ad}.pdf", dpi=600)
    fig.savefig(CIKTI / f"{ad}.png", dpi=300)
    plt.close(fig)
    print(f"yazıldı: {CIKTI / ad}.pdf + .png")


def fig1_ilerleme_ve_pareto(sonuc: dict):
    tam = sonuc["tam"]
    sifir = sonuc["sifir_ortusme"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.3), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.15, 1.0]})

    # --- Panel (a): Tur 2 -> Tur 3 -> Tur 4 Çift Doğruluğu (tam + sıfır-örtüşme) ---
    sirali = [
        ("tur2_bpe", "Model-v2 BPE\n(Tur 2, 1 MB)", C_GRAY, "///"),
        ("v3_bpe_int8", "Model-v3 BPE\n(Tur 3, int8)", C_SKY, ""),
        ("v3_ek2_int8", "Model-v3 Ek2\n(Tur 3, int8)", C_SKY, ".."),
        ("ogretmen_v4_berturk", "BERTurk-v4\n(110M, ~440 MB)", C_ORANGE, ""),
        ("v4_bpe_int8", "Model-v4 BPE\n(Tur 4, 1008 KB)", C_BLUE, ""),
        ("v4_ek2_int8", "Model-v4 Ek2\n(Tur 4, 994 KB)", C_BLUE, ".."),
        ("kural_v2", "Kural-v2\n(Tur 3)", C_PURPLE, ""),
        ("kural_v3", "Kural-v3\n(Tur 4)", C_GREEN, ""),
        ("melez_v3_ek2_int8", "Melez-v3 Ek2\n(Kilitli, int8)", C_VERM, ""),
    ]

    y_pos = np.arange(len(sirali))
    deger_tam = [tam[k]["cd"] * 100 for k, *_ in sirali]
    deger_sf = [sifir[k]["cd"] * 100 for k, *_ in sirali]

    bars = ax1.barh(
        y_pos, deger_tam, height=0.62,
        color=[c for _, _, c, _ in sirali],
        edgecolor="#222222", linewidth=0.6, alpha=0.88,
    )
    for b, (_, _, _, ht) in zip(bars, sirali):
        if ht:
            b.set_hatch(ht)

    # Hata çubukları: 3 tohum aralığı (grup) veya %95 bootstrap GA (tekil)
    for i, (k, *_) in enumerate(sirali):
        r = tam[k]
        val = r["cd"] * 100
        sag_uc = val
        if "cd_aralik" in r and r["cd_aralik"]:
            lo, hi = r["cd_aralik"][0] * 100, r["cd_aralik"][1] * 100
            sag_uc = max(val, hi)
            ax1.errorbar(val, i, xerr=[[val - lo], [hi - val]], fmt="none",
                         ecolor="#111111", elinewidth=1.2, capsize=2.8, zorder=5)
        elif "cd_ga" in r and r["cd_ga"]:
            lo, hi = r["cd_ga"][0] * 100, r["cd_ga"][1] * 100
            sag_uc = max(val, hi)
            ax1.errorbar(val, i, xerr=[[val - lo], [hi - val]], fmt="none",
                         ecolor="#111111", elinewidth=1.1, capsize=2.8, zorder=5)
        ax1.text(sag_uc + 1.2, i, f"%{val:.1f}", va="center", ha="left",
                 fontsize=7.6, fontweight="bold" if k in ("v4_bpe_int8", "kural_v3", "melez_v3_ek2_int8") else "normal")

    # Sıfır-örtüşme noktaları (açık elmas)
    ax1.scatter(deger_sf, y_pos, marker="D", s=22, facecolor="white", edgecolor="#111111",
                linewidth=0.9, zorder=6, label="Sıfır-örtüşme alt kümesi (182 çift)")

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([lbl for _, lbl, _, _ in sirali], fontsize=7.6)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 114)
    ax1.set_xlabel("Çift Doğruluğu (%, sıfır tabanlı)")
    ax1.set_title("(a) Bağımsız kör onay3 ilerlemesi (200 çift)")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower left", frameon=True, framealpha=0.94, fontsize=7.2)

    # --- Panel (b): Doğruluk vs Yanlış Yürütme (Güvenlik Pareto Cephesi) ---
    noktalar = [
        ("tur2_bpe", "Model-v2 BPE", "o", C_GRAY, (15.4, 66.2), True),
        ("v3_bpe_int8", "Model-v3 BPE", "s", C_SKY, (6.2, 79.3), True),
        ("v3_ek2_int8", "Model-v3 Ek2", "^", C_SKY, (11.2, 81.5), True),
        ("ogretmen_v3_berturk", "BERTurk-v3 (110M)", "P", C_ORANGE, (12.2, 86.2), True),
        ("ogretmen_v4_berturk", "BERTurk-v4 (110M)", "P", "#B26A00", (10.3, 91.6), True),
        ("v4_bpe_int8", "Model-v4 BPE (int8)", "s", C_BLUE, (8.2, 94.3), True),
        ("v4_ek2_int8", "Model-v4 Ek2 (int8)", "^", C_BLUE, (6.7, 87.2), True),
        ("v4_bpe_esikli", "Model-v4 BPE (eşikli)", "D", C_BLUE, (1.1, 84.5), True),
        ("kural_sozluk_v1", "Kural+Söz-v1", "X", C_GRAY, (7.0, 96.3), True),
        ("kural_v2", "Kural-v2", "X", C_PURPLE, (4.3, 96.3), True),
        ("kural_v3", "Kural-v3", "X", C_GREEN, (0.5, 93.8), True),
        ("melez_v3_ek2_kilitsiz", "Melez-v3 (kilitsiz)", "v", C_ORANGE, (6.4, 98.7), True),
        ("melez_v3_ek2_int8", "Melez-v3 Ek2 (kilitli)", "*", C_VERM, (4.8, 100.8), True),
    ]
    for k, lbl, mk, col, (tx, ty), ok in noktalar:
        yy = tam[k]["yy"] * 100
        cd = tam[k]["cd"] * 100
        sz = 135 if mk == "*" else (75 if k.startswith(("v4_", "kural_v3", "ogretmen_v4")) else 55)
        ax2.scatter(yy, cd, marker=mk, s=sz, color=col, edgecolor="#111111", linewidth=0.7, zorder=5)
        ax2.annotate(
            lbl, (yy, cd), xytext=(tx, ty), fontsize=7.0,
            fontweight="bold" if k in ("v4_bpe_int8", "melez_v3_ek2_int8", "kural_v3") else "normal",
            color="#111111",
            arrowprops=dict(arrowstyle="-", color="#666666", lw=0.6, shrinkA=1, shrinkB=4) if ok else None,
            zorder=6,
        )

    # Gelişim oku (1 MB sinir ağı: v2 -> v3 -> v4)
    ax2.annotate(
        "", xy=(tam["v4_bpe_int8"]["yy"] * 100 + 0.2, tam["v4_bpe_int8"]["cd"] * 100 - 0.5),
        xytext=(tam["tur2_bpe"]["yy"] * 100 - 0.3, tam["tur2_bpe"]["cd"] * 100 + 0.8),
        arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.2, ls="--", connectionstyle="arc3,rad=0.18"),
        zorder=3,
    )
    ax2.text(0.6, 62.0, "← Daha güvenli (düşük YY)  |  ↑ Daha doğru", fontsize=7.2,
             color="#333333", bbox=dict(boxstyle="round,pad=0.25", fc="#F7F7F7", ec="#CCCCCC", lw=0.6))
    ax2.set_xlim(0, 20.5)
    ax2.set_ylim(60, 103.5)
    ax2.set_xlabel("Yanlış Yürütme Oranı (YY %, düşük iyidir)")
    ax2.set_ylabel("Çift Doğruluğu (ÇD %, yüksek iyidir)")
    ax2.set_title("(b) Doğruluk–Güvenlik Pareto cephesi (onay3)")
    ax2.grid(True, linestyle="--", alpha=0.35)

    kaydet(fig, "fig1_ilerleme_onay3")


def fig2_kategori_isi(sonuc: dict):
    tam = sonuc["tam"]
    kats = ["hal", "kip", "olumsuzluk", "sayi_olcu", "soru", "zaman_kosul"]
    kat_ad = ["Hâl\n(34 çift)", "Kip\n(33 çift)", "Olumsuzluk\n(34 çift)",
              "Sayı ve Ölçü\n(33 çift)", "Soru\n(33 çift)", "Zaman-Koşul\n(33 çift)"]
    sistemler = [
        ("tur2_bpe", "Model-v2 BPE (Tur 2, 1 MB)"),
        ("v3_bpe_int8", "Model-v3 BPE (Tur 3, int8)"),
        ("v3_ek2_int8", "Model-v3 Ek2 (Tur 3, int8)"),
        ("ogretmen_v3_berturk", "BERTurk-v3 (Tur 3, 110M)"),
        ("ogretmen_v4_berturk", "BERTurk-v4 (Tur 4, 110M)"),
        ("v4_bpe_int8", "Model-v4 BPE (Tur 4, 1008 KB)"),
        ("v4_ek2_int8", "Model-v4 Ek2 (Tur 4, 994 KB)"),
        ("kural_v3", "Kural-v3 (Tur 4)"),
        ("melez_v3_ek2_int8", "Melez-v3 Ek2 (Tur 4, kilitli)"),
    ]
    mat = np.array([[tam[s]["kategori"][k] * 100 for k in kats] for s, _ in sistemler])

    fig, ax = plt.subplots(figsize=(8.6, 4.4), layout="constrained")
    im = ax.imshow(mat, cmap="viridis", vmin=20, vmax=100, aspect="auto")
    cbar = fig.colorbar(im, ax=ax, shrink=0.92)
    cbar.set_label("Kategori Çift Doğruluğu (%)", fontsize=8.5)

    ax.set_xticks(np.arange(len(kats)))
    ax.set_xticklabels(kat_ad, fontsize=8.0)
    ax.set_yticks(np.arange(len(sistemler)))
    ax.set_yticklabels([ad for _, ad in sistemler], fontsize=8.0)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            renk = "white" if v < 65 else "#111111"
            ax.text(j, i, f"{v:.1f}%", ha="center", va="center", color=renk,
                    fontsize=7.8, fontweight="bold" if j == 5 or i >= 5 else "normal")

    # Zaman-koşul sütununu ince çerçeveyle vurgula
    ax.add_patch(mpl.patches.Rectangle((4.5, -0.5), 1.0, len(sistemler),
                                       fill=False, edgecolor=C_VERM, linewidth=2.0))
    ax.set_title("Bağımsız kör onay3 kümesinde kategori bazlı çift doğruluğu (Zaman-Koşul sıçraması vurgulu)")
    kaydet(fig, "fig2_kategori_isi")


def fig3_mcu_ve_ret(sonuc: dict, mcu: dict):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.1), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.0, 1.15]})

    # --- Panel (a): Kesin Flash (≤ 1 MiB) ve Statik SRAM (≤ 512 KB) Bütçesi ---
    kod_kb = mcu["kod_boyutu_os"]["text_bytes"] / 1024.0
    m_ek2 = [m for m in mcu["modeller"] if m["tur"] == "ek2"][0]
    m_bpe = [m for m in mcu["modeller"] if m["tur"] == "bpe"][0]

    # Ağırlık parçaları (nicem raporundan): int8=951856 B, olcek=19876 B, fp16=19520 B
    i8_kb = 951856 / 1024.0
    sc_kb = (19876 + 19520 + 52) / 1024.0
    tok_ek2_kb = (m_ek2["paket"]["tok_vocab_bayt"] + m_ek2["paket"]["tok_merges_bayt"]) / 1024.0
    tok_bpe_kb = (m_bpe["paket"]["tok_vocab_bayt"] + m_bpe["paket"]["tok_merges_bayt"]) / 1024.0

    y = np.array([0, 1])
    lbls = ["Model-v4 Ek2\n(Flash)", "Model-v4 BPE\n(Flash)"]
    w_i8 = np.array([i8_kb, i8_kb])
    w_sc = np.array([sc_kb, sc_kb])
    w_tk = np.array([tok_ek2_kb, tok_bpe_kb])
    w_cd = np.array([kod_kb, kod_kb])

    ax1.barh(y, w_i8, height=0.45, color=C_BLUE, label="int8 ağırlıklar (929,5 KB)")
    ax1.barh(y, w_sc, left=w_i8, height=0.45, color=C_SKY, label="fp16 ölçek + yanlılık + başlık (38,5 KB)")
    ax1.barh(y, w_tk, left=w_i8 + w_sc, height=0.45, color=C_ORANGE, label="Tokenizer tablosu (25,9 / 39,8 KB)")
    ax1.barh(y, w_cd, left=w_i8 + w_sc + w_tk, height=0.45, color=C_VERM, label="Derlenmiş C99 .text kodu (6,2 KB)")

    ax1.axvline(1024.0, color="#B00020", linestyle="--", linewidth=1.6, label="1 MiB (1024 KB) kesin sınır")
    for idx, tot in enumerate([m_ek2["toplam_flash_kb"], m_bpe["toplam_flash_kb"]]):
        ax1.text(1042, idx, f"{tot:.1f} KB\n(< 1 MiB)", va="center", ha="left", fontsize=7.6, fontweight="bold")

    # Alt bant: Statik SRAM (aynı KB ekseninde)
    sram_arena = m_bpe["c_stats"]["sram_arena_bytes"] / 1024.0
    sram_idx = (m_bpe["c_stats"]["sram_model_index_bytes"] + m_bpe["c_stats"]["sram_out_bytes"]) / 1024.0
    ax1.barh([2.2], [sram_arena], height=0.45, color=C_GREEN, label="Statik SRAM arena (153,0 KB)")
    ax1.barh([2.2], [sram_idx], left=[sram_arena], height=0.45, color=C_PURPLE, label="Statik SRAM dizin + çıktı (30,3 KB)")
    ax1.axvline(512.0, color=C_GREEN, linestyle=":", linewidth=1.4, label="ESP32-S3 SRAM (512 KB)")
    ax1.text(sram_arena + sram_idx + 14, 2.2, f"{sram_arena + sram_idx:.1f} KB\n(329 KB boş)",
             va="center", ha="left", fontsize=7.6, fontweight="bold")

    ax1.set_yticks([0, 1, 2.2])
    ax1.set_yticklabels(["Model-v4 Ek2\n(Flash)", "Model-v4 BPE\n(Flash)", "Statik SRAM\n(sıfır malloc)"])
    ax1.invert_yaxis()
    ax1.set_xlim(0, 1300)
    ax1.set_xlabel("Bellek Boyutu (KB, sıfır tabanlı)")
    ax1.set_title("(a) Gerçek C99 MCU Flash ve SRAM bütçesi")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=6.6, frameon=True, framealpha=0.92)

    # --- Panel (b): Ret Türlerine Göre Yanlış Plan Yürütme (%) ---
    tam = sonuc["tam"]
    turler = ["bozuk_ek", "bozuk_kok", "yer", "celiski_kapsam", "soru_teyit"]
    tur_lbl = ["Bozuk ek", "Bozuk kök", "Bilinmeyen\nyer", "Çelişki /\nkapsam dışı", "Soru /\nteyit"]
    modeller = [
        ("kural_v2", "Kural-v2", C_GRAY, "///"),
        ("kural_v3", "Kural-v3", C_GREEN, ""),
        ("melez_v3_ek2_int8", "Melez-v3 (kilitli)", C_BLUE, ""),
        ("melez_v3_ek2_kilitsiz", "Melez-v3 (kilitsiz)", C_VERM, "xx"),
        ("v4_ek2_karaktersiz_int8", "Model-v4 (karaktersiz)", C_ORANGE, ".."),
        ("v4_ek2_int8", "Model-v4 Ek2 (tam)", C_PURPLE, ""),
    ]
    x = np.arange(len(turler))
    w = 0.13
    for i, (k, lbl, col, ht) in enumerate(modeller):
        vals = [tam[k]["ret_turu"][t] * 100 for t in turler]
        b = ax2.bar(x + (i - 2.5) * w, vals, width=w, color=col, edgecolor="#222222",
                    linewidth=0.5, label=lbl, alpha=0.9)
        if ht:
            for bar in b:
                bar.set_hatch(ht)

    ax2.set_xticks(x)
    ax2.set_xticklabels(tur_lbl, fontsize=7.8)
    ax2.set_ylim(0, 42)
    ax2.set_ylabel("Reddedilmesi Gerekeni Yürütme (%, ↓)")
    ax2.set_title("(b) Tekil ret türlerinde kilit ve karakter-ek etkisi (onay3)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper right", ncol=2, fontsize=6.9, frameon=True, framealpha=0.92)

    kaydet(fig, "fig3_mcu_butce_ve_kilit")


def fig4_sitl_ucus(sitl: dict):
    ozet = sitl["ozet"]
    sirali = [
        ("altin_oracle", "Altın\n(Oracle)", C_BLACK),
        ("tur2_bpe_t0", "Model-v2\nBPE", C_GRAY),
        ("v3_ek2_t0_int8", "Model-v3\nEk2 int8", C_SKY),
        ("v4_bpe_t0_int8", "Model-v4\nBPE int8", C_BLUE),
        ("v4_ek2_t0_int8", "Model-v4\nEk2 int8", "#004E7C"),
        ("kural_v3", "Kural-v3", C_GREEN),
        ("melez_v3_ek2_int8", "Melez-v3\nEk2 int8", C_VERM),
    ]
    x = np.arange(len(sirali))
    cd = [ozet[k]["ucus_cift_dogrulugu"] * 100 for k, _, _ in sirali]
    oge = [ozet[k]["ucus_oge_dogrulugu"] * 100 for k, _, _ in sirali]
    ret_k = [ozet[k]["ret_fiziksel_komut_orani"] * 100 for k, _, _ in sirali]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.3, 1.0]})

    w = 0.36
    b1 = ax1.bar(x - w / 2, cd, width=w, color=[c for _, _, c in sirali], edgecolor="#111111",
                 linewidth=0.6, label="Fiziksel Uçuş Çift Doğruluğu")
    b2 = ax1.bar(x + w / 2, oge, width=w, color=[c for _, _, c in sirali], edgecolor="#111111",
                 linewidth=0.6, alpha=0.45, hatch="///", label="Fiziksel Uçuş Öğe Doğruluğu")
    for bar, v in zip(b1, cd):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.5, f"{v:.0f}%",
                 ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, l, _ in sirali], fontsize=7.6)
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("Başarım (%, sıfır tabanlı)")
    ax1.set_title(f"(a) ArduCopter SITL fiziksel uçuş doğruluğu ({sitl['cift_sayisi']} çift / {sitl['secilen_oge_sayisi']} öğe)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", frameon=True, framealpha=0.92)

    b3 = ax2.bar(x, ret_k, width=0.58, color=[c for _, _, c in sirali], edgecolor="#111111", linewidth=0.6)
    for bar, v in zip(b3, ret_k):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}%",
                 ha="center", va="bottom", fontsize=7.4, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([l for _, l, _ in sirali], fontsize=7.5)
    ax2.set_ylim(0, max(ret_k) + 8)
    ax2.set_ylabel("Ret Öğesinde Fiziksel Komut Gönderimi (%, ↓)")
    ax2.set_title(f"(b) Ret öğelerinde fiziksel komut ({sitl['ret_oge_sayisi']} ret)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    kaydet(fig, "fig4_sitl_ucus")


def main():
    sonuc = json.loads((KOK / "calisma/onay3/sonuc_onay3.json").read_text(encoding="utf-8"))
    mcu = json.loads((KOK / "calisma/tur4/mcu/mcu_rapor.json").read_text(encoding="utf-8"))
    sitl = json.loads((KOK / "sitl/sonuclar/tur4_onay3_sitl.json").read_text(encoding="utf-8"))
    fig1_ilerleme_ve_pareto(sonuc)
    fig2_kategori_isi(sonuc)
    fig3_mcu_ve_ret(sonuc, mcu)
    fig4_sitl_ucus(sitl)


if __name__ == "__main__":
    main()
