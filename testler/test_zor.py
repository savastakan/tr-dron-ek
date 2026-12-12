"""A3a zor test kümeleri: yeni çekim biçimleri, küme boyutları, sızıntı, gürültü ve bozuk ek kuralları."""
# pyright: reportMissingImports=false
# ruff: noqa: I001
import logging
import sys
from collections import Counter
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from trdronek import cekim as c, sema, sizinti, uret, zor  # noqa: E402

PILOT = KOK / "veri/pilot"
ZOR = KOK / "veri/zor"
KUMELER = ("kalip_ayrik", "gurultu", "bozuk_ek", "uzun", "yeni_sozcuk")


# ---------------------------------------------------------- yeni çekim biçimleri (elle yazıldı)

def test_yeni_cekim_bicimleri():
    assert c.mastar("in") == "inmek" and c.mastar("kalk") == "kalkmak"
    assert c.isim_fiil("in", ek="(y)I") == "inmeyi"
    assert c.isim_fiil("kalk", ek="(y)I") == "kalkmayı"
    assert c.isim_fiil("in", ek="(y)A") == "inmeye"
    assert c.isim_fiil("in", True, "(y)A") == "inmemeye"
    assert c.isim_fiil("in", ek="n") == "inmen"
    assert c.isim_fiil("in", True, "n") == "inmemen"
    assert c.isim_fiil("kalk", ek="nI") == "kalkmanı"
    assert c.isim_fiil("kalk", True, "nI") == "kalkmamanı"
    assert c.isim_fiil("in", ek="sI") == "inmesi"
    assert c.isim_fiil("dön", True, "sI") == "dönmemesi"
    assert c.digi("var") == "vardığında"
    assert c.digi("in") == "indiğinde"
    assert c.digi("kalk") == "kalktığında"
    assert c.digi("art", "") == "arttığı"
    assert c.digi("azal", "") == "azaldığı"
    assert c.digi("git") == "gittiğinde"
    assert c.dilek_biz("in") == "insek" and c.dilek_biz("in", True) == "inmesek"
    assert c.gelecek("in") == "ineceksin" and c.gelecek("git") == "gideceksin"
    assert c.gelecek("kalk") == "kalkacaksın" and c.gelecek("in", "o") == "inecek"
    assert c.soru(c.gelecek("in", "o"), "sen") == "inecek misin"
    assert c.simdiki_biz("in") == "iniyoruz"
    assert c.soru(c.simdiki("in"), "biz") == "iniyor muyuz"
    assert c.soru(c.simdiki("kalk"), "biz") == "kalkıyor muyuz"
    assert c.emir_sana("in") == "insene" and c.emir_sana("kalk") == "kalksana"
    assert c.emir_sana("fotoğraf çek") == "fotoğraf çeksene"
    assert c.ar_maz("in") == "iner inmez" and c.ar_maz("kalk") == "kalkar kalkmaz"
    assert c.ar_maz("iniş yap") == "iniş yapar yapmaz"
    assert c.ip("yaklaş") == "yaklaşıp" and c.ip("uzaklaş") == "uzaklaşıp"
    assert c.ip("bekle") == "bekleyip" and c.ip("git") == "gidip"
    assert c.simdiki(c.olumsuz("in")) == "inmiyor"
    assert c.soru(c.simdiki(c.olumsuz("dön")), "sen") == "dönmüyor musun"
    assert c.hal("dron", "tamlayan") == "dronun"
    assert c.hal("araç", "tamlayan") == "aracın"
    assert c.hal("hava aracı", "tamlayan") == "hava aracının"
    assert c.hal(c.iyelik3("çevre"), "yonelme", iyelikli=True) == "çevresine"
    assert c.hal(c.iyelik3("çevre"), "ayrilma", iyelikli=True) == "çevresinden"


def test_et_birlesik_fiiller():
    assert c.genis_zaman("irtifa kaybet") == "irtifa kaybeder"
    assert c.ince("irtifa kaybet") == "irtifa kaybedince"
    assert c.simdiki("irtifa kaybet") == "irtifa kaybediyor"
    assert c.olumsuz("irtifa kaybet") == "irtifa kaybetme"
    assert c.genis_zaman("irtifa kazan") == "irtifa kazanır"


def test_yeni_yer_cekimleri():
    assert c.hal("barınak", "yonelme") == "barınağa"
    assert c.hal("çardak", "ayrilma") == "çardaktan"
    assert c.hal("samanlık", "belirtme") == "samanlığı"
    assert c.hal("göl", "yonelme") == "göle"
    assert c.hal("ova", "yonelme") == "ovaya"
    assert c.hal("kuyu", "belirtme") == "kuyuyu"
    assert c.hal("değirmen", "bulunma") == "değirmende"


