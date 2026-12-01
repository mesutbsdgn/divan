#!/usr/bin/env python3
"""Dongu modu güvenlik kapısı: askeri/mevzuat içerik kısıtı + istem sır taraması (fail-closed).

KURAL (dagit ile aynı, Divan K4/K5): askeri içerik YALNIZ Claude, GPT ya da Gemini ile işlenir.
Döngüde sınıf şuradan gelir (HERHANGİ biri askeri derse askeridir; "normal" hiçbir sinyali ezmez):
  - profilde TUR_ICERIK_SINIFI=askeri, ya da DAGIT_ICERIK=askeri ortamı;
  - proje kökünde/üstünde `.divan-icerik` dosyası (ilk satır: askeri);
  - --metin ile verilen istem dosyasındaki terimler (icerik_sinifi.sinifla).
Askeri sınıfta yasak: OpenCode/OpenClaw runner'ları, tanınmayan runner'lar, Çinli model adları.

Kullanım:
  icerik-kapi.py kapi --kok DİZİN [--uyg R] [--inc R] [--arastirma R] [--metin DOSYA] [--sir DOSYA]
Çıkış: 0 tamam · 65 gizli/kişisel veri · 66 kapı çalışamadı (fail-closed) · 67 içerik kısıtı.
"""
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
KOK_BECERI = pathlib.Path(__file__).resolve().parent.parent
DAGIT = KOK_BECERI.parent / "dagit"
# Askeri içerikte izinli runner ailesi (ad öneki). Tanınmayan runner reddedilir (fail-closed).
IZINLI_RUNNER = re.compile(r"^(claude|codex|antigravity|bekle)([-.].*)?$")
MODEL_DEGISKENLERI = re.compile(r"^TUR_[A-Z0-9_]*MODEL[A-Z0-9_]*$")


def _cik(rc, mesaj):
    print(f"divan dongu/icerik-kapi: {mesaj}", file=sys.stderr)
    sys.exit(rc)


def _ic(modul):
    sys.path.insert(0, str(DAGIT))
    import importlib
    return importlib.import_module(modul)


def runner_adi(yol):
    ad = pathlib.Path(yol).name
    return re.sub(r"\.sh$", "", ad)


def askeri_mi(kok, metin, ortam):
    sinif = _ic("icerik_sinifi")
    nedenler = []
    if (ortam.get("TUR_ICERIK_SINIFI") or "").strip().lower() == "askeri":
        nedenler.append("profil (TUR_ICERIK_SINIFI=askeri)")
    s, neden = sinif.sinifla(metin, dizin=kok, ortam=ortam)
    if s == "askeri":
        nedenler.append(neden)
    return bool(nedenler), "; ".join(nedenler)


def runner_denetle(roller, ortam):
    """roller: {rol: yol}. Askeri içerikte yasak olanları döndürür."""
    sinif = _ic("icerik_sinifi")
    sorun = []
    for rol, yol in roller.items():
        if not yol:
            continue
        ad = runner_adi(yol)
        if ad.split("-")[0] in {"opencode", "openclaw"} or ad in sinif.YASAK_ARKA:
            sorun.append(f"{rol} runner'ı '{ad}' askeri içeriğe kapalı (Çinli model yolu)")
        elif not IZINLI_RUNNER.match(ad):
            sorun.append(f"{rol} runner'ı '{ad}' tanınmıyor; askeri içerikte yalnız claude/codex/antigravity/bekle")
    for anahtar, deger in sorted(ortam.items()):
        if MODEL_DEGISKENLERI.match(anahtar) and deger and sinif.YASAK_MODEL.search(deger):
            sorun.append(f"{anahtar}='{deger}' askeri içeriğe kapalı")
    return sorun


def sir_tara(dosya):
    """Dagit'in istem kapısını aynen kullanır: anahtar bulgusu aşılamaz (65), tarayıcı arızası 66."""
    dosya = pathlib.Path(dosya).resolve()   # alt süreç dagit klasöründe koşar; göreli yol orada bulunmaz
    r = subprocess.run([sys.executable, str(DAGIT / "dagit_yardim.py"), "istem-kontrol", str(dosya), "dongu",
                        "--sessiz", "--yalniz-sir"], capture_output=True, text=True, cwd=str(DAGIT))
    if r.returncode in (65, 66):
        # Bulgu değerleri yazdırılmaz; dagit yalnız tür ve sayı bildirir.
        satirlar = [s for s in (r.stderr + r.stdout).splitlines() if s.startswith(("dagit", "divan", "istem"))]
        _cik(r.returncode, f"{dosya} modele GÖNDERİLMEZ (rc={r.returncode}). " + " | ".join(satirlar[:3]))
    elif r.returncode != 0:
        _cik(66, f"sır taraması beklenmedik sonuç verdi (rc={r.returncode}); fail-closed")


def kapi(a):
    def al(k):
        return a[a.index(k) + 1] if k in a else ""
    kok = al("--kok")
    if not kok:
        _cik(64, "--kok gerekli")
    metin_dosya, sir_dosya = al("--metin"), al("--sir")
    ortam = dict(os.environ)
    metin = ""
    try:
        if metin_dosya:
            metin = pathlib.Path(metin_dosya).read_text(encoding="utf-8", errors="replace")
        askeri, neden = askeri_mi(kok, metin, ortam)
        if askeri:
            sorun = runner_denetle({"uygulayıcı": al("--uyg"), "inceleyici": al("--inc"),
                                    "araştırma": al("--arastirma")}, ortam)
            if sorun:
                _cik(67, "ASKERİ İÇERİK (" + neden + "): " + "; ".join(sorun) +
                     ". Yalnız Claude, GPT ya da Gemini runner'ı kullan.")
        if sir_dosya:
            sir_tara(sir_dosya)
    except SystemExit:
        raise
    except Exception as e:  # sınıflandırıcı/tarayıcı arızası: sessizce geçme
        _cik(66, f"kapı çalışamadı ({type(e).__name__}: {e}); fail-closed")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "kapi":
        _cik(64, "kullanım: icerik-kapi.py kapi --kok DİZİN [--uyg R] [--inc R] [--arastirma R] [--metin D] [--sir D]")
    kapi(sys.argv[2:])
