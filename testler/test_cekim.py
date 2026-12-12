"""Çekim modülü birim testleri. Beklenen biçimler elle yazıldı."""
# pyright: reportMissingImports=false
# ruff: noqa: I001
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from trdronek import cekim as c  # noqa: E402


# ---------------------------------------------------------- ünlü uyumu

@pytest.mark.parametrize("kok,beklenen", [
    ("bina", "binaya"), ("kule", "kuleye"), ("ev", "eve"), ("köprü", "köprüye"),
    ("okul", "okula"), ("bahçe", "bahçeye"), ("depo", "depoya"), ("metre", "metreye"),
    ("derece", "dereceye"), ("park", "parka"),
])
def test_yonelme_iki_yollu_ve_y_kaynastirma(kok, beklenen):
    assert c.hal(kok, "yonelme") == beklenen


@pytest.mark.parametrize("kok,beklenen", [
    ("bina", "binayı"), ("kule", "kuleyi"), ("köprü", "köprüyü"), ("okul", "okulu"),
    ("depo", "depoyu"), ("göl", "gölü"), ("silo", "siloyu"), ("çatı", "çatıyı"),
])
def test_belirtme_dort_yollu(kok, beklenen):
    assert c.hal(kok, "belirtme") == beklenen


# ---------------------------------------------------------- ünsüz benzeşmesi

@pytest.mark.parametrize("kok,bulunma,ayrilma", [
    ("bina", "binada", "binadan"), ("kule", "kulede", "kuleden"),
    ("bahçe", "bahçede", "bahçeden"), ("ağaç", "ağaçta", "ağaçtan"),
    ("direk", "direkte", "direkten"), ("park", "parkta", "parktan"),
    ("pist", "pistte", "pistten"), ("köşk", "köşkte", "köşkten"),
    ("okul", "okulda", "okuldan"), ("hangar", "hangarda", "hangardan"),
])
def test_bulunma_ayrilma_d_t(kok, bulunma, ayrilma):
    assert c.hal(kok, "bulunma") == bulunma
    assert c.hal(kok, "ayrilma") == ayrilma


def test_gecmis_zaman_d_t():
    assert c.gecmis("art") == "arttı"
    assert c.gecmis("in") == "indi"
    assert c.gecmis("azal") == "azaldı"
    assert c.gecmis("çek", "sen") == "çektin"
    assert c.gecmis("başla") == "başladı"


# ---------------------------------------------------------- ünsüz yumuşaması

@pytest.mark.parametrize("kok,yon,bel,tam", [
    ("direk", "direğe", "direği", "direğin"),
    ("ağaç", "ağaca", "ağacı", "ağacın"),
    ("kavşak", "kavşağa", "kavşağı", "kavşağın"),
    ("çiftlik", "çiftliğe", "çiftliği", "çiftliğin"),
    ("sokak", "sokağa", "sokağı", "sokağın"),
    ("vinç", "vince", "vinci", "vincin"),
])
def test_yumusama(kok, yon, bel, tam):
    assert c.hal(kok, "yonelme") == yon
    assert c.hal(kok, "belirtme") == bel
    assert c.hal(kok, "tamlayan") == tam


@pytest.mark.parametrize("kok,yon,bel", [
    ("park", "parka", "parkı"), ("otopark", "otoparka", "otoparkı"),
    ("anıt", "anıta", "anıtı"), ("pist", "piste", "pisti"), ("köşk", "köşke", "köşkü"),
])
def test_yumusamayanlar(kok, yon, bel):
    assert c.hal(kok, "yonelme") == yon
    assert c.hal(kok, "belirtme") == bel


def test_fiil_yumusamasi():
    assert c.ince("git") == "gidince"
    assert c.genis_zaman("git") == "gider"
    assert c.simdiki("git") == "gidiyor"
    assert c.yeterlilik("git") == "gidebilirsin"
    assert c.olumsuz("git") == "gitme"
    assert c.meden("git") == "gitmeden"
    assert c.dikten("git") == "gittikten"
    assert c.genis_zaman("devam et") == "devam eder"


# ---------------------------------------------------------- kaynaştırma

def test_iyelik_ve_n_kaynastirma():
    assert c.iyelik3("yan") == "yanı"
    assert c.iyelik3("kule") == "kulesi"
    assert c.iyelik3("ağaç") == "ağacı"
    yan = c.iyelik3("yan")
    assert c.hal(yan, "bulunma", iyelikli=True) == "yanında"
    assert c.hal(yan, "ayrilma", iyelikli=True) == "yanından"
    assert c.hal(yan, "yonelme", iyelikli=True) == "yanına"
    assert c.hal(yan, "belirtme", iyelikli=True) == "yanını"
    ust = c.iyelik3("üst")
    assert c.hal(ust, "bulunma", iyelikli=True) == "üstünde"
    on = c.iyelik3("ön")
    assert c.hal(on, "ayrilma", iyelikli=True) == "önünden"


