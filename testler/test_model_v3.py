"""Tur 3 model, nicemleme (≤ 1 MiB int8), yüzey ipuçları, çift/damıtma kaybı ve melez-v2 testleri."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "egitim"))

torch = pytest.importorskip("torch")

from trdronek.model.ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON
from trdronek.model.ag_v3 import AyarV3, GorevV3, MLMV3, kodlayici_yukle_v3, parametre_sayisi
from trdronek.model.nicem import BIR_MIB, geri_yukle_int8, kaydet_int8, nicemle_paket
from trdronek.model.veri_v3 import sozcuk_ozellikleri


def test_gorev_v3_parametre_ve_bir_mib_butcesi(tmp_path):
    ayar = AyarV3()
    model = GorevV3(ayar)
    n_param = parametre_sayisi(model)
    # 6 katman, 4 başlık, sıkıştırılmış gömme: 1M parametrenin altında kalmalı
    assert 900_000 <= n_param <= 980_000, n_param
    tok_yol = KOK / "veri" / "derlem" / "tok_bpe.json"
    rapor = kaydet_int8(model, tmp_path / "m_int8.pt", tok_yolu=tok_yol if tok_yol.exists() else None)
    assert rapor["bir_mib_icinde"] is True, rapor
    assert rapor["toplam_agirlik_bayt"] < BIR_MIB
    if tok_yol.exists():
        assert rapor["cihaz_bir_mib_icinde"] is True, rapor
        assert rapor["toplam_cihaz_bayt"] < BIR_MIB


def test_mlm_ve_gorev_v3_ileri_ve_int8_geri_yukleme():
    ayar = AyarV3(V=256, e=16, d=48, L=2, f=96, h=4, azami_uzunluk=32, ozellik_sayisi=8)
    mlm = MLMV3(ayar)
    gorev = GorevV3(ayar)
    kodlayici_yukle_v3(gorev, mlm.state_dict())

    ids = torch.randint(5, 256, (2, 10))
    dolgu = torch.ones((2, 10), dtype=torch.bool)
    widx = torch.tensor([[-1, 0, 0, 1, 2, 2, 3, -1, -1, -1], [-1, 0, 1, 1, 2, -1, -1, -1, -1, -1]])
    n_soz = torch.tensor([4, 3])
    oz = torch.zeros((2, 10, 8))

    out_mlm = mlm(ids, dolgu)
    assert out_mlm.shape == (2, 10, 256)

    gorev.eval()
    with torch.no_grad():
        c_fp32 = gorev(ids, dolgu, widx, n_soz, oz)
    assert c_fp32["adim1"].shape == (2, len(ADIM1))
    assert c_fp32["adim2"].shape == (2, len(ADIM23))
    assert c_fp32["adim3"].shape == (2, len(ADIM23))
    assert c_fp32["yon"].shape == (2, 3, len(YON))
    assert c_fp32["goreli"].shape == (2, 3, len(GORELI))
    assert c_fp32["donus"].shape == (2, 3, len(DONUS))
    assert c_fp32["sozcuk"].shape == (2, 4, len(SOZCUK_ETIKET))

    paket, _ = nicemle_paket(gorev)
    gorev_q = geri_yukle_int8(gorev, paket)
    gorev_q.eval()
    with torch.no_grad():
        c_int8 = gorev_q(ids, dolgu, widx, n_soz, oz)
    # Gerçek int8 nicemleme çıktıları fp32'ye yakın olmalı
    assert (c_fp32["adim1"] - c_int8["adim1"]).abs().max().item() < 0.05


def test_sozcuk_ozellikleri_yuzey_ipuclari():
    yerler = ["kule", "bina"]
    soz = ["Kuleye", "beş", "metreye", "çıkma", "mı?"]
    oz = sozcuk_ozellikleri(soz, yerler, mod="tam")
    assert len(oz) == 5 and all(len(v) == 8 for v in oz)
    # Kuleye: yer_var=1, hal_yonelme=1, olumsuz_aday=0
    assert oz[0][0] == 1.0 and oz[0][6] == 1.0 and oz[0][4] == 0.0
    # beş: sayi_var=1
    assert oz[1][1] == 1.0
    # metreye: birim_var=1, hal_yonelme=1
    assert oz[2][2] == 1.0 and oz[2][6] == 1.0
    # çıkma: olumsuz_aday=1
    assert oz[3][4] == 1.0
    # mı?: soru_var=1
    assert oz[4][3] == 1.0

    # Yalnız yer ablasyonu 1 boyutlu
    oz_yer = sozcuk_ozellikleri(soz, yerler, mod="yer")
    assert oz_yer == [[1.0], [0.0], [0.0], [0.0], [0.0]]


def test_melez_v2_guvenlik_kilidi_modele_dusmez():
    import melez_v2
    ogeler = [{"id": "1", "metin": "10 metree tırman."}, {"id": "2", "metin": "Kuleye süzül."}]
    kural_c = [
        {"id": "1", "tahmin": {"tip": "reddet", "neden": "anlasilmadi"}, "meta": {"guvenlik_kilidi": True}},
        {"id": "2", "tahmin": {"tip": "reddet", "neden": "anlasilmadi"}, "meta": {"guvenlik_kilidi": False}},
    ]
    model_c = {
        "1": {"id": "1", "tahmin": {"tip": "plan", "adimlar": [{"eylem": "IRTIFA", "irtifa_m": 10}]}, "guven": 0.99},
        "2": {"id": "2", "tahmin": {"tip": "plan", "adimlar": [{"eylem": "YAKLAS", "hedef": "kule", "mesafe_m": None}]}, "guven": 0.85},
    }
    sonuc = melez_v2.birlestir(ogeler, kural_c, model_c, tau=0.5, kilit_acik=True)
    # 1. öğede güvenlik kilidi var -> modelin %99 emin tahminine rağmen REDDET korunur!
    assert sonuc[0]["tahmin"]["tip"] == "reddet"
    assert sonuc[0]["kaynak"] == "kural_v2_kilit"
    # 2. öğede güvenlik kilidi yok ve model güveni >= 0.5 -> model devreye girer
    assert sonuc[1]["tahmin"]["tip"] == "plan"
    assert sonuc[1]["kaynak"] == "model_v3"
