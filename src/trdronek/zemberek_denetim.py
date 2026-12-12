"""Üretilen her sözcüğü Zemberek (zemberek-python) çözümleyicisinden geçirir.

Kullanım: python -m trdronek.zemberek_denetim veri/pilot
Yalnız yazımı temiz öğeler denetlenir (ascii ve hata öğeleri bilerek bozuk).
Çıktı: çözümlenemeyen sözcükler ve örnek cümleleri (zemberek.json).
"""
import json
import logging
import re
import sys
from collections import defaultdict
from pathlib import Path


def sozcukler(metin: str) -> list:
    m = metin.replace("İ", "i").replace("I", "ı").lower()
    return list(re.findall(r"[^\W\d_]+", m))


def denetle(dizin: Path) -> dict:
    logging.disable(logging.WARNING)
    from zemberek import TurkishMorphology  # pyright: ignore[reportMissingImports]

    morf = TurkishMorphology.create_with_defaults()
    ornek = defaultdict(list)
    for yol in sorted(dizin.glob("*.jsonl")):
        try:
            ogeler = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines()]
        except (OSError, json.JSONDecodeError) as h:
            raise SystemExit(f"okunamadı: {yol}: {h}") from h
        for o in ogeler:
            if o["yazim"] != "temiz":
                continue
            for t in sozcukler(o["metin"]):
                if len(ornek[t]) < 3:
                    ornek[t].append(o["metin"])
    cozulemeyen = {}
    for t in sorted(ornek):
        if not morf.analyze(t).analysis_results:
            cozulemeyen[t] = ornek[t]
    return {"benzersiz_sozcuk": len(ornek), "cozulemeyen_sayi": len(cozulemeyen),
            "cozulemeyen": cozulemeyen}


if __name__ == "__main__":
    dizin = Path(sys.argv[1] if len(sys.argv) > 1 else "veri/pilot")
    r = denetle(dizin)
    (dizin / "zemberek.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])
