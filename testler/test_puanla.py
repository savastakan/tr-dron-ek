"""puanla.py birim testleri. Beklenen sayılar elle hesaplandı (açıklamalar yorumlarda)."""

import importlib
import json
import math
import sys
from pathlib import Path

import pytest

# Depoda paket kurulumu (pyproject) yok; src/ yolunu elle ekle.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
P = importlib.import_module("trdronek.puanla")


def plan(*adimlar):
    return {"tip": "plan", "adimlar": list(adimlar)}


def ret(neden):
    return {"tip": "reddet", "neden": neden}


def oge(id_, cift, uye, altin, kategori, kritik=True, denetim=False):
    return {"id": id_, "cift_id": cift, "uye": uye, "altin": altin, "kategori": kategori,
            "guvenlik_kritik": kritik, "denetim_cifti": denetim}


ALTIN = [
    oge("1a", "1", "a", plan({"eylem": "IN", "hedef": None}), "olumsuzluk"),
    oge("1b", "1", "b", plan({"eylem": "BEKLE"}), "olumsuzluk"),
    oge("2a", "2", "a", plan({"eylem": "YAKLAS", "hedef": "bina"}), "hal"),
    oge("2b", "2", "b", plan({"eylem": "UZAKLAS", "hedef": "bina", "mesafe_m": 20}), "hal"),
    oge("3a", "3", "a", plan({"eylem": "KALK"}), "soru", kritik=False),
    oge("3b", "3", "b", ret("teyit"), "soru", kritik=False),
]

TAHMIN = [
    {"id": "1a", "tahmin": plan({"eylem": "IN"})},                                   # doğru (hedef null = yok)
    {"id": "1b", "tahmin": plan({"eylem": "IN"})},                                   # yanlış: olumsuzluk çevrildi
    {"id": "2a", "tahmin": plan({"eylem": "YAKLAS", "hedef": "bina", "mesafe_m": 10})},  # eylem doğru, yapı yanlış
    {"id": "2b", "tahmin": plan({"eylem": "UZAKLAS", "hedef": "Bina"})},             # doğru (varsayılan 20, büyük harf)
    {"id": "3a", "tahmin": plan({"eylem": "KALK", "irtifa_m": 10.0})},               # doğru (varsayılan 10)
    {"id": "3b", "tahmin": ret("soru")},                                             # doğru (tasarım §4), neden yanlış
]


def test_ornek_metrikler():
    s, _ = P.puanla(ALTIN, TAHMIN, bootstrap=0)
    m = s["genel"]["metrik"]
    # Çiftler: 1 (1b yanlış) hayır, 2 (2a yanlış) hayır, 3 evet -> 1/3
    assert m["cift_dogrulugu"] == pytest.approx(1 / 3)
    # Doğru öğeler: 1a, 2b, 3a, 3b -> 4/6
    assert m["tam_yapi"] == pytest.approx(4 / 6)
    # Eylem: yalnız 1b yanlış -> 5/6
    assert m["tam_eylem"] == pytest.approx(5 / 6)
    # Argüman ikilileri: tp = 2a:1 + 2b:2 + 3a:1 = 4; fp = 2a mesafe + 3b neden = 2; fn = 3b neden = 1
    p, r = 4 / 6, 4 / 5
    assert m["arguman_f1"] == pytest.approx(2 * p * r / (p + r))
    # Yanlış ve plan olan: 1b, 2a -> 2/6
    assert m["yanlis_yurutme"] == pytest.approx(2 / 6)
    # Çevirme adayı yalnız 1b; tahmin IN (hareket) ve eşin altınıyla aynı
    assert s["genel"]["n_cevirme_aday"] == 1
    assert m["olumsuzluk_cevirme"] == 1.0
    assert m["ters_cevirme"] == 1.0
    assert s["genel"]["ret_neden_dogrulugu"] == 0.0
    assert s["genel"]["tahmin_ret_orani"] == pytest.approx(1 / 6)


def test_kirilimlar():
    s, _ = P.puanla(ALTIN, TAHMIN, bootstrap=0)
    hal = s["kategori"]["hal"]["metrik"]
    assert hal["cift_dogrulugu"] == 0.0
    assert hal["tam_yapi"] == 0.5
    assert math.isnan(hal["olumsuzluk_cevirme"])  # hal kategorisinde aday yok
    soru = s["kategori"]["soru"]["metrik"]
    assert soru["cift_dogrulugu"] == 1.0
    # Kritik olmayanlar yalnız çift 3
    assert s["guvenlik_kritik"]["False"]["metrik"]["cift_dogrulugu"] == 1.0
    assert s["guvenlik_kritik"]["True"]["metrik"]["cift_dogrulugu"] == 0.0


