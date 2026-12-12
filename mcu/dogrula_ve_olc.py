"""C99 MCU int8 motorunu paketler, PyTorch int8 ile bit-yakın eşdeğerliğini ve
saf-C on-MCU tokenizer başarımını onay3 (500 öğe) üzerinde doğrular.

Çıktı: calisma/tur4/mcu/mcu_rapor.json
"""

from __future__ import annotations

import json
import struct
import subprocess
from pathlib import Path

import numpy as np
import torch

from trdronek import puanla
from trdronek.model.ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON
from trdronek.model.ag_v4 import AyarV4, GorevV4
from trdronek.model.metin import cumle_on_belirtecleri, harf_mi
from trdronek.model.nicem import geri_yukle_int8
from trdronek.model.tokenizer import CLS, SEP, yukle
from trdronek.model.veri import coz, yerler_oku
from trdronek.model.veri_v4 import ornek_v4, sonek_kodla, yigin_v4
from trdronek.model.veri_v3 import sozcuk_ozellikleri

import paketle as mcu_paketle

KOK = Path(__file__).resolve().parents[1]
ONAY3 = KOK / "veri/onay3/onay3.jsonl"
YERLER3 = KOK / "veri/onay3/yerler.txt"
DERLEM = KOK / "veri/derlem"
CIKTI = KOK / "calisma/tur4/mcu"
IKILI = CIKTI / "trdronek_mcu"


