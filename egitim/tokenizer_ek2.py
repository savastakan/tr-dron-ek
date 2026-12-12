"""Ek tabanlı tokenizer v2 (V=4096): kök kapsamı düzeltmesi.

v1'de 4096'ya giremeyen kökler harflerine bölünüyordu ("direğe" -> di ##r ##e ##ğ ##e). v2 sözlüğü:
  1. özel + tek karakterler (v1 ile aynı)
  2. eğitim metnindeki bütün kökler (pilot eğitim + verilen ek eğitim dosyaları; test/zor kullanılmaz)
  3. ek parçaları (##...), derlem sıklığına göre, en çok EK_SINIR
  4. kök-altı parçalar: derlem köklerinde eğitilmiş BPE (## devam önekli), KOK_ALTI parça
  5. kalan yer: en sık derlem kökleri
Önbellek: v1 önbelleği (derlemin en sık 200k türü) + eğitim metninin türleri.
Kullanım: PYTHONPATH=src .venv/bin/python egitim/tokenizer_ek2.py [ek eğitim jsonl ...]
Çıktı: veri/derlem/tok_ek2.json, veri/derlem/tok_ek2_olcum.json
"""
import json
import logging
import sys
import warnings
from collections import Counter
from pathlib import Path

from trdronek.model.metin import cumle_on_belirtecleri, harf_mi
from trdronek.model.tokenizer import OZEL, EkTok

KOK = Path(__file__).resolve().parents[1]
D = KOK / "veri" / "derlem"
V = 4096
EK_SINIR = 900
KOK_ALTI = 900


def metinler(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(x)["metin"] for x in f if x.strip()]


def zemberek():
    from zemberek import TurkishMorphology
    logging.getLogger("zemberek").setLevel(logging.WARNING)
    return TurkishMorphology.create_with_defaults()


def bolut(morf, w):
    try:
        r = morf.analyze(w).analysis_results
    except Exception:  # noqa: BLE001 - zemberek bazı girdilerde içeriden hata veriyor
        return None
    if not r:
        return None
    p = [md.surface for md in r[0].morpheme_data_list if md.surface]
    return p if p and "".join(p) == w else None


def kok_alti_parcalar(kok_sayim, n):
    """Kök dizgilerinde ## önekli BPE; kök-altı parçaları döndürür (ilk ve ## biçimleri)."""
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    t = Tokenizer(models.BPE(continuing_subword_prefix="##"))
    t.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    tr = trainers.BpeTrainer(vocab_size=n + 300, continuing_subword_prefix="##", show_progress=False,
                             limit_alphabet=80, min_frequency=5)

    def satirlar():
        for k, c in kok_sayim.most_common(300000):
            yield " ".join([k] * min(c, 50))
    t.train_from_iterator(satirlar(), trainer=tr)
    parca = sorted(t.get_vocab().items(), key=lambda x: x[1])
    return [p for p, _ in parca if len(p.replace("##", "")) > 1][:n]


