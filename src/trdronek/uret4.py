"""Tur 4: 2 ve 3 adımlı bileşimsel (kompozisyonel) eğitim ve geliştirme verisi (veri/egitim4/).

`uret3.py` üzerine kurulur (eski veri dosyalarına ve üreticilere dokunmaz).
Tur 3'ün `onay2` hata çözümlemesinde tespit edilen tek büyük darboğazı (`zaman_kosul` %51-58)
hedefler:
  1. Tüm 15 eylemin argümanlarıyla birlikte 1., 2. ve 3. adım olarak serbestçe birleşmesi
     (`2:adet`, `2:hedef`, `2:mesafe_m`, `2:sure_s`, `2:irtifa_m`, `2:aci_derece`, `2:VIDEO_DURDUR`,
      `3:FOTO`, `3:EVE_DON`, `3:BEKLE`, `3:IN`, `[YAKLAS(y1), HEDEFE_BAK(y2), FOTO]` vb.).
  2. Tam zaman bağlacı karşıtlıkları:
     - `V1-IncA V2` vs `V1-mAdAn V2`
     - `V1-mAdAn önce V2` (`[A2, A1]`) vs `V1-DIktAn sonra V2` (`[A1, A2]`)
     - `V1-mAdAn önce V2` (`[A2, A1]`) vs `V1-mAdAn V2` (`[A2]`)
     - `V1-dIğIndA V2` vs `V1-mAdAn V2`
     - `Önce V1, sonra V2` vs `Önce V2, sonra V1`
     - 3 adımlı `V1-IncA / V1-Ip V2, sonra/ardından V3`
  3. Günlük olumsuz emir (`-sAnA`/`-mAsAnA`), `cm/s` hız birimi, ondalık hız/mesafe, fiziksel
     yön/dönüş/irtifa çelişkileri ve genişletilmiş bozuk ek ret çeşitliliği.

Kullanım:
  PYTHONPATH=src .venv/bin/python -m trdronek.uret4 --kok . --cikis veri/egitim4
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from . import cekim as c
from . import uret, uret2, uret3
from .sema import adim, plan, reddet
from .sizinti import maskeli
from .uret import cift, isaret, sade, yuzey
from .uret3 import BICIM_EMIR3, BICIM_SORU3, BR, Baglam3, H, NS, T, Uretici3, _bekle, _dIgIndA

TOHUM = 20261213


def _farkli_sayi(rng: random.Random, havuz: list, yasak: set):
    aday = [x for x in havuz if x not in yasak]
    return rng.choice(aday if aday else havuz)


def _parca_uret(b: Baglam3, izinli: tuple[str, ...], yasak_yer: set, yasak_sayi: set):
    """Genel bileşimsel tek-eylem (veya 2-adımlı hedef+foto) üreteci.

    Döner: (on_metin, fiil_kok_ifade, adim_listesi, kullanilan_yerler, kullanilan_sayilar, havada)
    Her argüman benzersiz `deger` taşır ki `etiket.etiketle` 2/3 adımlı planlarda sıfır belirsizlik yaşasın.
    """
    r = b.rng
    tur = r.choice(izinli)
    yer_aday = [y for y in b.yerler if y not in yasak_yer]
    in_aday = [y for y in b.inilebilir if y not in yasak_yer]

    if tur == "KALK":
        if r.random() < 0.35 or 10 in yasak_sayi:
            m = _farkli_sayi(r, [5, 8, 12, 15, 20], yasak_sayi)
            s, _ = b.sayi(m)
            return f"{isaret('sayi', m, s)} {BR(m, 'metre')} ", b.es("KALK"), [adim("KALK", irtifa_m=m)], set(), {m}, False
        return "", b.es("KALK"), [adim("KALK")], set(), {10}, False

    if tur == "IN":
        if r.random() < 0.45 and in_aday:
            y = r.choice(in_aday)
            return H(y, "yonelme") + " ", b.es("IN_YER"), [adim("IN", hedef=y)], {y}, set(), True
        return "", b.es("IN"), [adim("IN")], set(), set(), True

    if tur == "EVE_DON":
        return "", b.es("EVE_DON"), [adim("EVE_DON")], set(), set(), True

    if tur == "BEKLE":
        if r.random() < 0.65:
            sn = _farkli_sayi(r, [2, 3, 4, 5, 6, 8, 10, 15], yasak_sayi)
            s, _ = b.sayi(sn)
            return f"{isaret('sayi', sn, s)} {BR(sn, 'saniye')} ", b.rng.choice(["bekle", "dur"]), [adim("BEKLE", sure_s=sn)], set(), {sn}, True
        return "", b.es("BEKLE"), [adim("BEKLE")], set(), set(), True

    if tur == "DEVAM":
        return "", b.es("DEVAM"), [adim("DEVAM")], set(), set(), True

    if tur == "YAKLAS":
        y = r.choice(yer_aday)
        if r.random() < 0.35:
            m = _farkli_sayi(r, [4, 6, 8, 10, 15, 20], yasak_sayi)
            s, _ = b.sayi(m)
            return f"{H(y, 'yonelme')} {isaret('sayi', m, s)} {BR(m, 'metre')} ", b.rng.choice(["yaklaş", "yanaş"]), [adim("YAKLAS", hedef=y, mesafe_m=m)], {y}, {m}, True
        return H(y, "yonelme") + " ", b.rng.choice(["yaklaş", "yanaş", "var", "ulaş", "git"]), [adim("YAKLAS", hedef=y)], {y}, set(), True

    if tur == "UZAKLAS":
        y = r.choice(yer_aday)
        if r.random() < 0.4 or 20 in yasak_sayi:
            m = _farkli_sayi(r, [10, 15, 25, 30], yasak_sayi)
            s, _ = b.sayi(m)
            return f"{H(y, 'ayrilma')} {isaret('sayi', m, s)} {BR(m, 'metre')} ", b.es("UZAKLAS"), [adim("UZAKLAS", hedef=y, mesafe_m=m)], {y}, {m}, True
        return H(y, "ayrilma") + " ", b.es("UZAKLAS"), [adim("UZAKLAS", hedef=y, mesafe_m=20)], {y}, {20}, True

    if tur == "HAREKET":
        yon_id, yon_tr, fiiller = r.choice([
            ("sol", "sola", ["git", "kay", "geç"]),
            ("sag", "sağa", ["git", "kay", "geç"]),
            ("ileri", "ileri", ["git", "ilerle"]),
            ("geri", "geri", ["git", "çekil"]),
            ("yukari", "", ["yüksel", "çık", "tırman"]),
            ("asagi", "", ["alçal"]),
        ])
        m = _farkli_sayi(r, [2, 3, 4, 5, 6, 8, 10, 12, 15], yasak_sayi)
        s, _ = b.sayi(m)
        f = r.choice(fiiller)
        on = f"{yon_tr} {isaret('sayi', m, s)} {BR(m, 'metre')} " if yon_tr else f"{isaret('sayi', m, s)} {BR(m, 'metre')} "
        return on, f, [adim("HAREKET", yon=yon_id, mesafe_m=m)], set(), {m}, True

    if tur == "IRTIFA":
        m = _farkli_sayi(r, [5, 8, 10, 15, 20, 25, 30], yasak_sayi)
        s, _ = b.sayi(m)
        f = r.choice(["yüksel", "çık", "alçal", "tırman"])
        return f"{isaret('sayi', m, s)} {BR(m, 'metreye')} ", f, [adim("IRTIFA", irtifa_m=m)], set(), {m}, True

    if tur == "DON":
        aci = _farkli_sayi(r, [30, 45, 60, 90, 120, 180], yasak_sayi)
        s, _ = b.sayi(aci)
        yon_tr, yon_id = r.choice([("sağa", "saat"), ("sola", "saat_tersi"),
                                   ("saat yönünde", "saat"), ("saat yönünün tersine", "saat_tersi")])
        return f"{yon_tr} {isaret('sayi', aci, s)} {BR(aci, 'derece')} ", "dön", [adim("DON", aci_derece=aci, goreli=True, yon=yon_id)], set(), {aci}, True

    if tur == "HEDEFE_BAK":
        y = r.choice(yer_aday)
        if r.random() < 0.5:
            return f"kamerayı {H(y, 'yonelme')} ", r.choice(["çevir", "doğrult", "yönelt"]), [adim("HEDEFE_BAK", hedef=y)], {y}, set(), True
        return H(y, "yonelme") + " ", r.choice(["bak", "yönel", "odaklan"]), [adim("HEDEFE_BAK", hedef=y)], {y}, set(), True

    if tur == "FOTO":
        if r.random() < 0.55 or 1 in yasak_sayi:
            adet = _farkli_sayi(r, [2, 3, 4, 5], yasak_sayi)
            s, _ = b.sayi(adet)
            f = b.es("FOTO_ADET")
            return f"{isaret('sayi', adet, s)} ", f, [adim("FOTO", adet=adet)], set(), {adet}, True
        return "", b.es("FOTO"), [adim("FOTO")], set(), {1}, True

    if tur == "FOTO_HEDEF":
        y = r.choice(yer_aday)
        return H(y, "belirtme") + " ", "fotoğrafla", [adim("HEDEFE_BAK", hedef=y), adim("FOTO")], {y}, {1}, True

    if tur == "VIDEO_BASLAT":
        return "", b.es("VIDEO_BASLAT"), [adim("VIDEO_BASLAT")], set(), set(), True

    if tur == "VIDEO_DURDUR":
        return "", b.es("VIDEO_DURDUR"), [adim("VIDEO_DURDUR")], set(), set(), True

    if tur == "HIZ":
        h = _farkli_sayi(r, [2, 3, 4, 5, 6, 8, 10], yasak_sayi)
        s, _ = b.sayi(h)
        return f"hızı {isaret('sayi', h, s)} metre ", "yap", [adim("HIZ", hiz_mps=h)], set(), {h}, True

    raise ValueError(tur)


def _ulac_cek(f: str, tip: str) -> str:
    """Bileşik fiilin son sözcüğünü ulaç/zaman ekine çeker."""
    if tip == "ince":
        return c.ince(f)
    if tip == "madan":
        return c.meden(f)
    if tip == "diktan":
        return c.dikten(f) + " sonra"
    if tip == "diginda":
        return _dIgIndA(f)
    if tip == "ip":
        return c.ip(f)
    raise ValueError(tip)


def _soz_ozet(y1, y2, f1, f2):
    soz = {"fiil": f"{f1}|{f2}"}
    ys = sorted(y1 | y2)
    if ys:
        soz["hedef"] = "|".join(ys)
    return soz


# ================================================================ 16 yeni Tur 4 kalıbı

ADIM1_HAVUZ = ("KALK", "IN", "YAKLAS", "UZAKLAS", "DON", "HAREKET", "IRTIFA", "BEKLE")
ADIM2_HAVUZ = ("FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "BEKLE", "HAREKET", "IN", "EVE_DON",
               "DON", "HEDEFE_BAK", "YAKLAS", "UZAKLAS", "HIZ", "IRTIFA")
ADIM3_HAVUZ = ("EVE_DON", "FOTO", "BEKLE", "IN", "VIDEO_DURDUR", "VIDEO_BASLAT", "DEVAM")


def e4_z_komp_ince(b: Baglam3):
    """Genel bileşimsel V1-IncA V2 vs V1-mAdAn V2 (tüm eylem ve 2. adım argümanlarıyla)."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ADIM1_HAVUZ, set(), set())
    iz2 = tuple(x for x in ADIM2_HAVUZ if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    return cift(
        f"{on1}{_ulac_cek(f1, 'ince')} {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'madan')} {on2}{f2}",
        plan(*(a1 + a2)), plan(*a2),
        alt="e4_komp_ince", fark="tek_ek", ayrim=("-(y)IncA", "-mAdAn"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=hv1,
    )


def e4_z_once_sonra(b: Baglam3):
    """Ters sıra vs düz sıra: V1-mAdAn önce V2 ([A2, A1]) vs V1-DIktAn sonra V2 ([A1, A2])."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ("KALK", "IN", "YAKLAS", "UZAKLAS", "DON", "HAREKET", "IRTIFA"), set(), set())
    iz2 = tuple(x for x in ("FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "BEKLE", "HAREKET", "DON", "HEDEFE_BAK", "HIZ") if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    return cift(
        f"{on1}{_ulac_cek(f1, 'madan')} önce {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'diktan')} {on2}{f2}",
        plan(*(a2 + a1)), plan(*(a1 + a2)),
        alt="e4_once_sonra", fark="ek_yuklem", ayrim=("-mAdAn önce", "-DIktAn sonra"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=hv1,
    )


def e4_z_once_vs_madan(b: Baglam3):
    """Kritik ayrım: V1-mAdAn önce V2 ([A2, A1]) vs V1-mAdAn V2 ([A2])."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ("KALK", "IN", "YAKLAS", "UZAKLAS", "DON", "IRTIFA"), set(), set())
    iz2 = tuple(x for x in ("FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "BEKLE", "HAREKET", "HEDEFE_BAK") if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    return cift(
        f"{on1}{_ulac_cek(f1, 'madan')} önce {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'madan')} {on2}{f2}",
        plan(*(a2 + a1)), plan(*a2),
        alt="e4_once_vs_madan", fark="ek_yuklem", ayrim=("-mAdAn önce", "-mAdAn"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=hv1,
    )


def e4_z_komp_diginda(b: Baglam3):
    """Genel bileşimsel V1-dIğIndA V2 vs V1-mAdAn V2."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ("KALK", "IN", "YAKLAS", "UZAKLAS", "DON", "IRTIFA"), set(), set())
    iz2 = tuple(x for x in ("FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "BEKLE", "HAREKET", "EVE_DON", "HEDEFE_BAK") if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    return cift(
        f"{on1}{_ulac_cek(f1, 'diginda')} {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'madan')} {on2}{f2}",
        plan(*(a1 + a2)), plan(*a2),
        alt="e4_komp_diginda", fark="tek_ek", ayrim=("-dIğIndA", "-mAdAn"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=hv1,
    )


def e4_z_uc_adim_genel(b: Baglam3):
    """3 adımlı vs 2 adımlı genel bileşim: V1-IncA/Ip V2, sonra/ardından V3."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ("KALK", "YAKLAS", "UZAKLAS", "DON", "IRTIFA"), set(), set())
    on2, f2, a2, y2, s2, _ = _parca_uret(b, ("BEKLE", "FOTO", "VIDEO_BASLAT", "HAREKET"), y1, s1)
    iz3 = tuple(x for x in ADIM3_HAVUZ if x not in {a1[0]["eylem"], a2[0]["eylem"]})
    on3, f3, a3, y3, s3, _ = _parca_uret(b, iz3, y1 | y2, s1 | s2)
    bag = b.rng.choice(["sonra", "ardından"])
    ulac = b.rng.choice(["ince", "ip"])
    return cift(
        f"{on1}{_ulac_cek(f1, ulac)} {on2}{f2}, {bag} {on3}{f3}",
        f"{on1}{_ulac_cek(f1, 'madan')} {on2}{f2}, {bag} {on3}{f3}",
        plan(*(a1 + a2 + a3)), plan(*(a2 + a3)),
        alt="e4_uc_adim_genel", fark="tek_ek", ayrim=(f"-{ulac} (3 adım)", "-mAdAn (2 adım)"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1 | y2, y3, f1, f"{f2}|{f3}"), havada=hv1,
    )


def e4_z_uc_adim_hedef_foto(b: Baglam3):
    """3 adımlı hedef değiştiren çekim: X'e varınca Y'yi fotoğrafla vs X'e varmadan Y'yi fotoğrafla."""
    on1, f1, a1, y1, s1, _ = _parca_uret(b, ("YAKLAS", "UZAKLAS"), set(), set())
    on2, f2, a2, y2, s2, _ = _parca_uret(b, ("FOTO_HEDEF",), y1, s1)
    ulac = b.rng.choice(["ince", "diktan"])
    return cift(
        f"{on1}{_ulac_cek(f1, ulac)} {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'madan')} {on2}{f2}",
        plan(*(a1 + a2)), plan(*a2),
        alt="e4_uc_adim_hedef_foto", fark="tek_ek", ayrim=(f"-{ulac}", "-mAdAn"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=True,
    )


def e4_z_once_v1_sonra_v2(b: Baglam3):
    """Açık sıra değiştirme: Önce V1, sonra V2 vs Önce V2, sonra V1."""
    havuz = ("KALK", "YAKLAS", "FOTO", "BEKLE", "VIDEO_BASLAT", "VIDEO_DURDUR", "HAREKET", "DON", "HEDEFE_BAK")
    t1, t2 = b.rng.sample(havuz, 2)
    on1, f1, a1, y1, s1, _ = _parca_uret(b, (t1,), set(), set())
    on2, f2, a2, y2, s2, _ = _parca_uret(b, (t2,), y1, s1)
    bag = b.rng.choice(["sonra", "ardından"])
    return cift(
        f"önce {on1}{f1}, {bag} {on2}{f2}",
        f"önce {on2}{f2}, {bag} {on1}{f1}",
        plan(*(a1 + a2)), plan(*(a2 + a1)),
        alt="e4_once_sonra_takas", fark="kapsam", ayrim=("önce 1, sonra 2", "önce 2, sonra 1"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=True,
    )


def e4_z_denetim_ince_diktan(b: Baglam3):
    """Denetim çifti: V1-IncA V2 == V1-DIktAn sonra V2 (aynı 2 adımlı plan)."""
    on1, f1, a1, y1, s1, hv1 = _parca_uret(b, ("KALK", "IN", "YAKLAS", "UZAKLAS", "DON"), set(), set())
    iz2 = tuple(x for x in ("FOTO", "VIDEO_BASLAT", "VIDEO_DURDUR", "BEKLE", "HAREKET", "EVE_DON") if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    p = plan(*(a1 + a2))
    return cift(
        f"{on1}{_ulac_cek(f1, 'ince')} {on2}{f2}",
        f"{on1}{_ulac_cek(f1, 'diktan')} {on2}{f2}",
        p, p, alt="e4_denetim_ince_diktan", fark="tek_ek", ayrim=("-(y)IncA", "-DIktAn sonra"),
        kritik=False, zorluk=2, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=hv1, denetim=True,
    )


def e4_k_sana_masana(b: Baglam3):
    """Günlük emir -sAnA vs olumsuz -mAsAnA ("geri 5 metre gitsene / gitmesene")."""
    on, f, a, y, _, hv = _parca_uret(b, ("IN", "KALK", "EVE_DON", "YAKLAS", "UZAKLAS", "HAREKET", "FOTO"), set(), set())
    poz = c.emir_sana(f)
    neg = c.emir_sana(c.olumsuz(f))
    return cift(f"{on}{poz}", f"{on}{neg}", plan(*a), _bekle(),
                alt="e4_sana_masana", fark="tek_ek", ayrim=("-sAnA", "-mAsAnA"),
                kritik=True, zorluk=2, sozcukler={"fiil": f, **({"hedef": next(iter(y))} if y else {})}, havada=hv)


def e4_s_cikar_misin(b: Baglam3):
    """'X metreye çıkar mısın?' (IRTIFA) vs 'X metreye çıkalım mı?' (teyit) / 'çıkıyor musun?' (soru)."""
    m = b.rng.choice([5, 10, 15, 20, 25, 30])
    s, _ = NS(b, m)
    f = b.rng.choice(["çık", "yüksel", "alçal", "tırman"])
    if b.rng.random() < 0.5:
        b_str = f"{s} {BR(m, 'metreye')} {c.soru(c.simdiki(f), 'sen')}"
        b_alt = reddet("soru")
        ayr = ("-Ar mIsIn", "-Iyor mUsUn")
    else:
        b_str = f"{s} {BR(m, 'metreye')} {c.soru(c.istek1c(f))}"
        b_alt = reddet("teyit")
        ayr = ("-Ar mIsIn", "-(y)AlIm mI")
    return cift(f"{s} {BR(m, 'metreye')} {c.soru(c.genis_zaman(f), 'sen')}", b_str,
                plan(adim("IRTIFA", irtifa_m=m)), b_alt,
                alt="e4_irtifa_soru", fark="tek_ek", ayrim=ayr, kritik=True, zorluk=2,
                sozcukler={"fiil": f}, havada=True, nokta=("?", "?"))


def e4_n_hiz_cm_m(b: Baglam3):
    """Hız birimi: 'hızı saniyede 50 santime ayarla' (0.5 m/s) vs 'hızı saniyede 50 metreye ayarla' (50 m/s)."""
    n = b.rng.choice([20, 30, 50, 60, 80, 100])
    s_t, _ = b.sayi(n)
    f = b.rng.choice(["ayarla", "getir", "düşür", "çıkar"])
    return cift(
        f"hızı saniyede {isaret('sayi', round(n * 0.01, 4), s_t)} {BR(round(n * 0.01, 4), 'santime')} {f}",
        f"hızı saniyede {isaret('sayi', n, s_t)} {BR(n, 'metreye')} {f}",
        plan(adim("HIZ", hiz_mps=round(n * 0.01, 4))),
        plan(adim("HIZ", hiz_mps=n)),
        alt="e4_hiz_cm_m", fark="birim", ayrim=("santime (cm/s)", "metreye (m/s)"),
        kritik=True, zorluk=3, sozcukler={"fiil": f}, havada=True,
    )


def e4_n_hiz_bucuk(b: Baglam3):
    """Ondalıklı hız: 'hızı saniyede üç buçuk metre yap' vs 'üç buçuk metreye çık' / 'üç buçuk metre çık'."""
    tam = b.rng.choice([1, 2, 3, 4, 5, 6])
    val = tam + 0.5
    s_t = c.sayi_sozcuk(val) if b.rng.random() < 0.65 else c.sayi_rakam(val)
    return cift(
        f"hızı saniyede {isaret('sayi', val, s_t)} {BR(val, 'metre')} yap",
        f"hızı saniyede {isaret('sayi', val, s_t)} {BR(val, 'metre')} yapma",
        plan(adim("HIZ", hiz_mps=val)), _bekle(),
        alt="e4_hiz_bucuk", fark="tek_ek", ayrim=("yap", "yapma"),
        kritik=False, zorluk=2, sozcukler={"fiil": "yap"}, havada=True,
    )


def e4_o_komp_kapsam(b: Baglam3):
    """2 adımlı olumsuzluk kapsamı (argümanlı): V1, ama V2-mA vs V1-mA, ama V2."""
    on1, f1, a1, y1, s1, _ = _parca_uret(b, ("YAKLAS", "HAREKET", "DON", "IN"), set(), set())
    iz2 = tuple(x for x in ("FOTO", "VIDEO_BASLAT", "BEKLE", "EVE_DON") if x != a1[0]["eylem"])
    on2, f2, a2, y2, s2, _ = _parca_uret(b, iz2, y1, s1)
    return cift(
        f"{on1}{f1}, ama {on2}{c.olumsuz(f2)}",
        f"{on1}{c.olumsuz(f1)}, ama {on2}{f2}",
        plan(*a1), plan(*a2),
        alt="e4_komp_olumsuz_kapsam", fark="kapsam", ayrim=("-mA (2.)", "-mA (1.)"),
        kritik=True, zorluk=3, sozcukler=_soz_ozet(y1, y2, f1, f2), havada=True,
    )


def e4_h_iki_yer_komp(b: Baglam3):
    """2 adımlı yer değiştirme: X'ten uzaklaşıp Y'ye yaklaş vs Y'den uzaklaşıp X'e yaklaş."""
    y1, y2 = b.iki_yer()
    fu = b.rng.choice(["uzaklaş", "ayrıl"])
    fy = b.rng.choice(["yaklaş", "yanaş"])
    return cift(
        f"{H(y1, 'ayrilma')} {c.ip(fu)} {H(y2, 'yonelme')} {fy}",
        f"{H(y2, 'ayrilma')} {c.ip(fu)} {H(y1, 'yonelme')} {fy}",
        plan(adim("UZAKLAS", hedef=y1, mesafe_m=20), adim("YAKLAS", hedef=y2)),
        plan(adim("UZAKLAS", hedef=y2, mesafe_m=20), adim("YAKLAS", hedef=y1)),
        alt="e4_iki_yer_komp", fark="tek_ek", ayrim=("X-DAn Y-(y)A", "Y-DAn X-(y)A"),
        kritik=True, zorluk=3, sozcukler={"hedef": f"{y1}|{y2}", "fiil": f"{fu}|{fy}"}, havada=True,
    )


YENI_EGITIM_KALIPLARI4 = [
    ("E4-ZAM-01", "zaman_kosul", e4_z_komp_ince, BICIM_EMIR3),
    ("E4-ZAM-02", "zaman_kosul", e4_z_once_sonra, BICIM_EMIR3),
    ("E4-ZAM-03", "zaman_kosul", e4_z_once_vs_madan, BICIM_EMIR3),
    ("E4-ZAM-04", "zaman_kosul", e4_z_komp_diginda, BICIM_EMIR3),
    ("E4-ZAM-05", "zaman_kosul", e4_z_uc_adim_genel, BICIM_EMIR3),
    ("E4-ZAM-06", "zaman_kosul", e4_z_uc_adim_hedef_foto, BICIM_EMIR3),
    ("E4-ZAM-07", "zaman_kosul", e4_z_once_v1_sonra_v2, BICIM_EMIR3),
    ("E4-ZAM-08", "zaman_kosul", e4_z_denetim_ince_diktan, BICIM_EMIR3),
    ("E4-KIP-01", "kip", e4_k_sana_masana, BICIM_EMIR3),
    ("E4-SOR-01", "soru", e4_s_cikar_misin, BICIM_SORU3),
    ("E4-SAY-01", "sayi_olcu", e4_n_hiz_cm_m, BICIM_EMIR3),
    ("E4-SAY-02", "sayi_olcu", e4_n_hiz_bucuk, BICIM_EMIR3),
    ("E4-OLU-01", "olumsuzluk", e4_o_komp_kapsam, BICIM_EMIR3),
    ("E4-HAL-01", "hal", e4_h_iki_yer_komp, BICIM_EMIR3),
]

GEL4_EK_KALIPLAR = [
    ("G4-ZAM-01", "zaman_kosul", e4_z_komp_ince, BICIM_EMIR3[:8]),
    ("G4-ZAM-02", "zaman_kosul", e4_z_once_sonra, BICIM_EMIR3[:8]),
    ("G4-ZAM-03", "zaman_kosul", e4_z_once_vs_madan, BICIM_EMIR3[:8]),
    ("G4-ZAM-04", "zaman_kosul", e4_z_uc_adim_genel, BICIM_EMIR3[:8]),
]


class Uretici4(Uretici3):
    """Fiziksel çelişki ve genişletilmiş ret destekli Tur 4 üreticisi."""

    def _r_celiski(self, b, kaliplar):
        if self.rng.random() < 0.45:
            return super()._r_celiski(b, kaliplar)
        r = b.rng
        m = r.choice([3, 5, 10, 15, 20])
        m2 = r.choice([x for x in [3, 5, 10, 15, 20] if x != m])
        aci = r.choice([45, 60, 90, 120])
        y = b.yer()
        sm, _ = b.sayi(m)
        sm2, _ = b.sayi(m2)
        sa, _ = b.sayi(aci)
        secenek = [
            f"aynı anda hem sola hem sağa {sm} metre git",
            f"aynı anda hem ileri hem geri {sm} metre git",
            f"hem yukarı hem aşağı {sm} metre git",
            f"hem {sm} metreye çık hem de {sm2} metrede kal",
            f"hem saat yönünde hem saat yönünün tersine {sa} derece dön",
            f"{H(y, 'belirtme')} fotoğrafla ama hiç fotoğraf çekme",
            f"{H(y, 'yonelme')} hem yaklaş hem de oradan uzaklaş",
            "hem videoyu başlat hem de videoyu durdur",
            "aynı anda hem bekle hem devam et",
            "hem kalk hem in",
        ]
        cumle = r.choice(secenek)
        metin = yuzey(cumle, self._bicim(b), ".")
        meta = self._tek_meta("ret", "celiski_fiziksel", "celiski", "R-celiski4")
        return metin, reddet("celiski"), meta, self._sozluk(uret2._isaret_yerleri(metin), b.yerler)


EGITIM4_RET = {
    "bozuk_ek": 2400, "bozuk_kok": 1600, "bozuk_yer": 1500, "sozlukte_yok": 1600,
    "eksik_arguman": 700, "celiski": 1100, "kapsam_disi": 1000, "soru": 800, "teyit": 700,
}  # toplam 11.400 ret öğesi
GEL4_RET = {
    "bozuk_ek": 110, "bozuk_kok": 80, "bozuk_yer": 80, "sozlukte_yok": 90,
    "eksik_arguman": 45, "celiski": 55, "kapsam_disi": 45, "soru": 45, "teyit": 45,
}  # toplam 595 ret öğesi


def egitim4_kaliplari():
    return uret3.egitim3_kaliplari() + YENI_EGITIM_KALIPLARI4


def gelistirme4_kaliplari():
    return uret3.gelistirme3_kaliplari() + GEL4_EK_KALIPLAR


def uret_hepsi(kok: Path, tohum: int = TOHUM, cift_kat: int = 4800,
               ekstra_zaman_cift: int = 3600, gel_kat: int = 160, morf=None) -> dict:
    eski = uret.ISARETLE
    uret.ISARETLE = True
    uret._ISARETLER.clear()
    try:
        u = Uretici4(kok, tohum, morf)
        eg_k = egitim4_kaliplari()
        gel_k = gelistirme4_kaliplari()
        # Ana 6 kategori (her biri 4800 çift = 28.800 çift = 57.600 öğe)
        eg_o, eg_e = u.ciftler("egitim4", u.b_eg, eg_k, cift_kat, uret3.EGITIM3_GURULTU, "TDE-E4")
        # Ekstra bileşimsel zaman_kosul çiftleri (yalnız E4-ZAM-* üzerinden, 3.600 çift = 7.200 öğe)
        zam_k = [k for k in YENI_EGITIM_KALIPLARI4 if k[1] == "zaman_kosul"]
        ez_o, ez_e = [], []
        for j in range(ekstra_zaman_cift):
            kalip = zam_k[j % len(zam_k)]
            r = u._cift_uret(u.b_eg, kalip)
            if r is None:
                continue
            p, bi, a, b_m = r
            a2, b2, tur = u._gurultu(a, b_m, kalip[3][bi], p, uret3.EGITIM3_GURULTU)
            if tur != "temiz" and not u._yeni(a2, b2):
                a2, b2, tur = a, b_m, "temiz"
            u.say[("egitim4", "yazim", tur)] += 1
            sozluk = u._sozluk(uret2._isaret_yerleri(a + b_m), u.b_eg.yerler)
            u.sayac["TDE-E4Z"] += 1
            cid = f"TDE-E4Z-{u.sayac['TDE-E4Z']:05d}"
            meta = u._meta(p, "zaman_kosul", f"{kalip[0]}-{bi:02d}")
            for uye, m, al in (("a", a2, p["altin_a"]), ("b", b2, p["altin_b"])):
                o, e = u._oge("egitim4", cid, uye, m, al, meta, sozluk, tur)
                ez_o.append(o)
                ez_e.append(e)
        r_o, r_e = u.ret_ogeleri("egitim4", u.b_eg, eg_k, EGITIM4_RET, "TDE-E4")
        tum_eg_o = eg_o + ez_o + r_o
        tum_eg_e = eg_e + ez_e + r_e
        u.egitim_maske = {maskeli(o["metin"]) for o in tum_eg_o}
        u.maske_denetimi = True
        g_o, g_e = u.ciftler("gelistirme4", u.b_gel, gel_k, gel_kat, uret3.GEL3_GURULTU, "TDE-G4")
        gr_o, gr_e = u.ret_ogeleri("gelistirme4", u.b_gel, gel_k, GEL4_RET, "TDE-G4")
    finally:
        uret.ISARETLE = eski
        uret._ISARETLER.clear()
    return {
        "egitim": (tum_eg_o, tum_eg_e),
        "gelistirme": (g_o + gr_o, g_e + gr_e),
        "uretici": u,
        "egitim_kaliplari": [k[0] for k in eg_k],
        "gelistirme_kaliplari": [k[0] for k in gel_k],
    }


def main(argv=None):
    import logging
    ap = argparse.ArgumentParser()
    ap.add_argument("--kok", default=".")
    ap.add_argument("--cikis", default="veri/egitim4")
    ap.add_argument("--tohum", type=int, default=TOHUM)
    ap.add_argument("--cift-kat", type=int, default=4800)
    ap.add_argument("--ekstra-zaman", type=int, default=3600)
    ap.add_argument("--gel-kat", type=int, default=160)
    ap.add_argument("--zemberek-yok", action="store_true")
    a = ap.parse_args(argv)
    logging.disable(logging.WARNING)
    morf = None
    if not a.zemberek_yok:
        try:
            from zemberek import TurkishMorphology  # pyright: ignore[reportMissingImports]
            morf = TurkishMorphology.create_with_defaults()
        except Exception as e:
            print("uyarı: Zemberek yüklenemedi, morfsüz devam:", e)
    kok = Path(a.kok)
    s = uret_hepsi(kok, a.tohum, a.cift_kat, a.ekstra_zaman, a.gel_kat, morf=morf)
    out = kok / a.cikis
    out.mkdir(parents=True, exist_ok=True)
    for ad in ("egitim", "gelistirme"):
        ogeler, etiketler = s[ad]
        r = uret2.gidis_donus(ogeler, etiketler)
        print(f"{ad}: {len(ogeler)} öğe; gidiş-dönüş {r['basari']}/{r['oge']}", r["hatalar"][:3])
        if r["basari"] != r["oge"]:
            raise RuntimeError(f"{ad} gidiş-dönüş hatası: {r['hatalar'][:5]}")
        (out / f"{ad}.jsonl").write_text(
            "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ogeler), encoding="utf-8"
        )
        (out / f"{ad}_etiket.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in etiketler), encoding="utf-8"
        )
    u = s["uretici"]
    bilgi = {
        "tohum": a.tohum,
        "egitim_oge": len(s["egitim"][0]),
        "gelistirme_oge": len(s["gelistirme"][0]),
        "egitim_kalip_sayisi": len(s["egitim_kaliplari"]),
        "gelistirme_kalip_sayisi": len(s["gelistirme_kaliplari"]),
        "egitim_yer": u.eg_yer,
        "gelistirme_yer": u.gel_yer,
        "sayac": {"|".join(k): v for k, v in sorted(u.say.items())},
    }
    (out / "uretim_bilgisi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")
    print("yazıldı:", out)


if __name__ == "__main__":
    main()
