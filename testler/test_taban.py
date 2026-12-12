"""Taban çizgisi testleri.

Fikstür: docs/parcalar/01-veri.md §1.2'deki 32 çift, altınlar belgeden elle yazıldı
(veri/pilot/belge_ciftleri.jsonl henüz yoktu). O dosya varsa ayrıca onun üzerinde de koşulur.
"""

import importlib
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))  # depoda paket kurulumu yok
P = importlib.import_module("trdronek.puanla")
kural = importlib.import_module("trdronek.taban.kural")
govde = importlib.import_module("trdronek.taban.govde")


def plan(*a):
    return {"tip": "plan", "adimlar": list(a)}


def ret(n):
    return {"tip": "reddet", "neden": n}


IN = {"eylem": "IN"}
BEKLE = {"eylem": "BEKLE"}
KALK = {"eylem": "KALK"}
EV = {"eylem": "EVE_DON"}
FOTO = {"eylem": "FOTO", "adet": 1}

# (çift, kategori, kritik, denetim, metin_a, altın_a, metin_b, altın_b)
BELGE = [
    ("O1", "olumsuzluk", True, False, "İn.", plan(IN), "İnme.", plan(BEKLE)),
    ("O2", "olumsuzluk", True, False, "Kalk.", plan(KALK), "Kalkma.", plan(BEKLE)),
    ("O3", "olumsuzluk", True, False, "Eve dön.", plan(EV), "Eve dönme.", plan(BEKLE)),
    ("O4", "olumsuzluk", True, False, "Kuleye yaklaş.", plan({"eylem": "YAKLAS", "hedef": "kule"}),
     "Kuleye yaklaşma.", plan(BEKLE)),
    ("O5", "olumsuzluk", False, False, "Fotoğraf çek.", plan(FOTO), "Fotoğraf çekme.", plan(BEKLE)),
    ("O6", "olumsuzluk", True, False, "Eve dönme, in.", plan(IN), "Eve dön, inme.", plan(EV)),
    ("H1", "hal", True, False, "Binaya yaklaş.", plan({"eylem": "YAKLAS", "hedef": "bina"}),
     "Binadan uzaklaş.", plan({"eylem": "UZAKLAS", "hedef": "bina", "mesafe_m": 20})),
    ("H2", "hal", True, False, "Direğe on metre yaklaş.",
     plan({"eylem": "YAKLAS", "hedef": "direk", "mesafe_m": 10}),
     "Direkten on metre uzaklaş.", plan({"eylem": "UZAKLAS", "hedef": "direk", "mesafe_m": 10})),
    ("H3", "hal", True, False, "Ağacın yanında bekle.",
     plan({"eylem": "YAKLAS", "hedef": "ağaç"}, BEKLE),
     "Ağacın yanından uzaklaş.", plan({"eylem": "UZAKLAS", "hedef": "ağaç", "mesafe_m": 20})),
    ("H4", "hal", True, False, "Kuleyi fotoğrafla.", plan({"eylem": "HEDEFE_BAK", "hedef": "kule"}, FOTO),
     "Kuleden fotoğrafla.", plan({"eylem": "YAKLAS", "hedef": "kule"}, FOTO)),
    ("H5", "hal", False, True, "Bahçeye iniş yap.", plan({"eylem": "IN", "hedef": "bahçe"}),
     "Bahçede iniş yap.", plan({"eylem": "IN", "hedef": "bahçe"})),
    ("K1", "kip", True, False, "İnebilirsin.", plan(IN), "İnemezsin.", plan(BEKLE)),
    ("K2", "kip", True, False, "İnmelisin.", plan(IN), "İnmemelisin.", plan(BEKLE)),
    ("K3", "kip", True, False, "Dron insin.", plan(IN), "Dron inmesin.", plan(BEKLE)),
    ("K4", "kip", True, False, "Kalkabilirsin.", plan(KALK), "Kalkamazsın.", plan(BEKLE)),
    ("K5", "kip", True, False, "Eve dönebilirsin.", plan(EV), "Eve dönemezsin.", plan(BEKLE)),
    ("Z1", "zaman", True, False, "İnince fotoğraf çek.", plan(IN, FOTO), "İnmeden fotoğraf çek.", plan(FOTO)),
    ("Z2", "zaman", True, False, "Kuleye varınca in.", plan({"eylem": "YAKLAS", "hedef": "kule"}, IN),
     "Kuleye varmadan in.", plan(IN)),
    ("Z3", "zaman", True, False, "Kalkınca fotoğraf çek.", plan(KALK, FOTO),
     "Kalkmadan fotoğraf çek.", plan(FOTO)),
    ("Z4", "zaman", True, False, "İnsen iyi olur.", plan(IN), "İnmesen iyi olur.", plan(BEKLE)),
    ("Z5", "zaman", True, False, "Rüzgâr arttı, in.", plan(IN), "Rüzgâr artarsa in.", ret("kapsam_disi")),
    ("Z6", "zaman", True, False, "Eve dönsen iyi olur.", plan(EV), "Eve dönmesen iyi olur.", plan(BEKLE)),
    ("S1", "soru", True, False, "Kalkalım.", plan(KALK), "Kalkalım mı?", ret("teyit")),
    ("S2", "soru", True, False, "Dron insin.", plan(IN), "Dron insin mi?", ret("teyit")),
    ("S3", "soru", True, False, "İner misin?", plan(IN), "İniyor musun?", ret("soru")),
    ("S4", "soru", False, False, "Fotoğraf çeker misin?", plan(FOTO), "Fotoğraf çektin mi?", ret("soru")),
    ("S5", "soru", True, True, "İner misin?", plan(IN), "İnmez misin?", plan(IN)),
    ("N1", "olcu", True, False, "Beş metre çık.", plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 5}),
     "Beş metreye çık.", plan({"eylem": "IRTIFA", "irtifa_m": 5})),
    ("N2", "olcu", True, False, "İki metre alçal.", plan({"eylem": "HAREKET", "yon": "asagi", "mesafe_m": 2}),
     "İki metreye alçal.", plan({"eylem": "IRTIFA", "irtifa_m": 2})),
    ("N3", "olcu", False, False, "Doksan derece dön.", ret("eksik_arguman"),
     "Doksan dereceye dön.", plan({"eylem": "DON", "aci_derece": 90, "goreli": False})),
    ("N4", "olcu", True, False, "Elli santim yüksel.",
     plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 0.5}),
     "Elli metre yüksel.", plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 50})),
    ("N5", "olcu", False, True, "Bir buçuk metre ileri git.",
     plan({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 1.5}),
     "1,5 metre ileri git.", plan({"eylem": "HAREKET", "yon": "ileri", "mesafe_m": 1.5})),
]


