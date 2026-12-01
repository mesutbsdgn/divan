"""Tek hata sınıflandırıcı: bütün arka uçlar için aynı tablo ve aynı öncelik."""
import pathlib, subprocess, sys
import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import hata_sinifi as h  # noqa: E402
import dagit_yardim  # noqa: E402


@pytest.mark.parametrize("metin,beklenen", [
    ("Your credit balance is too low", h.BAKIYE),
    ("insufficient_quota: billing hard limit", h.BAKIYE),
    ("overloaded_error 529", h.GECICI), ("HTTP 503 service unavailable", h.GECICI), ("request timed out", h.GECICI),
    ("stream disconnected before completion", h.GECICI), ("ECONNRESET", h.GECICI), ("connection refused", h.GECICI),
    ("429 Too Many Requests", h.KOTA), ("usage limit reached for GPT", h.KOTA), ("RESOURCE_EXHAUSTED", h.KOTA), ("rate limit exceeded", h.KOTA),
    ("401 unauthorized", h.KIMLIK), ("not logged in", h.KIMLIK), ("invalid api key", h.KIMLIK), ("refresh token expired", h.KIMLIK), ("sign in required", h.KIMLIK),
    ("unrecognized_model: x", h.MODEL_YOK), ("model not recognized as a known model", h.MODEL_YOK),
    ("syntax error in generated code", h.GOREV), ("", h.GOREV), (None, h.GOREV),
])
def test_tablo(metin, beklenen):
    assert h.siniflandir(metin) == beklenen


def test_oncelik_bakiye_uste_gecici_kotanin_ustunde():
    assert h.siniflandir("rate limit; credit balance too low") == h.BAKIYE
    assert h.siniflandir("429 rate limit but also overloaded") == h.GECICI
    assert h.siniflandir("401 unauthorized and rate limit") == h.KOTA
    # 'unrecognized_model' her çağrının stderr'inde olabilir: gerçek hata sözcükleri önce aranır
    assert h.siniflandir("warning unrecognized_model ... 429 rate limit") == h.KOTA


@pytest.mark.parametrize("metin", ["port 15003 acik", "id=4290", "build 5000 ok", "satir 1500"])
def test_durum_kodlari_sayi_siniriyla_eslesir(metin):
    assert h.siniflandir(metin) == h.GOREV


def test_dis_kod_iki_ic_kodu_katlar():
    assert h.dis_kod(h.MODEL_YOK) == 5 and h.dis_kod(h.BAKIYE) == 2
    assert [h.dis_kod(x) for x in (2, 3, 5, 6)] == [2, 3, 5, 6]


def test_yedege_yalniz_altyapi_hatasinda_gecilir():
    assert h.GOREV not in h.YEDEGE_GECER and {2, 5, 6, 7, 8} == h.YEDEGE_GECER


def test_eski_claude_siniflandirici_ayni_kaynaktan_gelir():
    for m in ("credit balance", "overloaded", "429", "401", "unrecognized_model", "x"):
        assert dagit_yardim.siniflandir_claude(m) == h.siniflandir(m)


def test_komut_satiri():
    r = subprocess.run([sys.executable, str(KOK / "hata_sinifi.py"), "--dis"], input="credit balance low", capture_output=True, text=True)
    assert r.stdout.strip() == "2"
    r = subprocess.run([sys.executable, str(KOK / "hata_sinifi.py"), "--ad"], input="503", capture_output=True, text=True)
    assert r.stdout.strip() == "gecici"


def test_dagit_shte_satir_ici_siniflandirma_kalmadi():
    sh = (KOK / "dagit.sh").read_text(encoding="utf-8")
    assert sh.count("hata_sinifi") >= 4
    for eski in ("usage limit|rate.?limit|quota|429|too many requests|at capacity",
                 'if any(w in h for w in ("quota", "rate limit", "usage limit", "429", "resource_exhausted"'):
        assert eski not in sh
