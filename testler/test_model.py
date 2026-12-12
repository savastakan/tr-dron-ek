"""A4b model, tokenizer ve çözüm testleri. Çalıştır: .venv/bin/python -m pytest -q testler/test_model.py"""
import sys
from pathlib import Path

import pytest
import torch

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from trdronek.model.ag import (  # noqa: E402
    ADIM1,
    ADIM23,
    DONUS,
    GORELI,
    MLM,
    SOZCUK_ETIKET,
    YON,
    Ayar,
    Gorev,
    parametre_sayisi,
    rope,
)
from trdronek.model.metin import cumle_on_belirtecleri, kucuk  # noqa: E402
from trdronek.model.veri import (  # noqa: E402
    coz,
    hedefler,
    jsonl,
    ornek,
    yerler_oku,
    yigin,
)

DERLEM = KOK / "veri" / "derlem"
tok_var = pytest.mark.skipif(not (DERLEM / "tok_ek.json").exists(), reason="tokenizer eğitilmedi")


def test_kucuk_turkce():
    assert kucuk("İNME IŞIK") == "inme ışık"


def test_on_belirtec_sozcuk_indisi():
    p, i = cumle_on_belirtecleri(["Direğe", "1,5", "metre", "yaklaş."])
    assert p == ["direğe", "1", ",", "5", "metre", "yaklaş", "."]
    assert i == [0, 1, 1, 1, 2, 3, 3]


def test_parametre_sayisi_yapilandirma_b():
    a = Ayar()
    g = Gorev(a)
    # 02-model.md B: gömme 458 752 + katmanlar 463 936 + son LN 224 = 922 912
    assert parametre_sayisi(g.kod) == 922_912
    assert parametre_sayisi(g) == 938_506
    assert parametre_sayisi(MLM(a)) - parametre_sayisi(g.kod) == 16_976  # dönüşüm + LN + yanlılık


def test_sinif_sayilari_tasarim_4():
    assert len(ADIM1) == 21 and len(ADIM23) == 16
    assert len(SOZCUK_ETIKET) == 46 and SOZCUK_ETIKET[0] == "O"


def test_rope_konum0_degistirmez_normu_korur():
    x = torch.randn(1, 2, 5, 56)
    hd = 56
    frek = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
    aci = torch.arange(5).float()[:, None] * frek[None]
    y = rope(x, aci.cos(), aci.sin())
    assert torch.allclose(y[..., 0, :], x[..., 0, :])
    assert torch.allclose(y.norm(dim=-1), x.norm(dim=-1), atol=1e-5)


@tok_var
@pytest.mark.parametrize("tur", ["bpe", "ek"])
def test_tokenizer_sozcuk_hizasi(tur):
    from trdronek.model.tokenizer import yukle
    tok = yukle(tur, DERLEM)
    assert tok.vocab_boyutu == 4096
    soz = ["Lütfen", "direğe", "on", "beş", "metre", "yaklaş."]
    ids, widx = tok.encode_sozcukler(soz)
    assert len(ids) == len(widx) and 1 not in ids  # UNK yok
    assert sorted(set(widx)) == list(range(len(soz)))
    assert widx == sorted(widx)


@tok_var
def test_ek_tokenizer_morfem_siniri():
    from trdronek.model.tokenizer import yukle
    tok = yukle("ek", DERLEM)
    assert tok.parcalar(tok.encode_sozcukler(["inmemelisin"])[0]) == ["in", "##me", "##meli", "##sin"]
    assert tok.parcalar(tok.encode_sozcukler(["binadan"])[0]) == ["bina", "##dan"]


def _mukemmel_cikti(h, n_soz):
    """Altın hedeflerden tek-sıcak logitler (çözüm mantığını ağdan bağımsız sınar)."""
    def bir(n, i):
        v = torch.full((n,), -10.0)
        v[i] = 10.0
        return v
    return {
        "adim1": bir(len(ADIM1), h["adim1"])[None], "adim2": bir(len(ADIM23), h["adim2"])[None],
        "adim3": bir(len(ADIM23), h["adim3"])[None],
        "yon": torch.stack([bir(len(YON), i) for i in h["yon"]])[None],
        "goreli": torch.stack([bir(len(GORELI), i) for i in h["goreli"]])[None],
        "donus": torch.stack([bir(len(DONUS), i) for i in h["donus"]])[None],
        "sozcuk": torch.stack([bir(len(SOZCUK_ETIKET), i) for i in h["sozcuk"]])[None][:, :n_soz],
    }


@pytest.mark.parametrize("bolum", ["egitim", "gelistirme"])
def test_hedef_cozum_gidis_donus(bolum):
    """A4a etiketlerinden başlık hedefi -> mükemmel logit -> coz() altını birebir vermeli."""
    altin = {o["id"]: o["altin"] for o in jsonl(KOK / f"veri/pilot/{bolum}.jsonl")}
    yer = yerler_oku(KOK / "src/trdronek/taban/yerler_pilot.txt")
    hatali = []
    for k in jsonl(KOK / f"veri/pilot/{bolum}_etiket.jsonl"):
        c = _mukemmel_cikti(hedefler(k), len(k["sozcukler"]))
        plan, guven, tip = coz(c, 0, k["sozcukler"], yer)
        if plan != altin[k["id"]]:
            hatali.append((k["id"], plan, altin[k["id"]]))
    assert not hatali, hatali[:3]


@tok_var
def test_gorev_ileri_gecis_ve_yigin():
    from trdronek.model.tokenizer import yukle
    tok = yukle("bpe", DERLEM)
    kay = jsonl(KOK / "veri/pilot/gelistirme_etiket.jsonl")[:4]
    y = yigin([ornek(tok, k["sozcukler"], k) for k in kay])
    m = Gorev(Ayar()).eval()
    c = m(y["ids"], y["dolgu"], y["widx"], y["n_soz"])
    assert c["adim1"].shape == (4, 21)
    assert c["sozcuk"].shape[:2] == (4, int(y["n_soz"].max()))
    assert torch.isfinite(c["sozcuk"]).all()


def test_yer_bitleri_cekimli_bicim():
    from trdronek.model.veri import yer_bitleri
    yer = ["direk", "ağaç", "kule"]
    assert yer_bitleri(["Direğe", "on", "metre", "yaklaş."], yer) == [1, 0, 0, 0]
    assert yer_bitleri(["agaca", "kuleden", "in"], yer) == [1, 1, 0]
    assert yer_bitleri(["in"], None) == [0]


def test_yer_ozelligi_parametre_maliyeti():
    a = Ayar()
    assert parametre_sayisi(Gorev(a, yer_ozelligi=True)) - parametre_sayisi(Gorev(a)) == a.d == 112
