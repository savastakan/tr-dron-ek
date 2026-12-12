"""Tur 4 model testleri: karakter son-ek modülü, kesin ≤ 1 MiB int8 bütçesi (BPE ve Ek2), ileri/geri geçiş."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "egitim"))

torch = pytest.importorskip("torch")

from trdronek.model.ag_v3 import MLMV3
from trdronek.model.ag_v4 import AyarV4, CHAR_PAD, GorevV4, SONEK_UZUNLUK, kodlayici_yukle_v4, parametre_sayisi
from trdronek.model.nicem import BIR_MIB, geri_yukle_int8, kaydet_int8, nicemle_paket
from trdronek.model.veri_v4 import sonek_kodla


@pytest.mark.parametrize("tok_dosya", ["tok_bpe.json", "tok_ek2.json"])
def test_gorev_v4_kesin_bir_mib_icinde(tmp_path, tok_dosya):
    ayar = AyarV4()
    model = GorevV4(ayar)
    n_param = parametre_sayisi(model)
    assert 955_000 <= n_param <= 970_000, n_param
    tok_yol = KOK / "veri" / "derlem" / tok_dosya
    rapor = kaydet_int8(model, tmp_path / "m4_int8.pt", tok_yolu=tok_yol if tok_yol.exists() else None)
    assert rapor["bir_mib_icinde"] is True, rapor
    if tok_yol.exists():
        assert rapor["cihaz_bir_mib_icinde"] is True, rapor
        assert rapor["toplam_cihaz_bayt"] < BIR_MIB, rapor


def test_sonek_kodla_ve_gorev_v4_ileri_int8():
    s1 = sonek_kodla("İnme.")
    s2 = sonek_kodla("İnm.")
    assert len(s1) == SONEK_UZUNLUK and len(s2) == SONEK_UZUNLUK
    assert s1 != s2 and s1[0] == CHAR_PAD

    ayar = AyarV4(V=256, e=16, d=48, L=2, f=96, h=4, azami_uzunluk=32, ozellik_sayisi=8, karakter_ek=True)
    mlm = MLMV3(ayar)
    gorev = GorevV4(ayar)
    kodlayici_yukle_v4(gorev, mlm.state_dict())

    ids = torch.randint(5, 256, (2, 8))
    dolgu = torch.ones((2, 8), dtype=torch.bool)
    widx = torch.tensor([[-1, 0, 1, 1, 2, -1, -1, -1], [-1, 0, 0, 1, -1, -1, -1, -1]])
    n_soz = torch.tensor([3, 2])
    oz = torch.zeros((2, 8, 8))
    sonek = torch.randint(0, 48, (2, 8, SONEK_UZUNLUK))

    gorev.eval()
    with torch.no_grad():
        c1 = gorev(ids, dolgu, widx, n_soz, oz, sonek)
    paket, _ = nicemle_paket(gorev)
    gorev_q = geri_yukle_int8(gorev, paket)
    gorev_q.eval()
    with torch.no_grad():
        c2 = gorev_q(ids, dolgu, widx, n_soz, oz, sonek)
    assert (c1["adim1"] - c2["adim1"]).abs().max().item() < 0.05