def oku_jsonl(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def girdi_paketi_yaz(ornekler: list[dict], yol: Path):
    parcalar = [struct.pack("<I", len(ornekler))]
    for o in ornekler:
        T = len(o["ids"])
        W = o["n_soz"]
        parcalar.append(struct.pack("<ii", T, W))
        parcalar.append(np.asarray(o["ids"], dtype=np.int32).tobytes())
        parcalar.append(np.asarray(o["widx"], dtype=np.int32).tobytes())
        parcalar.append(np.asarray(o["oz"], dtype=np.float32).reshape(T, 8).tobytes())
        parcalar.append(np.asarray(o["sonek"], dtype=np.uint8).reshape(T, 6).tobytes())
    yol.write_bytes(b"".join(parcalar))


def cikti_oku(yol: Path, ornekler: list[dict]) -> list[dict]:
    ham = yol.read_bytes()
    off = 0
    out = []

    def al(shape):
        nonlocal off
        n = int(np.prod(shape))
        arr = np.frombuffer(ham, dtype=np.float32, count=n, offset=off).reshape(shape).copy()
        off += n * 4
        return torch.from_numpy(arr)

    for o in ornekler:
        W = o["n_soz"]
        out.append({
            "adim1": al((1, len(ADIM1))),
            "adim2": al((1, len(ADIM23))),
            "adim3": al((1, len(ADIM23))),
            "yon": al((1, 3, len(YON))),
            "goreli": al((1, 3, len(GORELI))),
            "donus": al((1, 3, len(DONUS))),
            "sozcuk": al((1, W, len(SOZCUK_ETIKET))),
        })
    assert off == len(ham), (off, len(ham))
    return out


def c_ile_tokenla(tdk_yolu: Path, ogeler: list[dict], yerler, tur: str) -> tuple[list[dict], list[list[int]]]:
    """Saf C99 on-MCU tokenizer ile tüm onay3 ön-belirteçlerini kodlar."""
    pretoks = []
    araliklar = []
    for o in ogeler:
        soz = o["metin"].split(" ")
        parcalar, indis = cumle_on_belirtecleri(soz)
        bas = len(pretoks)
        for p in parcalar:
            pretoks.append((1 if harf_mi(p) else 0, p))
        araliklar.append((soz, indis, bas, len(pretoks)))

    tsv = CIKTI / f"pretok_{tur}.tsv"
    tsv.write_text("".join(f"{a}\t{p}\n" for a, p in pretoks), encoding="utf-8")
    r = subprocess.run([str(IKILI), "--tok-test", str(tdk_yolu), str(tsv)],
                       check=True, capture_output=True, text=True)
    satirlar = r.stdout.splitlines()
    assert len(satirlar) == len(pretoks), (len(satirlar), len(pretoks))
    c_parca_ids = [[int(x) for x in s.split()] if s.strip() else [] for s in satirlar]

    c_ornekler = []
    ham_ids_list = []
    for soz, indis, bas, bit in araliklar:
        ids = [CLS]
        widx = [-1]
        for k, pids in enumerate(c_parca_ids[bas:bit]):
            for tid in pids:
                ids.append(tid)
                widx.append(indis[k])
        ids = ids[:127] + [SEP]
        widx = widx[:127] + [-1]
        ham_ids_list.append(ids)

        soz_oz = sozcuk_ozellikleri(soz, yerler, "tam")
        oz = [soz_oz[w] if w >= 0 else [0.0] * 8 for w in widx]
        soz_sn = [sonek_kodla(w) for w in soz]
        sonek = [soz_sn[w] if w >= 0 else [0] * 6 for w in widx]
        c_ornekler.append({
            "ids": ids, "widx": widx, "n_soz": len(soz), "oz": oz, "oz_dim": 8, "sonek": sonek
        })
    return c_ornekler, ham_ids_list


def kod_boyutu_olc() -> dict:
    o_yolu = CIKTI / "trdronek_mcu_os.o"
    r = subprocess.run(["size", str(o_yolu)], check=True, capture_output=True, text=True)
    satir = r.stdout.strip().splitlines()[-1].split()
    return {
        "text_bytes": int(satir[0]),
        "data_bytes": int(satir[1]),
        "bss_bytes": int(satir[2]),
        "total_obj_bytes": int(satir[3]),
    }


def degerlendir_model(ad: str, tur: str, tok_dosya: str, ogeler: list[dict], yerler, reps: int = 5) -> dict:
    kosu = KOK / "calisma/tur4" / ad
    tdk = CIKTI / f"{ad}.tdk"
    paket_bilgi = mcu_paketle.paketle(kosu, tur, DERLEM / tok_dosya, tdk)

    tok = yukle(tur, DERLEM)
    gunluk = json.loads((kosu / "gunluk.json").read_text(encoding="utf-8"))
    T_cal = float(gunluk["T"])

    ayar = AyarV4(ozellik_sayisi=8, karakter_ek=True)
    model_fp = GorevV4(ayar)
    paket_int8 = torch.load(kosu / "en_iyi_int8.pt", map_location="cpu", weights_only=True)["paket"]
    model_pt = geri_yukle_int8(model_fp, paket_int8).eval()

    # 1) PyTorch int8 ile aynı girdiler üzerinden bit-yakın C99 doğrulaması
    py_orn = [ornek_v4(tok, o["metin"].split(" "), None, yerler, ozellik_modu="tam") for o in ogeler]
    in_bin = CIKTI / f"in_{ad}.bin"
    out_bin = CIKTI / f"out_{ad}.bin"
    girdi_paketi_yaz(py_orn, in_bin)

    r_c = subprocess.run([str(IKILI), "--verify", str(tdk), str(in_bin), str(out_bin), str(reps)],
                         check=True, capture_output=True, text=True)
    c_stats = json.loads(r_c.stdout.strip())
    c_outs = cikti_oku(out_bin, py_orn)

    max_fark = {k: 0.0 for k in ("adim1", "adim2", "adim3", "yon", "goreli", "donus", "sozcuk")}
    esit_plan = 0
    tah_pt, tah_c = [], []

    with torch.no_grad():
        for i, (o, orn) in enumerate(zip(ogeler, py_orn)):
            y = yigin_v4([orn], "cpu")
            pt_c = model_pt(y["ids"], y["dolgu"], y["widx"], y["n_soz"], y["oz"], y["sonek"])
            cc = c_outs[i]
            for k in max_fark:
                f = float((pt_c[k].float() - cc[k].float()).abs().max().item())
                if f > max_fark[k]:
                    max_fark[k] = f
            soz = o["metin"].split(" ")
            p_pt, g_pt, t_pt = coz(pt_c, 0, soz, yerler, T=T_cal)
            p_c, g_c, t_c = coz(cc, 0, soz, yerler, T=T_cal)
            if p_pt == p_c:
                esit_plan += 1
            tah_pt.append({"id": o["id"], "tahmin": p_pt, "guven": round(g_pt, 6), "cozum": t_pt})
            tah_c.append({"id": o["id"], "tahmin": p_c, "guven": round(g_c, 6), "cozum": t_c})

    s_pt, _ = puanla.puanla(ogeler, tah_pt, bootstrap=0)
    s_c, _ = puanla.puanla(ogeler, tah_c, bootstrap=0)

    # 2) Saf-C on-MCU tokenizer (sıfır Zemberek önbelleği) doğrulaması
    c_tok_orn, c_tok_ids = c_ile_tokenla(tdk, ogeler, yerler, tur)
    tok_eslesme = sum(a["ids"] == b for a, b in zip(py_orn, c_tok_ids))
    in_ctok = CIKTI / f"in_{ad}_ctok.bin"
    out_ctok = CIKTI / f"out_{ad}_ctok.bin"
    girdi_paketi_yaz(c_tok_orn, in_ctok)
    subprocess.run([str(IKILI), "--verify", str(tdk), str(in_ctok), str(out_ctok), "1"],
                   check=True, capture_output=True, text=True)
    c_tok_outs = cikti_oku(out_ctok, c_tok_orn)
    tah_ctok = []
    for i, o in enumerate(ogeler):
        soz = o["metin"].split(" ")
        p_t, g_t, t_t = coz(c_tok_outs[i], 0, soz, yerler, T=T_cal)
        tah_ctok.append({"id": o["id"], "tahmin": p_t, "guven": round(g_t, 6), "cozum": t_t})
    s_ctok, _ = puanla.puanla(ogeler, tah_ctok, bootstrap=0)
    ret_idx = [i for i, o in enumerate(ogeler) if o["altin"]["tip"] == "reddet"]
    ret_yur_ctok = sum(tah_ctok[i]["tahmin"]["tip"] == "plan" for i in ret_idx) / len(ret_idx)

    # Analitik MCU gecikme kestirimi (ölçülen gerçek MAC sayısından — şeffaf modelleme):
    # ESP32-S3: 240 MHz Xtensa LX7 (skaler FPU ~0.35-0.70 MAC/çevrim, PIE int8 SIMD ~2.0-3.5 MAC/çevrim)
    # STM32H7 (Cortex-M7): 480 MHz (skaler FPU ~0.50-0.80 MAC/çevrim, CMSIS-NN int8 ~2.5-4.0 MAC/çevrim)
    macs = c_stats["mean_macs"]
    esp32s3_skaler_ms = (macs / (240e6 * 0.50)) * 1e3
    esp32s3_simd_ms = (macs / (240e6 * 2.50)) * 1e3
    cm7_skaler_ms = (macs / (480e6 * 0.65)) * 1e3
    cm7_simd_ms = (macs / (480e6 * 3.00)) * 1e3

    return {
        "model": ad,
        "tur": tur,
        "paket": paket_bilgi,
        "c_stats": c_stats,
        "max_abs_logit_farki": {k: round(v, 7) for k, v in max_fark.items()},
        "plan_eslesmesi": f"{esit_plan}/{len(ogeler)}",
        "pytorch_int8_onay3": {
            "cd": round(s_pt["genel"]["metrik"]["cift_dogrulugu"], 4),
            "yy": round(s_pt["genel"]["metrik"]["yanlis_yurutme"], 4),
            "oc": round(s_pt["genel"]["metrik"]["olumsuzluk_cevirme"], 4),
        },
        "c99_int8_onay3": {
            "cd": round(s_c["genel"]["metrik"]["cift_dogrulugu"], 4),
            "yy": round(s_c["genel"]["metrik"]["yanlis_yurutme"], 4),
            "oc": round(s_c["genel"]["metrik"]["olumsuzluk_cevirme"], 4),
        },
        "saf_c_tokenizer_onay3": {
            "token_id_birebir_eslesme": f"{tok_eslesme}/{len(ogeler)}",
            "cd": round(s_ctok["genel"]["metrik"]["cift_dogrulugu"], 4),
            "yy": round(s_ctok["genel"]["metrik"]["yanlis_yurutme"], 4),
            "oc": round(s_ctok["genel"]["metrik"]["olumsuzluk_cevirme"], 4),
            "ret_yur": round(ret_yur_ctok, 4),
        },
        "analitik_mcu_gecikme_ms": {
            "not": "Gerçek ölçülen ortalama MAC sayısından analitik kestirim; gerçek kart ölçümü değildir.",
            "esp32s3_240mhz_skaler_fpu_ms": round(esp32s3_skaler_ms, 1),
            "esp32s3_240mhz_pie_simd_ms": round(esp32s3_simd_ms, 1),
            "cortex_m7_480mhz_skaler_ms": round(cm7_skaler_ms, 1),
            "cortex_m7_480mhz_cmsis_nn_ms": round(cm7_simd_ms, 1),
        },
    }


def main():
    ogeler = oku_jsonl(ONAY3)
    yerler = yerler_oku(YERLER3)
    kod_boyut = kod_boyutu_olc()
    rapor = {
        "kod_boyutu_os": kod_boyut,
        "modeller": [
            degerlendir_model("v4_bpe_t0", "bpe", "tok_bpe.json", ogeler, yerler, reps=5),
            degerlendir_model("v4_ek2_t0", "ek2", "tok_ek2.json", ogeler, yerler, reps=5),
        ],
    }
    for m in rapor["modeller"]:
        m["toplam_flash_bayt"] = m["paket"]["toplam_bayt"] + kod_boyut["text_bytes"] + kod_boyut["data_bytes"]
        m["toplam_flash_kb"] = round(m["toplam_flash_bayt"] / 1024, 2)
        m["flash_bir_mib_icinde"] = m["toplam_flash_bayt"] <= 1_048_576
        m["toplam_statik_sram_bayt"] = (
            m["c_stats"]["sram_arena_bytes"]
            + m["c_stats"]["sram_model_index_bytes"]
            + m["c_stats"]["sram_out_bytes"]
        )
        m["toplam_statik_sram_kb"] = round(m["toplam_statik_sram_bayt"] / 1024, 2)

    out_json = CIKTI / "mcu_rapor.json"
    out_json.write_text(json.dumps(rapor, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(rapor, indent=2, ensure_ascii=False))
    print("yazıldı:", out_json)


if __name__ == "__main__":
    main()