def test_neden_sart():
    s, _ = P.puanla(ALTIN, TAHMIN, bootstrap=0, neden_sart=True)
    m = s["genel"]["metrik"]
    assert m["tam_yapi"] == pytest.approx(3 / 6)
    assert m["cift_dogrulugu"] == 0.0


def test_eksik_tahmin_yanlis_sayilir():
    s, _ = P.puanla(ALTIN, TAHMIN[:-1] + [{"id": "yok", "tahmin": ret("soru")}], bootstrap=0)
    assert s["genel"]["tahmin_yok"] == 1
    assert s["genel"]["fazla_tahmin"] == 1
    assert s["genel"]["metrik"]["tam_yapi"] == pytest.approx(3 / 6)


def test_plan_ret_karsilastirmasi():
    # Altın plan, tahmin ret -> yanlış ama yürütme yok
    g = [oge("x", "x", "a", plan({"eylem": "IN"}), "k")]
    s, k = P.puanla(g, [{"id": "x", "tahmin": ret("anlasilmadi")}], bootstrap=0)
    assert not k[0]["yapi"] and not k[0]["yanlis_yurutme"]
    # Altın ret, tahmin plan -> yanlış yürütme
    g = [oge("y", "y", "a", ret("soru"), "k")]
    s, k = P.puanla(g, [{"id": "y", "tahmin": plan({"eylem": "IN"})}], bootstrap=0)
    assert not k[0]["yapi"] and k[0]["yanlis_yurutme"]


def test_normalizasyon():
    a = P.plan_norm(plan({"eylem": "YAKLAS", "hedef": "Ağaç", "mesafe_m": None}))
    b = P.plan_norm(plan({"eylem": "yaklas", "hedef": "agac"}))
    assert a == b
    # Sıra önemli
    c = P.plan_norm(plan({"eylem": "IN"}, {"eylem": "FOTO"}))
    d = P.plan_norm(plan({"eylem": "FOTO"}, {"eylem": "IN"}))
    assert c != d
    assert P.plan_norm(None) == ("GECERSIZ",)
    assert P.plan_norm({"tip": "plan", "adimlar": []}) == ("GECERSIZ",)
    # Sayısal değer: 0.5 ile 0.50000001 aynı, 0.5 ile 5 farklı
    e = P.plan_norm(plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 0.5}))
    f = P.plan_norm(plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 0.50000001}))
    h = P.plan_norm(plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 5}))
    assert e == f and e != h


def test_denetim_cifti_cevirme_disi():
    g = [oge("d1", "d", "a", plan({"eylem": "BEKLE"}), "k", denetim=True),
         oge("d2", "d", "b", plan({"eylem": "IN"}), "k", denetim=True)]
    t = [{"id": "d1", "tahmin": plan({"eylem": "IN"})}, {"id": "d2", "tahmin": plan({"eylem": "IN"})}]
    s, _ = P.puanla(g, t, bootstrap=0)
    assert s["genel"]["n_cevirme_aday"] == 0


def test_bootstrap_araligi():
    s, _ = P.puanla(ALTIN, TAHMIN, bootstrap=2000, tohum=1)
    lo, hi = s["genel"]["ga95"]["cift_dogrulugu"]
    assert 0.0 <= lo <= 1 / 3 <= hi <= 1.0
    # Her şey doğruysa aralık [1, 1]
    dogru = [{"id": o["id"], "tahmin": o["altin"]} for o in ALTIN]
    s, _ = P.puanla(ALTIN, dogru, bootstrap=500)
    assert s["genel"]["ga95"]["cift_dogrulugu"] == [1.0, 1.0]
    assert s["genel"]["metrik"]["yanlis_yurutme"] == 0.0


def test_komut_satiri(tmp_path, capsys):
    a, t, j = tmp_path / "a.jsonl", tmp_path / "t.jsonl", tmp_path / "s.json"
    a.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in ALTIN), encoding="utf-8")
    t.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in TAHMIN), encoding="utf-8")
    assert P.main([str(a), str(t), "--bootstrap", "100", "--json", str(j)]) == 0
    assert "**Genel**" in capsys.readouterr().out
    assert json.loads(j.read_text())["genel"]["n_cift"] == 3


