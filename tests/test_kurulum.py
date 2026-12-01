"""Kurulum yolları: install.sh (git klon + kur), pip/pipx paketi (wheel), ön koşul denetimi. Ağ kullanmaz (yerel depo/yerel tekerlek)."""
import os, pathlib, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMIZ_ORTAM_ANAHTARLARI = ("DIVAN_", "DAGIT_", "TUR_")


def ortam(home, **ek):
    e = {k: v for k, v in os.environ.items() if not k.startswith(TEMIZ_ORTAM_ANAHTARLARI)}
    e.update({"HOME": str(home), "DIVAN_GUNCELLEME_KONTROL": "0"}, **ek)
    return e


def kos(args, env, cwd=None, timeout=300):
    return subprocess.run(args, capture_output=True, text=True, env=env, cwd=cwd, timeout=timeout)


def test_install_sh_on_kosul_denetimi():
    r = kos(["bash", str(ROOT / "install.sh"), "--check"], ortam(ROOT))
    assert r.returncode == 0 and "git" in r.stdout and "Python 3.9+" not in r.stdout.replace("✓", "")
    assert "Ön koşullar tamam" in r.stdout


def test_install_sh_python_yoksa_net_hata(tmp_path):
    bos = tmp_path / "bin"; bos.mkdir()
    for ad in ("git", "bash", "uname", "sed", "mkdir", "dirname"):
        yol = shutil.which(ad)
        if yol:
            (bos / ad).symlink_to(yol)
    r = kos([shutil.which("bash"), str(ROOT / "install.sh"), "--check"], ortam(tmp_path, PATH=str(bos)))
    assert r.returncode == 1 and "Python 3.9+ YOK" in r.stdout


def test_install_sh_yerel_depodan_kurar_ve_calisir(tmp_path):
    if not (ROOT / ".git").exists():
        pytest.skip("git deposu değil")
    home = tmp_path / "home"; home.mkdir()
    hedef = tmp_path / "kurulum" / "divan"
    r = kos(["bash", str(ROOT / "install.sh"), "--dir", str(hedef)], ortam(home, DIVAN_REPO=str(ROOT)))
    assert r.returncode == 0, r.stdout + r.stderr
    assert (hedef / "divan").exists() and "Kuruldu: divan" in r.stdout
    kopya = kos([str(hedef / "divan"), "surum"], ortam(home))
    assert kopya.stdout.startswith("divan ")
    assert kos([str(hedef / "divan"), "hedefler"], ortam(home)).returncode == 0
    d = kos([str(hedef / "divan"), "doktor", "--hizli"], ortam(home))
    assert d.returncode == 0, d.stdout[-600:]
    # ikinci çalıştırma: var olan kurulum güncellenir, bozulmaz
    r2 = kos(["bash", str(ROOT / "install.sh"), "--dir", str(hedef), "--no-link"], ortam(home, DIVAN_REPO=str(ROOT)))
    assert r2.returncode == 0 and "güncelleniyor" in r2.stdout


def test_install_sh_git_olmayan_dolu_klasoru_ezmez(tmp_path):
    home = tmp_path / "h"; home.mkdir()
    dolu = tmp_path / "dolu"; dolu.mkdir(); (dolu / "x").write_text("1")
    r = kos(["bash", str(ROOT / "install.sh"), "--dir", str(dolu)], ortam(home, DIVAN_REPO=str(ROOT)))
    assert r.returncode == 1 and (dolu / "x").read_text() == "1"


def test_pip_paketi_tekerlekten_kurulur_ve_calisir(tmp_path):
    pytest.importorskip("setuptools")
    kopya = tmp_path / "kaynak"
    shutil.copytree(ROOT, kopya, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache", "incelemeler-*", "build", "dist", "*.egg-info"))
    home = tmp_path / "home"; home.mkdir()
    out = tmp_path / "tekerlek"
    r = kos([sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation", "-q", str(kopya), "-w", str(out)], ortam(home))
    if r.returncode != 0:
        pytest.skip("tekerlek üretilemedi (ağsız/eksik araç): " + (r.stderr or r.stdout)[-300:])
    wheel = next(out.glob("divan_skill-*.whl"))
    venv = tmp_path / "venv"
    assert kos([sys.executable, "-m", "venv", str(venv)], ortam(home)).returncode == 0
    r = kos([str(venv / "bin/pip"), "install", "--no-deps", "-q", str(wheel)], ortam(home))
    assert r.returncode == 0, r.stderr
    divan = venv / "bin/divan"
    assert divan.exists() and (venv / "bin/diwan").exists()
    s = kos([str(divan), "surum"], ortam(home))
    assert s.returncode == 0 and s.stdout.strip() == "divan " + (ROOT / "VERSION").read_text().strip(), s.stdout + s.stderr
    assert kos([str(venv / "bin/diwan"), "hedefler"], ortam(home)).returncode == 0
    d = kos([str(divan), "doktor", "--hizli"], ortam(home))
    assert d.returncode == 0, d.stdout[-800:]
    assert "git deposu değil" in d.stdout   # pip kurulumunda güncelleme yolu bilgi olarak anlatılır
    paylasim = venv / "share/divan"
    assert os.access(paylasim / "modlar/dagit/dagit.sh", os.X_OK), "betiklerin çalıştırma biti kayboldu"
    assert not (paylasim / "tests/incelemeler-20261201").exists()
    # kurulumdan sonra güvenlik kapısı da çalışır
    proje = home / "proje"; proje.mkdir()
    k = kos([str(divan), "dagit", "kod", "-d", str(proje), "Talimname maddelerini özetle, çıktıyı tablo yap."], ortam(home))
    assert k.returncode == 67, k.stdout + k.stderr


def test_pip_kurulumu_icin_uzak_surum_bildirimi(tmp_path):
    """Git olmayan kurulum: uzak VERSION dosyasından (file:// ile sınanır) yeni sürümü bildirir."""
    kopya = tmp_path / "kaynak"
    shutil.copytree(ROOT, kopya, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "incelemeler-*"))
    uzak = tmp_path / "VERSION-uzak"; uzak.write_text("99.0.0\n")
    home = tmp_path / "home"; home.mkdir()
    env = ortam(home, DIVAN_DURUM=str(tmp_path / "durum"), DIVAN_VERSION_URL=uzak.as_uri())
    env.pop("DIVAN_GUNCELLEME_KONTROL")
    r = kos([str(kopya / "divan"), "guncelle", "--kontrol"], env)
    assert "Yeni sürüm: 99.0.0" in r.stdout, r.stdout + r.stderr
    g = kos([str(kopya / "divan"), "guncelle"], env)
    assert "pipx upgrade divan-skill" in g.stdout
