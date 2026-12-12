"""Canlı deneme: Türkçe komut yaz -> Kural-v3 plana çevirsin -> ArduCopter SITL uçursun.

SITL'i bir kez başlatır, araç hazır olunca komut bekler; her komut aynı uçuşta sırayla
yürütülür (yerde başlar, önce "10 metreye kalk" gibi bir komut verin).

Kullanım:
  PYTHONPATH=src python sitl/canli.py                      # etkileşimli
  PYTHONPATH=src python sitl/canli.py --komut "10 metreye kalk" --komut "kuleye 5 metre yaklaş"
  --ikili  SITL ikilisi (varsayılan: TRDRONEK_SITL ortam değişkeni, yoksa sitl/arducopter;
           Windows'ta örneğin C:\\ardu-sim\\ArduCopter.exe)
  --ornek  SITL örnek numarası (-I); TCP 5760+10*ornek, FlightGear görüntüsü UDP 5503+10*ornek
  --fg     FlightGear görüntüsü için SITL'e --enable-fgview verir

Yer adları: yurutucu.SAHNE ve taban/yerler_pilot.txt (150 m çitin içinde halkalara dizilir).
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yurutucu as Y  # noqa: E402
from trdronek.taban.kural_sozluk import VARSAYILAN_YERLER, yer_sozlugu_oku  # noqa: E402
from trdronek.taban.kural_v3 import KuralV3  # noqa: E402


def sahne_kur(yerler):
    """Sabit sahneye ek yer adlarını 38 m / 58 m halkalara yerleştirir (degerlendir_tur4 ile aynı)."""
    sahne = dict(Y.SAHNE)
    n = len(yerler)
    for i, ad in enumerate(yerler):
        if ad in sahne:
            continue
        aci = 2.0 * math.pi * i / max(n, 1)
        r = 38.0 if i % 2 == 0 else 58.0
        sahne[ad] = (round(r * math.cos(aci), 2), round(r * math.sin(aci), 2))
    return sahne


def durum(a):
    d = a.d
    return (f"kip {d['kip']}, {'silahlı' if d['silahli'] else 'silahsız'}, "
            f"kuzey {d['x']:.1f} m, doğu {d['y']:.1f} m, irtifa {d['alt']:.1f} m, baş {d['bas']:.0f}°, foto {d['foto']}")


def komut_yurut(a, cozucu, metin):
    plan, _ = cozucu.coz_ayrintili(metin)
    print(f"  plan: {json.dumps(plan, ensure_ascii=False)}", flush=True)
    if plan.get("tip") != "plan":
        print(f"  reddedildi ({plan.get('neden')}), araç komut almadı", flush=True)
        return
    kayit = Y.plani_yurut(a, plan)
    for h in kayit["hatalar"]:
        print(f"  yürütme hatası: {h}", flush=True)
    print(f"  bitti ({kayit['sim_sure']:.1f} s): {durum(a)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ikili", default=os.environ.get("TRDRONEK_SITL", Y.IKILI))
    ap.add_argument("--ornek", type=int, default=1)
    ap.add_argument("--fg", action="store_true")
    ap.add_argument("--komut", action="append", help="sırayla yürütülecek komut (tekrarlanabilir)")
    g = ap.parse_args()

    if not os.path.exists(g.ikili):
        raise SystemExit(f"SITL ikilisi bulunamadı: {g.ikili} (--ikili ya da TRDRONEK_SITL ile verin)")
    Y.IKILI = g.ikili
    yerler = yer_sozlugu_oku(VARSAYILAN_YERLER)
    Y.SAHNE = sahne_kur(yerler)
    cozucu = KuralV3(list(Y.SAHNE))

    ek = ("--enable-fgview",) if g.fg else ()
    print(f"SITL başlatılıyor: {g.ikili} (örnek {g.ornek}, TCP {5760 + 10 * g.ornek})", flush=True)
    if g.fg:
        print(f"FlightGear görüntüsü: UDP {5503 + 10 * g.ornek}", flush=True)
    p = Y.sitl_baslat(1, g.ornek, ek_arg=ek)
    try:
        a = Y.Arac(g.ornek)
        print("Araç hazırlanıyor (EKF/GPS, ~30 s)...", flush=True)
        if not Y.hazir_ol(a):
            raise SystemExit("SITL hazır olmadı")
        print(f"Hazır: {durum(a)}", flush=True)
        print("Yerler: " + ", ".join(sorted(Y.SAHNE)), flush=True)
        if g.komut:
            for metin in g.komut:
                print(f"> {metin}", flush=True)
                komut_yurut(a, cozucu, metin)
            return
        print('Komut yazın (çıkmak için boş satır ya da "çık"):', flush=True)
        while True:
            try:
                metin = input("> ").strip()
            except EOFError:
                break
            if not metin or metin.lower() in ("çık", "cik", "q"):
                break
            komut_yurut(a, cozucu, metin)
    finally:
        p.terminate()
        p.wait(10)


if __name__ == "__main__":
    main()
