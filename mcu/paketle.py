"""GorevV4 int8 modelini ve tokenizer tablosunu tek bir ≤ 1 MiB düz ikili (.tdk) MCU paketine dönüştürür.

Biçim (little-endian, sıfır hizalama boşluğu):
  1) 52 baytlık TrdHeader
  2) 991.252 baytlık sıkılaştırılmış int8 ağırlık + fp16 ölçek/yanlılık bloğu
  3) Sıkılaştırılmış tokenizer bloğu:
     - Ek2: 4096 adet '\0' sonlandırmalı UTF-8 dizesi (26.540 B)
     - BPE: 4096 adet '\0' sonlandırmalı UTF-8 dizesi (24.916 B) + 3971 × (uint16 a, uint16 b) (15.884 B)
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import numpy as np
import torch

BIR_MIB = 1_048_576
HEADER_FMT = "<4s14H3I2f"
assert struct.calcsize(HEADER_FMT) == 52


def _i8_blok(paket: dict, ad: str, out_dim: int, in_dim: int) -> bytes:
    kayit = paket[ad]
    assert kayit["tip"] == "int8", f"{ad} int8 değil: {kayit['tip']}"
    q = kayit["q"].detach().cpu().numpy().astype(np.int8)
    s = kayit["olcek"].detach().cpu().numpy().astype(np.float16)
    assert q.shape == (out_dim, in_dim), f"{ad} q biçim hatası: {q.shape}"
    assert s.shape == (out_dim,), f"{ad} ölçek biçim hatası: {s.shape}"
    return q.tobytes(order="C") + s.view(np.uint16).tobytes(order="C")


def _f16_blok(paket: dict, ad: str, n: int) -> bytes:
    kayit = paket[ad]
    assert kayit["tip"] == "fp16", f"{ad} fp16 değil: {kayit['tip']}"
    v = kayit["v"].detach().cpu().numpy().astype(np.float16).reshape(-1)
    assert v.size == n, f"{ad} fp16 boyut hatası: {v.size} != {n}"
    return v.view(np.uint16).tobytes(order="C")


def tokenizer_paketle(tok_yolu: Path, tur: str) -> tuple[bytes, bytes, int, int]:
    d = json.loads(tok_yolu.read_text(encoding="utf-8"))
    if tur == "bpe":
        vocab_map = d["model"]["vocab"]
        ters = [""] * len(vocab_map)
        for s, idx in vocab_map.items():
            ters[idx] = s
        vocab_bytes = b"".join(s.encode("utf-8") + b"\x00" for s in ters)
        merges = d["model"]["merges"]
        outs = [vocab_map[a + b] for a, b in merges]
        merge_base = outs[0]
        assert outs == list(range(merge_base, merge_base + len(outs))), "BPE merge çıkışları ardışık değil"
        merges_bytes = b"".join(struct.pack("<HH", vocab_map[a], vocab_map[b]) for a, b in merges)
        return vocab_bytes, merges_bytes, len(merges), merge_base
    vocab_map = d["vocab"]
    ters = [""] * len(vocab_map)
    for s, idx in vocab_map.items():
        ters[idx] = s
    vocab_bytes = b"".join(s.encode("utf-8") + b"\x00" for s in ters)
    return vocab_bytes, b"", 0, 0


def paketle(kosu_dizini: Path, tur: str, tok_yolu: Path, cikti: Path) -> dict:
    veri = torch.load(kosu_dizini / "en_iyi_int8.pt", map_location="cpu", weights_only=True)
    paket = veri["paket"]
    gunluk = json.loads((kosu_dizini / "gunluk.json").read_text(encoding="utf-8"))
    T_cal = float(gunluk.get("T", 1.0))
    esik = float(gunluk.get("esik", 0.0))

    V, e, d, L, f, h = 4096, 40, 120, 6, 288, 4
    oz_dim, char_v, char_d, sonek_len = 8, 48, 12, 6

    parcalar = [
        _i8_blok(paket, "kod.gom.weight", V, e),
        _i8_blok(paket, "kod.gom_proj.weight", d, e),
        _f16_blok(paket, "kod.gom_proj.bias", d),
        _i8_blok(paket, "ozellik_proj.weight", d, oz_dim),
        _i8_blok(paket, "char_gom.weight", char_v, char_d),
        _i8_blok(paket, "char_proj.weight", d, sonek_len * char_d),
    ]
    for i in range(L):
        p = f"kod.katmanlar.{i}"
        parcalar += [
            _f16_blok(paket, f"{p}.ln1.weight", d),
            _f16_blok(paket, f"{p}.ln1.bias", d),
            _i8_blok(paket, f"{p}.qkv.weight", 3 * d, d),
            _f16_blok(paket, f"{p}.qkv.bias", 3 * d),
            _i8_blok(paket, f"{p}.o.weight", d, d),
            _f16_blok(paket, f"{p}.o.bias", d),
            _f16_blok(paket, f"{p}.ln2.weight", d),
            _f16_blok(paket, f"{p}.ln2.bias", d),
            _i8_blok(paket, f"{p}.f1.weight", f, d),
            _f16_blok(paket, f"{p}.f1.bias", f),
            _i8_blok(paket, f"{p}.f2.weight", d, f),
            _f16_blok(paket, f"{p}.f2.bias", d),
        ]
    parcalar += [
        _f16_blok(paket, "kod.ln.weight", d),
        _f16_blok(paket, "kod.ln.bias", d),
        _f16_blok(paket, "adim_sorgu", 3 * d),
        _i8_blok(paket, "adim1.weight", 21, d),
        _f16_blok(paket, "adim1.bias", 21),
        _i8_blok(paket, "adim2.weight", 16, d),
        _f16_blok(paket, "adim2.bias", 16),
        _i8_blok(paket, "adim3.weight", 16, d),
        _f16_blok(paket, "adim3.bias", 16),
        _i8_blok(paket, "yon.weight", 7, d),
        _f16_blok(paket, "yon.bias", 7),
        _f16_blok(paket, "goreli.weight", 3 * d),
        _f16_blok(paket, "goreli.bias", 3),
        _f16_blok(paket, "donus.weight", 3 * d),
        _f16_blok(paket, "donus.bias", 3),
        _i8_blok(paket, "sozcuk.weight", 46, d),
        _f16_blok(paket, "sozcuk.bias", 46),
    ]
    weights_bytes = b"".join(parcalar)
    assert len(weights_bytes) == veri["rapor"]["toplam_agirlik_bayt"], (
        len(weights_bytes), veri["rapor"]["toplam_agirlik_bayt"]
    )

    vocab_bytes, merges_bytes, n_merges, merge_base = tokenizer_paketle(tok_yolu, tur)
    tok_type = 1 if tur == "bpe" else 0
    hdr = struct.pack(
        HEADER_FMT,
        b"TDK4", 4, tok_type,
        V, e, d, L, f, h,
        oz_dim, char_v, char_d, sonek_len,
        n_merges, merge_base,
        len(weights_bytes), len(vocab_bytes), len(merges_bytes),
        T_cal, esik,
    )
    blob = hdr + weights_bytes + vocab_bytes + merges_bytes
    assert len(blob) <= BIR_MIB, f"MCU paketi 1 MiB sınırını aştı: {len(blob)} > {BIR_MIB}"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_bytes(blob)
    return {
        "dosya": str(cikti),
        "tur": tur,
        "baslik_bayt": len(hdr),
        "agirlik_bayt": len(weights_bytes),
        "tok_vocab_bayt": len(vocab_bytes),
        "tok_merges_bayt": len(merges_bytes),
        "toplam_bayt": len(blob),
        "toplam_kb": round(len(blob) / 1024, 2),
        "bir_mib_bosluk_bayt": BIR_MIB - len(blob),
        "bir_mib_icinde": len(blob) <= BIR_MIB,
        "T_cal": T_cal,
        "esik": esik,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kosu", required=True)
    ap.add_argument("--tur", required=True, choices=["ek2", "bpe"])
    ap.add_argument("--tok", required=True)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    r = paketle(Path(a.kosu), a.tur, Path(a.tok), Path(a.cikti))
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
