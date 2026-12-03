"""Divan güvenlik kapıları: askeri içerik sağlayıcı kısıtı, sır taraması fail-closed, tam girdi taraması.
Gerçek model/ağ yok: test_dagit_sh.Ortam sahte CLI'ları kullanır."""
import os, pathlib, shutil, subprocess, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_dagit_sh import Ortam, KOK  # noqa: E402

ASKERI = "Birlik komutanlarının harekât emri talimnamesindeki görevleri özetle, yalnız madde işaretiyle liste biçiminde ver; dosyaya dokunma."
NORMAL = "Python'da slugify fonksiyonunun testlerini yaz, çıktı biçimi pytest olsun; yalnız test dosyasına dokun ve testleri çalıştır."


@pytest.fixture
def ortam(tmp_path):
    return Ortam(tmp_path)


@pytest.fixture(autouse=True)
def _ag_kapisi(ortam):
    yield
    assert not ortam.ag_cagrilari()


# ---------------- sınıflandırıcı ----------------
def test_siniflandirici_askeri_ve_normal():
    sys.path.insert(0, str(KOK))
    import icerik_sinifi as ic
    assert ic.sinifla(ASKERI, None, {})[0] == "askeri"
    assert ic.sinifla(NORMAL, None, {})[0] == "normal"
    assert ic.sinifla("birlik subay silah", None, {})[0] == "askeri"          # 3 zayıf terim
    assert ic.sinifla("birlik toplantısı", None, {})[0] == "normal"            # tek zayıf terim yetmez


def test_acik_beyan_ve_dizin_isareti(tmp_path):
    import icerik_sinifi as ic
    assert ic.sinifla(NORMAL, None, {"DAGIT_ICERIK": "askeri"})[0] == "askeri"
    proje = tmp_path / "a" / "b"
    proje.mkdir(parents=True)
    (tmp_path / "a" / ".divan-icerik").write_text("askeri\n")
    assert ic.sinifla(NORMAL, str(proje), {})[0] == "askeri"                   # üst dizindeki işaret


def test_hedef_ve_model_kisiti():
    import icerik_sinifi as ic
    for h in ("kod", "kod-oku", "ara", "opencode", "kod17"):
        assert not ic.hedef_izinli(h)[0], h
    for h in ("codex", "codex-oku", "sol", "opus", "opus-oku", "sonnet", "haiku", "agy", "agy-oku"):
        assert ic.hedef_izinli(h)[0], h
    for m in ("qwen3.8-max", "qwen-token-plan/deepseek-v4.1-flash", "ollama/glm-5.3-flash:cloud", "kimi-k3"):
        assert not ic.hedef_izinli("codex", m)[0], m
    assert ic.hedef_izinli("codex", "gpt-6.2-sol")[0]


def test_zincir_suzme():
    import icerik_sinifi as ic
    kalan, atlanan = ic.zincir_suz(["codex|gpt-6-luna", "opencode|qwen-token-plan/deepseek-v4.1-flash", "claude|x"])
    assert kalan == ["codex|gpt-6-luna", "claude|x"] and len(atlanan) == 1


# ---------------- dagit.sh uçtan uca (sahte CLI) ----------------
def test_askeri_icerik_kod_hedefine_gitmez_rc67(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), ASKERI)
    assert r.returncode == 67 and "Claude, GPT ya da Gemini" in r.stderr
    assert not ortam.model_cagrilari(), "hiçbir model çağrılmamalı"


def test_askeri_icerik_acik_qwen_modeliyle_gitmez(ortam):
    r = ortam.dagit("codex", "-m", "qwen3.8-max", "-d", str(ortam.proje), ASKERI)
    assert r.returncode == 67 and not ortam.model_cagrilari()


def test_askeri_icerik_codex_hedefine_gider(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), ASKERI, plan="ok")
    assert r.returncode == 0, r.stderr
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["codex"]
    assert "askeri" in r.stderr


def test_askeri_icerikte_yedek_zincirinde_deepseek_yok(ortam):
    # codex kota verir; normal içerikte sıradaki adım opencode (DeepSeek) olurdu — askeri içerikte atlanır, iş durur.
    r = ortam.dagit("codex", "-d", str(ortam.proje), ASKERI, plan="kota,ok")
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["codex"], "yedek olarak opencode/DeepSeek çağrılmamalı"
    assert r.returncode != 0


def test_normal_icerikte_yedek_zinciri_degismedi(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL, plan="kota,ok")
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["codex", "opencode"]


def test_dizin_isareti_normal_gorevi_askeri_yapar(ortam):
    (ortam.proje / ".divan-icerik").write_text("askeri\n")
    r = ortam.dagit("kod", "-d", str(ortam.proje), NORMAL)
    assert r.returncode == 67 and not ortam.model_cagrilari()


def test_ortam_degiskeni_askeri_beyani(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), NORMAL, env={"DAGIT_ICERIK": "askeri"})
    assert r.returncode == 67


# ---------------- sır taraması: fail-closed ----------------
SIR = "Şu anahtarla bağlan: " + "AK" + "IA" + "Q7ZXM3TN5HK9P2LW" + " ve sonucu yalnız tablo olarak yaz, dosyaya dokunma, testleri çalıştır."


def test_sir_bulunca_rc65(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), SIR)
    assert r.returncode == 65 and not ortam.model_cagrilari()


def test_sir_izin_isareti_modele_giden_istemde_gecerli_degil(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), SIR + "  sir-tara:izin")
    assert r.returncode == 65, "metindeki izin işareti taramayı atlatamaz"


