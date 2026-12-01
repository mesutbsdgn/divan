"""Divan komut satırı girişi (pip/pipx kurulumu için ince sarmalayıcı).

Gerçek başlatıcı `share/divan/divan` (bash) dosyasıdır; bu modül onu bulur ve çalıştırır. Windows'ta Git Bash/WSL gerekir.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import sysconfig


def kok():
    """Kurulu Divan kökü: DIVAN_ROOT, paket yanı (checkout), ya da <prefix>/share/divan."""
    if os.environ.get("DIVAN_ROOT"):
        return pathlib.Path(os.environ["DIVAN_ROOT"])
    adaylar = [pathlib.Path(__file__).resolve().parent.parent,
               pathlib.Path(sysconfig.get_path("data")) / "share" / "divan",
               pathlib.Path(sys.prefix) / "share" / "divan"]
    for a in adaylar:
        if (a / "divan").is_file() and (a / "lib" / "divan.py").is_file():
            return a
    raise SystemExit("divan: kurulu dosyalar bulunamadı (pipx reinstall divan-skill ya da install.sh dene)")


def _calistirilabilir_yap(k):
    """Tekerlek (wheel) bazı ortamlarda çalıştırma bitini düşürebilir; betikleri onar."""
    for yol in list(k.glob("divan")) + list(k.glob("diwan")) + list(k.glob("kur.sh")) + list(k.glob("modlar/**/*.sh")) + list(k.glob("modlar/dongu/bin/*")):
        try:
            if yol.is_file() and not os.access(yol, os.X_OK):
                yol.chmod(yol.stat().st_mode | 0o111)
        except OSError:
            pass


def main(argv=None, ad="divan"):
    k = kok()
    _calistirilabilir_yap(k)
    bash = shutil.which("bash")
    if not bash:
        raise SystemExit("divan: bash bulunamadı (Windows: Git for Windows ya da WSL kur)")
    env = dict(os.environ, DIVAN_ROOT=str(k))
    args = [bash, str(k / "divan")] + list(sys.argv[1:] if argv is None else argv)
    if os.name == "nt":
        raise SystemExit(subprocess.call(args, env=env))
    os.execvpe(bash, args, env)


def main_diwan():
    main(ad="diwan")
