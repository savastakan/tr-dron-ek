"""KuralV3 birim testleri: çelişki kilidi, sözlük dışı yer/deiktik, -mAsAnA, cm/s hız ve ASCII üç."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
P = importlib.import_module("trdronek.puanla")
ks = importlib.import_module("trdronek.taban.kural_sozluk")
kv2 = importlib.import_module("trdronek.taban.kural_v2")
kv3 = importlib.import_module("trdronek.taban.kural_v3")


def plan(*a):
    return {"tip": "plan", "adimlar": list(a)}


@pytest.fixture(scope="module")
def cozucu_v3():
    return kv3.KuralV3(ks.yer_sozlugu_oku(ks.VARSAYILAN_YERLER))


@pytest.mark.parametrize("metin,beklenen", [
    ("Abi, geri beş metre gitmesene.", plan({"eylem": "BEKLE", "sure_s": None})),
    ("Yirmi metreye çıkar mısın?", plan({"eylem": "IRTIFA", "irtifa_m": 20})),
    ("Hızı saniyede elli santime ayarla.", plan({"eylem": "HIZ", "hiz_mps": 0.5})),
    ("Hizi saniyede uc bucuk metre yap.", plan({"eylem": "HIZ", "hiz_mps": 3.5})),
    ("Kapıdan uzağa git lütfen.", plan({"eylem": "UZAKLAS", "hedef": "kapı", "mesafe_m": 20})),
    ("Hava karardı, eve dön lütfen.", plan({"eylem": "EVE_DON"})),
    ("Usta, kuleye in.", plan({"eylem": "IN", "hedef": "kule"})),
])
def test_kural_v3_duzeltmeler(cozucu_v3, metin, beklenen):
    t = cozucu_v3.coz(metin)
    assert P.yapi_dogru(P.plan_norm(beklenen), P.plan_norm(t), neden_sart=True), (metin, t)


@pytest.mark.parametrize("metin,neden", [
    ("Aynı anda hem sola hem sağa beş metre git.", "celiski"),
    ("Aynı anda hem ileri hem geri on metre git.", "celiski"),
    ("Hem yirmi metreye çık hem de beş metrede kal.", "celiski"),
    ("Hem saat yönünde hem saat yönünün tersine doksan derece dön.", "celiski"),
    ("Kuleyi fotoğrafla ama hiç fotoğraf çekme.", "celiski"),
    ("Stadyuma iniş yap.", "eksik_arguman"),
    ("Viyadüğü fotoğrafla.", "eksik_arguman"),
    ("Müzenin önünde bekle.", "eksik_arguman"),
    ("Şurayı fotoğrafla.", "eksik_arguman"),
])
def test_kural_v3_guvenlik_kilidi(cozucu_v3, metin, neden):
    # "stadyum", "viyadük", "müze" pilot yer sözlüğünde olmayan yer adları olarak test edilir
    k3 = kv3.KuralV3(["kule", "bina", "kapı"])
    t, meta = k3.coz_ayrintili(metin)
    assert t["tip"] == "reddet", (metin, t, meta)
    assert t["neden"] == neden, (metin, t, meta)
    assert meta["guvenlik_kilidi"] is True, (metin, meta)


def test_kural_v2_dokunulmaz():
    k2 = kv2.KuralV2(["kule", "bina"])
    assert k2.coz("Yirmi metreye çıkar mısın?") == {"tip": "reddet", "neden": "teyit"}
