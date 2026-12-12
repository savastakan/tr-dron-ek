"""KuralV2 birim testleri: dilbilgisi genişletmeleri, güvenlik kilidi ve v1 dokunulmazlığı."""

import importlib
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
P = importlib.import_module("trdronek.puanla")
kural = importlib.import_module("trdronek.taban.kural")
ks = importlib.import_module("trdronek.taban.kural_sozluk")
kv2 = importlib.import_module("trdronek.taban.kural_v2")


def plan(*a):
    return {"tip": "plan", "adimlar": list(a)}


def ret(n):
    return {"tip": "reddet", "neden": n}


@pytest.fixture(scope="module")
def cozucu_v2():
    return kv2.KuralV2(ks.yer_sozlugu_oku(ks.VARSAYILAN_YERLER))


def test_belge_ciftleri_tam_gecer(cozucu_v2):
    belge_yol = KOK / "veri" / "pilot" / "belge_ciftleri.jsonl"
    if not belge_yol.exists():
        pytest.skip("belge_ciftleri.jsonl yok")
    ogeler = P.oku_jsonl(belge_yol)
    tahmin = [{"id": o["id"], "tahmin": cozucu_v2.coz(o["metin"])} for o in ogeler]
    s, _ = P.puanla(ogeler, tahmin, bootstrap=0)
    assert s["genel"]["metrik"]["cift_dogrulugu"] == 1.0
    assert s["genel"]["metrik"]["olumsuzluk_cevirme"] == 0.0