@pytest.mark.parametrize("kok,beklenen", [
    ("bina", "binanın"), ("kule", "kulenin"), ("köprü", "köprünün"), ("okul", "okulun"),
    ("ağaç", "ağacın"), ("direk", "direğin"),
])
def test_tamlayan_n_kaynastirma(kok, beklenen):
    assert c.hal(kok, "tamlayan") == beklenen


def test_fiilde_y_kaynastirma():
    assert c.yeterlilik("bekle") == "bekleyebilirsin"
    assert c.ince("bekle") == "bekleyince"
    assert c.istek1c("bekle") == "bekleyelim"
    assert c.yetersizlik("bekle") == "bekleyemezsin"
    assert c.gelecek_olumsuz("in") == "inmeyeceksin"
    assert c.gelecek_olumsuz("kalk") == "kalkmayacaksın"


# ---------------------------------------------------------- istisna sözlüğü

@pytest.mark.parametrize("kok,yon,ayr,bel", [
    ("saat", "saate", "saatten", "saati"),
    ("terminal", "terminale", "terminalden", "terminali"),
    ("santral", "santrale", "santralden", "santrali"),
    ("kontrol", "kontrole", "kontrolden", "kontrolü"),
])
def test_ince_ek_alan_istisnalar(kok, yon, ayr, bel):
    assert c.hal(kok, "yonelme") == yon
    assert c.hal(kok, "ayrilma") == ayr
    assert c.hal(kok, "belirtme") == bel


# ---------------------------------------------------------- fiil ekleri

@pytest.mark.parametrize("kok,olumsuz,genis,simdiki", [
    ("in", "inme", "iner", "iniyor"),
    ("kalk", "kalkma", "kalkar", "kalkıyor"),
    ("dön", "dönme", "döner", "dönüyor"),
    ("yaklaş", "yaklaşma", "yaklaşır", "yaklaşıyor"),
    ("uzaklaş", "uzaklaşma", "uzaklaşır", "uzaklaşıyor"),
    ("çek", "çekme", "çeker", "çekiyor"),
    ("var", "varma", "varır", "varıyor"),
    ("kon", "konma", "konar", "konuyor"),
    ("bekle", "bekleme", "bekler", "bekliyor"),
    ("fotoğrafla", "fotoğraflama", "fotoğraflar", "fotoğraflıyor"),
    ("yüksel", "yükselme", "yükselir", "yükseliyor"),
    ("alçal", "alçalma", "alçalır", "alçalıyor"),
    ("havalan", "havalanma", "havalanır", "havalanıyor"),
    ("dur", "durma", "durur", "duruyor"),
    ("uç", "uçma", "uçar", "uçuyor"),
    ("söyle", "söyleme", "söyler", "söylüyor"),
])
def test_temel_fiil(kok, olumsuz, genis, simdiki):
    assert c.olumsuz(kok) == olumsuz
    assert c.genis_zaman(kok) == genis
    assert c.simdiki(kok) == simdiki


def test_cok_sozcuklu_fiil():
    assert c.olumsuz("iniş yap") == "iniş yapma"
    assert c.olumsuz("fotoğraf çek") == "fotoğraf çekme"
    assert c.yeterlilik("eve dön") == "eve dönebilirsin"
    assert c.olumsuz("devam et") == "devam etme"


# ---------------------------------------------------------- belgedeki 32 çiftin biçimleri

def test_belge_olumsuzluk():
    assert c.olumsuz("in") == "inme"                  # O1
    assert c.olumsuz("kalk") == "kalkma"              # O2
    assert c.hal("ev", "yonelme") == "eve"            # O3
    assert c.olumsuz("dön") == "dönme"                # O3, O6
    assert c.hal("kule", "yonelme") == "kuleye"       # O4
    assert c.olumsuz("yaklaş") == "yaklaşma"          # O4
    assert c.olumsuz("çek") == "çekme"                # O5


def test_belge_hal():
    assert c.hal("bina", "yonelme") == "binaya"       # H1
    assert c.hal("bina", "ayrilma") == "binadan"      # H1
    assert c.hal("direk", "yonelme") == "direğe"      # H2
    assert c.hal("direk", "ayrilma") == "direkten"    # H2
    assert c.hal("ağaç", "tamlayan") == "ağacın"      # H3
    yan = c.iyelik3("yan")
    assert c.hal(yan, "bulunma", iyelikli=True) == "yanında"    # H3
    assert c.hal(yan, "ayrilma", iyelikli=True) == "yanından"   # H3
    assert c.hal("kule", "belirtme") == "kuleyi"      # H4
    assert c.hal("kule", "ayrilma") == "kuleden"      # H4
    assert c.hal("bahçe", "yonelme") == "bahçeye"     # H5
    assert c.hal("bahçe", "bulunma") == "bahçede"     # H5


