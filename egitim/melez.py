"""Melez sistem: kural tabanı "anlamadım" derse modelin tahminini kullan.

Yeni eğitim yapmaz; var olan tahmin dosyalarını birleştirir ve puanlar.
Plan: docs/onay/melez-plan.md
"""
import json
import statistics as st
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
C = KOK / "calisma" / "melez"
PY = sys.executable
PILOT_YER = KOK / "src/trdronek/taban/yerler_pilot.txt"
KUMELER = {  # ad: (altın, yer sözlüğü, model tahmin dizini kalıbı, model tahmin adı)
    "pilot_test": ("veri/pilot/test.jsonl", PILOT_YER, "calisma/tur2/{k}", "pilot_test"),
    "serbest": ("veri/zor/serbest.jsonl", KOK / "veri/zor/serbest_yerler.txt", "calisma/tur2/{k}", "serbest"),
    "gurultu": ("veri/zor/gurultu.jsonl", PILOT_YER, "calisma/tur2/{k}", "gurultu"),
    "uzun": ("veri/zor/uzun.jsonl", PILOT_YER, "calisma/tur2/{k}", "uzun"),
    "kalip_ayrik": ("veri/zor/kalip_ayrik.jsonl", PILOT_YER, "calisma/tur2/{k}", "kalip_ayrik"),
    "yeni_sozcuk": ("veri/zor/yeni_sozcuk.jsonl", KOK / "veri/zor/yeni_sozcuk_yerler.txt", "calisma/tur2/{k}", "yeni_sozcuk"),
    "bozuk_ek": ("veri/zor/bozuk_ek.jsonl", PILOT_YER, "calisma/tur2/{k}", "bozuk_ek"),
    "onay": ("veri/onay/onay.jsonl", KOK / "veri/onay/yerler.txt", "calisma/onay/{k}", "onay"),
}
DUSME = {"A": {"anlasilmadi"}, "B": {"anlasilmadi", "eksik_arguman"}}


def oku(yol):
    """JSON Lines dosyasını kimliğe göre sözlük olarak okur; okunamazsa yolu söyleyerek durur."""
    try:
        with open(yol, encoding="utf-8") as f:
            kayitlar = [json.loads(s) for s in f if s.strip()]
        return {k["id"]: k for k in kayitlar}
    except (OSError, ValueError, KeyError) as e:
        raise RuntimeError(f"okunamadı: {yol}: {e}") from e


def calistir(*arg):
    r = subprocess.run([PY, *map(str, arg)], capture_output=True, text=True, cwd=KOK)
    if r.returncode != 0:
        raise RuntimeError(f"{arg}: {r.stderr[-400:]}")


def kural_tahmin(kume, taban):
    altin, yer, _, _ = KUMELER[kume]
    cikti = C / f"{kume}_{taban}.jsonl"
    if taban == "kural":
        calistir("-m", "trdronek.taban.kural", altin, cikti)
    else:
        calistir("-m", "trdronek.taban.kural_sozluk", "--yerler", yer, altin, cikti)
    return oku(cikti)


def puanla(kume, tahmin_yolu, etiket):
    altin = KUMELER[kume][0]
    j = C / f"p_{kume}_{etiket}.json"
    calistir("-m", "trdronek.puanla", altin, tahmin_yolu, "--bootstrap", "200", "--json", j)
    try:
        return json.loads(j.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RuntimeError(f"puan dosyası okunamadı: {j}: {e}") from e


def ozet(kume, tahmin, etiket):
    """Tahmin sözlüğünü yazar, puanlar; ölçüleri döndürür."""
    yol = C / f"t_{kume}_{etiket}.jsonl"
    try:
        with open(yol, "w", encoding="utf-8") as f:
            for i, t in tahmin.items():
                f.write(json.dumps({"id": i, "tahmin": t}, ensure_ascii=False) + "\n")
    except OSError as e:
        raise RuntimeError(f"yazılamadı: {yol}: {e}") from e
    p = puanla(kume, yol, etiket)
    m = p["genel"]["metrik"]
    altin = oku(KOK / KUMELER[kume][0])
    ret = [i for i, a in altin.items() if a["altin"]["tip"] == "reddet"]
    yur = sum(tahmin[i]["tip"] == "plan" for i in ret) / len(ret) if ret else None
    hk = [i for i, a in altin.items() if a.get("yazim") == "hata_kok"]
    hk_yur = sum(tahmin[i]["tip"] == "plan" for i in hk) / len(hk) if hk else None
    return {"cd": m["cift_dogrulugu"], "tye": m["tam_yapi"], "yy": m["yanlis_yurutme"],
            "oc": m["olumsuzluk_cevirme"], "ret_yur": yur, "hata_kok_yur": hk_yur}


def ort(liste, anahtar):
    v = [x[anahtar] for x in liste if x[anahtar] is not None]
    return st.mean(v) if v else None


def main():
    C.mkdir(parents=True, exist_ok=True)
    sonuc = {}
    for kume in KUMELER:
        _, _, kalip, ad = KUMELER[kume]
        for taban in ("kuralsozluk", "kural"):
            kt = {i: v["tahmin"] for i, v in kural_tahmin(kume, taban).items()}
            sonuc[(kume, taban, "yalniz_kural")] = ozet(kume, kt, f"{taban}")
            for tok in ("bpe", "ek2"):
                for esik in ("", "_esikli"):
                    mt = [oku(KOK / kalip.format(k=f"{tok}_t{t}") / f"tahmin_{ad}{esik}.jsonl") for t in range(3)]
                    if taban == "kuralsozluk":
                        sonuc[(kume, "-", f"yalniz_{tok}{esik}")] = [
                            ozet(kume, {i: v["tahmin"] for i, v in m.items()}, f"{tok}{t}{esik}")
                            for t, m in enumerate(mt)]
                    for tur, nedenler in DUSME.items():
                        tohumlar = []
                        for t, m in enumerate(mt):
                            melez = {i: (m[i]["tahmin"] if (k["tip"] == "reddet" and k.get("neden") in nedenler) else k)
                                     for i, k in kt.items()}
                            tohumlar.append(ozet(kume, melez, f"{taban}_{tur}_{tok}{t}{esik}"))
                        sonuc[(kume, taban, f"melez{tur}_{tok}{esik}")] = tohumlar
    duz = {}
    for (kume, taban, ad), v in sonuc.items():
        if isinstance(v, list):
            v = {a: ort(v, a) for a in v[0]} | {"cd_min": min((x["cd"] for x in v if x["cd"] is not None), default=None),
                                                   "cd_max": max((x["cd"] for x in v if x["cd"] is not None), default=None)}
        duz[f"{kume}|{taban}|{ad}"] = v
    (C / "melez.json").write_text(json.dumps(duz, indent=1, ensure_ascii=False), encoding="utf-8")
    print("yazıldı:", C / "melez.json", len(duz), "satır")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print("hata:", e, file=sys.stderr)
        sys.exit(2)
