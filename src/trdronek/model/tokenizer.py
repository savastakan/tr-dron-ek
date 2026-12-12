"""İki tokenizer, V=4096, ortak arayüz:

    tok.encode_sozcukler(sozcukler) -> (ids, sozcuk_indisleri)   # [CLS]/[SEP] eklenmez
    tok.vocab_boyutu, tok.ozel[...]

- BPETok: HF tokenizers BPE, ön-belirteçler üzerinde eğitilir.
- EkTok: Zemberek'in yüzey bölütlemesi (önbellek) + kök ve ##ek sözlüğü; önbellekte olmayan
  sözcükte sözlük üzerinde açgözlü en uzun eşleşme (cihazdaki C çözücünün benzeri).
"""
import json

from .metin import cumle_on_belirtecleri, harf_mi

OZEL = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]"]
PAD, UNK, CLS, SEP, MASK = range(5)


class BPETok:
    def __init__(self, hf_tok):
        self.t = hf_tok
        self.vocab_boyutu = hf_tok.get_vocab_size()

    @classmethod
    def egit(cls, satir_yineleyici, V=4096):
        from tokenizers import Tokenizer, models, pre_tokenizers, trainers
        t = Tokenizer(models.BPE(unk_token=OZEL[UNK]))
        t.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
        tr = trainers.BpeTrainer(vocab_size=V, special_tokens=OZEL, limit_alphabet=120,
                                 min_frequency=2, show_progress=False)
        t.train_from_iterator(satir_yineleyici, trainer=tr)
        assert [t.token_to_id(o) for o in OZEL] == list(range(5))
        return cls(t)

    def kaydet(self, yol):
        self.t.save(str(yol))

    @classmethod
    def yukle(cls, yol):
        from tokenizers import Tokenizer
        return cls(Tokenizer.from_file(str(yol)))

    def encode_on(self, parcalar):
        """Ön-belirteç listesi -> (ids, ön-belirteç indisleri)."""
        if not parcalar:
            return [], []
        e = self.t.encode(parcalar, is_pretokenized=True, add_special_tokens=False)
        return e.ids, e.word_ids

    def encode_sozcukler(self, sozcukler):
        parcalar, indis = cumle_on_belirtecleri(sozcukler)
        ids, wids = self.encode_on(parcalar)
        return ids, [indis[w] for w in wids]

    def parcalar(self, ids):
        return [self.t.id_to_token(i) for i in ids]


class EkTok:
    def __init__(self, vocab, onbellek):
        self.vocab = vocab                      # parça -> id ("##" önekli = sözcük içi)
        self.ters = {i: p for p, i in vocab.items()}
        self.onbellek = onbellek                # sözcük -> [kök, ek1, ek2, ...] (yüzey)
        self.vocab_boyutu = len(vocab)
        self._kod = {}
        self.sayac = {"onbellek": 0, "acgozlu": 0}

    # --- sözlük kurma ---
    @classmethod
    def kur(cls, bolut_sayilari, karakterler, V=4096):
        """bolut_sayilari: {"kök": n, "##ek": n}; karakterler: tek harf/rakam/noktalama kümesi."""
        vocab = {o: i for i, o in enumerate(OZEL)}
        for c in sorted(karakterler):
            for p in (c, "##" + c) if harf_mi(c) else (c,):
                vocab.setdefault(p, len(vocab))
        for p, _ in sorted(bolut_sayilari.items(), key=lambda x: (-x[1], x[0])):
            if len(vocab) >= V:
                break
            vocab.setdefault(p, len(vocab))
        return vocab

    def kaydet(self, yol):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump({"vocab": self.vocab, "onbellek": self.onbellek}, f, ensure_ascii=False)

    @classmethod
    def yukle(cls, yol):
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        return cls(d["vocab"], d["onbellek"])

    # --- kodlama ---
    def _acgozlu(self, s, ilk):
        """Sözlükte açgözlü en uzun eşleşme (WordPiece gibi)."""
        out, i = [], 0
        while i < len(s):
            bulundu = None
            for j in range(len(s), i, -1):
                p = s[i:j] if (ilk and i == 0) else "##" + s[i:j]
                if p in self.vocab:
                    bulundu = (self.vocab[p], j)
                    break
            if bulundu is None:
                out.append(UNK)
                i += 1
            else:
                out.append(bulundu[0])
                i = bulundu[1]
        return out

    def _kodla(self, p):
        if p in self._kod:
            return self._kod[p]
        if not harf_mi(p):
            ids = [self.vocab.get(p, UNK)]
        elif p in self.onbellek:
            ids = []
            for k, b in enumerate(self.onbellek[p]):
                anahtar = b if k == 0 else "##" + b
                ids += [self.vocab[anahtar]] if anahtar in self.vocab else self._acgozlu(b, k == 0)
        else:
            ids = self._acgozlu(p, True)
        self._kod[p] = ids
        return ids

    def encode_on(self, parcalar):
        ids, wids = [], []
        for k, p in enumerate(parcalar):
            if harf_mi(p):
                self.sayac["onbellek" if p in self.onbellek else "acgozlu"] += 1
            for i in self._kodla(p):
                ids.append(i)
                wids.append(k)
        return ids, wids

    def encode_sozcukler(self, sozcukler):
        parcalar, indis = cumle_on_belirtecleri(sozcukler)
        ids, wids = self.encode_on(parcalar)
        return ids, [indis[w] for w in wids]

    def parcalar(self, ids):
        return [self.ters[i] for i in ids]


DOSYA = {"bpe": "tok_bpe.json", "ek": "tok_ek.json", "ek2": "tok_ek2.json"}


def yukle(tur, dizin):
    from pathlib import Path
    d = Path(dizin) / DOSYA[tur]
    return BPETok.yukle(d) if tur == "bpe" else EkTok.yukle(d)
