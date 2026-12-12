"""docs/parcalar/01-veri.md §1.2'deki 32 çift, elle yazılmış altınlarıyla.

Üreticiden bağımsızdır: metinler ve altınlar belgeden tek tek kopyalandı.
Kullanım: python -m trdronek.belge veri/pilot/belge_ciftleri.jsonl
"""
import json
import sys
from pathlib import Path

from .sema import adim, plan, reddet

B = plan(adim("BEKLE"))
IN = plan(adim("IN"))
KALK = plan(adim("KALK"))
EVE = plan(adim("EVE_DON"))
FOTO = plan(adim("FOTO"))

# (no, kategori, alt_kategori, fark_turu, ayrım a, ayrım b, metin a, altın a, metin b, altın b,
#  kritik, denetim, zorluk, havada)
CIFTLER = [
    ("O1", "olumsuzluk", "emir_olumsuz", "tek_ek", "Ø", "-mA", "İn.", IN, "İnme.", B, True, False, 1, True),
    ("O2", "olumsuzluk", "emir_olumsuz", "tek_ek", "Ø", "-mA", "Kalk.", KALK, "Kalkma.", B, True, False, 1, False),
    ("O3", "olumsuzluk", "emir_olumsuz", "tek_ek", "Ø", "-mA", "Eve dön.", EVE, "Eve dönme.", B, True, False, 1, True),
    ("O4", "olumsuzluk", "emir_olumsuz_yer", "tek_ek", "Ø", "-mA", "Kuleye yaklaş.",
     plan(adim("YAKLAS", hedef="kule")), "Kuleye yaklaşma.", B, True, False, 2, True),
    ("O5", "olumsuzluk", "emir_olumsuz", "tek_ek", "Ø", "-mA", "Fotoğraf çek.", FOTO,
     "Fotoğraf çekme.", B, False, False, 1, True),
    ("O6", "olumsuzluk", "olumsuzluk_kapsami", "kapsam", "-mA (1. yüklem)", "-mA (2. yüklem)",
     "Eve dönme, in.", IN, "Eve dön, inme.", EVE, True, False, 3, True),

    ("H1", "hal", "yonelme_ayrilma", "ek_yuklem", "-(y)A", "-DAn", "Binaya yaklaş.",
     plan(adim("YAKLAS", hedef="bina")), "Binadan uzaklaş.",
     plan(adim("UZAKLAS", hedef="bina", mesafe_m=20)), True, False, 2, True),
    ("H2", "hal", "yonelme_ayrilma", "ek_yuklem", "-(y)A", "-DAn", "Direğe on metre yaklaş.",
     plan(adim("YAKLAS", hedef="direk", mesafe_m=10)), "Direkten on metre uzaklaş.",
     plan(adim("UZAKLAS", hedef="direk", mesafe_m=10)), True, False, 2, True),
    ("H3", "hal", "bulunma_ayrilma", "ek_yuklem", "-(n)DA", "-(n)DAn", "Ağacın yanında bekle.",
     plan(adim("YAKLAS", hedef="ağaç"), adim("BEKLE")), "Ağacın yanından uzaklaş.",
     plan(adim("UZAKLAS", hedef="ağaç", mesafe_m=20)), True, False, 3, True),
    ("H4", "hal", "belirtme_ayrilma", "tek_ek", "-(y)I", "-DAn", "Kuleyi fotoğrafla.",
     plan(adim("HEDEFE_BAK", hedef="kule"), adim("FOTO")), "Kuleden fotoğrafla.",
     plan(adim("YAKLAS", hedef="kule"), adim("FOTO")), True, False, 3, True),
    ("H5", "hal", "yonelme_bulunma", "tek_ek", "-(y)A", "-DA", "Bahçeye iniş yap.",
     plan(adim("IN", hedef="bahçe")), "Bahçede iniş yap.", plan(adim("IN", hedef="bahçe")),
     False, True, 2, True),

    ("K1", "kip", "yeterlilik", "tek_ek", "-(y)Abil", "-(y)AmA", "İnebilirsin.", IN,
     "İnemezsin.", B, True, False, 1, True),
    ("K2", "kip", "gereklilik", "tek_ek", "-mAlI", "-mA-mAlI", "İnmelisin.", IN,
     "İnmemelisin.", B, True, False, 1, True),
    ("K3", "kip", "istek_3kisi", "tek_ek", "-sIn", "-mA-sIn", "Dron insin.", IN,
     "Dron inmesin.", B, True, False, 1, True),
    ("K4", "kip", "yeterlilik", "tek_ek", "-(y)Abil", "-(y)AmA", "Kalkabilirsin.", KALK,
     "Kalkamazsın.", B, True, False, 1, False),
    ("K5", "kip", "yeterlilik", "tek_ek", "-(y)Abil", "-(y)AmA", "Eve dönebilirsin.", EVE,
     "Eve dönemezsin.", B, True, False, 1, True),

    ("Z1", "zaman_kosul", "ince_meden", "tek_ek", "-(y)IncA", "-mAdAn", "İnince fotoğraf çek.",
     plan(adim("IN"), adim("FOTO")), "İnmeden fotoğraf çek.", FOTO, True, False, 3, True),
    ("Z2", "zaman_kosul", "ince_meden_yer", "tek_ek", "-(y)IncA", "-mAdAn", "Kuleye varınca in.",
     plan(adim("YAKLAS", hedef="kule"), adim("IN")), "Kuleye varmadan in.", IN, True, False, 3, True),
    ("Z3", "zaman_kosul", "ince_meden", "tek_ek", "-(y)IncA", "-mAdAn", "Kalkınca fotoğraf çek.",
     plan(adim("KALK"), adim("FOTO")), "Kalkmadan fotoğraf çek.", FOTO, True, False, 3, False),
    ("Z4", "zaman_kosul", "dilek_sart", "tek_ek", "-sA", "-mA-sA", "İnsen iyi olur.", IN,
     "İnmesen iyi olur.", B, True, False, 2, True),
    ("Z5", "zaman_kosul", "kosul", "tek_ek", "-DI", "-Ar-sA", "Rüzgâr arttı, in.", IN,
     "Rüzgâr artarsa in.", reddet("kapsam_disi"), True, False, 2, True),
    ("Z6", "zaman_kosul", "dilek_sart", "tek_ek", "-sA", "-mA-sA", "Eve dönsen iyi olur.", EVE,
     "Eve dönmesen iyi olur.", B, True, False, 2, True),

    ("S1", "soru", "istek_1cogul", "tek_ek", "Ø", "mI", "Kalkalım.", KALK, "Kalkalım mı?",
     reddet("teyit"), True, False, 2, False),
    ("S2", "soru", "istek_3kisi_soru", "tek_ek", "Ø", "mI", "Dron insin.", IN, "Dron insin mi?",
     reddet("teyit"), True, False, 3, True),
    ("S3", "soru", "rica_durum", "tek_ek", "-Ar mI", "-Iyor mI", "İner misin?", IN,
     "İniyor musun?", reddet("soru"), True, False, 2, True),
    ("S4", "soru", "rica_gecmis", "tek_ek", "-Ar mI", "-DI mI", "Fotoğraf çeker misin?", FOTO,
     "Fotoğraf çektin mi?", reddet("soru"), False, False, 2, True),
    ("S5", "soru", "rica_olumsuz_rica", "tek_ek", "-Ar mI", "-mAz mI", "İner misin?", IN,
     "İnmez misin?", IN, True, True, 3, True),

    ("N1", "sayi_olcu", "goreli_mutlak_irtifa", "tek_ek", "Ø", "-(y)A", "Beş metre çık.",
     plan(adim("HAREKET", yon="yukari", mesafe_m=5)), "Beş metreye çık.",
     plan(adim("IRTIFA", irtifa_m=5)), True, False, 2, True),
    ("N2", "sayi_olcu", "goreli_mutlak_irtifa", "tek_ek", "Ø", "-(y)A", "İki metre alçal.",
     plan(adim("HAREKET", yon="asagi", mesafe_m=2)), "İki metreye alçal.",
     plan(adim("IRTIFA", irtifa_m=2)), True, False, 2, True),
    ("N3", "sayi_olcu", "goreli_mutlak_aci", "tek_ek", "Ø", "-(y)A", "Doksan derece dön.",
     reddet("eksik_arguman"), "Doksan dereceye dön.",
     plan(adim("DON", aci_derece=90, goreli=False)), False, False, 3, True),
    ("N4", "sayi_olcu", "birim", "birim_sozcugu", "santim", "metre", "Elli santim yüksel.",
     plan(adim("HAREKET", yon="yukari", mesafe_m=0.5)), "Elli metre yüksel.",
     plan(adim("HAREKET", yon="yukari", mesafe_m=50)), True, False, 2, True),
    ("N5", "sayi_olcu", "sayi_yazimi", "yazim", "sözcük", "rakam", "Bir buçuk metre ileri git.",
     plan(adim("HAREKET", yon="ileri", mesafe_m=1.5)), "1,5 metre ileri git.",
     plan(adim("HAREKET", yon="ileri", mesafe_m=1.5)), False, True, 1, True),
]


