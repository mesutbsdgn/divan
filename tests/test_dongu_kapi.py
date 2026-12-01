"""Dongu modu güvenlik kapısı: askeri içerik runner kısıtı ve istem sır taraması (ağ/jeton kullanmaz)."""
import os, pathlib, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
KAPI = str(ROOT / "modlar" / "dongu" / "scripts" / "icerik-kapi.py")
TUR_DONGU = str(ROOT / "modlar" / "dongu" / "scripts" / "tur-dongu.sh")
RUNNERS = ROOT / "modlar" / "dongu" / "runners"
SIR = "bağlan: " + "AK" + "IA" + "Q7ZXM3TN5HK9P2LW" + " sonra testleri çalıştır, yalnız tablo yaz."


@pytest.fixture
def proje(tmp_path):
    p = tmp_path / "proje"; p.mkdir()
    return p


def kapi(proje, *args, env=None):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("TUR_", "DAGIT_", "DIVAN_"))}
    e.update(env or {})
    return subprocess.run([sys.executable, "-I", KAPI, "kapi", "--kok", str(proje), *args],
                          capture_output=True, text=True, env=e, timeout=60)


def test_normal_proje_cinli_runner_kullanabilir(proje):
    assert kapi(proje, "--uyg", str(RUNNERS / "openclaw-uygulayici.sh"), "--inc", str(RUNNERS / "opencode-inceleyici.sh")).returncode == 0


def test_profil_askeri_openclaw_reddedilir(proje):
    r = kapi(proje, "--uyg", str(RUNNERS / "claude.sh"), "--inc", str(RUNNERS / "openclaw-inceleyici.sh"),
             env={"TUR_ICERIK_SINIFI": "askeri"})
    assert r.returncode == 67 and "openclaw" in r.stderr


def test_profil_askeri_claude_codex_antigravity_gecer(proje):
    for uyg, inc in (("claude.sh", "claude-inceleyici.sh"), ("codex-uygulayici.sh", "codex-inceleyici.sh"),
                     ("claude.sh", "antigravity-inceleyici.sh")):
        r = kapi(proje, "--uyg", str(RUNNERS / uyg), "--inc", str(RUNNERS / inc), env={"TUR_ICERIK_SINIFI": "askeri"})
        assert r.returncode == 0, (uyg, inc, r.stderr)


def test_dizin_isareti_askeri_opencode_reddedilir(proje):
    (proje / ".divan-icerik").write_text("askeri\n")
    r = kapi(proje, "--uyg", str(RUNNERS / "opencode.sh"), "--inc", str(RUNNERS / "claude-inceleyici.sh"))
    assert r.returncode == 67


def test_askeri_cinli_model_degiskeni_reddedilir(proje):
    for var in ("TUR_UYGULAYICI_MODEL", "TUR_INCELEYICI_MODEL", "TUR_ARASTIRMA_MODEL"):
        r = kapi(proje, "--uyg", str(RUNNERS / "claude.sh"), env={"TUR_ICERIK_SINIFI": "askeri", var: "qwen-token-plan/qwen3.8-flash"})
        assert r.returncode == 67, var


def test_askeri_taninmayan_runner_reddedilir(proje):
    r = kapi(proje, "--uyg", str(proje / "benim-runner.sh"), env={"TUR_ICERIK_SINIFI": "askeri"})
    assert r.returncode == 67 and "tanınmıyor" in r.stderr


def test_istem_metni_askeri_ise_profil_normal_dese_de_reddedilir(proje):
    m = proje / "prompt.md"; m.write_text("Talimname maddelerini özetle ve soru üret. Çıktı: tablo.", encoding="utf-8")
    r = kapi(proje, "--uyg", str(RUNNERS / "openclaw.sh"), "--metin", str(m), env={"TUR_ICERIK_SINIFI": "normal", "DAGIT_ICERIK": "normal"})
    assert r.returncode == 67


def test_istem_metni_normal_cinli_runner_gecer(proje):
    m = proje / "prompt.md"; m.write_text("Swift test dosyasındaki hatayı düzelt, testleri çalıştır, çıktıyı listele.", encoding="utf-8")
    assert kapi(proje, "--uyg", str(RUNNERS / "openclaw.sh"), "--metin", str(m)).returncode == 0


