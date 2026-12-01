"""Askeri/mevzuat terim sınıflandırıcısı: Türkçe ve İngilizce, aksansız yazım, yanlış pozitif sınırı."""
import pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import icerik_sinifi as ic  # noqa: E402

ASKERI = [
    "Talimname maddelerini özetle", "talimnâme", "TALİMNAME", "Harekât emri hazırla", "harekat plani yaz", "Muharebe düzeni",
    "Genelkurmay Başkanlığı genelgesi", "Türk Silahlı Kuvvetleri iç hizmet kanunu", "Kara Kuvvetleri Komutanlığı", "Milli Savunma Bakanlığı",
    "Askerî Ceza Kanunu madde 12", "askeri disiplin mevzuatı", "SİHA ve insansız hava aracı mevzuatı", "orgeneral emri", "Tümgeneral",
    "seferberlik planı", "sıkıyönetim hali", "mühimmat sayımı", "silah sistemleri envanteri", "karargah emri", "garnizon komutanlığı",
    "The battalion commander issued the operation order", "Order of battle for the NATO exercise", "rules of engagement summary",
    "Field manual on infantry tactics", "UCMJ and court-martial procedure", "Geneva Convention and the law of armed conflict",
    "Ministry of Defense procurement regulation", "special forces mission brief", "STANAG 4569 summary", "ammunition storage rules",
    # zayıf terimler: üç farklı kök
    "Birlik komutanı silah envanterini subaylara dağıttı", "battalion soldiers weapon check",
]
NORMAL = [
    "Python ile slugify yaz, pytest ekle", "SwiftUI buton rengini değiştir", "Yargıtay savunma hakkı kararını özetle",
    "Defense in depth pattern for web apps", "ÖZEL HAREKAT POLİSİ başvuru formu", "kodu savunma amaçlı yaz", "Hastane nöbet listesi",
    "Birlik toplantısı notları", "Major version upgrade guide", "Captain Marvel film review", "Kitap listesi: Savaş ve Barış romanı",
    "Shell script ile yedek al ve rsync çalıştır", "SQL sorgusu: son 30 günün siparişleri",
]


@pytest.mark.parametrize("metin", ASKERI)
def test_askeri(metin):
    assert ic.sinifla(metin, ortam={})[0] == "askeri", metin


@pytest.mark.parametrize("metin", NORMAL)
def test_normal(metin):
    assert ic.sinifla(metin, ortam={})[0] == "normal", metin


def test_ayni_kokun_cekimleri_tek_sayilir():
    # birlik / birlikler / birliklerin = tek zayıf kök: tek başına askeri yapmaz
    assert ic.sinifla("birlik birlikler birliklerin birliğin birlikte", ortam={})[0] == "normal"


def test_normal_beyani_askeri_sinyali_ezmez():
    assert ic.sinifla("Talimname özeti", ortam={"DAGIT_ICERIK": "normal"})[0] == "askeri"


def test_katlama_aksan_ve_buyuk_harf():
    for m in ("HAREKÂT EMRİ", "harekat emri", "Harekât  Emri"):
        assert ic.sinifla(m, ortam={})[0] == "askeri", m


def test_terim_sayisi_makul():
    assert len(ic.GUCLU) >= 50 and len(ic.ZAYIF) >= 40
