"""veri/onay3 hazırlama, şema/sızıntı doğrulama, kör dosya üretimi ve uzlaşı ölçümü."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from trdronek import puanla, sema
from trdronek.sizinti import normal

KOK = Path(__file__).resolve().parents[1]
ONAY3 = KOK / "veri" / "onay3"


def oku(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def kor_hazirla():
    ogeler = oku(ONAY3 / "onay3.jsonl")
    yerler = [s.strip() for s in (ONAY3 / "yerler.txt").read_text(encoding="utf-8").splitlines()
              if s.strip() and not s.startswith("#")]
    assert len(ogeler) == 500, f"500 öğe beklendi, {len(ogeler)} bulundu"

    kullanilan_yer, metin_norm = set(), set()
    for o in ogeler:
        sema.dogrula(o["altin"])
        mn = normal(o["metin"])
        assert mn not in metin_norm, f"yinelenen metin: {o['id']} {o['metin']}"
        metin_norm.add(mn)
        if o["altin"]["tip"] == "plan":
            for a in o["altin"]["adimlar"]:
                if a.get("hedef"):
                    assert a["hedef"] in yerler, f"yerler.txt dışında hedef: {a['hedef']}"
                    kullanilan_yer.add(a["hedef"])

    by_cid = {}
    for o in ogeler:
        if o.get("cift_id"):
            by_cid.setdefault(o["cift_id"], []).append(o)
    assert len(by_cid) == 200, f"200 çift beklendi, {len(by_cid)} bulundu"
    for cid, c in by_cid.items():
        assert len(c) == 2, cid
        if c[0]["denetim_cifti"]:
            assert c[0]["altin"] == c[1]["altin"], cid
        else:
            assert c[0]["altin"] != c[1]["altin"], cid

    ortusme = {}
    for rel in ("veri/egitim4/egitim.jsonl", "veri/onay/onay.jsonl", "veri/onay2/onay2.jsonl"):
        p = KOK / rel
        if p.exists():
            eski_m = {normal(x["metin"]) for x in oku(p)}
            ortusme[rel] = len(metin_norm & eski_m)

    kor = [{"id": o["id"], "metin": o["metin"], "baslangic_durumu": o.get("baslangic_durumu")} for o in ogeler]
    (ONAY3 / "onay3_kor.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kor), encoding="utf-8"
    )
    print(f"onay3 doğrulandı: 500 öğe, 200 çift, {len(yerler)} yer adı ({len(kullanilan_yer)} kullanıldı)")
    print("örtüşme:", ortusme)
    print("yazıldı:", ONAY3 / "onay3_kor.jsonl")


def uzlasi():
    altin = oku(ONAY3 / "onay3.jsonl")
    et2 = {x["id"]: x for x in oku(ONAY3 / "onay3_etiket2.jsonl")}
    assert len(et2) == len(altin), f"eksik etiket2: {len(et2)} / {len(altin)}"
    ayni_plan, ayni_neden, farklar = 0, 0, []
    emin_degil = sum(1 for x in et2.values() if x.get("emin_degil"))
    for o in altin:
        a1 = puanla.plan_norm(o["altin"])
        a2 = puanla.plan_norm(et2[o["id"]]["altin"])
        if puanla.yapi_dogru(a1, a2, neden_sart=False):
            ayni_plan += 1
        else:
            farklar.append({"id": o["id"], "metin": o["metin"], "a1": o["altin"], "a2": et2[o["id"]]["altin"]})
        if puanla.yapi_dogru(a1, a2, neden_sart=True):
            ayni_neden += 1
    rapor = {
        "toplam": len(altin), "ayni_plan": ayni_plan,
        "ayni_plan_oran": round(ayni_plan / len(altin), 4),
        "ayni_neden": ayni_neden, "emin_degil": emin_degil, "farklar": farklar,
    }
    (ONAY3 / "uzlasi.json").write_text(json.dumps(rapor, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Uzlaşma: plan {ayni_plan}/{len(altin)} ({rapor['ayni_plan_oran']*100:.1f}%), neden dahil {ayni_neden}/{len(altin)}, emin_degil={emin_degil}")
    if farklar:
        for f in farklar[:5]:
            print(" ", f)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "kor-hazirla":
        kor_hazirla()
    elif cmd == "uzlasi":
        uzlasi()
    else:
        sys.exit(2)