def test_istemde_anahtar_modele_gitmez_ve_asilamaz(proje):
    m = proje / "prompt.md"; m.write_text(SIR, encoding="utf-8")
    for env in ({}, {"DAGIT_SIR_IZIN": "1"}, {"DAGIT_ISTEM_KONTROL": "0"}):
        r = kapi(proje, "--uyg", str(RUNNERS / "claude.sh"), "--metin", str(m), "--sir", str(m), env=env)
        assert r.returncode == 65, (env, r.stderr)
        assert "Q7ZXM3TN5HK9P2LW" not in r.stdout + r.stderr   # değer yazdırılmaz


def test_tarayici_arizasi_fail_closed(proje, monkeypatch):
    m = proje / "prompt.md"; m.write_text("temiz bir istem: testleri çalıştır ve listele.", encoding="utf-8")
    r = kapi(proje, "--sir", str(proje / "yok.md"))
    assert r.returncode in (65, 66)  # okunamayan istem sessizce geçmez


def kur_dongu(tmp_path, runner_uyg, runner_inc, sinif, istem="Swift hatasını düzelt, testleri çalıştır, çıktıyı listele."):
    """Küçük bir git deposunda tur-dongu.sh'yi gerçekten başlatır; runner çağrılırsa iz dosyası yazar."""
    p = tmp_path / "p"; p.mkdir()
    sh = lambda *a: subprocess.run(a, cwd=p, check=True, capture_output=True)
    sh("git", "init", "-q", "-b", "calisma")
    (p / "prompts").mkdir(); (p / "prompts" / "ACTIVE_TURN.md").write_text(istem * 30, encoding="utf-8")
    sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"); sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "ilk")
    iz = tmp_path / "iz"
    for ad in (runner_uyg, runner_inc):
        f = tmp_path / ad; f.write_text(f'#!/bin/bash\necho cagrildi >> "{iz}"\nexit 1\n'); f.chmod(0o755)
    e = {k: v for k, v in os.environ.items() if not k.startswith(("TUR_", "DAGIT_", "DIVAN_"))}
    e.update({"TUR_KOK": str(p), "TUR_PROJE": "T", "TUR_IZINLI_YOLLAR": "src", "TUR_UYGULAYICI_RUNNER": str(tmp_path / runner_uyg),
              "TUR_INCELEYICI_RUNNER": str(tmp_path / runner_inc), "TUR_ICERIK_SINIFI": sinif, "TUR_MAX": "1"})
    r = subprocess.run(["bash", TUR_DONGU], cwd=p, capture_output=True, text=True, env=e, timeout=90)
    return r, iz


def test_dongu_askeri_openclaw_hic_baslamaz(tmp_path):
    r, iz = kur_dongu(tmp_path, "claude.sh", "openclaw-inceleyici.sh", "askeri")
    assert r.returncode == 67, r.stderr[-400:]
    assert not iz.exists(), "runner çağrıldı: kapı model çağrısından önce durdurmalı"


def test_dongu_askeri_istem_normal_dese_de_durur(tmp_path):
    r, iz = kur_dongu(tmp_path, "openclaw-uygulayici.sh", "claude-inceleyici.sh", "normal",
                      istem="Talimname hükümlerini özetle ve soru üret, çıktıyı tablo yap, testleri çalıştır. ")
    assert r.returncode == 67 and not iz.exists()


def test_dongu_istemde_anahtar_runner_cagrilmadan_durur(tmp_path):
    r, iz = kur_dongu(tmp_path, "claude.sh", "claude-inceleyici.sh", "normal", istem=SIR + " ")
    assert r.returncode == 65 and not iz.exists()


def test_dongu_normal_istem_runner_cagrilir(tmp_path):
    r, iz = kur_dongu(tmp_path, "claude.sh", "claude-inceleyici.sh", "normal")
    assert iz.exists(), r.stderr[-400:]   # kapı normal içeriği engellemez