def test_istem_kontrol_kapali_sir_taramasini_kapatmaz(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), SIR, env={"DAGIT_ISTEM_KONTROL": "0"})
    assert r.returncode == 65 and not ortam.model_cagrilari()


def test_tarayici_coker_se_sevk_durur_rc66(ortam):
    # sir_tara.py bozuk bir sürümle değiştirilir: tarayıcı istisna atar.
    (ortam.repo / "sir_tara.py").write_text("def tara(*a, **k):\n    raise RuntimeError('bozuk')\n", encoding="utf-8")
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL)
    assert r.returncode == 66 and "sır tarayıcısı" in r.stderr
    assert not ortam.model_cagrilari(), "denetlenemeyen istem modele gitmemeli"


def test_siniflandirici_coker_se_sevk_durur_rc66(ortam):
    (ortam.repo / "icerik_sinifi.py").write_text("raise RuntimeError('bozuk')\n", encoding="utf-8")
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL)
    assert r.returncode == 66 and not ortam.model_cagrilari()


def test_sonradan_eklenen_harita_da_taranir(ortam):
    # Harita sonradan eklenir; içinde sır varsa sevk durmalı (Sol incelemesi B2).
    harita = ortam.harita_yolu()
    harita.parent.mkdir(parents=True, exist_ok=True)
    harita.write_text("# harita\nanahtar = " + "AK" + "IA" + "Q7ZXM3TN5HK9P2LW" + "\n", encoding="utf-8")
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL, env={"DAGIT_HARITA": "1"})
    assert r.returncode == 65, r.stderr
    assert not ortam.model_cagrilari()


# ---------------- durum KOD klasörüne yazılmaz ----------------
def test_durum_divan_durum_klasorune_yazilir(ortam, tmp_path):
    durum = tmp_path / "durum"
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL, env={"DIVAN_DURUM": str(durum)}, plan="ok")
    assert r.returncode == 0, r.stderr
    assert (durum / "dagit" / "kayit.tsv").is_file()
    assert not (ortam.repo / "kayit.tsv").exists(), "kod klasörüne durum yazılmamalı"


def test_yardim_stdout_rc0(ortam):
    r = ortam.dagit("--help")
    assert r.returncode == 0 and "HEDEF" in r.stdout and "Çıkış:" in r.stdout and "67" in r.stdout


# ---------------- Sol 6.2 incelemesi (1 Ara 2026, ikinci tur) düzeltmeleri ----------------
def test_normal_beyani_askeri_sinyali_gecersiz_kilmaz(tmp_path):
    import icerik_sinifi as ic
    assert ic.sinifla(ASKERI, None, {"DAGIT_ICERIK": "normal"})[0] == "askeri"
    ust = tmp_path / "ust"; alt = ust / "alt"; alt.mkdir(parents=True)
    (ust / ".divan-icerik").write_text("askeri\n"); (alt / ".divan-icerik").write_text("normal\n")
    assert ic.sinifla(NORMAL, str(alt), {})[0] == "askeri", "alt dizindeki 'normal' üst dizindeki 'askeri'yi ezemez"
    assert ic.sinifla(NORMAL, None, {"DAGIT_ICERIK": "normal"})[0] == "normal"


def test_anahtar_hicbir_ortam_degiskeniyle_gecilemez(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), SIR, env={"DAGIT_SIR_IZIN": "1"})
    assert r.returncode == 65 and not ortam.model_cagrilari()


def test_tarayici_modulu_eksikse_sevk_durur_rc66(ortam):
    (ortam.repo / "sir_tara.py").unlink()
    r = ortam.dagit("codex", "-d", str(ortam.proje), NORMAL)
    assert r.returncode == 66 and not ortam.model_cagrilari(), "ImportError sessizce geçmemeli"


def test_askeri_harita_kapali_hedefi_durdurur(ortam):
    harita = ortam.harita_yolu()
    harita.parent.mkdir(parents=True, exist_ok=True)
    harita.write_text("# harita\nBirlik komutanı harekât emri talimname dosyaları burada.\n", encoding="utf-8")
    r = ortam.dagit("kod", "-d", str(ortam.proje), NORMAL, env={"DAGIT_HARITA": "1"})
    assert r.returncode == 67 and not ortam.model_cagrilari(), r.stderr


@pytest.mark.parametrize("kotu", ["a\nopencode|qwen3.8-max", "a b", "a|b", "$(id)", "a;b"])
def test_cok_satirli_ya_da_kotu_model_adi_reddedilir(ortam, kotu):
    r = ortam.dagit("codex", "-m", kotu, "-d", str(ortam.proje), NORMAL)
    assert r.returncode == 64 and not ortam.model_cagrilari()


@pytest.mark.parametrize("hedef", ["neon", "argon", "carbon", "hidrojen", "hydra", "agy"])
def test_yazan_gemini_hedefi_varsayilan_kapali(ortam, hedef):
    r = ortam.dagit(hedef, "-d", str(ortam.proje), "kısa bir dosya yaz, testleri çalıştır, çıktı tek satır")
    assert r.returncode == 64, r.stderr
    assert "salt okunur" in r.stderr.lower() and "DAGIT_GEMINI_YAZMA" in r.stderr


def test_salt_okunur_gemini_ve_acik_izin_kapiya_takilmaz(ortam):
    for args, env in ((("neon-oku",), {}), (("carbon",), {"DAGIT_GEMINI_YAZMA": "1"})):
        r = ortam.dagit(*args, "-d", str(ortam.proje), "incele ve tek satır yaz", env={**env, "DAGIT_AGY_BIN": str(ortam.tmp / "yok-agy")})
        assert "yazan Gemini hedefi kapalı" not in r.stderr, (args, r.stderr)