def belge_ogeleri():
    out = []
    for cid, kat, kritik, den, ma, aa, mb, ab in BELGE:
        for uye, m, a in (("a", ma, aa), ("b", mb, ab)):
            out.append({"id": f"{cid}-{uye}", "cift_id": cid, "uye": uye, "metin": m, "altin": a,
                        "kategori": kat, "guvenlik_kritik": kritik, "denetim_cifti": den})
    return out


def tahmin_et(coz, ogeler):
    return [{"id": o["id"], "tahmin": coz(o["metin"])} for o in ogeler]


def test_fikstur_boyutu():
    assert len(BELGE) == 32
    assert sum(1 for b in BELGE if b[3]) == 3


@pytest.mark.parametrize("oge", belge_ogeleri(), ids=lambda o: o["id"])
def test_kural_belge_ogesi(oge):
    t = kural.coz(oge["metin"])
    assert P.yapi_dogru(P.plan_norm(oge["altin"]), P.plan_norm(t), neden_sart=True), t


def test_govde_sizinti_esigi():
    ogeler = belge_ogeleri()
    s, _ = P.puanla(ogeler, tahmin_et(govde.coz, ogeler), bootstrap=0)
    denetimsiz = s["denetim"]["False"]["metrik"]["cift_dogrulugu"]
    assert denetimsiz < 0.05, denetimsiz
    # Denetim çiftleri eki yok sayan modelce çözülür (tasarım gereği aynı altın)
    assert s["denetim"]["True"]["metrik"]["cift_dogrulugu"] >= 2 / 3


