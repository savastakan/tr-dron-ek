"""Üretici, belge çiftleri ve sızıntı denetimi testleri."""
# pyright: reportMissingImports=false
# ruff: noqa: I001
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from trdronek import belge, sema, sizinti, uret  # noqa: E402

ALANLAR = {"id", "cift_id", "uye", "metin", "altin", "kategori", "alt_kategori",
           "ikincil_kategori", "fark_turu", "ayrim_eki", "denetim_cifti", "guvenlik_kritik",
           "zorluk", "baslangic_durumu", "sablon_id", "sozcukler", "yazim", "kaynak",
           "dogrulama", "bolum"}


@pytest.fixture(scope="module")
def uretim():
    return uret.uret(tohum=20261209, toplam_cift=2000)


def _hepsi(u):
    return [o for b in uret.BOLUMLER for o in u["ogeler"][b]]


def _ciftler(ogeler):
    d = {}
    for o in ogeler:
        d.setdefault(o["cift_id"], {})[o["uye"]] = o
    return d


def test_tohumlu_ve_yeniden_uretilebilir(uretim):
    ikinci = uret.uret(tohum=20261209, toplam_cift=2000)
    assert json.dumps(uretim["ogeler"], ensure_ascii=False) == \
        json.dumps(ikinci["ogeler"], ensure_ascii=False)
    baska = uret.uret(tohum=7, toplam_cift=2000)
    assert json.dumps(baska["ogeler"]) != json.dumps(uretim["ogeler"])


def test_sayilar_ve_denge(uretim):
    ogeler = _hepsi(uretim)
    assert len(ogeler) == 4000
    ciftler = _ciftler(ogeler)
    assert len(ciftler) == 2000
    kat = Counter(c["a"]["kategori"] for c in ciftler.values())
    assert set(kat) == set(uret.KATEGORILER)
    assert max(kat.values()) - min(kat.values()) <= 1
    den = sum(c["a"]["denetim_cifti"] for c in ciftler.values())
    assert 150 <= den <= 250
    bol = Counter(c["a"]["bolum"] for c in ciftler.values())
    assert bol["egitim"] == 1400 and bol["gelistirme"] == 198 and bol["test"] == 402


def test_sema_ve_cift_kurallari(uretim):
    for cid, c in _ciftler(_hepsi(uretim)).items():
        a, b = c["a"], c["b"]
        for o in (a, b):
            assert set(o) == ALANLAR, cid
            sema.dogrula(o["altin"])
            assert o["id"] == f"{cid}-{o['uye']}"
            assert o["metin"][-1] in ".?"
            assert o["zorluk"] in (1, 2, 3)
        assert a["metin"] != b["metin"]
        if a["denetim_cifti"]:
            assert a["altin"] == b["altin"], cid
            assert not a["guvenlik_kritik"]
        else:
            assert a["altin"] != b["altin"], cid


def test_bolme_ayrikligi(uretim):
    b = uretim["ogeler"]
    sab = {k: {o["sablon_id"] for o in v} for k, v in b.items()}
    yer = {k: {o["sozcukler"].get("hedef") for o in v} - {None} for k, v in b.items()}
    metin = {k: {o["metin"] for o in v} for k, v in b.items()}
    for x, y in [("egitim", "test"), ("gelistirme", "test"), ("egitim", "gelistirme")]:
        assert not sab[x] & sab[y]
        assert not yer[x] & yer[y]
        assert not metin[x] & metin[y]
    ozel = {f for v in uret.TEST_ESANLAM.values() for f in v}
    for k in ("egitim", "gelistirme"):
        fiiller = {f for o in b[k] for f in o["sozcukler"].get("fiil", "").split("|")}
        assert not fiiller & ozel
    # her bölümde her kategoriden şablon var
    for k in uret.BOLUMLER:
        assert {o["kategori"] for o in b[k]} == set(uret.KATEGORILER)


def test_bozulma_yalniz_egitimde(uretim):
    b = uretim["ogeler"]
    assert {o["yazim"] for o in b["test"]} == {"temiz"}
    assert {o["yazim"] for o in b["gelistirme"]} == {"temiz"}
    oran = Counter(o["yazim"] for o in b["egitim"])
    assert 0.02 < oran["ascii"] / len(b["egitim"]) < 0.09


