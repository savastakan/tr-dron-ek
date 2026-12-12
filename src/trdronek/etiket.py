"""Pilot eğitim ve geliştirme kümeleri için sözcük düzeyinde etiketler (biçim: A4a-etiket.md).

Kullanım: python -m trdronek.etiket --pilot veri/pilot
Etiketler metin eşleştirmeyle değil, üreticinin işaretli kipinden çıkar: üretici aynı tohumla
ISARETLE açık olarak yeniden çalıştırılır; argüman taşıyan parçalar (yer adı, sayı, birim)
işaretlerle gelir. İşaretler silinince metin pilot dosyasıyla birebir aynı olmalıdır.
"""
import argparse
import json
from pathlib import Path

from . import cozucu, uret

SAYISAL = cozucu.SAYISAL


class EtiketHatasi(ValueError):
    pass


def oku(yol: Path) -> list:
    try:
        return [json.loads(x) for x in yol.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, json.JSONDecodeError) as h:
        raise SystemExit(f"okunamadı: {yol}: {h}") from h


def _alan_cozumle(tur: str, deger, altin: dict) -> str:
    """İşaretin (tür, değer) bilgisini öğenin altınındaki adım ve alana bağlar."""
    if altin["tip"] == "reddet":
        return "O"
    bulunan = []
    for k, a in enumerate(altin["adimlar"], 1):
        if tur == "hedef":
            if a.get("hedef") == deger:
                bulunan.append(f"{k}:hedef")
            continue
        for alan in SAYISAL:
            v = a.get(alan)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v - deger) < 1e-9:
                bulunan.append(f"{k}:{alan}" + (".birim" if tur == "birim" else ""))
    if len(bulunan) > 1:
        raise EtiketHatasi(f"belirsiz işaret {tur}={deger}: {bulunan}")
    return bulunan[0] if bulunan else "O"


def etiketle(isaretli: str, altin: dict, isaretler: list) -> tuple:
    """İşaretli metni (sözcükler, etiketler) çiftine çevirir."""
    gorunur, indis = [], []
    cur, i = None, 0
    while i < len(isaretli):
        h = isaretli[i]
        if h == "\x01":
            j = isaretli.index("\x02", i)
            cur = int(isaretli[i + 1:j])
            i = j + 1
            continue
        if h == "\x03":
            cur = None
            i += 1
            continue
        gorunur.append(h)
        indis.append(cur)
        i += 1
    metin = "".join(gorunur)
    sozcukler, etiketler, bas = [], [], 0
    for w in metin.split(" "):
        idx = {x for x in indis[bas:bas + len(w)] if x is not None}
        bas += len(w) + 1
        if len(idx) > 1:
            raise EtiketHatasi(f"bir sözcükte iki işaret: {w}")
        sozcukler.append(w)
        if idx:
            tur, deger = isaretler[idx.pop()]
            etiketler.append(_alan_cozumle(tur, deger, altin))
        else:
            etiketler.append("O")
    return metin, sozcukler, etiketler


def uret_etiketli(tohum: int = 20261209, toplam_cift: int = 2000) -> dict:
    """Üreticiyi işaretli kipte çalıştırır; bölüm -> [(öğe, işaretli metin)]."""
    eski = uret.ISARETLE
    uret.ISARETLE = True
    uret._ISARETLER.clear()
    try:
        s = uret.uret(tohum, toplam_cift)
        isaretler = list(uret._ISARETLER)
    finally:
        uret.ISARETLE = eski
        uret._ISARETLER.clear()
    return {"ogeler": s["ogeler"], "isaretler": isaretler}


def kayitlar(pilot_dizin: Path, tohum: int = 20261209, yerler=None) -> dict:
    """bölüm -> etiket kayıtları; pilot dosyasıyla metin ve kimlik eşleşmesini de denetler."""
    yerler = yerler if yerler is not None else uret.YERLER
    s = uret_etiketli(tohum)
    out = {}
    for bolum in ("egitim", "gelistirme"):
        dosya = oku(pilot_dizin / f"{bolum}.jsonl")
        uretilen = s["ogeler"][bolum]
        if len(dosya) != len(uretilen):
            raise EtiketHatasi(f"{bolum}: öğe sayısı farklı")
        kay = []
        for o_dosya, o in zip(dosya, uretilen, strict=True):
            metin, sozcukler, etiketler = etiketle(o["metin"], o["altin"], s["isaretler"])
            if o_dosya["id"] != o["id"] or metin != o_dosya["metin"]:
                raise EtiketHatasi(f"pilot dosyasıyla uyuşmuyor: {o_dosya['id']}")
            kay.append({"id": o["id"], "sozcukler": sozcukler, "etiketler": etiketler,
                        "adim_siniflari": cozucu.adim_siniflari(o["altin"])})
        out[bolum] = kay
    return out


def gidis_donus(kayit_listesi: list, altinlar: dict, yerler) -> dict:
    """Her kayıt için çözücüyle plan kur, altınla karşılaştır."""
    basari, hatalar = 0, []
    for k in kayit_listesi:
        try:
            p = cozucu.coz(k["sozcukler"], k["etiketler"], k["adim_siniflari"], yerler)
        except cozucu.CozumHatasi as h:
            hatalar.append((k["id"], f"hata: {h}"))
            continue
        if p == altinlar[k["id"]]:
            basari += 1
        else:
            hatalar.append((k["id"], f"fark: {p} != {altinlar[k['id']]}"))
    return {"oge": len(kayit_listesi), "basari": basari, "hatalar": hatalar}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="veri/pilot")
    ap.add_argument("--tohum", type=int, default=20261209)
    a = ap.parse_args(argv)
    dizin = Path(a.pilot)
    kay = kayitlar(dizin, a.tohum)
    for bolum, liste in kay.items():
        (dizin / f"{bolum}_etiket.jsonl").write_text(
            "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in liste), encoding="utf-8")
        altin = {o["id"]: o["altin"] for o in oku(dizin / f"{bolum}.jsonl")}
        r = gidis_donus(liste, altin, uret.YERLER)
        print(bolum, r["oge"], "öğe;", r["basari"], "gidiş-dönüş başarılı;", r["hatalar"][:5])


if __name__ == "__main__":
    main()
