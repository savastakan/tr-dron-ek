"""İki tokenizer'ı (V=4096) eğitir ve token sayılarını ölçer.

  BPE : veri/derlem/tok_bpe.json  (wiki_on.txt + pilot eğitim cümleleri)
  Ek  : veri/derlem/tok_ek.json   (Zemberek yüzey bölütlemesi, en sık K sözcük türü + pilot eğitim)
  Ölçüm: veri/derlem/tok_olcum.json

Kullanım: PYTHONPATH=src .venv/bin/python egitim/tokenizer_egit.py [--tur-sayisi 200000]
"""
import argparse
import json
import logging
import time
import warnings
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from trdronek.model.metin import harf_mi
from trdronek.model.tokenizer import BPETok, EkTok

KOK = Path(__file__).resolve().parents[1]
D = KOK / "veri" / "derlem"
V = 4096
OLCUM_KUMELERI = {
    "pilot_egitim": "veri/pilot/egitim.jsonl", "pilot_gelistirme": "veri/pilot/gelistirme.jsonl",
    "pilot_test": "veri/pilot/test.jsonl", "kalip_ayrik": "veri/zor/kalip_ayrik.jsonl",
    "gurultu": "veri/zor/gurultu.jsonl", "bozuk_ek": "veri/zor/bozuk_ek.jsonl",
    "uzun": "veri/zor/uzun.jsonl", "yeni_sozcuk": "veri/zor/yeni_sozcuk.jsonl",
    "serbest": "veri/zor/serbest.jsonl",
}


def _say(satirlar):
    c = Counter()
    for s in satirlar:
        c.update(s.split())
    return c


def tur_sayilari():
    """wiki_on.txt + pilot eğitimdeki ön-belirteç sıklıkları (4 süreç)."""
    def parcalar():
        with open(D / "wiki_on.txt", encoding="utf-8") as f:
            buf = []
            for s in f:
                buf.append(s)
                if len(buf) == 50000:
                    yield buf
                    buf = []
            if buf:
                yield buf
    toplam = Counter()
    with Pool(4) as h:
        for c in h.imap_unordered(_say, parcalar()):
            toplam.update(c)
    return toplam


def zemberek_bolut(morf, w):
    """İlk çözümlemenin yüzey parçaları; birleşimi sözcüğe eşit değilse None."""
    try:
        r = morf.analyze(w).analysis_results
    except Exception:  # noqa: BLE001 - zemberek bazı girdilerde içeriden hata veriyor
        return None
    if not r:
        return None
    parca = [md.surface for md in r[0].morpheme_data_list if md.surface]
    if not parca or "".join(parca) != w:
        return None
    return parca


def ek_onbellegi(sayim, pilot_turleri, K):
    from zemberek import TurkishMorphology
    logging.getLogger("zemberek").setLevel(logging.WARNING)
    morf = TurkishMorphology.create_with_defaults()
    turler = [w for w, _ in sayim.most_common() if harf_mi(w)][:K]
    turler = list(dict.fromkeys(turler + sorted(pilot_turleri)))
    t0 = time.time()
    onbellek, cozulemeyen = {}, 0
    for w in turler:
        b = zemberek_bolut(morf, w)
        if b is None:
            cozulemeyen += 1
        else:
            onbellek[w] = b
    return onbellek, {"cozumlenen_tur": len(turler), "bolutlenen": len(onbellek),
                      "cozulemeyen": cozulemeyen, "sure_s": round(time.time() - t0, 1)}


def jsonl_metinler(yol):
    with open(KOK / yol, encoding="utf-8") as f:
        return [json.loads(x)["metin"] for x in f if x.strip()]


def olc(tok, ad):
    out = {}
    for kume, yol in OLCUM_KUMELERI.items():
        metinler = jsonl_metinler(yol)
        if isinstance(tok, EkTok):
            tok.sayac = {"onbellek": 0, "acgozlu": 0}
        tok_say = soz_say = unk = 0
        for m in metinler:
            ids, _ = tok.encode_sozcukler(m.split(" "))
            tok_say += len(ids)
            soz_say += len(m.split(" "))
            unk += sum(1 for i in ids if i == 1)
        r = {"oge": len(metinler), "token_komut": round(tok_say / len(metinler), 2),
             "token_sozcuk": round(tok_say / soz_say, 3), "unk_orani": round(unk / max(tok_say, 1), 5)}
        if isinstance(tok, EkTok):
            s = tok.sayac
            r["onbellek_orani"] = round(s["onbellek"] / max(1, s["onbellek"] + s["acgozlu"]), 4)
        out[kume] = r
        print(ad, kume, r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur-sayisi", type=int, default=200000)
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    bilgi = {}
    t0 = time.time()
    bpe = BPETok.egit((s for yol in (D / "wiki_on.txt", D / "pilot_egitim_on.txt")
                       for s in open(yol, encoding="utf-8")), V)  # noqa: SIM115
    bpe.kaydet(D / "tok_bpe.json")
    bilgi["bpe_sure_s"] = round(time.time() - t0, 1)
    print("BPE", bpe.vocab_boyutu, bilgi["bpe_sure_s"], "s")

    t0 = time.time()
    sayim = tur_sayilari()
    with open(D / "pilot_egitim_on.txt", encoding="utf-8") as f:
        pilot_sayim = _say(f)
    sayim.update(pilot_sayim)
    bilgi["tur_sayim_s"] = round(time.time() - t0, 1)
    bilgi["toplam_tur"] = len(sayim)
    harf_toplam = sum(n for w, n in sayim.items() if harf_mi(w))
    onbellek, zb = ek_onbellegi(sayim, {w for w in pilot_sayim if harf_mi(w)}, a.tur_sayisi)
    bilgi["zemberek"] = zb
    bilgi["onbellek_derlem_kapsami"] = round(
        sum(sayim[w] for w in onbellek) / harf_toplam, 4)  # harf ön-belirteçlerinin yüzde kaçı önbellekte
    bolut = Counter()
    for w, parca in onbellek.items():
        n = sayim[w]
        for k, p in enumerate(parca):
            bolut[p if k == 0 else "##" + p] += n
    karakter = {c for w, n in sayim.items() if n >= 1000 for c in w if len(w) == 1 or harf_mi(c)}
    karakter |= {w for w, n in sayim.items() if len(w) == 1 and n >= 1000}
    vocab = EkTok.kur(bolut, karakter, V)
    ek = EkTok(vocab, onbellek)
    ek.kaydet(D / "tok_ek.json")
    bilgi["ek_vocab"] = len(vocab)
    bilgi["ek_karakter"] = len(karakter)
    print("Ek", bilgi)

    bilgi["olcum"] = {"bpe": olc(bpe, "bpe"), "ek": olc(EkTok.yukle(D / "tok_ek.json"), "ek")}
    (D / "tok_olcum.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        raise SystemExit(f"tokenizer eğitimi başarısız: {e}") from e