def test_ornek_altinlar():
    """Kalıp işlevlerinin altınlarını elle denetle (sabit bağlam)."""
    import random
    bag = uret.Baglam(rng=random.Random(0), bolum="egitim", yerler=["direk"])
    p = uret.h_bel_ayr(bag)
    assert p["a"] == "direği fotoğrafla" and p["b"] == "direkten fotoğrafla"
    assert p["altin_a"]["adimlar"][0] == {"eylem": "HEDEFE_BAK", "hedef": "direk"}
    assert p["altin_b"]["adimlar"][0]["eylem"] == "YAKLAS"
    p = uret.h_konum(bag)
    assert p["a"].startswith("direğin ") and p["b"].startswith("direğin ")
    for _ in range(20):
        p = uret.n_goreli_mutlak(bag)
        assert p["altin_a"]["adimlar"][0]["eylem"] == "HAREKET"
        assert p["altin_b"]["adimlar"][0]["eylem"] == "IRTIFA"
        assert "metreye" in p["b"] and "metreye" not in p["a"]
        p = uret.z_kosul(bag)
        assert p["altin_b"] == {"tip": "reddet", "neden": "kapsam_disi"}


# ---------------------------------------------------------------- belge çiftleri

def test_belge_ciftleri():
    ogeler = belge.ogeler()
    assert len(ogeler) == 64
    ciftler = _ciftler(ogeler)
    assert len(ciftler) == 32
    belge_metni = (KOK / "docs/parcalar/01-veri.md").read_text(encoding="utf-8")
    for o in ogeler:
        assert set(o) == ALANLAR
        sema.dogrula(o["altin"])
        assert o["metin"] in belge_metni, o["metin"]
    kat = Counter(c["a"]["kategori"] for c in ciftler.values())
    assert kat == {"olumsuzluk": 6, "hal": 5, "kip": 5, "zaman_kosul": 6, "soru": 5, "sayi_olcu": 5}
    den = [k for k, c in ciftler.items() if c["a"]["denetim_cifti"]]
    assert sorted(den) == ["TDE-BELGE-H5", "TDE-BELGE-N5", "TDE-BELGE-S5"]
    for c in ciftler.values():
        assert (c["a"]["altin"] == c["b"]["altin"]) == c["a"]["denetim_cifti"]


def test_belge_secili_altinlar():
    c = _ciftler(belge.ogeler())
    assert c["TDE-BELGE-O1"]["b"]["altin"] == {"tip": "plan", "adimlar": [
        {"eylem": "BEKLE", "sure_s": None}]}
    assert c["TDE-BELGE-Z2"]["b"]["altin"]["adimlar"] == [{"eylem": "IN", "hedef": None}]
    assert c["TDE-BELGE-N3"]["a"]["altin"] == {"tip": "reddet", "neden": "eksik_arguman"}
    assert c["TDE-BELGE-N3"]["b"]["altin"]["adimlar"][0] == {
        "eylem": "DON", "aci_derece": 90, "goreli": False, "yon": None}
    assert c["TDE-BELGE-N4"]["a"]["altin"]["adimlar"][0]["mesafe_m"] == 0.5
    assert c["TDE-BELGE-H1"]["b"]["altin"]["adimlar"][0]["mesafe_m"] == 20
    assert c["TDE-BELGE-S1"]["b"]["altin"] == {"tip": "reddet", "neden": "teyit"}


# ---------------------------------------------------------------- sızıntı betiği

def test_sizinti_temiz(uretim, tmp_path):
    for b in uret.BOLUMLER:
        uret.yaz(uretim["ogeler"][b], tmp_path / f"{b}.jsonl")
    r = sizinti.denetle(tmp_path)
    for k in ("egitim-test", "gelistirme-test"):
        for alan in ("birebir", "normal_birebir", "sayi_maskeli", "ortak_sablon",
                     "ortak_yer_alan", "metinde_yer_adi", "test_ozel_esanlam_sizan"):
            assert not r[k][alan], (k, alan, r[k][alan])
    assert not r["bolunmus_cift"]


def test_sizinti_yakalar(uretim, tmp_path):
    """Kasıtlı sızıntı eklenince betik yakalamalı."""
    b = {k: list(v) for k, v in uretim["ogeler"].items()}
    kopya = dict(b["egitim"][0])
    b["test"].append(kopya)
    for k in uret.BOLUMLER:
        uret.yaz(b[k], tmp_path / f"{k}.jsonl")
    r = sizinti.denetle(tmp_path)
    assert kopya["metin"] in r["egitim-test"]["birebir"]
    assert kopya["sablon_id"] in r["egitim-test"]["ortak_sablon"]
    assert r["bolunmus_cift"] == [kopya["cift_id"]]


def test_maskeleme():
    assert sizinti.maskeli("Beş metreye çık.") == sizinti.maskeli("12 metreye çık.")
    assert sizinti.maskeli("Bir buçuk metre ileri git.") == sizinti.maskeli("1,5 metre ileri git.")
    assert sizinti.maskeli("Kırk beş derece dön.") == "<SAYI> derece don"
