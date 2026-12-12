"""Ortak metin ön işleme: iki tokenizer da aynı ön-belirteçleri görür.

Sözcük = metin.split(" ") (A4a etiket biçimi). Her sözcük harf dizileri, tek tek rakamlar ve
noktalama işaretlerine bölünür (ön-belirteç). Türkçe küçük harf: İ->i, I->ı.
"""
import re

_ON = re.compile(r"\d|[^\W\d_]+|[^\w\s]|_")


def kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def sozcukler(metin: str) -> list:
    return metin.split(" ")


def on_belirtecler(sozcuk: str) -> list:
    """Tek sözcüğü (küçültülmüş) ön-belirteçlere böler: "direğe," -> ["direğe", ","]."""
    return _ON.findall(kucuk(sozcuk))


def cumle_on_belirtecleri(sozcuk_listesi: list) -> tuple:
    """(ön-belirteçler, her ön-belirtecin sözcük indisi)."""
    parcalar, indis = [], []
    for i, w in enumerate(sozcuk_listesi):
        for p in on_belirtecler(w):
            parcalar.append(p)
            indis.append(i)
    return parcalar, indis


def harf_mi(p: str) -> bool:
    return p.isalpha()