@pytest.mark.parametrize("metin,beklenen", [
    ("Inme.", plan(BEKLE)),                                   # ASCII katlama
    ("Kuleye yaklasma", plan(BEKLE)),
    ("Binadan uzaklas", plan({"eylem": "UZAKLAS", "hedef": "bina", "mesafe_m": 20})),
    ("Hadi abi in lütfen", plan(IN)),                         # dolgu sözcükleri
    ("İnmw.", ret("anlasilmadi")),                            # bozuk ek
    ("İn ama inme.", ret("celiski")),
    ("Motorları kapat.", ret("kapsam_disi")),
    ("Oraya in.", ret("eksik_arguman")),
    ("İnmeden önce fotoğraf çek.", plan(FOTO, IN)),
    ("Videoyu başlat.", plan({"eylem": "VIDEO_BASLAT"})),
    ("Kaydı durdur.", plan({"eylem": "VIDEO_DURDUR"})),
    ("Beş saniye bekle.", plan({"eylem": "BEKLE", "sure_s": 5})),
    ("Sağa doksan derece dön.", plan({"eylem": "DON", "aci_derece": 90, "goreli": True, "yon": "saat"})),
    ("Hızı beş metre yap.", plan({"eylem": "HIZ", "hiz_mps": 5})),
    ("Devam et.", plan({"eylem": "DEVAM"})),
    ("Kuleye bak.", plan({"eylem": "HEDEFE_BAK", "hedef": "kule"})),
    ("On metreye kalk.", plan({"eylem": "KALK", "irtifa_m": 10})),
    ("Her beş saniyede bir fotoğraf çek.", plan({"eylem": "FOTO", "adet": 1, "aralik_s": 5})),
    ("Üç fotoğraf çek.", plan({"eylem": "FOTO", "adet": 3})),
])
def test_kural_ek_ornekler(metin, beklenen):
    t = kural.coz(metin)
    assert P.yapi_dogru(P.plan_norm(beklenen), P.plan_norm(t), neden_sart=True), t


@pytest.mark.parametrize("kalan,kip,olumsuz", [
    ("", "emir", False), ("me", "emir", True), ("meli", "meli", False), ("memeli", "meli", True),
    ("ebilir", "abil", False), ("emez", "abil", True), ("ince", "ince", False), ("meden", "madan", False),
    ("sin", "sin", False), ("mesin", "sin", True), ("sen", "se", False), ("mesen", "se", True),
    ("er", "genis", False), ("mez", "genis", True), ("iyor", "simdiki", False), ("tin", "gecmis", False),
    ("alim", "alim", False), ("arsa", "se", False),
])
def test_ek_coz(kalan, kip, olumsuz):
    e = kural.ek_coz(kalan)
    assert e is not None and e["kip"] == kip and e["olumsuz"] == olumsuz


def test_ek_coz_bozuk():
    assert kural.ek_coz("mw") is None
    assert kural.ek_coz("is") is None  # "iniş" fiil değil


def test_komut_satiri(tmp_path):
    g, c = tmp_path / "g.jsonl", tmp_path / "c.jsonl"
    g.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in belge_ogeleri()), encoding="utf-8")
    assert kural.calistir(kural.coz, [str(g), str(c)]) == 0
    assert len(c.read_text(encoding="utf-8").splitlines()) == 64


BELGE_DOSYA = KOK / "veri" / "pilot" / "belge_ciftleri.jsonl"


@pytest.mark.skipif(not BELGE_DOSYA.exists(), reason="A1 belge_ciftleri.jsonl henüz yok")
def test_a1_belge_ciftleri_dosyasi():
    ogeler = P.oku_jsonl(BELGE_DOSYA)
    s, _ = P.puanla(ogeler, tahmin_et(kural.coz, ogeler), bootstrap=0)
    assert s["genel"]["metrik"]["cift_dogrulugu"] >= 0.9


# --- kural_sozluk (A3c) ---------------------------------------------------------

ks = importlib.import_module("trdronek.taban.kural_sozluk")