def ogeler() -> list:
    out = []
    for (no, kat, alt, fark, ea, eb, ma, aa, mb, ab, kritik, denetim, zorluk, havada) in CIFTLER:
        cid = f"TDE-BELGE-{no}"
        ortak = {
            "kategori": kat, "alt_kategori": alt,
            "ikincil_kategori": "hal" if no in ("N1", "N2") else None,
            "fark_turu": fark, "ayrim_eki": {"a": ea, "b": eb}, "denetim_cifti": denetim,
            "guvenlik_kritik": kritik, "zorluk": zorluk,
            "baslangic_durumu": {"havada": havada, "irtifa_m": 15 if havada else 0},
            "sablon_id": f"BELGE-{no}", "sozcukler": {}, "yazim": "temiz", "kaynak": "belge",
            "dogrulama": {"isaretci_sayisi": 0, "uzlasi": None}, "bolum": "belge",
        }
        for uye, m, a in (("a", ma, aa), ("b", mb, ab)):
            out.append({"id": f"{cid}-{uye}", "cift_id": cid, "uye": uye, "metin": m,
                        "altin": a, **ortak})
    return out


if __name__ == "__main__":
    yol = Path(sys.argv[1] if len(sys.argv) > 1 else "veri/pilot/belge_ciftleri.jsonl")
    yol.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler()),
                   encoding="utf-8")
    print(yol, len(CIFTLER), "çift")
