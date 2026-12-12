"""veri/egitim2: boyutlar, gidiş-dönüş, sızıntı yasağı, ayrıklık, bayt değişmezliği."""
# pyright: reportMissingImports=false
# ruff: noqa: I001
import hashlib
import logging
import sys
from collections import Counter
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from trdronek import cozucu, egitim2_rapor, sema, uret2, zor  # noqa: E402

E2 = KOK / "veri/egitim2"

# Görev boyunca değişmemesi gereken dosyalar (SHA-256 ilk 16 hane, görev başındaki değerler)
DEGISMEZ = {
    "veri/pilot/egitim.jsonl": "f56dfc11f11c51bb", "veri/pilot/gelistirme.jsonl": "0b637215012ae743",
    "veri/pilot/test.jsonl": "94bb2e2bc8a3135d", "veri/pilot/egitim_etiket.jsonl": "ae9a81c3bba70814",
    "veri/pilot/gelistirme_etiket.jsonl": "caa55d5a566ab4a8",
    "veri/zor/bozuk_ek.jsonl": "c032424024ca0e59", "veri/zor/gurultu.jsonl": "6b754efea612efd0",
    "veri/zor/kalip_ayrik.jsonl": "bcfdcac57fdea06e", "veri/zor/serbest.jsonl": "45b01e1c3759948a",
    "veri/zor/uzun.jsonl": "ddb64367aa8ce1a8", "veri/zor/yeni_sozcuk.jsonl": "931d7f6d3a4bd4e5",
}


@pytest.fixture(scope="module")
def veri():
    return {k: (uret2._oku(E2 / f"{k}.jsonl"), uret2._oku(E2 / f"{k}_etiket.jsonl"))
            for k in ("egitim", "gelistirme")}


def test_degismez_dosyalar():
    for yol, ozet in DEGISMEZ.items():
        assert hashlib.sha256((KOK / yol).read_bytes()).hexdigest()[:16] == ozet, yol


def test_yeniden_uretilebilir(veri):
    logging.disable(logging.WARNING)
    from zemberek import TurkishMorphology
    s = uret2.uret_hepsi(KOK, morf=TurkishMorphology.create_with_defaults())
    for k in ("egitim", "gelistirme"):
        assert s[k][0] == veri[k][0], k
        assert s[k][1] == veri[k][1], k


def _ciftler(ogeler):
    d = {}
    for o in ogeler:
        if o["cift_id"] != o["id"]:
            d.setdefault(o["cift_id"], {})[o["uye"]] = o
    return d


def test_boyutlar(veri):
    eg, ge = veri["egitim"][0], veri["gelistirme"][0]
    assert len(_ciftler(eg)) >= 15000
    assert sum(o["cift_id"] == o["id"] for o in eg) >= 3000
    assert len(_ciftler(ge)) >= 500
    assert sum(o["cift_id"] == o["id"] for o in ge) >= 200
    kaliplar = {o["sablon_id"].rsplit("-", 1)[0] for o in eg if o["cift_id"] != o["id"]}
    assert len(kaliplar) >= 90
    kat = Counter(next(iter(c.values()))["kategori"] for c in _ciftler(eg).values())
    assert set(kat) == set(uret2.KATEGORILER)
    hedef = {h for o in eg for h in uret2._hedefler(o)}
    assert len(hedef) >= 300


def test_sema_cift_ve_ret(veri):
    for k, (ogeler, _) in veri.items():
        for o in ogeler:
            sema.dogrula(o["altin"])
            assert o["yer_sozlugu"] and len(set(o["yer_sozlugu"])) == len(o["yer_sozlugu"])
            if o["altin"]["tip"] == "plan":
                for a in o["altin"]["adimlar"]:
                    if a.get("hedef"):
                        assert a["hedef"] in o["yer_sozlugu"], o["id"]
            if o["fark_turu"] == "sozlukte_yok":
                assert o["altin"] == sema.reddet("eksik_arguman")
                assert o["sozcukler"]["hedef"] not in o["yer_sozlugu"]
        for cid, c in _ciftler(ogeler).items():
            assert set(c) == {"a", "b"}, cid
            assert c["a"]["yer_sozlugu"] == c["b"]["yer_sozlugu"]
            assert (c["a"]["altin"] == c["b"]["altin"]) == c["a"]["denetim_cifti"], cid
        tek = [o for o in ogeler if o["cift_id"] == o["id"]]
        assert all(o["altin"]["tip"] == "reddet" and o["uye"] == "a" for o in tek)
        nedenler = {o["altin"]["neden"] for o in ogeler if o["altin"]["tip"] == "reddet"}
        assert nedenler == set(sema.NEDENLER), (k, nedenler)


@pytest.mark.parametrize("kume", ["egitim", "gelistirme"])
def test_gidis_donus(veri, kume):
    ogeler, etiketler = veri[kume]
    r = uret2.gidis_donus(ogeler, etiketler)
    assert r["basari"] == r["oge"] == len(ogeler), r["hatalar"][:5]
    for o, e in zip(ogeler, etiketler, strict=True):
        assert e["id"] == o["id"] and " ".join(e["sozcukler"]) == o["metin"]


def test_yeni_etiketler_var(veri):
    et = Counter(x for e in veri["egitim"][1] for x in e["etiketler"])
    assert et["2:hedef"] > 100 and et["2:mesafe_m"] > 100 and et["1:adet"] > 100
    assert any(c["donus_yonu"] == "saat_tersi" for e in veri["egitim"][1] for c in e["adim_siniflari"])


def test_sizinti_yok():
    r = egitim2_rapor.denetle(KOK)
    for k in ("egitim", "gelistirme"):
        for kume in uret2.test_dosyalari(KOK):
            assert r[k][kume] == {"birebir": 0, "normal": 0, "sayi_maskeli": 0, "ortak_yer_alan": 0}, (k, kume)
        assert not r[k]["metinde_test_yer_adi_bicimi"]
        assert not r[k]["yer_sozlugunde_test_yer_adi"]
        assert not r[k]["yasak_fiil"], r[k]["yasak_fiil"]
        assert not r[k]["kalip_ayrik_kalibi"]
    assert not r["egitim"]["gelistirme_fiili_egitimde"]
    assert r["gelistirme"]["pilot_kalibi_sayisi"] == 0
    assert set(r["egitim_gelistirme"].values()) == {0}, r["egitim_gelistirme"]


def test_gelistirme_ayrikligi(veri):
    eg, ge = veri["egitim"][0], veri["gelistirme"][0]
    assert not {h for o in eg for h in o["yer_sozlugu"]} & {h for o in ge for h in uret2._hedefler(o)}
    assert all(o["sablon_id"].startswith(("G2-", "R-")) for o in ge)
    kalip_ayrik = {k[0] for k in zor.YENI_KALIPLAR}
    assert not {o["sablon_id"].rsplit("-", 1)[0] for o in eg + ge} & kalip_ayrik


def test_yer_havuzu():
    assert len(set(uret2.YER_HAVUZU)) == len(uret2.YER_HAVUZU)
    assert set(uret2.INILEBILIR2) <= set(uret2.YER_HAVUZU)
    # çözücü her adı kendi çekimli biçiminden geri bulur
    for y in uret2.YER_HAVUZU:
        for h in ("yonelme", "ayrilma", "belirtme", "bulunma", "tamlayan"):
            assert cozucu.yalin(uret2.c.hal(y, h), uret2.YER_HAVUZU) == y, (y, h)
