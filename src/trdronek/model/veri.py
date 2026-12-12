"""İnce ayar verisi (A4a etiket biçimi) ve tahminden plana çözüm (trdronek.cozucu ile)."""
import json
from pathlib import Path

import torch

from .. import cozucu
from .ag import ADIM1, ADIM23, DONUS, GORELI, SOZCUK_ETIKET, YON
from .tokenizer import CLS, PAD, SEP

AZAMI = 128


def jsonl(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"{yol}: okunamadı ({e})") from e


def yerler_oku(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            return [s.strip() for s in f if s.strip() and not s.startswith("#")]
    except OSError as e:
        raise ValueError(f"{yol}: yer sözlüğü okunamadı ({e})") from e


def kodla(tok, sozcukler):
    ids, widx = tok.encode_sozcukler(sozcukler)
    ids, widx = ids[: AZAMI - 2], widx[: AZAMI - 2]
    return [CLS] + ids + [SEP], [-1] + widx + [-1]


def hedefler(kayit):
    """A4a kaydı -> başlık hedefleri (sınıf indisleri)."""
    a = kayit["adim_siniflari"]
    if a[0]["eylem"] == "REDDET":
        a1 = ADIM1.index(f"REDDET:{a[0]['neden']}")
    else:
        a1 = ADIM1.index(a[0]["eylem"])
    a2 = ADIM23.index(a[1]["eylem"]) if len(a) > 1 else ADIM23.index("YOK")
    a3 = ADIM23.index(a[2]["eylem"]) if len(a) > 2 else ADIM23.index("YOK")
    yon, gor, don = [], [], []
    for k in range(3):
        s = a[k] if k < len(a) else {}
        yon.append(YON.index(s.get("yon") or "-"))
        g = s.get("goreli")
        gor.append(GORELI.index("-" if g is None else ("true" if g else "false")))
        don.append(DONUS.index(s.get("donus_yonu") or "-"))
    soz = [SOZCUK_ETIKET.index(e) for e in kayit["etiketler"]]
    return {"adim1": a1, "adim2": a2, "adim3": a3, "yon": yon, "goreli": gor, "donus": don, "sozcuk": soz}


def yer_bitleri(sozcukler, yerler):
    """Sözcük başına 0/1: yer sözlüğündeki bir adın çekimli biçimi mi (cozucu.yalin ile aynı kural)."""
    if not yerler:
        return [0] * len(sozcukler)
    out = []
    for w in sozcukler:
        try:
            cozucu.yalin(w, yerler)
            out.append(1)
        except cozucu.CozumHatasi:
            out.append(0)
    return out


def ornek(tok, sozcukler, kayit=None, yerler=None):
    ids, widx = kodla(tok, sozcukler)
    bit = yer_bitleri(sozcukler, yerler)
    o = {"ids": ids, "widx": widx, "n_soz": len(sozcukler),
         "yer": [bit[w] if w >= 0 else 0 for w in widx]}
    if kayit is not None:
        o["hedef"] = hedefler(kayit)
    return o


def yigin(ornekler, cihaz="cpu"):
    B = len(ornekler)
    T = max(len(o["ids"]) for o in ornekler)
    W = max(o["n_soz"] for o in ornekler)
    ids = torch.full((B, T), PAD, dtype=torch.long)
    widx = torch.full((B, T), -1, dtype=torch.long)
    yer = torch.zeros((B, T))
    for i, o in enumerate(ornekler):
        ids[i, : len(o["ids"])] = torch.tensor(o["ids"])
        widx[i, : len(o["widx"])] = torch.tensor(o["widx"])
        yer[i, : len(o["yer"])] = torch.tensor(o["yer"], dtype=torch.float)
    y = {"ids": ids.to(cihaz), "dolgu": (ids != PAD).to(cihaz), "widx": widx.to(cihaz),
         "n_soz": torch.tensor([o["n_soz"] for o in ornekler]).to(cihaz), "yer": yer.to(cihaz)}
    if "hedef" in ornekler[0]:
        h = [o["hedef"] for o in ornekler]
        for k in ("adim1", "adim2", "adim3"):
            y[k] = torch.tensor([x[k] for x in h]).to(cihaz)
        for k in ("yon", "goreli", "donus"):
            y[k] = torch.tensor([x[k] for x in h]).to(cihaz)
        soz = torch.full((B, W), -100, dtype=torch.long)
        # token'ı olmayan sözcük (ör. boş dize) kayba girmez
        for i, (o, x) in enumerate(zip(ornekler, h, strict=True)):
            var = set(o["widx"]) - {-1}
            for j, e in enumerate(x["sozcuk"]):
                if j in var:
                    soz[i, j] = e
        y["sozcuk"] = soz.to(cihaz)
    return y


def _adim_sinifi(eylem, yon_p, gor_p, don_p):
    s = {"eylem": eylem, "yon": None, "goreli": None, "donus_yonu": None, "neden": None}
    if eylem == "HAREKET":
        s["yon"] = YON[1 + int(yon_p[1:].argmax())]          # "-" hariç
    if eylem == "DON":
        s["goreli"] = GORELI[1 + int(gor_p[1:].argmax())] == "true"
        d = DONUS[int(don_p.argmax())]
        s["donus_yonu"] = None if d == "-" else d
    return s


def guven_hesapla(cikti, i, n, T=1.0):
    """Ortak güven: seçilen adım sınıflarının olasılıkları çarpımı × en düşük sözcük etiketi olasılığı.
    T: sıcaklık (geliştirme kümesinde ayarlanır). 1. adım ret ise yalnız 1. adım olasılığı."""
    p1 = (cikti["adim1"][i] / T).softmax(-1)
    g = float(p1.max())
    if ADIM1[int(p1.argmax())].startswith("REDDET:"):
        return g
    p2 = (cikti["adim2"][i] / T).softmax(-1)
    g *= float(p2.max())
    if ADIM23[int(p2.argmax())] != "YOK":
        g *= float((cikti["adim3"][i] / T).softmax(-1).max())
    if n:
        g *= float((cikti["sozcuk"][i, :n] / T).softmax(-1).max(-1).values.min())
    return g


def coz(cikti, i, sozcukler, yerler, T=1.0):
    """Bir öğenin başlık çıktılarından plan + güven + çözüm bilgisi (güven: guven_hesapla)."""
    n = len(sozcukler)
    guven = guven_hesapla(cikti, i, n, T)
    a1 = ADIM1[int(cikti["adim1"][i].argmax())]
    if a1.startswith("REDDET:"):
        return {"tip": "reddet", "neden": a1.split(":", 1)[1]}, guven, "model_ret"
    adimlar = [a1]
    a2 = ADIM23[int(cikti["adim2"][i].argmax())]
    if a2 != "YOK":
        adimlar.append(a2)
        a3 = ADIM23[int(cikti["adim3"][i].argmax())]
        if a3 != "YOK":
            adimlar.append(a3)
    siniflar = [_adim_sinifi(e, cikti["yon"][i, k], cikti["goreli"][i, k], cikti["donus"][i, k])
                for k, e in enumerate(adimlar)]
    etiket = [SOZCUK_ETIKET[int(j)] for j in cikti["sozcuk"][i, :n].argmax(-1)]
    etiket = [e if e == "O" or int(e.split(":")[0]) <= len(adimlar) else "O" for e in etiket]
    try:
        return cozucu.coz(sozcukler, etiket, siniflar, yerler), guven, "dogrudan"
    except cozucu.CozumHatasi:
        pass
    # adımın şemasında olmayan alan etiketlerini at, bir kez daha dene
    temiz = []
    for e in etiket:
        if e != "O":
            k, alan = e.split(":", 1)
            if alan.split(".")[0] not in cozucu.VARSAYILAN[adimlar[int(k) - 1]]:
                e = "O"
        temiz.append(e)
    try:
        return cozucu.coz(sozcukler, temiz, siniflar, yerler), guven, "duzeltilmis"
    except cozucu.CozumHatasi:
        return {"tip": "reddet", "neden": "anlasilmadi"}, guven, "cozum_hatasi_ret"


def yol(*p):
    return Path(__file__).resolve().parents[3].joinpath(*p)
