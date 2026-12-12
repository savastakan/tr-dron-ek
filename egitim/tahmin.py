"""Dondurulmuş bir koşunun ağırlıklarıyla CPU'da tahmin (eşiksiz ve eşikli).

Kullanım:
  PYTHONPATH=src .venv/bin/python egitim/tahmin.py --kosu calisma/tur2/ek2_t0 \
      --girdi veri/zor/serbest.jsonl --yer veri/zor/serbest_yerler.txt --cikti /tmp/t --ad serbest
Çıktı: <cikti>/tahmin_<ad>.jsonl ve <cikti>/tahmin_<ad>_esikli.jsonl
  (her satır {"id", "tahmin", "guven", "cozum"}; biçim ince_ayar2.py çıktısıyla aynı)

Girdi: JSON Lines; her satırda en az "id" ve "metin". Sıcaklık, eşik, tokenizer türü ve yer özelliği
koşunun gunluk.json dosyasından okunur; ağırlık: <kosu>/swa.pt. Çözüm mantığı ince_ayar2.py'deki
işlevlerin kendisidir (kopya değil), böylece eğitimdeki tahminle aynı yol izlenir.
"""
import argparse
import json
import sys
from pathlib import Path

import torch

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ince_ayar2 import cikti_al, coz_hepsi, esikle  # noqa: E402

from trdronek.model.ag import Ayar, Gorev  # noqa: E402
from trdronek.model.tokenizer import yukle  # noqa: E402
from trdronek.model.veri import jsonl, yerler_oku  # noqa: E402


def kosu_yukle(kosu: Path):
    """(model, tokenizer, ayar sözlüğü) - CPU, değerlendirme kipinde."""
    try:
        g = json.loads((kosu / "gunluk.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"{kosu}/gunluk.json okunamadı: {e}") from e
    a = g["ayar"]
    ayar = {"tur": a["tur"], "yer": bool(a.get("yer", 1)), "sicaklik": float(g["sicaklik"]),
            "esik": float(g["esik"])}
    model = Gorev(Ayar(), yer_ozelligi=ayar["yer"])
    try:
        durum = torch.load(kosu / "swa.pt", map_location="cpu", weights_only=True)
    except OSError as e:
        raise ValueError(f"{kosu}/swa.pt okunamadı: {e}") from e
    model.load_state_dict(durum)
    model.eval()
    return model, yukle(ayar["tur"], KOK / "veri" / "derlem"), ayar


def tahmin_et(kosu: Path, ogeler: list, yerler: list, is_parcacigi: int = 4):
    """Döner: (eşiksiz tahminler, eşikli tahminler, ayar). Giriş düğümü sınırı için en çok 4 iş parçacığı."""
    torch.set_num_threads(is_parcacigi)
    model, tok, ayar = kosu_yukle(kosu)

    def yer_fn(_o):
        return yerler
    with torch.no_grad():
        h, s = cikti_al(model, tok, ogeler, yer_fn, "cpu", ayar["yer"])
    t = coz_hepsi(h, s, ogeler, yer_fn, ayar["sicaklik"])
    return t, esikle(t, ayar["esik"]), ayar


def yaz(yol: Path, satirlar: list):
    try:
        with open(yol, "w", encoding="utf-8") as f:
            for x in satirlar:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    except OSError as e:
        raise ValueError(f"{yol} yazılamadı: {e}") from e


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kosu", required=True, help="koşu dizini, ör. calisma/tur2/ek2_t0")
    ap.add_argument("--girdi", required=True, help="JSON Lines (id, metin)")
    ap.add_argument("--yer", required=True, help="yer sözlüğü dosyası (satır başına yalın ad)")
    ap.add_argument("--cikti", required=True, help="çıktı dizini")
    ap.add_argument("--ad", help="çıktı adı (varsayılan: girdi dosyasının adı)")
    ap.add_argument("--is-parcacigi", type=int, default=4, help="CPU iş parçacığı sayısı")
    a = ap.parse_args(argv)
    ogeler = jsonl(Path(a.girdi))
    eksik = [i for i, o in enumerate(ogeler) if "id" not in o or "metin" not in o]
    if eksik:
        raise ValueError(f"{a.girdi}: {len(eksik)} satırda id ya da metin yok (ilki satır {eksik[0] + 1})")
    t, te, ayar = tahmin_et(Path(a.kosu), ogeler, yerler_oku(Path(a.yer)), a.is_parcacigi)
    ad = a.ad or Path(a.girdi).stem
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    yaz(cikti / f"tahmin_{ad}.jsonl", t)
    yaz(cikti / f"tahmin_{ad}_esikli.jsonl", te)
    print(f"{len(t)} öğe; tür={ayar['tur']} yer={ayar['yer']} T={ayar['sicaklik']} eşik={ayar['esik']}"
          f" -> {cikti}/tahmin_{ad}[_esikli].jsonl")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(f"tahmin başarısız: {e}") from e