# ---------------------------------------------------------- kümeler

@pytest.fixture(scope="module")
def morf():
    logging.disable(logging.WARNING)
    from zemberek import TurkishMorphology
    return TurkishMorphology.create_with_defaults()


@pytest.fixture(scope="module")
def kumeler():
    return {k: zor.oku(ZOR / f"{k}.jsonl") for k in KUMELER}


def _ciftler(ogeler):
    d = {}
    for o in ogeler:
        d.setdefault(o["cift_id"], {})[o["uye"]] = o
    return d


def test_yeniden_uretilebilir_ve_dosyalar_guncel(kumeler, morf):
    s = zor.uret_hepsi(PILOT, morf=morf)
    for k in KUMELER:
        assert s["kumeler"][k] == kumeler[k], k


def test_boyutlar_ve_kategoriler(kumeler):
    alt_sinir = {"kalip_ayrik": 300, "gurultu": 300, "uzun": 200, "yeni_sozcuk": 300}
    for k, n in alt_sinir.items():
        ciftler = _ciftler([o for o in kumeler[k] if o["fark_turu"] != "bozuk_kok"])
        assert len(ciftler) >= n, k
        kat = Counter(cf["a"]["kategori"] for cf in ciftler.values())
        assert set(kat) == set(zor.KATEGORILER), k
    assert len(kumeler["bozuk_ek"]) >= 200


def test_sema_ve_ciftler(kumeler):
    for k, ogeler in kumeler.items():
        for o in ogeler:
            sema.dogrula(o["altin"])
            assert o["bolum"] == k
        if k == "bozuk_ek":
            continue
        ciftli = [o for o in ogeler if o["fark_turu"] != "bozuk_kok"]  # bozuk_kok tek tek puanlanır
        for cid, cf in _ciftler(ciftli).items():
            assert set(cf) == {"a", "b"}, cid
            assert cf["a"]["metin"] != cf["b"]["metin"]
            assert (cf["a"]["altin"] == cf["b"]["altin"]) == cf["a"]["denetim_cifti"], cid


def test_kalip_ayrik_yeni_kaliplar(kumeler):
    pilot_kalip = {k.ad for k in uret.KALIPLAR}
    ogeler = kumeler["kalip_ayrik"]
    kaliplar = {o["sablon_id"].rsplit("-", 1)[0] for o in ogeler}
    assert not kaliplar & pilot_kalip
    assert all(x.startswith("ZK-") for x in kaliplar)
    say = Counter(next(k[1] for k in zor.YENI_KALIPLAR if k[0] == x) for x in kaliplar)
    assert all(say[k] >= 4 for k in zor.KATEGORILER), say
    # yalnız testte görülen pilot eşanlamlıları kullanılmamalı
    ozel = {f for v in uret.TEST_ESANLAM.values() for f in v}
    for o in ogeler:
        assert not set(o["sozcukler"].get("fiil", "").split("|")) & ozel, o["metin"]


def test_pilot_egitimle_sizinti_yok():
    for k in KUMELER:
        r = sizinti.denetle_kume(PILOT, ZOR / f"{k}.jsonl")
        for alan in ("birebir", "normal_birebir", "sayi_maskeli", "ortak_yer_alan",
                     "metinde_yer_adi", "kume_ici_tekrar"):
            assert not r[alan], (k, alan, r[alan])


def _fark(a, b):
    ta, tb = a.split(" "), b.split(" ")
    if len(ta) != len(tb):
        return None
    return [(x, y) for x, y in zip(ta, tb, strict=True) if x != y]


def _gurultu_ciftleri(ogeler):
    """Eski çift bağıyla (bozuk_kok öğeleri de) çiftleri kurar."""
    d = {}
    for o in ogeler:
        d.setdefault(o["sozcukler"].get("eski_cift", o["cift_id"]), {})[o["uye"]] = o
    return d


