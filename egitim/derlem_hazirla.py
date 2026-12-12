"""Wikipedia tr (20231101) -> küçük harfli, ön-belirteçlenmiş satırlar.

Çıktı: veri/derlem/wiki_on.txt (satır başına bir paragraf, ön-belirteçler boşlukla ayrık)
       veri/derlem/pilot_egitim_on.txt (pilot eğitim cümleleri; etiket yok)
       veri/derlem/derlem_bilgi.json
Kullanım: PYTHONPATH=src .venv/bin/python egitim/derlem_hazirla.py
"""
import json
import time
from multiprocessing import Pool
from pathlib import Path

import pyarrow.parquet as pq

from trdronek.model.metin import cumle_on_belirtecleri

KOK = Path(__file__).resolve().parents[1]
D = KOK / "veri" / "derlem"
EN_AZ_SOZCUK = 4


def isle(metin):
    out = []
    for p in metin.split("\n"):
        s = p.split()
        if len(s) < EN_AZ_SOZCUK:
            continue
        on, _ = cumle_on_belirtecleri(s)
        out.append(" ".join(on))
    return out


def main():
    try:
        calistir()
    except OSError as e:
        raise SystemExit(f"derlem hazırlanamadı: {e}") from e


def calistir():
    t0 = time.time()
    dosyalar = sorted((D / "wikipedia" / "20231101.tr").glob("*.parquet"))
    if not dosyalar:
        raise SystemExit("Wikipedia parquet dosyaları yok: önce indirin")
    madde = sozcuk = karakter = satir = 0
    with open(D / "wiki_on.txt", "w", encoding="utf-8") as f, Pool(4) as havuz:
        for yol in dosyalar:
            metinler = pq.read_table(yol, columns=["text"]).column("text").to_pylist()
            madde += len(metinler)
            karakter += sum(len(m) for m in metinler)
            for satirlar in havuz.imap(isle, metinler, chunksize=256):
                for s in satirlar:
                    f.write(s + "\n")
                    satir += 1
                    sozcuk += s.count(" ") + 1
    with open(KOK / "veri/pilot/egitim.jsonl", encoding="utf-8") as g:
        pilot = [json.loads(x)["metin"] for x in g]
    with open(D / "pilot_egitim_on.txt", "w", encoding="utf-8") as f:
        for m in pilot:
            f.write(" ".join(cumle_on_belirtecleri(m.split(" "))[0]) + "\n")
    bilgi = {"kaynak": "wikimedia/wikipedia 20231101.tr", "lisans": "CC BY-SA 3.0, GFDL (HF etiketleri)",
             "madde": madde, "ham_karakter": karakter, "satir": satir, "on_belirtec": sozcuk,
             "pilot_egitim_cumle": len(pilot), "sure_s": round(time.time() - t0, 1)}
    (D / "derlem_bilgi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1))
    print(bilgi)


if __name__ == "__main__":
    main()