def test_belge_kip():
    assert c.yeterlilik("in") == "inebilirsin"        # K1
    assert c.yetersizlik("in") == "inemezsin"         # K1
    assert c.gereklilik("in") == "inmelisin"          # K2
    assert c.gereklilik("in", olumsuz_mu=True) == "inmemelisin"  # K2
    assert c.istek3("in") == "insin"                  # K3, S2
    assert c.istek3("in", olumsuz_mu=True) == "inmesin"  # K3
    assert c.yeterlilik("kalk") == "kalkabilirsin"    # K4
    assert c.yetersizlik("kalk") == "kalkamazsın"     # K4
    assert c.yeterlilik("dön") == "dönebilirsin"      # K5
    assert c.yetersizlik("dön") == "dönemezsin"       # K5
    assert c.gereklilik("in", kisi="o") == "inmeli"
    assert c.gereklilik("kalk", olumsuz_mu=True) == "kalkmamalısın"
    assert c.istek3("dön") == "dönsün"
    assert c.istek3("kalk") == "kalksın"


def test_belge_zaman_kosul():
    assert c.ince("in") == "inince"                   # Z1
    assert c.meden("in") == "inmeden"                 # Z1
    assert c.ince("var") == "varınca"                 # Z2
    assert c.meden("var") == "varmadan"               # Z2
    assert c.ince("kalk") == "kalkınca"               # Z3
    assert c.meden("kalk") == "kalkmadan"             # Z3
    assert c.dilek("in") == "insen"                   # Z4
    assert c.dilek("in", olumsuz_mu=True) == "inmesen"  # Z4
    assert c.gecmis("art") == "arttı"                 # Z5
    assert c.kosul_genis("art") == "artarsa"          # Z5
    assert c.dilek("dön") == "dönsen"                 # Z6
    assert c.dilek("dön", olumsuz_mu=True) == "dönmesen"  # Z6
    assert c.ince("dön") == "dönünce"
    assert c.dikten("in") == "indikten"
    assert c.dikten("kalk") == "kalktıktan"
    assert c.kosul_genis("azal") == "azalırsa"


def test_belge_soru():
    assert c.istek1c("kalk") == "kalkalım"            # S1
    assert c.soru(c.istek1c("kalk")) == "kalkalım mı"  # S1
    assert c.soru(c.istek3("in")) == "insin mi"       # S2
    assert c.soru(c.genis_zaman("in"), "sen") == "iner misin"      # S3, S5
    assert c.soru(c.simdiki("in"), "sen") == "iniyor musun"        # S3
    assert c.soru(c.genis_zaman("çek"), "sen") == "çeker misin"    # S4
    assert c.soru(c.gecmis("çek", "sen")) == "çektin mi"           # S4
    assert c.soru(c.olumsuz_genis("in"), "sen") == "inmez misin"   # S5
    assert c.soru(c.genis_zaman("kalk"), "sen") == "kalkar mısın"
    assert c.soru(c.olumsuz_genis("kalk"), "sen") == "kalkmaz mısın"
    assert c.soru(c.simdiki("dön"), "sen") == "dönüyor musun"
    assert c.soru(c.istek1c("dön")) == "dönelim mi"


def test_belge_sayi():
    assert c.hal("metre", "yonelme") == "metreye"     # N1, N2
    assert c.hal("derece", "yonelme") == "dereceye"   # N3
    assert c.sayi_sozcuk(5) == "beş"                  # N1
    assert c.sayi_sozcuk(2) == "iki"                  # N2
    assert c.sayi_sozcuk(90) == "doksan"              # N3
    assert c.sayi_sozcuk(50) == "elli"                # N4
    assert c.sayi_sozcuk(1.5) == "bir buçuk"          # N5
    assert c.sayi_rakam(1.5) == "1,5"                 # N5
    assert c.sayi_sozcuk(0.5) == "yarım"
    assert c.sayi_sozcuk(45) == "kırk beş"
    assert c.sayi_sozcuk(135) == "yüz otuz beş"
    assert c.sayi_sozcuk(270) == "iki yüz yetmiş"
    assert c.sayi_sozcuk(10.5) == "on buçuk"


def test_yazim_yardimcilari():
    assert c.ilk_buyuk("inme.") == "İnme."
    assert c.ilk_buyuk("ışık") == "Işık"
    assert c.ilk_buyuk("çık") == "Çık"
    assert c.ascii_katla("Ağacın yanından uzaklaş") == "Agacin yanindan uzaklas"
    assert c.ascii_katla("İnme, dön") == "Inme, don"
