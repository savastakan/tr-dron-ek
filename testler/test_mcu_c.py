"""C99 MCU int8 çalışma zamanı, <1 MiB .tdk ikili paketi ve PyTorch eşdeğerlik testleri."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
MCU_DIR = KOK / "mcu"
OUT_DIR = KOK / "calisma/tur4/mcu"
RAPOR_YOL = OUT_DIR / "mcu_rapor.json"


def test_c99_sifir_uyari_derlenir(tmp_path):
    obj = tmp_path / "trdronek_mcu.o"
    r = subprocess.run(
        ["gcc", "-Os", "-std=c99", "-Wall", "-Wextra", "-Werror", "-c",
         str(MCU_DIR / "trdronek_mcu.c"), "-o", str(obj)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    assert obj.exists()


def test_tdk_ve_kod_bir_mib_icinde():
    if not RAPOR_YOL.exists():
        pytest.skip("mcu_rapor.json henüz üretilmemiş")
    rapor = json.loads(RAPOR_YOL.read_text(encoding="utf-8"))
    assert rapor["kod_boyutu_os"]["text_bytes"] < 16_384
    assert rapor["kod_boyutu_os"]["bss_bytes"] == 0
    for m in rapor["modeller"]:
        assert m["paket"]["bir_mib_icinde"] is True
        assert m["flash_bir_mib_icinde"] is True
        assert m["toplam_flash_bayt"] <= 1_048_576
        # ESP32-S3 (512 KB dahili SRAM) içinde rahat sığmalı
        assert m["toplam_statik_sram_bayt"] < 256 * 1024


def test_c99_pytorch_esdegerligi():
    if not RAPOR_YOL.exists():
        pytest.skip("mcu_rapor.json henüz üretilmemiş")
    rapor = json.loads(RAPOR_YOL.read_text(encoding="utf-8"))
    for m in rapor["modeller"]:
        assert m["plan_eslesmesi"] == "500/500"
        assert m["c99_int8_onay3"] == m["pytorch_int8_onay3"]
        for bas, fark in m["max_abs_logit_farki"].items():
            assert fark < 1e-4, f"{m['model']} {bas} farkı yüksek: {fark}"
        if m["tur"] == "bpe":
            assert m["saf_c_tokenizer_onay3"]["token_id_birebir_eslesme"] == "500/500"
            assert m["saf_c_tokenizer_onay3"]["cd"] == m["c99_int8_onay3"]["cd"]
