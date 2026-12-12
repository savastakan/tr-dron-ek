"""Tarama sonuçlarından en iyi yapılandırmayı seçer (yalnız geliştirme kümesi).

Ölçüt: SWA modelinin eşiksiz geliştirme çift doğruluğu; eşitlikte düşük yanlış yürütme.
Kullanım: .venv/bin/python egitim/tarama_sec.py calisma/tur2/tarama bpe   -> "lr donem" yazar
"""
import json
import sys
from pathlib import Path


def sec(dizin, tur):
    adaylar = []
    for g in sorted(Path(dizin).glob(f"{tur}_lr*_d*/gunluk.json")):
        try:
            d = json.loads(g.read_text())
        except (OSError, json.JSONDecodeError) as e:
            print(f"# atlandı {g}: {e}", file=sys.stderr)
            continue
        m = d["dev_swa"]
        adaylar.append(((m["cift_dogrulugu"], -m["yanlis_yurutme"]), d["ayar"]["lr"], d["ayar"]["donem"], g.parent.name))
    if not adaylar:
        raise SystemExit(f"tarama sonucu yok: {dizin} {tur}")
    adaylar.sort(reverse=True)
    for a in adaylar:
        print(f"# {a[3]} cd={a[0][0]:.4f} yy={-a[0][1]:.4f}", file=sys.stderr)
    return adaylar[0][1], adaylar[0][2]


if __name__ == "__main__":
    lr, donem = sec(sys.argv[1], sys.argv[2])
    print(lr, donem)