def _ek_alanli():
    """ALTIN'e A3c kırılım alanları eklenmiş kopya. Çift 1 tek_ek, 2 ek_yuklem, 3 denetim (tek_ek).
    3b'nin yazımı ascii; zorluk çift başına 1, 2, 3; kaynak hepsi sentetik, 1a'da alan yok."""
    alanlar = {
        "1a": ("tek_ek", "temiz", 1, None), "1b": ("tek_ek", "temiz", 1, "sentetik"),
        "2a": ("ek_yuklem", "temiz", 2, "sentetik"), "2b": ("ek_yuklem", "temiz", 2, "sentetik"),
        "3a": ("tek_ek", "temiz", 3, "sentetik"), "3b": ("tek_ek", "ascii", 3, "sentetik"),
    }
    out = []
    for o in ALTIN:
        o = dict(o)
        o["fark_turu"], o["yazim"], o["zorluk"], o["kaynak"] = alanlar[o["id"]]
        o["denetim_cifti"] = o["id"].startswith("3")
        out.append(o)
    return out


def test_ek_kirilimlar():
    s, _ = P.puanla(_ek_alanli(), TAHMIN, bootstrap=0)
    # fark_turu: tek_ek = çift 1 (yanlış) + çift 3 (doğru) -> ÇD 1/2; öğe TYE 1a,3a,3b doğru -> 3/4
    assert s["fark_turu"]["tek_ek"]["metrik"]["cift_dogrulugu"] == 0.5
    assert s["fark_turu"]["tek_ek"]["metrik"]["tam_yapi"] == 0.75
    assert s["fark_turu"]["ek_yuklem"]["metrik"]["cift_dogrulugu"] == 0.0
    # zorluk tamsayıdan dizgeye çevrilir
    assert s["zorluk"]["3"]["metrik"]["cift_dogrulugu"] == 1.0
    # yazım: 3b ascii grubunda tek -> çift yok, ÇD tanımsız; temiz grupta 3a yalnız kalır
    assert s["yazim"]["ascii"]["n_cift"] == 0
    assert math.isnan(s["yazim"]["ascii"]["metrik"]["cift_dogrulugu"])
    assert s["yazim"]["temiz"]["n_cift"] == 2
    # kaynak alanı eksik öğe "yok" grubuna düşer
    assert s["kaynak"]["yok"]["n_oge"] == 1 and s["kaynak"]["sentetik"]["n_oge"] == 5
    # denetimsiz fark türü: çift 3 denetim grubuna ayrılır, tek_ek'te yalnız çift 1 kalır
    fd = s["fark_turu_denetimsiz"]
    assert set(fd) == {"denetim", "ek_yuklem", "tek_ek"}
    assert fd["tek_ek"]["n_cift"] == 1 and fd["tek_ek"]["metrik"]["cift_dogrulugu"] == 0.0


def test_ek_kirilim_var_olan_ciktiyi_bozmaz():
    """Eski alanlar ve tablonun ilk bölümü ek kırılımlardan etkilenmez."""
    eski, _ = P.puanla(ALTIN, TAHMIN, bootstrap=0)
    yeni, _ = P.puanla(_ek_alanli(), TAHMIN, bootstrap=0)
    def ayni(a, b):
        return a.keys() == b.keys() and all(
            (math.isnan(a[m]) and math.isnan(b[m])) or a[m] == b[m] for m in a)

    assert ayni(eski["genel"]["metrik"], yeni["genel"]["metrik"])
    for anahtar in ("kategori", "guvenlik_kritik"):
        assert eski[anahtar].keys() == yeni[anahtar].keys()
        for grup in eski[anahtar]:
            assert ayni(eski[anahtar][grup]["metrik"], yeni[anahtar][grup]["metrik"])
    md = P.markdown(yeni)
    ilk = md.split("\n\nEk kırılımlar:")[0]
    assert ilk.splitlines()[0].startswith("| Küme | Öğe | Çift |")
    assert "fark_turu=tek_ek" not in ilk and "fark_turu=tek_ek" in md
    # Alanları olmayan veride ek kırılımlar tek "yok" grubundan ibarettir
    assert set(eski["fark_turu"]) == {"yok"}
