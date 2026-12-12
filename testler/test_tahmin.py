"""egitim/tahmin.py doğrulaması: CPU'da yeniden üretilen tahminler GPU'da yazılmış dosyalarla aynı mı.

Çalıştır: .venv/bin/python -m pytest -q testler/test_tahmin.py
Altı ana koşu × (serbest, pilot test) × (eşiksiz, eşikli); `tahmin` alanı öğe öğe karşılaştırılır.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "egitim"))
sys.path.insert(0, str(KOK / "src"))

import tahmin as T  # noqa: E402

KOSULAR = ["bpe_t0", "bpe_t1", "bpe_t2", "ek2_t0", "ek2_t1", "ek2_t2"]
KUMELER = {
    "serbest": ("veri/zor/serbest.jsonl", "veri/zor/serbest_yerler.txt"),
    "pilot_test": ("veri/pilot/test.jsonl", "src/trdronek/taban/yerler_pilot.txt"),
}


def _oku(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def karsilastir(kosu, kume):
    """Döner: {eşiksiz: farklı öğe sayısı, eşikli: ..., n: öğe, farklar: [...]}."""
    girdi, yer = KUMELER[kume]
    ogeler = _oku(KOK / girdi)
    t, te, _ = T.tahmin_et(KOK / "calisma/tur2" / kosu, ogeler, T.yerler_oku(KOK / yer))
    sonuc = {"n": len(ogeler), "farklar": []}
    for tur, yeni, ek in (("esiksiz", t, ""), ("esikli", te, "_esikli")):
        eski = {x["id"]: x["tahmin"] for x in _oku(KOK / "calisma/tur2" / kosu / f"tahmin_{kume}{ek}.jsonl")}
        assert [x["id"] for x in yeni] == [o["id"] for o in ogeler]
        fark = [x["id"] for x in yeni if x["tahmin"] != eski[x["id"]]]
        sonuc[tur] = len(fark)
        sonuc["farklar"] += [(tur, i) for i in fark]
    return sonuc


@pytest.mark.parametrize("kume", list(KUMELER))
@pytest.mark.parametrize("kosu", KOSULAR)
def test_cpu_tahmini_kayitli_dosyayla_ayni(kosu, kume):
    s = karsilastir(kosu, kume)
    assert s["esiksiz"] == 0 and s["esikli"] == 0, s["farklar"][:5]


def test_dondurulmus_dosyalar_degismedi():
    satirlar = (KOK / "docs/onay/dondurma.sha256").read_text().split("\n")
    for s in filter(None, satirlar):
        ozet, yol = s.split(maxsplit=1)
        assert hashlib.sha256((KOK / yol).read_bytes()).hexdigest() == ozet, yol


def test_komut_satiri(tmp_path):
    girdi = tmp_path / "g.jsonl"
    girdi.write_text(json.dumps({"id": "x1", "metin": "Kuleye yaklaş."}, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    yer = tmp_path / "y.txt"
    yer.write_text("kule\n", encoding="utf-8")
    T.main(["--kosu", str(KOK / "calisma/tur2/ek2_t0"), "--girdi", str(girdi), "--yer", str(yer),
            "--cikti", str(tmp_path / "c"), "--ad", "deneme"])
    for ek in ("", "_esikli"):
        satir = _oku(tmp_path / "c" / f"tahmin_deneme{ek}.jsonl")
        assert len(satir) == 1 and satir[0]["id"] == "x1"
        assert set(satir[0]) == {"id", "tahmin", "guven", "cozum"}
    with pytest.raises(ValueError):
        bozuk = tmp_path / "b.jsonl"
        bozuk.write_text('{"id": "x"}\n', encoding="utf-8")
        T.main(["--kosu", str(KOK / "calisma/tur2/ek2_t0"), "--girdi", str(bozuk), "--yer", str(yer),
                "--cikti", str(tmp_path / "c")])
