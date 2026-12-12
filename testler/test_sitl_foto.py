"""sitl/yurutucu.foto: ArduPilot çoklu çekimde 0 s aralığı reddeder (AP_Camera::take_multiple_pictures),
bu yüzden aralık verilmemiş çoklu çekimde sıfırdan büyük bir aralık gönderilmeli."""
import os
import sys

import pytest

pytest.importorskip("pymavlink")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sitl"))
import yurutucu as Y  # noqa: E402


class SahteArac:
    def __init__(self):
        self.gonderilen = []
        self.beklenen = 0.0

    def long(self, komut, *param):
        self.gonderilen.append((komut, param))

    def sim_bekle(self, s):
        self.beklenen += s


def _gonder(**arg):
    a = SahteArac()
    Y.foto(a, **arg)
    (komut, (kimlik, aralik, adet, _)), = a.gonderilen
    assert komut == Y.M.MAV_CMD_IMAGE_START_CAPTURE and kimlik == 0
    return aralik, adet, a.beklenen


def test_tek_foto_araliksiz():
    assert _gonder(adet=1, aralik_s=None)[:2] == (0, 1)


def test_coklu_foto_araliksiz_sifir_gondermez():
    aralik, adet, bekleme = _gonder(adet=3, aralik_s=None)
    assert aralik > 0 and adet == 3
    assert bekleme >= aralik * adet


def test_coklu_foto_verilen_aralik_korunur():
    assert _gonder(adet=3, aralik_s=2)[:2] == (2, 3)
