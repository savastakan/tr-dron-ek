"""Ön eğitim derlemini her tokenizer için uint16 diziye çevirir (satırlar arasında [SEP]).

Girdi : veri/derlem/wiki_on.txt + pilot_egitim_on.txt (x TEKRAR; etiketsiz eğitim cümleleri)
Çıktı : veri/derlem/onegitim_<tur>.npy
Kullanım: PYTHONPATH=src .venv/bin/python egitim/onegitim_veri.py bpe|ek
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from trdronek.model.tokenizer import SEP, yukle

KOK = Path(__file__).resolve().parents[1]
D = KOK / "veri" / "derlem"
TEKRAR = 20
_tok = None


def _bas(tur):
    global _tok
    _tok = yukle(tur, D)


def _kodla(satirlar):
    if _tok is None:
        raise RuntimeError("tokenizer yüklenmedi")
    out = []
    for s in satirlar:
        ids, _ = _tok.encode_on(s.split())
        out.extend(ids)
        out.append(SEP)
    return np.asarray(out, dtype=np.uint16)


def _parcalar():
    with open(D / "wiki_on.txt", encoding="utf-8") as f:
        buf = []
        for s in f:
            buf.append(s)
            if len(buf) == 20000:
                yield buf
                buf = []
        if buf:
            yield buf
    with open(D / "pilot_egitim_on.txt", encoding="utf-8") as f:
        pilot = f.readlines()
    for _ in range(TEKRAR):
        yield pilot


def main(tur):
    t0 = time.time()
    with Pool(4, initializer=_bas, initargs=(tur,)) as h:
        dizi = np.concatenate(list(h.imap(_kodla, _parcalar())))
    np.save(D / f"onegitim_{tur}.npy", dizi)
    print(tur, "token", len(dizi), "süre", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, IndexError) as e:
        raise SystemExit(f"kullanım: onegitim_veri.py bpe|ek ({e})") from e