@pytest.mark.parametrize("metin,beklenen", [
    # İsim-fiil + yardımcı yüklemler
    ("Kalkmak zorundasın.", plan({"eylem": "KALK", "irtifa_m": 10})),
    ("Kalkmak zorunda değilsin.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Fotoğraf çekmen lazım.", plan({"eylem": "FOTO", "adet": 1, "aralik_s": None})),
    ("Fotoğraf çekmemen lazım.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Kuleye yaklaşman gerek.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None})),
    ("Kuleye yaklaşmaman gerek.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Hava aracının kalkması gerekiyor.", plan({"eylem": "KALK", "irtifa_m": 10})),
    ("Hava aracının kalkmaması gerekiyor.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Eve dönmeyi unutma.", plan({"eylem": "EVE_DON"})),
    ("Eve dönmeyi unut.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Okula iniş yapmaya çalış.", plan({"eylem": "IN", "hedef": "okul"})),
    ("Okula iniş yapmamaya çalış.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Bahçeye inmeye başla.", plan({"eylem": "IN", "hedef": "bahçe"})),
    ("Video kaydetmeye başla.", plan({"eylem": "VIDEO_BASLAT"})),
    ("Video çekmeyi durdur.", plan({"eylem": "VIDEO_DURDUR"})),
    # Zaman ve kip genişletmeleri
    ("Kalktığında fotoğraf çek.", plan({"eylem": "KALK", "irtifa_m": 10}, {"eylem": "FOTO", "adet": 1, "aralik_s": None})),
    ("Kuleye vardığında in.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None}, {"eylem": "IN", "hedef": None})),
    ("Tamam, okula iniyoruz.", plan({"eylem": "IN", "hedef": "okul"})),
    ("Fotoğraf çeksen fena olmaz.", plan({"eylem": "FOTO", "adet": 1, "aralik_s": None})),
    ("Fotoğraf çekmesen fena olmaz.", plan({"eylem": "BEKLE", "sure_s": None})),
    # Devrik cümle ve söylem "bak"
    ("Sekiz metre yaklaş kuleye.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": 8})),
    ("Sekiz metre uzaklaş kuleden.", plan({"eylem": "UZAKLAS", "hedef": "kule", "mesafe_m": 8})),
    ("Dönmelisin artık eve.", plan({"eylem": "EVE_DON"})),
    ("Bak dron, yaklaş bahçeye.", plan({"eylem": "YAKLAS", "hedef": "bahçe", "mesafe_m": None})),
    ("Bak dron, batarya yeterli, 5 metre yüksel.", plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 5})),
    ("Şu kuleye bir yaklaş bakalım.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None})),
    # Eşanlamlılar ve ölçü ayrımları
    ("Kuleye yanaş.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None})),
    ("Kamerayı kuleye doğrult.", plan({"eylem": "HEDEFE_BAK", "hedef": "kule"})),
    ("Video kaydını aç.", plan({"eylem": "VIDEO_BASLAT"})),
    ("Üç kare çek.", plan({"eylem": "FOTO", "adet": 3, "aralik_s": None})),
    ("İrtifayı yirmi metre yükselt.", plan({"eylem": "HAREKET", "yon": "yukari", "mesafe_m": 20})),
    ("İrtifayı yirmi metreye yükselt.", plan({"eylem": "IRTIFA", "irtifa_m": 20})),
    ("Bahçeye yakın dur.", plan({"eylem": "YAKLAS", "hedef": "bahçe", "mesafe_m": None}, {"eylem": "BEKLE", "sure_s": None})),
    ("Bahçeden uzak dur.", plan({"eylem": "UZAKLAS", "hedef": "bahçe", "mesafe_m": 20})),
    ("Sağa çeyrek tur dön.", plan({"eylem": "DON", "aci_derece": 90, "goreli": True, "yon": "saat"})),
    ("Yarım saat bekle.", plan({"eylem": "BEKLE", "sure_s": 1800})),
    # Dolgu yazım hatası altını bozmaz
    ("Hcam, kuleye yaklaş lüften.", plan({"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None})),
])
def test_kural_v2_genisletmeler(cozucu_v2, metin, beklenen):
    t = cozucu_v2.coz(metin)
    assert P.yapi_dogru(P.plan_norm(beklenen), P.plan_norm(t), neden_sart=True), (metin, t)


@pytest.mark.parametrize("metin,neden", [
    ("10 metree tırman.", "anlasilmadi"),
    ("Doksan derecee dön.", "anlasilmadi"),
    ("Bahçed fotoğrafla.", "eksik_arguman"),
    ("Kalkından fotoğraf çek.", "anlasilmadi"),
    ("Kuleye inm.", "anlasilmadi"),
    ("Kuleye yaklş.", "anlasilmadi"),
    ("İstaysona uçma.", "eksik_arguman"),
    ("Şelaleye yaklaş.", "eksik_arguman"),
    ("Motorları kapat.", "kapsam_disi"),
    ("Yükü bırak.", "kapsam_disi"),
    ("İn ama inme.", "celiski"),
])
def test_kural_v2_guvenlik_kilidi(cozucu_v2, metin, neden):
    t, meta = cozucu_v2.coz_ayrintili(metin)
    assert t["tip"] == "reddet", (metin, t, meta)
    assert t["neden"] == neden, (metin, t, meta)
    assert meta["guvenlik_kilidi"] is True, (metin, meta)


def test_kural_v2_yumusak_ret_melez_icin(cozucu_v2):
    # Temiz cümle, bilinen yer adı var ama tanınmayan bir eylem sözcüğü: melez modele düşebilir
    t, meta = cozucu_v2.coz_ayrintili("Kuleye süzül.")
    assert t["tip"] == "reddet"
    assert meta["guvenlik_kilidi"] is False


def test_kural_v1_dokunulmaz():
    # Frozen kural.py davranışı değişmedi
    assert kural.coz("Kalkmak zorundasın.") == ret("anlasilmadi")
    assert kural.coz("İn.") == plan({"eylem": "IN", "hedef": None})


def test_kural_v2_cli(tmp_path):
    g, c, y = tmp_path / "g.jsonl", tmp_path / "c.jsonl", tmp_path / "y.txt"
    y.write_text("köşk\n", encoding="utf-8")
    g.write_text(json.dumps({"id": "1", "metin": "Köşke yanaş."}, ensure_ascii=False) + "\n", encoding="utf-8")
    assert kv2.main(["--yerler", str(y), str(g), str(c)]) == 0
    satir = json.loads(c.read_text(encoding="utf-8").strip())
    assert satir["tahmin"]["adimlar"][0]["eylem"] == "YAKLAS"
    assert satir["tahmin"]["adimlar"][0]["hedef"] == "köşk"
    assert "meta" in satir