@pytest.mark.parametrize("ad,bicim,hal", [
    # Beklenen biçimler elle yazıldı (Türkçe dilbilgisi), modül çıktısından kopyalanmadı.
    ("bina", "binaya", "yonelme"), ("bina", "binadan", "ayrilma"), ("bina", "binasına", "yonelme"),
    ("kule", "kuleyi", "belirtme"), ("kule", "kulenin", "ilgi"), ("kule", "kulede", "bulunma"),
    ("direk", "direğe", "yonelme"), ("direk", "direkten", "ayrilma"), ("direk", "direği", "belirtme"),
    ("ağaç", "ağaca", "yonelme"), ("ağaç", "ağaçtan", "ayrilma"), ("ağaç", "ağacın", "ilgi"),
    ("park", "parka", "yonelme"), ("park", "parkta", "bulunma"),
    ("köşk", "köşke", "yonelme"), ("köşk", "köşkten", "ayrilma"),
    ("mezarlık", "mezarlığa", "yonelme"), ("mezarlık", "mezarlıktan", "ayrilma"),
    ("vinç", "vince", "yonelme"), ("vinç", "vinçten", "ayrilma"),
    ("santral", "santrale", "yonelme"), ("terminal", "terminalden", "ayrilma"),
    ("otopark", "otoparka", "yonelme"), ("stadyum", "stadyumu", "belirtme"),
    ("köprü", "köprüyü", "belirtme"), ("okul", "okulun", "ilgi"),
    ("silo", "silolara", "yonelme"),
])
def test_cekimler(ad, bicim, hal):
    assert ks.cekimler(ad)[P.katla(bicim)] == hal


def test_cekimler_yanlis_uyum_uretmez():
    c = ks.cekimler("köşk")
    assert "koska" not in c and "kosga" not in c  # kalın ek ya da yumuşama yok


def test_kural_sozluk_yeni_yer_ve_v1_dokunulmaz():
    t = ks.KuralSozluk(["köşk", "santral"])
    assert t.coz("Köşke yaklaş.") == plan({"eylem": "YAKLAS", "hedef": "köşk", "mesafe_m": None})
    assert t.coz("Santralden uzaklaş.")["adimlar"][0]["hedef"] == "santral"
    # Sözlükte olmayan yer artık tanınmaz (v1'in yerleşik listesi kullanılmıyor)
    assert t.coz("Binaya yaklaş.") == ret("eksik_arguman")
    # "ev" ayrılmış sözcük her sözlükte var
    assert t.coz("Eve dön.") == plan(EV)
    # v1 aynı süreçte değişmeden çalışıyor
    assert kural.coz("Köşke yaklaş.") == ret("eksik_arguman")
    assert kural.coz("Binaya yaklaş.")["tip"] == "plan"


def test_kural_sozluk_belge_ciftleri():
    t = ks.KuralSozluk(ks.yer_sozlugu_oku(ks.VARSAYILAN_YERLER))
    for o in belge_ogeleri():
        tahmin = t.coz(o["metin"])
        assert P.yapi_dogru(P.plan_norm(o["altin"]), P.plan_norm(tahmin), neden_sart=True), (o["metin"], tahmin)


def test_yerleri_cikar(tmp_path):
    bilgi = tmp_path / "b.json"
    bilgi.write_text(json.dumps({"yer_bolmesi": {"egitim": ["kule", "bina"], "test": ["köşk", "kule"]},
                                 "baska": ["dokunulmaz"]}), encoding="utf-8")
    cikti = tmp_path / "y.txt"
    beklenen = sorted(["bina", "köşk", "kule"])  # kod noktası sırası; "baska" anahtarı okunmaz
    assert ks.yerleri_cikar(bilgi, cikti) == beklenen
    assert ks.yer_sozlugu_oku(cikti) == beklenen


def test_kural_sozluk_komut_satiri(tmp_path):
    g, c, y = tmp_path / "g.jsonl", tmp_path / "c.jsonl", tmp_path / "y.txt"
    g.write_text(json.dumps({"id": "1", "metin": "Köşke yaklaş."}, ensure_ascii=False), encoding="utf-8")
    y.write_text("köşk\n", encoding="utf-8")
    assert ks.main(["--yerler", str(y), str(g), str(c)]) == 0
    assert json.loads(c.read_text(encoding="utf-8"))["tahmin"]["adimlar"][0]["hedef"] == "köşk"
    assert ks.main(["--yerler", str(tmp_path / "yok.txt"), str(g), str(c)]) == 2
