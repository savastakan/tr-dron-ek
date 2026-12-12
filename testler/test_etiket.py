"""Sözcük etiketleri ve çözücü (gidiş-dönüş) testleri."""
# pyright: reportMissingImports=false
# ruff: noqa: I001
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from trdronek import cozucu, etiket, sema, uret  # noqa: E402

PILOT = KOK / "veri/pilot"


@pytest.fixture(scope="module")
def kayit():
    return etiket.kayitlar(PILOT)


def test_dosyalar_guncel(kayit):
    for bolum in ("egitim", "gelistirme"):
        assert etiket.oku(PILOT / f"{bolum}_etiket.jsonl") == kayit[bolum]


@pytest.mark.parametrize("bolum", ["egitim", "gelistirme"])
def test_gidis_donus_tum_ogeler(kayit, bolum):
    ogeler = etiket.oku(PILOT / f"{bolum}.jsonl")
    altin = {o["id"]: o["altin"] for o in ogeler}
    r = etiket.gidis_donus(kayit[bolum], altin, uret.YERLER)
    assert r["oge"] == len(ogeler) and r["basari"] == len(ogeler), r["hatalar"][:5]


@pytest.mark.parametrize("bolum", ["egitim", "gelistirme"])
def test_sozcukler_cumleyi_degistirmez(kayit, bolum):
    ogeler = {o["id"]: o for o in etiket.oku(PILOT / f"{bolum}.jsonl")}
    for k in kayit[bolum]:
        assert " ".join(k["sozcukler"]) == ogeler[k["id"]]["metin"]
        assert len(k["sozcukler"]) == len(k["etiketler"])
        assert set(k) == {"id", "sozcukler", "etiketler", "adim_siniflari"}


def test_varsayilanlar_sema_ile_ayni():
    for e, alanlar in sema.EYLEMLER.items():
        beklenen = {a: (cozucu.ZORUNLU if v is sema.ZORUNLU else v) for a, v in alanlar.items()}
        assert cozucu.VARSAYILAN[e] == beklenen, e
    assert set(cozucu.VARSAYILAN) == set(sema.EYLEMLER)


def test_ornek_etiketler(kayit):
    k = {x["id"]: x for x in kayit["egitim"]}
    # elle bakılmış örnekler: çok sözcüklü sayı ve birim
    for x in kayit["egitim"]:
        if x["sozcukler"][:3] == ["İki", "yüz", "yetmiş"] or x["sozcukler"][:2] == ["Yüz", "otuz"]:
            assert x["etiketler"][:2] in (["1:aci_derece", "1:aci_derece"], ["O", "O"])
    assert any("1:mesafe_m.birim" in x["etiketler"] for x in k.values())


# ---------------------------------------------------------- çözücünün parçaları (elle)

@pytest.mark.parametrize("sozcukler,beklenen", [
    (["beş"], 5), (["on", "beş"], 15), (["iki", "yüz", "yetmiş"], 270), (["yüz", "otuz", "beş"], 135),
    (["bir", "buçuk"], 1.5), (["yarım"], 0.5), (["1,5"], 1.5), (["25"], 25), (["kirk", "bes"], 45),
    (["on", "buçuk"], 10.5), (["altmış."], 60),
])
def test_sayi_oku(sozcukler, beklenen):
    assert cozucu.sayi_oku(sozcukler) == beklenen


@pytest.mark.parametrize("sozcuk,beklenen", [
    ("Direğe", "direk"), ("ağacın", "ağaç"), ("agaca", "ağaç"), ("otoparka", "otopark"),
    ("parktan", "park"), ("kulübeye", "kulübe"), ("Kayığı", "kayık"), ("vince", "vinç"),
    ("terminale.", "terminal"), ("ırmağa", "ırmak"), ("Irmaktan", "ırmak"),
])
def test_yalin(sozcuk, beklenen):
    assert cozucu.yalin(sozcuk, uret.YERLER + ["direk", "ağaç"]) == beklenen


def test_yalin_sozlukte_yok():
    with pytest.raises(cozucu.CozumHatasi):
        cozucu.yalin("barajdan", uret.YERLER)


def test_coz_elle():
    s = cozucu.adim_siniflari({"tip": "plan", "adimlar": [sema.adim("HAREKET", yon="asagi", mesafe_m=0.5)]})
    p = cozucu.coz(["Elli", "santim", "alçal."], ["1:mesafe_m", "1:mesafe_m.birim", "O"], s, [])
    assert p == {"tip": "plan", "adimlar": [{"eylem": "HAREKET", "yon": "asagi", "mesafe_m": 0.5}]}
    s = cozucu.adim_siniflari(sema.plan(sema.adim("UZAKLAS", hedef="bina")))
    p = cozucu.coz(["Binadan", "uzaklaş."], ["1:hedef", "O"], s, ["bina"])
    assert p == sema.plan(sema.adim("UZAKLAS", hedef="bina", mesafe_m=20))
    s = cozucu.adim_siniflari(sema.reddet("soru"))
    assert cozucu.coz(["İniyor", "musun?"], ["O", "O"], s, []) == sema.reddet("soru")
    s = cozucu.adim_siniflari(sema.plan(sema.adim("DON", aci_derece=90, goreli=False)))
    assert cozucu.coz(["Doksan", "dereceye", "dön."], ["1:aci_derece", "1:aci_derece.birim", "O"],
                      s, []) == sema.plan(sema.adim("DON", aci_derece=90, goreli=False))
    with pytest.raises(cozucu.CozumHatasi):  # HAREKET mesafesi etiketlenmemiş
        cozucu.coz(["Beş", "metre", "çık."], ["O", "O", "O"],
                   [{"eylem": "HAREKET", "yon": "yukari", "goreli": None, "donus_yonu": None,
                     "neden": None}], [])