def test_gurultu_kok_bozuk_altin_kurali(kumeler):
    """Kullanıcı kararı: fiil kökü bozuksa REDDET(anlasilmadi), yer adı bozuksa
    REDDET(eksik_arguman); öğeler tek tek puanlanır."""
    hk = [o for o in kumeler["gurultu"] if o["yazim"] == "hata_kok"]
    assert len(hk) == 300
    for o in hk:
        s = o["sozcukler"]
        beklenen = "eksik_arguman" if s["bozuk_tur"] == "yer" else "anlasilmadi"
        assert o["altin"] == {"tip": "reddet", "neden": beklenen}
        assert o["fark_turu"] == "bozuk_kok" and o["denetim_cifti"] is False
        assert o["cift_id"] == o["id"] and s["es_oge"].startswith(s["eski_cift"])
        assert s["bozuk_bicim"] in o["metin"] and s["bozuk_sozcuk"] not in o["metin"].split(" ")
        if s["bozuk_tur"] == "yer":
            assert s["bozuk_kok"] == s["hedef"]
        else:
            assert s["bozuk_kok"] in s["fiil"].split("|")
    # öteki türlerde çift yapısı değişmedi
    assert all(o["cift_id"] != o["id"] for o in kumeler["gurultu"] if o["yazim"] != "hata_kok")


def test_gurultu_ayrim_eki_korunur(kumeler):
    pilot = {o["id"]: o for o in zor.oku(PILOT / "test.jsonl")}
    turler = Counter()
    for cf in _gurultu_ciftleri(kumeler["gurultu"]).values():
        a, b = cf["a"], cf["b"]
        tur = a["yazim"]
        turler[tur] += 1
        kaynak = a["sozcukler"]["kaynak_cift"]
        pa, pb = pilot[f"{kaynak}-a"], pilot[f"{kaynak}-b"]
        if tur != "hata_kok":
            assert a["altin"] == pa["altin"] and b["altin"] == pb["altin"]
        if tur in ("hata", "hata_kok"):
            # ayrım bölgesi (farklı sözcükler) kaynakla aynı kalmalı
            assert _fark(a["metin"], b["metin"]) == _fark(pa["metin"], pb["metin"])
            assert a["metin"] != pa["metin"]
        if tur == "soru_isaretsiz":
            assert "?" not in a["metin"] + b["metin"] and a["metin"][-1] != "."
    assert set(turler) == {"ascii", "hata", "hata_kok", "soru_isaretsiz", "kucuk_noktasiz",
                           "karisik"}


def test_bozuk_ek_gercekten_belirsiz(kumeler, morf):
    for o in kumeler["bozuk_ek"]:
        assert o["altin"] == {"tip": "reddet", "neden": "anlasilmadi"}
        z = o["sozcukler"]["bozuk"]
        x, y = o["ayrim_eki"]["a"], o["ayrim_eki"]["b"]
        assert z not in (x, y)
        assert zor.lev(z, x) == zor.lev(z, y) == o["sozcukler"]["uzaklik"] <= 2
        assert not morf.analyze(z).analysis_results, z


def test_uzun_cumleler(kumeler):
    for cf in _ciftler(kumeler["uzun"]).values():
        m = cf["a"]["metin"]
        assert m.count(",") + m.count(";") + m.count(":") >= 2, m
    devrik = sum(cf["a"]["sozcukler"]["devrik"] for cf in _ciftler(kumeler["uzun"]).values())
    assert devrik >= 30


def test_yeni_sozcuk_pilotta_yok(kumeler):
    pilot_metin = []
    for f in ("egitim", "gelistirme", "test", "belge_ciftleri"):
        pilot_metin += [" " + sizinti.normal(o["metin"]) for o in zor.oku(PILOT / f"{f}.jsonl")]
    pilot_yer = set(uret.YERLER) | {"bina", "kule", "direk", "ağaç", "bahçe", "ev"}
    assert not set(zor.YENI_YER) & pilot_yer
    pilot_tok = {t for m in pilot_metin for t in m.split()}
    for y in zor.YENI_YER:  # yeni yer adının hiçbir çekimli biçimi pilotta geçmemeli
        bicimler = {c.hal(y, h) for h in c.HALLER} | {c.iyelik3(y)}
        assert not {sizinti.normal(b) for b in bicimler} & pilot_tok, y
    for f in zor.YENI_FIILLER:  # yeni fiil tümcesi (çekimli hâlleri dahil) pilotta geçmemeli
        g = sizinti.normal(f)
        g = g[:-1] if c.unluyle_biter(g) else g
        assert not any(" " + g in m for m in pilot_metin), f
    modlar = Counter()
    for cf in _ciftler(kumeler["yeni_sozcuk"]).values():
        s = cf["a"]["sozcukler"]
        modlar[(s["yeni_yer"], s["yeni_fiil"])] += 1
        assert s["yeni_yer"] or s["yeni_fiil"]
        if s["yeni_yer"]:
            assert s["hedef"] in zor.YENI_YER
        if s["yeni_fiil"]:
            assert set(s["yeni_fiiller"]) <= set(zor.YENI_FIILLER)
    assert modlar[(True, False)] >= 50 and modlar[(False, True)] >= 50 and modlar[(True, True)] >= 30