def kur(egitim_dosyalari):
    warnings.filterwarnings("ignore")
    v1 = EkTok.yukle(D / "tok_ek.json")
    sys.path.insert(0, str(Path(__file__).parent))
    from tokenizer_egit import tur_sayilari  # noqa: PLC0415
    sayim = tur_sayilari()
    morf = zemberek()
    onbellek = dict(v1.onbellek)
    egitim_turleri = Counter()
    for yol in egitim_dosyalari:
        for m in metinler(yol):
            for p in cumle_on_belirtecleri(m.split(" "))[0]:
                if harf_mi(p):
                    egitim_turleri[p] += 1
    yeni = 0
    for w in egitim_turleri:
        if w not in onbellek:
            b = bolut(morf, w)
            if b:
                onbellek[w] = b
                yeni += 1
    egitim_kokleri = {onbellek[w][0] for w in egitim_turleri if w in onbellek}
    kok_sayim, ek_sayim = Counter(), Counter()
    for w, parca in onbellek.items():
        n = sayim.get(w, 0) + egitim_turleri.get(w, 0)
        kok_sayim[parca[0]] += n
        for p in parca[1:]:
            ek_sayim["##" + p] += n
    vocab = {o: i for i, o in enumerate(OZEL)}
    for c in sorted(k for k in v1.vocab if k not in OZEL):
        if len(c.replace("##", "")) == 1:
            vocab.setdefault(c, len(vocab))
    n_karakter = len(vocab)
    for k in sorted(egitim_kokleri, key=lambda k: -kok_sayim[k]):
        vocab.setdefault(k, len(vocab))
    n_egitim_kok = len(vocab) - n_karakter
    for e, _ in ek_sayim.most_common(EK_SINIR):
        vocab.setdefault(e, len(vocab))
    n_ek = len(vocab) - n_karakter - n_egitim_kok
    for p in kok_alti_parcalar(kok_sayim, KOK_ALTI):
        if len(vocab) >= V:
            break
        vocab.setdefault(p, len(vocab))
    n_alt = len(vocab) - n_karakter - n_egitim_kok - n_ek
    for k, _ in kok_sayim.most_common():
        if len(vocab) >= V:
            break
        vocab.setdefault(k, len(vocab))
    bilgi = {"karakter": n_karakter, "egitim_kok": n_egitim_kok, "ek": n_ek, "kok_alti": n_alt,
             "derlem_kok": len(vocab) - n_karakter - n_egitim_kok - n_ek - n_alt, "toplam": len(vocab),
             "onbellek": len(onbellek), "egitimden_yeni_cozumlenen": yeni,
             "egitim_dosyalari": [str(Path(p).relative_to(KOK)) for p in egitim_dosyalari]}
    return EkTok(vocab, onbellek), bilgi, sayim, onbellek


def kok_bolunme(tok, kokler):
    """Kök başına parça sayısı ve harflerine bölünme oranı (parçaların yarıdan fazlası tek harf)."""
    parca, harf = [], 0
    for k in kokler:
        ids = tok._acgozlu(k, True) if k not in tok.vocab else [tok.vocab[k]]
        pp = [tok.ters[i].replace("##", "") for i in ids]
        parca.append(len(pp))
        if len(pp) > 1 and sum(len(x) == 1 for x in pp) > len(pp) / 2:
            harf += 1
    return {"kok": len(kokler), "ort_parca": round(sum(parca) / len(parca), 3),
            "harflerine_bolunen": round(harf / len(kokler), 4)}


def main(ek_dosyalar):
    dosyalar = [KOK / "veri/pilot/egitim.jsonl"] + [Path(p).resolve() for p in ek_dosyalar]
    tok, bilgi, sayim, onbellek = kur(dosyalar)
    tok.kaydet(D / "tok_ek2.json")
    v1 = EkTok.yukle(D / "tok_ek.json")
    # kök kapsamı ölçümü: (a) eğitim metninin kökleri, (b) derlemde sıklık sırası 200k-400k olan türlerin
    # kökleri (önbellekte değil; yeniden çözümlenir) - ikisi de test/zor kümelerinden bağımsız
    egitim_kok = sorted({onbellek[w][0] for m in sum((metinler(p) for p in dosyalar), [])
                         for w in cumle_on_belirtecleri(m.split(" "))[0] if w in onbellek})
    morf = zemberek()
    seyrek = [w for w, _ in sayim.most_common(400000)[200000:] if harf_mi(w)][:20000]
    seyrek_kok = sorted({b[0] for b in (bolut(morf, w) for w in seyrek) if b})
    olcum = {"bilgi": bilgi,
             "egitim_kokleri": {"v1": kok_bolunme(v1, egitim_kok), "v2": kok_bolunme(tok, egitim_kok)},
             "seyrek_derlem_kokleri": {"v1": kok_bolunme(v1, seyrek_kok), "v2": kok_bolunme(tok, seyrek_kok)},
             "ornek": {w: {"v1": v1.parcalar(v1.encode_sozcukler([w])[0]),
                           "v2": tok.parcalar(tok.encode_sozcukler([w])[0])}
                       for w in ["direğe", "alçalsan", "inmemelisin", "kayalığa", "tırmansana", "yanaşsana"]}}
    (D / "tok_ek2_olcum.json").write_text(json.dumps(olcum, ensure_ascii=False, indent=1))
    print(json.dumps(olcum, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError) as e:
        raise SystemExit(f"tokenizer v2 başarısız: {e}") from e
