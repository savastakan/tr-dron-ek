"""Pilot küme istatistikleri ve rastgele örnekler (rapor için).

Kullanım: python -m trdronek.istatistik veri/pilot > istatistik.md
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

from .uret import BOLUMLER, KATEGORILER


def oku(yol: Path) -> list:
    try:
        return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    except (OSError, json.JSONDecodeError) as h:
        raise SystemExit(f"okunamadı: {yol}: {h}") from h


def kisa(altin: dict) -> str:
    if altin["tip"] == "reddet":
        return f"REDDET({altin['neden']})"
    parca = []
    for a in altin["adimlar"]:
        arg = [f"{k}={v}" for k, v in a.items() if k != "eylem" and v is not None]
        parca.append(f"{a['eylem']}({', '.join(arg)})")
    return " → ".join(parca)


def main(dizin: Path) -> None:
    bol = {b: oku(dizin / f"{b}.jsonl") for b in BOLUMLER}
    ciftA = {b: [o for o in v if o["uye"] == "a"] for b, v in bol.items()}
    print("## Kategori başına çift sayısı (denetim çifti parantezde)\n")
    print("| Kategori | " + " | ".join(BOLUMLER) + " | Toplam |")
    print("|---|" + "---|" * (len(BOLUMLER) + 1))
    for k in KATEGORILER:
        hucre, top, topd = [], 0, 0
        for b in BOLUMLER:
            n = sum(o["kategori"] == k for o in ciftA[b])
            d = sum(o["kategori"] == k and o["denetim_cifti"] for o in ciftA[b])
            hucre.append(f"{n} ({d})")
            top += n
            topd += d
        print(f"| {k} | " + " | ".join(hucre) + f" | {top} ({topd}) |")
    tum = [o for b in BOLUMLER for o in ciftA[b]]
    print("| **Toplam** | " + " | ".join(str(len(ciftA[b])) for b in BOLUMLER) + f" | {len(tum)} |")

    print("\n## Benzersiz cümle, şablon, güvenlik-kritik oranı\n")
    print("| Bölüm | Öğe | Benzersiz cümle | Şablon | Kalıp | Kritik çift (tümü) | Kritik (denetim hariç) |")
    print("|---|---|---|---|---|---|---|")
    for b in BOLUMLER:
        ogeler = bol[b]
        sab = {o["sablon_id"] for o in ogeler}
        kal = {s.rsplit("-", 1)[0] for s in sab}
        a = ciftA[b]
        kr = sum(o["guvenlik_kritik"] for o in a)
        nd = [o for o in a if not o["denetim_cifti"]]
        krn = sum(o["guvenlik_kritik"] for o in nd)
        print(f"| {b} | {len(ogeler)} | {len({o['metin'] for o in ogeler})} | {len(sab)} | "
              f"{len(kal)} | {kr}/{len(a)} = {kr / len(a):.1%} | {krn}/{len(nd)} = {krn / len(nd):.1%} |")
    hepsi = [o for b in BOLUMLER for o in bol[b]]
    print(f"| toplam | {len(hepsi)} | {len({o['metin'] for o in hepsi})} | "
          f"{len({o['sablon_id'] for o in hepsi})} | | | |")

    print("\n## Kategori başına şablon sayısı (eğitim/geliştirme/test)\n")
    for k in KATEGORILER:
        s = [len({o["sablon_id"] for o in bol[b] if o["kategori"] == k}) for b in BOLUMLER]
        krt = [o for o in tum if o["kategori"] == k and not o["denetim_cifti"]]
        print(f"- {k}: {s[0]}/{s[1]}/{s[2]}; kritik oranı (denetim hariç) "
              f"{sum(o['guvenlik_kritik'] for o in krt) / len(krt):.1%}")

    print("\n## Diğer dağılımlar (bütün öğeler)\n")
    print("- zorluk:", dict(sorted(Counter(o["zorluk"] for o in hepsi).items())))
    print("- yazım:", dict(Counter(o["yazim"] for o in hepsi)))
    print("- fark türü (çift):", dict(Counter(o["fark_turu"] for o in tum)))
    print("- adım sayısı:", dict(sorted(Counter(len(o["altin"].get("adimlar", [])) for o in hepsi).items())),
          "(0 = REDDET)")
    eyl = Counter()
    for o in hepsi:
        if o["altin"]["tip"] == "reddet":
            eyl["REDDET:" + o["altin"]["neden"]] += 1
        else:
            eyl.update(a["eylem"] for a in o["altin"]["adimlar"])
    print("- eylem/ret dağılımı:", dict(eyl.most_common()))

    print("\n## Rastgele 40 örnek (tohum 1; kategori başına 6–7, üç bölümden)\n")
    rng = random.Random(1)
    print("| # | Bölüm | Şablon | Cümle | Altın |")
    print("|---|---|---|---|---|")
    i = 0
    for j, k in enumerate(KATEGORILER):
        aday = [o for o in hepsi if o["kategori"] == k]
        for o in rng.sample(aday, 7 if j < 4 else 6):
            i += 1
            print(f"| {i} | {o['bolum']} | {o['sablon_id']} | {o['metin']} | {kisa(o['altin'])} |")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "veri/pilot"))
