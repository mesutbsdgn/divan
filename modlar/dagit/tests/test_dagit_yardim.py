"""dagit_yardim.py için kapsamlı birim testleri.

Yalnız standart kütüphane + pytest. Ağ yok, model çağrısı yok, deterministik.
Tüm geçici dosyalar tmp_path altında; kaynak dosyaya dokunulmaz.
"""
import io
import json
import os
import pathlib
import signal
import subprocess
import sys
import time
import types
import urllib.error
import urllib.request

import pytest

import dagit_yardim as m


def _zaman(f):
    """bekçi artık time.monotonic kullanır; yalnız bekçi modülündeki `time` adını taklitle değiştir
    (genel time.monotonic'i yamalamak subprocess/pytest içindeki saat okumalarını bozar)."""
    return types.SimpleNamespace(monotonic=f, time=time.time, sleep=time.sleep)


# ----------------------------------------------------------------- yardımcılar
class R:
    """subprocess.run sonucu taklidi."""

    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self.stdout = out
        self.stderr = err


@pytest.fixture
def state(tmp_path, monkeypatch):
    """Modül düzeyi durum yollarını tmp_path'e taşır."""
    monkeypatch.setattr(m, "KOK", tmp_path)
    monkeypatch.setattr(m, "DURUM", tmp_path / "durum.json")
    monkeypatch.setattr(m, "HARITALAR", tmp_path / "haritalar")
    monkeypatch.setattr(m, "ONBELLEK", tmp_path / "onbellek")
    return tmp_path


def yaz(yol, icerik, encoding="utf-8"):
    yol = pathlib.Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(icerik, encoding=encoding)
    return yol


# ============================================================ bekci
def _fake_popen(proc, kayit=None):
    def kur(*a, **k):
        if kayit is not None:
            kayit["args"] = a
            kayit["kwargs"] = k
        return proc
    return kur


class ProcHemen:
    def __init__(self, rc):
        self.pid = 4242
        self._rc = rc

    def wait(self, timeout=None):
        return self._rc


class ProcHepTimeout:
    def __init__(self):
        self.pid = 4243

    def wait(self, timeout=None):
        raise subprocess.TimeoutExpired("x", 1)


def test_bekci_normal_cikis_sifir(tmp_path, monkeypatch):
    kayit = {}
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(0), kayit))
    c, h, n = tmp_path / "c", tmp_path / "h", tmp_path / "n"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "10", "--cikti", str(c), "--hata", str(h), "--neden", str(n), "true"])
    assert e.value.code == 0
    assert kayit["args"][0] == ["true"]
    assert n.read_text() == "\n"


def test_bekci_ayirici_komutu_kirpar(tmp_path, monkeypatch):
    kayit = {}
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(0), kayit))
    c, h = tmp_path / "c", tmp_path / "h"
    with pytest.raises(SystemExit):
        m.bekci(["--toplam", "10", "--cikti", str(c), "--hata", str(h), "--", "echo", "hi"])
    assert kayit["args"][0] == ["echo", "hi"]


def test_bekci_negatif_rc_sinyal_kodu(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(-9)))
    c, h = tmp_path / "c", tmp_path / "h"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "10", "--cikti", str(c), "--hata", str(h), "x"])
    assert e.value.code == 137  # 128 - (-9)


def test_bekci_zorunlu_arg_yoksa(tmp_path):
    with pytest.raises(SystemExit) as e:
        m.bekci(["--cikti", "c", "--hata", "h"])
    assert e.value.code == 2


def test_bekci_toplam_sure_asildi(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHepTimeout()))
    monkeypatch.setattr(m.os, "killpg", lambda pid, sig: None)
    tik = iter([0.0, 1000.0, 1000.0])
    monkeypatch.setattr(m, "time", _zaman(lambda: next(tik)))
    c, h, n = tmp_path / "c", tmp_path / "h", tmp_path / "n"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "1", "--cikti", str(c), "--hata", str(h), "--neden", str(n), "x"])
    assert e.value.code == 124
    assert "toplam süre aşıldı (1 sn)" in n.read_text()


def test_bekci_ilk_olay_gelmedi(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHepTimeout()))
    monkeypatch.setattr(m.os, "killpg", lambda pid, sig: None)
    tik = iter([0.0, 1000.0])
    monkeypatch.setattr(m, "time", _zaman(lambda: next(tik)))
    c, h, n = tmp_path / "c", tmp_path / "h", tmp_path / "n"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "99999", "--ilk", "5", "--cikti", str(c), "--hata", str(h),
                 "--neden", str(n), "x"])
    assert e.value.code == 125
    assert "ilk olay gelmedi" in n.read_text()


def test_bekci_bos_cikti_takildi(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHepTimeout()))
    monkeypatch.setattr(m.os, "killpg", lambda pid, sig: None)
    tik = iter([0.0, 10.0, 1000.0])
    monkeypatch.setattr(m, "time", _zaman(lambda: next(tik)))
    gercek = os.path.getsize

    def sahte(p):
        return 100 if str(p).endswith("/c") else gercek(p)
    monkeypatch.setattr(m.os.path, "getsize", sahte)
    c, h, n = tmp_path / "c", tmp_path / "h", tmp_path / "n"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "999999", "--bos", "5", "--cikti", str(c), "--hata", str(h),
                 "--neden", str(n), "x"])
    assert e.value.code == 126
    assert "yeni çıktı yok" in n.read_text()


def test_bekci_izle_ikisi_stderr_de_sayilir(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHepTimeout()))
    killed = []
    monkeypatch.setattr(m.os, "killpg", lambda pid, sig: killed.append(sig))
    tik = iter([0.0, 1000.0])
    monkeypatch.setattr(m, "time", _zaman(lambda: next(tik)))
    gercek = os.path.getsize

    def sahte(p):
        s = str(p)
        if s.endswith("/c"):
            return 0
        if s.endswith("/h"):
            return 5000
        return gercek(p)
    monkeypatch.setattr(m.os.path, "getsize", sahte)
    c, h = tmp_path / "c", tmp_path / "h"
    with pytest.raises(SystemExit) as e:
        m.bekci(["--toplam", "1", "--izle", "ikisi", "--cikti", str(c), "--hata", str(h), "x"])
    assert e.value.code == 124
    assert signal.SIGTERM in killed


def test_bekci_girdi_dosyasi_acilir(tmp_path, monkeypatch):
    kayit = {}
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(0), kayit))
    g = yaz(tmp_path / "in", "veri\n")
    c, h = tmp_path / "c", tmp_path / "h"
    with pytest.raises(SystemExit):
        m.bekci(["--toplam", "10", "--cikti", str(c), "--hata", str(h),
                 "--girdi", str(g), "cat"])
    assert kayit["kwargs"]["stdin"] is not subprocess.DEVNULL


def test_bekci_neden_yoksa_dosya_yazilmaz(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(0)))
    c, h = tmp_path / "c", tmp_path / "h"
    with pytest.raises(SystemExit):
        m.bekci(["--toplam", "10", "--cikti", str(c), "--hata", str(h), "x"])
    assert not (tmp_path / "n").exists()


# ============================================================ _durum_ac / _durum_yaz
def test_durum_ac_dosya_yok(state):
    kilit, d = m._durum_ac(False)
    try:
        assert d == {}
    finally:
        kilit.close()


def test_durum_ac_gecerli_json(state):
    yaz(state / "durum.json", json.dumps({"a": {"kadar": 1}}))
    kilit, d = m._durum_ac(False)
    try:
        assert d == {"a": {"kadar": 1}}
    finally:
        kilit.close()


def test_durum_ac_bozuk_json_karantinaya(state):
    yaz(state / "durum.json", "{bozuk")
    kilit, d = m._durum_ac(False)
    try:
        assert d == {}
    finally:
        kilit.close()
    assert (state / "durum.bozuk.json").exists()
    assert not (state / "durum.json").exists()


def test_durum_yaz_atomik(state):
    m._durum_yaz({"k": {"kadar": 5}})
    assert json.loads((state / "durum.json").read_text()) == {"k": {"kadar": 5}}


# ============================================================ durum
def test_durum_bos_kullanim(state):
    with pytest.raises(SystemExit) as e:
        m.durum([])
    assert e.value.code == 64


def test_durum_oku_yok_acik(state, capsys):
    m.durum(["oku", "yok"])
    assert capsys.readouterr().out.strip() == "acik"


def test_durum_yaz_ve_oku_kapali(state, capsys):
    m.durum(["yaz", "openclaw:x", "2"])
    m.durum(["oku", "openclaw:x"])
    out = capsys.readouterr().out
    assert out.startswith("kapali")
    assert "kota" in out


def test_durum_yaz_rc0_siler(state, capsys):
    m.durum(["yaz", "k", "2"])
    m.durum(["yaz", "k", "0"])
    m.durum(["oku", "k"])
    assert capsys.readouterr().out.strip() == "acik"


def test_durum_yaz_rc3_degisiklik_yapmaz(state, capsys):
    m.durum(["yaz", "k", "3"])
    m.durum(["oku", "k"])
    assert capsys.readouterr().out.strip() == "acik"


def test_durum_oku_suresi_gecmis(state, capsys):
    yaz(state / "durum.json", json.dumps({"k": {"kadar": 1, "neden": "kota"}}))
    m.durum(["oku", "k"])
    assert capsys.readouterr().out.strip() == "acik"


def test_durum_liste_bos(state, capsys):
    m.durum(["liste"])
    assert "tüm arka uçlar açık" in capsys.readouterr().out


def test_durum_liste_kapali(state, capsys):
    m.durum(["yaz", "k", "5"])
    m.durum(["liste"])
    out = capsys.readouterr().out
    assert "KAPALI" in out and "kimlik/oturum" in out


def test_durum_sifirla(state, capsys):
    m.durum(["yaz", "k", "2"])
    m.durum(["sifirla"])
    assert "sıfırlandı" in capsys.readouterr().out
    assert json.loads((state / "durum.json").read_text()) == {}


def test_durum_bilinmeyen_alt_komut_sessiz(state, capsys):
    m.durum(["zzz"])
    assert capsys.readouterr().out == ""


# ============================================================ _dosyalar
def test_dosyalar_git_basarili(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(0, "a.py\nsub/b.py\n"))
    r = m._dosyalar(str(tmp_path))
    assert r == [os.path.join(str(tmp_path), "a.py"), os.path.join(str(tmp_path), "sub/b.py")]


def test_dosyalar_git_hata_walk(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(128, ""))
    yaz(tmp_path / "a.py", "x")
    yaz(tmp_path / "node_modules" / "skip.js", "x")
    yaz(tmp_path / ".git" / "skip", "x")
    yaz(tmp_path / "sub" / "b.py", "x")
    r = m._dosyalar(str(tmp_path))
    adlar = {os.path.relpath(x, tmp_path) for x in r}
    assert "a.py" in adlar and os.path.join("sub", "b.py") in adlar
    assert not any("node_modules" in x or ".git" in x for x in adlar)


def test_dosyalar_git_exception_walk(tmp_path, monkeypatch):
    def patla(*a, **k):
        raise FileNotFoundError("git yok")
    monkeypatch.setattr(m.subprocess, "run", patla)
    yaz(tmp_path / "a.py", "x")
    assert m._dosyalar(str(tmp_path))


# ============================================================ dogrula
def _dogrula_metin(tmp_path, metin):
    return yaz(tmp_path / "metin.txt", metin)


def test_dogrula_gecerli_referans(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "foo.py", "l1\nl2\nl3\nl4\nl5\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "foo.py:3")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    out = capsys.readouterr().out
    assert "1 iddia/referans denetlendi" in out
    assert "✓" in out


def test_dogrula_dosya_bulunamadi(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "_dosyalar", lambda d: [])
    metin = _dogrula_metin(tmp_path, "nope.py:1")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "dosya bulunamadı" in capsys.readouterr().out


def test_dogrula_satir_aralik_disi(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "foo.py", "l1\nl2\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "foo.py:99")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "dosya 2 satır, satır yok" in capsys.readouterr().out


def test_dogrula_alt_klasorden_bulur(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "sub" / "bar.py", "l1\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "bar.py:1")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "✓" in capsys.readouterr().out


def test_dogrula_ayni_adli_dosyalar_satir_var(tmp_path, monkeypatch, capsys):
    f1 = yaz(tmp_path / "a" / "x.py", "l1\n")
    f2 = yaz(tmp_path / "b" / "x.py", "l1\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f1), str(f2)])
    metin = _dogrula_metin(tmp_path, "x.py:1")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "hiçbirinde bu satır yok" not in capsys.readouterr().out


def test_dogrula_ayni_adli_dosyalar_satir_yok(tmp_path, monkeypatch, capsys):
    f1 = yaz(tmp_path / "a" / "x.py", "l1\n")
    f2 = yaz(tmp_path / "b" / "x.py", "l1\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f1), str(f2)])
    metin = _dogrula_metin(tmp_path, "x.py:99")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "hiçbirinde bu satır yok" in capsys.readouterr().out


def test_dogrula_sabit_iddia_tutar(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "code.py", "MAX_SIZE = 5\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "MAX_SIZE = 5")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "✓" in capsys.readouterr().out


def test_dogrula_sabit_iddia_tutmuyor(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "code.py", "MAX_SIZE = 9\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "MAX_SIZE = 5")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "TUTMUYOR" in capsys.readouterr().out


def test_dogrula_sabit_tanim_yok(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "code.py", "OTHER = 1\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "MAX_SIZE = 5")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "kodda tanımı bulunamadı" in capsys.readouterr().out


def test_dogrula_sabit_ondalik_virgul(tmp_path, monkeypatch, capsys):
    f = yaz(tmp_path / "code.py", "MAX_SIZE = 5.5\n")
    monkeypatch.setattr(m, "_dosyalar", lambda d: [str(f)])
    metin = _dogrula_metin(tmp_path, "MAX_SIZE = 5,5")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert "✓" in capsys.readouterr().out


def test_dogrula_iddia_yoksa_sessiz(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "_dosyalar", lambda d: [])
    metin = _dogrula_metin(tmp_path, "sadece düz metin, referans yok")
    m.dogrula(["--dizin", str(tmp_path), "--metin", str(metin)])
    assert capsys.readouterr().out == ""


def test_dogrula_zorunlu_arg_yoksa(tmp_path):
    with pytest.raises(SystemExit) as e:
        m.dogrula(["--dizin", str(tmp_path)])
    assert e.value.code == 2


# ============================================================ _depo_koku / _head
def test_depo_koku_git_basarili(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(0, "/kok\n"))
    assert m._depo_koku(str(tmp_path)) == "/kok"


def test_depo_koku_git_yok(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(128, ""))
    assert m._depo_koku(str(tmp_path)) == os.path.realpath(str(tmp_path))


def test_head_basarili(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(0, "abc123\n"))
    assert m._head(str(tmp_path)) == "abc123"


def test_head_basarisiz(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(1, ""))
    assert m._head(str(tmp_path)) == ""


# ============================================================ _harita_yolu
def test_harita_yolu_slug(state, monkeypatch):
    monkeypatch.setattr(m, "_depo_koku", lambda d: "/tmp/foo/bar")
    k, yol = m._harita_yolu("/tmp/foo/bar")
    assert k == "/tmp/foo/bar"
    assert yol == state / "haritalar" / "tmp_foo_bar.md"


def test_harita_yolu_uzunluk_kirpilir(state, monkeypatch):
    monkeypatch.setattr(m, "_depo_koku", lambda d: "/" + "a" * 300)
    _, yol = m._harita_yolu("/x")
    assert len(yol.name) <= len("a" * 120) + len(".md")


# ============================================================ harita
def test_harita_kullanim_hatasi():
    with pytest.raises(SystemExit) as e:
        m.harita([])
    assert e.value.code == 64
    with pytest.raises(SystemExit) as e2:
        m.harita(["yol"])
    assert e2.value.code == 64


def test_harita_yol(state, monkeypatch, capsys):
    hedef = state / "haritalar" / "x.md"
    monkeypatch.setattr(m, "_harita_yolu", lambda d: ("/k", hedef))
    m.harita(["yol", "/k"])
    assert capsys.readouterr().out.strip() == str(hedef)


def test_harita_basla(state, monkeypatch, capsys):
    hedef = state / "haritalar" / "x.md"
    monkeypatch.setattr(m, "_harita_yolu", lambda d: ("/k", hedef))
    monkeypatch.setattr(m, "_head", lambda k: "HEADHASH")
    govde = yaz(state / "govde.md", "GOVDE METNI")
    m.harita(["basla", "/k", str(govde)])
    assert capsys.readouterr().out.strip() == str(hedef)
    t = hedef.read_text()
    assert t.startswith("<!-- dagit-harita")
    assert "GOVDE METNI" in t


def test_harita_baglam_dosya_yok(state, monkeypatch, capsys):
    hedef = state / "haritalar" / "yok.md"
    monkeypatch.setattr(m, "_harita_yolu", lambda d: ("/k", hedef))
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError()))
    m.harita(["baglam", "/k"])
    assert capsys.readouterr().out == ""


def _harita_baglam_kur(state, monkeypatch, tarih, diff_rc=0):
    hedef = state / "haritalar" / "x.md"
    bas = {"kok": "/k", "head": "H" * 40, "tarih": tarih}
    yaz(hedef, f"<!-- dagit-harita {json.dumps(bas)} -->\nGOVDE SATIRI\n")
    monkeypatch.setattr(m, "_harita_yolu", lambda d: ("/k", hedef))

    def run(cmd, **k):
        if "--name-only" in cmd:
            return R(diff_rc, "a.py\nb.py\n" if diff_rc == 0 else "")
        if "--porcelain" in cmd:
            return R(0, " M c.py\n?? d.py\n")
        return R(0, "")
    monkeypatch.setattr(m.subprocess, "run", run)
    return hedef


def test_harita_baglam_degisenler(state, monkeypatch, capsys):
    bugun = time.strftime("%Y-%m-%d %H:%M:%S")
    _harita_baglam_kur(state, monkeypatch, bugun)
    m.harita(["baglam", "/k"])
    out = capsys.readouterr().out
    assert "[PROJE HARİTASI" in out
    assert "Haritadan sonra değişen 4 dosya" in out
    assert "GOVDE SATIRI" in out
    assert "[HARİTA SONU]" in out


def test_harita_baglam_taban_yok(state, monkeypatch, capsys):
    bugun = time.strftime("%Y-%m-%d %H:%M:%S")
    _harita_baglam_kur(state, monkeypatch, bugun, diff_rc=128)
    m.harita(["baglam", "/k"])
    assert "commit'i" in capsys.readouterr().err


def test_harita_baglam_eski_uyari(state, monkeypatch, capsys):
    _harita_baglam_kur(state, monkeypatch, "2000-01-01 00:00:00")
    m.harita(["baglam", "/k"])
    assert "harita eski" in capsys.readouterr().err


# ============================================================ _alibaba_anahtarlari
def test_anahtarlar_env_degiskeni(tmp_path, monkeypatch):
    monkeypatch.setenv("QWEN_TOKEN_PLAN_API_KEY", "envkey")
    monkeypatch.setattr(pathlib.Path, "home", classmethod(lambda cls: tmp_path))
    assert m._alibaba_anahtarlari() == {"qwen-token-plan": "envkey"}


def test_anahtarlar_env_dosyasi(tmp_path, monkeypatch):
    monkeypatch.delenv("QWEN_TOKEN_PLAN_API_KEY", raising=False)
    monkeypatch.setattr(pathlib.Path, "home", classmethod(lambda cls: tmp_path))
    yaz(tmp_path / ".config" / "ai-anahtarlar.env", "QWEN_TOKEN_PLAN_API_KEY=dosyakey\n")
    assert m._alibaba_anahtarlari().get("qwen-token-plan") == "dosyakey"


def test_anahtarlar_openclaw_provider(tmp_path, monkeypatch):
    monkeypatch.delenv("QWEN_TOKEN_PLAN_API_KEY", raising=False)
    monkeypatch.setattr(pathlib.Path, "home", classmethod(lambda cls: tmp_path))
    cfg = {"models": {"providers": {"qwen-a": {"apiKey": "kk", "baseUrl": "http://u"}}}}
    yaz(tmp_path / ".openclaw" / "openclaw.json", json.dumps(cfg))
    a = m._alibaba_anahtarlari()
    assert a.get("qwen-a") == "kk"
    assert a.get("qwen-a#url") == "http://u"


def test_anahtarlar_bos(tmp_path, monkeypatch):
    monkeypatch.delenv("QWEN_TOKEN_PLAN_API_KEY", raising=False)
    monkeypatch.setattr(pathlib.Path, "home", classmethod(lambda cls: tmp_path))
    assert m._alibaba_anahtarlari() == {}


# ============================================================ _http
class FakeResp:
    def __init__(self, status, data):
        self.status = status
        self._data = data

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_http_basarili(monkeypatch):
    yakalanan = {}

    def urlopen(req, timeout=None):
        yakalanan["req"] = req
        return FakeResp(200, b"govde-verisi")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    kod, sn, govde = m._http("http://x/models", "sir", {"a": 1})
    assert kod == 200
    assert govde == b"govde-verisi"
    assert yakalanan["req"].get_header("Authorization") == "Bearer sir"
    assert yakalanan["req"].data is not None


def test_http_http_error(monkeypatch):
    def urlopen(req, timeout=None):
        raise urllib.error.HTTPError("http://x", 404, "yok", {}, io.BytesIO(b"hatali"))
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    kod, _, govde = m._http("http://x", "sir")
    assert kod == 404
    assert govde == b"hatali"


def test_http_genel_hata(monkeypatch):
    def urlopen(req, timeout=None):
        raise ValueError("baglanti yok")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    kod, _, govde = m._http("http://x", "sir")
    assert kod == 0
    assert b"baglanti yok" in govde


def test_http_govde_yoksa_data_none(monkeypatch):
    yakalanan = {}

    def urlopen(req, timeout=None):
        yakalanan["req"] = req
        return FakeResp(200, b"")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    m._http("http://x/models", "sir")
    assert yakalanan["req"].data is None


# ============================================================ saglik
def _saglik_kur(monkeypatch, anahtar=None, http=None, gateway="running\n",
                codex="Logged in\n", which_rc=0):
    monkeypatch.setenv("DAGIT_CODEX_BIN", "codex-test")
    monkeypatch.setattr(m, "_alibaba_anahtarlari", lambda: (anahtar if anahtar is not None else {}))
    monkeypatch.setattr(m, "_http", http if http is not None else (lambda *a, **k: (200, 0.1, b"")))
    yazil = []
    monkeypatch.setattr(m, "durum", lambda a: yazil.append(a))

    def run(cmd, **k):
        if cmd[:2] == ["openclaw", "gateway"]:
            return R(0, gateway)
        if cmd[:1] == ["which"]:
            return R(which_rc, "/usr/local/bin/opencode\n" if which_rc == 0 else "")
        if len(cmd) >= 2 and cmd[-2:] == ["login", "status"]:
            return R(0, codex)
        return R(0, "")
    monkeypatch.setattr(m.subprocess, "run", run)
    return yazil


def test_saglik_anahtar_yok(monkeypatch, capsys):
    _saglik_kur(monkeypatch)
    m.saglik([])
    out = capsys.readouterr().out
    assert "dagit sağlık" in out
    assert "anahtar bulunamadı" in out


def test_saglik_uc_nokta_ok(monkeypatch, capsys):
    _saglik_kur(monkeypatch, anahtar={"qwen-token-plan": "k"})
    m.saglik([])
    out = capsys.readouterr().out
    assert "qwen-token-plan" in out and "OK" in out


def test_saglik_gateway_kapali_ve_codex_yok(monkeypatch, capsys):
    _saglik_kur(monkeypatch, anahtar={"qwen-token-plan": "k"},
                gateway="stopped\n", codex="not logged\n", which_rc=1)
    m.saglik([])
    out = capsys.readouterr().out
    assert "ÇALIŞMIYOR" in out
    assert "bulunamadı" in out


def test_saglik_derin_uretim_ok(monkeypatch, capsys):
    def http(url, *a, **k):
        return (200, 0.2, b"") if "/models" in url or "/chat/completions" in url else (500, 0, b"")
    yazil = _saglik_kur(monkeypatch, anahtar={"qwen-token-plan": "k"}, http=http)
    m.saglik(["--derin"])
    out = capsys.readouterr().out
    assert "üretim OK" in out
    yazmalar = [x for x in yazil if len(x) >= 3]
    hedefler = {x[1] for x in yazmalar}
    assert "openclaw:qwen-token-plan/deepseek-v4.1-flash" in hedefler
    assert any(x[2] == "0" for x in yazmalar)


def test_saglik_derin_kota_dolu(monkeypatch, capsys):
    def http(url, *a, **k):
        if "/chat/completions" in url:
            return (429, 0.1, b"")
        return (200, 0.1, b"")
    yazil = _saglik_kur(monkeypatch, anahtar={"qwen-token-plan": "k"}, http=http)
    m.saglik(["--derin"])
    assert "KOTA DOLU" in capsys.readouterr().out
    assert any(len(x) >= 3 and x[2] == "2" for x in yazil)


def test_saglik_derin_uretim_hata(monkeypatch, capsys):
    def http(url, *a, **k):
        if "/chat/completions" in url:
            return (500, 0.1, b"")
        return (200, 0.1, b"")
    yazil = _saglik_kur(monkeypatch, anahtar={"qwen-token-plan": "k"}, http=http)
    m.saglik(["--derin"])
    assert "üretim HATA 500" in capsys.readouterr().out
    assert any(len(x) >= 3 and x[2] == "6" for x in yazil)


# ============================================================ kayit_gocu
def test_kayit_gocu_yeni_dosya(tmp_path):
    yol = tmp_path / "kayit.tsv"
    m.kayit_gocu([str(yol)])
    assert yol.read_text().strip().split("\t") == m.YENI_BASLIK


def test_kayit_gocu_zaten_yeni(tmp_path):
    yol = yaz(tmp_path / "kayit.tsv", "\t".join(m.YENI_BASLIK) + "\nX\n")
    m.kayit_gocu([str(yol)])
    assert yol.read_text().splitlines()[0].split("\t") == m.YENI_BASLIK


def test_kayit_gocu_eski_baslik_donusturur(tmp_path):
    eski = ["tarih", "rc", "ozet"]
    yol = yaz(tmp_path / "kayit.tsv", "\t".join(eski) + "\n2020-01-01\t0\tbir ozet\n")
    m.kayit_gocu([str(yol)])
    satirlar = yol.read_text().splitlines()
    assert satirlar[0].split("\t") == m.YENI_BASLIK
    d = dict(zip(m.YENI_BASLIK, satirlar[1].split("\t")))
    assert d["tarih"] == "2020-01-01"
    assert d["rc"] == "0"
    assert d["ozet"] == "bir ozet"
    assert d["hedef"] == ""


def test_kayit_gocu_tmp_kalmaz(tmp_path):
    yol = yaz(tmp_path / "kayit.tsv", "a\tb\n1\t2\n")
    m.kayit_gocu([str(yol)])
    assert not (tmp_path / "kayit.tsv.tmp").exists()


# ============================================================ efor
def _efor(tmp_path, metin, hedef="kod"):
    p = yaz(tmp_path / "prompt.txt", metin)
    m.efor([str(p), hedef])
    return p


def test_efor_yuksek_zor_kelime(tmp_path, capsys):
    _efor(tmp_path, "refaktör ve mimari değişiklik yap")
    assert capsys.readouterr().out.strip() == "yuksek"


def test_efor_cok_dosya(tmp_path, capsys):
    _efor(tmp_path, " ".join(f"f{i}.py" for i in range(11)))
    out = capsys.readouterr()
    assert out.out.strip() == "yuksek"
    assert "11 dosya" in out.err


def test_efor_orat_dosya(tmp_path, capsys):
    _efor(tmp_path, " ".join(f"f{i}.py" for i in range(5)))
    assert capsys.readouterr().out.strip() == "orta"


def test_efor_uzun_istem(tmp_path, capsys):
    _efor(tmp_path, "x" * 6001)
    out = capsys.readouterr()
    assert out.out.strip() == "orta"
    assert "uzun istem" in out.err


def test_efor_codex_taban(tmp_path, capsys):
    _efor(tmp_path, "merhaba dunya", hedef="codex")
    assert capsys.readouterr().out.strip() == "orta"


def test_efor_dusuk_basit_kelime(tmp_path, capsys):
    _efor(tmp_path, "özetle ve listele şunu burada a.py", hedef="ara")
    assert capsys.readouterr().out.strip() == "dusuk"


def test_efor_yuksek_varken_dusuk_sayilmaz(tmp_path, capsys):
    _efor(tmp_path, "özetle ama refaktör de yap")
    assert capsys.readouterr().out.strip() == "yuksek"


# ============================================================ _arka_tahmin
def test_arka_tahmin_acik_alan():
    assert m._arka_tahmin({"arka": "acik"}) == "acik"


def test_arka_tahmin_gpt_model():
    assert m._arka_tahmin({"model": "gpt-6"}) == "codex"


def test_arka_tahmin_ara_hedefi():
    assert m._arka_tahmin({"model": "deepseek", "hedef": "ara"}) == "openclaw"


def test_arka_tahmin_varsayilan():
    assert m._arka_tahmin({"model": "deepseek", "hedef": "kod"}) == "opencode"


# ============================================================ yonlendir
def _kayit(tmp_path, satirlar):
    bas = ["tarih", "hedef", "model", "rc", "not", "arka"]
    govde = ["\t".join(bas)]
    for s in satirlar:
        govde.append("\t".join(str(s.get(h, "")) for h in bas))
    return yaz(tmp_path / "kayit.tsv", "\n".join(govde) + "\n")


def _tarih(gun_once=0):
    import datetime
    return (datetime.datetime.now() - datetime.timedelta(days=gun_once)).strftime("%Y-%m-%d %H:%M:%S")


def test_yonlendir_dosya_yok(tmp_path, capsys):
    m.yonlendir([str(tmp_path / "yok.tsv"), "openclaw|x", "codex|y"])
    out = capsys.readouterr().out.splitlines()
    assert out == ["openclaw|x", "codex|y"]


def test_yonlendir_tek_adim(tmp_path, capsys):
    k = _kayit(tmp_path, [])
    m.yonlendir([str(k), "openclaw|x"])
    assert capsys.readouterr().out.strip() == "openclaw|x"


def test_yonlendir_dusuk_basari_one_alir(tmp_path, capsys):
    satirlar = []
    for _ in range(5):
        satirlar.append({"tarih": _tarih(), "model": "deepseek", "hedef": "kod", "rc": "2", "arka": "openclaw"})
    for _ in range(4):
        satirlar.append({"tarih": _tarih(), "model": "gpt-6", "hedef": "kod", "rc": "0", "arka": "codex"})
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "openclaw|deepseek", "codex|gpt-6"])
    out = capsys.readouterr()
    assert out.out.splitlines()[0] == "codex|gpt-6"
    assert "öne alındı" in out.err


def test_yonlendir_iyi_basari_degismez(tmp_path, capsys):
    satirlar = [{"tarih": _tarih(), "model": "gpt-6", "hedef": "kod", "rc": "0", "arka": "codex"}
                for _ in range(4)]
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "codex|gpt-6", "openclaw|deepseek"])
    out = capsys.readouterr()
    assert out.out.splitlines()[0] == "codex|gpt-6"
    assert out.err == ""


def test_yonlendir_gorev_hatasi_sayilmaz(tmp_path, capsys):
    satirlar = [{"tarih": _tarih(), "model": "deepseek", "hedef": "kod", "rc": "3", "arka": "openclaw"}
                for _ in range(6)]
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "openclaw|deepseek", "codex|gpt-6"])
    assert capsys.readouterr().out.splitlines()[0] == "openclaw|deepseek"


def test_yonlendir_onbellek_atlanir(tmp_path, capsys):
    satirlar = [{"tarih": _tarih(), "model": "deepseek", "hedef": "kod", "rc": "2",
                 "not": "önbellek", "arka": "openclaw"} for _ in range(6)]
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "openclaw|deepseek", "codex|gpt-6"])
    assert capsys.readouterr().out.splitlines()[0] == "openclaw|deepseek"


def test_yonlendir_eski_kayit_atlanir(tmp_path, capsys):
    satirlar = [{"tarih": _tarih(10), "model": "deepseek", "hedef": "kod", "rc": "2", "arka": "openclaw"}
                for _ in range(6)]
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "openclaw|deepseek", "codex|gpt-6"])
    assert capsys.readouterr().out.splitlines()[0] == "openclaw|deepseek"


def test_yonlendir_bozuk_tarih_atlanir(tmp_path, capsys):
    satirlar = [{"tarih": "bozuk", "model": "deepseek", "hedef": "kod", "rc": "2", "arka": "openclaw"}
                for _ in range(6)]
    k = _kayit(tmp_path, satirlar)
    m.yonlendir([str(k), "openclaw|deepseek", "codex|gpt-6"])
    assert capsys.readouterr().out.splitlines()[0] == "openclaw|deepseek"


# ============================================================ _anahtar
def _git_cur_dispatcher(head="abc123\n", diff=b"d", status=b"s"):
    def run(cmd, **k):
        if "rev-parse" in cmd:
            return R(0, head)
        if "diff" in cmd:
            return R(0, diff)
        if "status" in cmd:
            return R(0, status)
        return R(1, "")
    return run


def test_anahtar_ara_deterministik(monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError()))
    k1 = m._anahtar("ara", "orta", "deepseek", "/d", "istem")
    k2 = m._anahtar("ara", "orta", "deepseek", "/d", "istem")
    assert k1 == k2 and len(k1) == 32


def test_anahtar_git_yoksa_none(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: R(128, ""))
    assert m._anahtar("codex-oku", "orta", "gpt", str(tmp_path), "istem") is None


def test_anahtar_git_var(monkeypatch):
    monkeypatch.setattr(m.subprocess, "run", _git_cur_dispatcher())
    k = m._anahtar("codex-oku", "orta", "gpt", "/d", "istem")
    assert isinstance(k, str) and len(k) == 32


def test_anahtar_kaydedilmemis_degisiklik_anahtari_etkiler(monkeypatch):
    k1 = m._anahtar("codex-oku", "orta", "gpt", "/d", "istem")
    monkeypatch.setattr(m, "_anahtar", m._anahtar)
    monkeypatch.setattr(m.subprocess, "run", _git_cur_dispatcher(status=b"FARKLI"))
    k2 = m._anahtar("codex-oku", "orta", "gpt", "/d", "istem")
    assert k1 != k2


# ============================================================ onbellek
def test_onbellek_temizle(state, monkeypatch, capsys):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    d = state / "onbellek"
    d.mkdir()
    eski = yaz(d / "eski.txt", "x")
    yeni = yaz(d / "yeni.txt", "x")
    gecmis = time.time() - 8 * 86400
    os.utime(eski, (gecmis, gecmis))
    m.onbellek(["temizle"])
    assert not eski.exists() and yeni.exists()


def test_onbellek_hedef_uygun_degil(state, monkeypatch):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    with pytest.raises(SystemExit) as e:
        m.onbellek(["al", "kod", "orta", "m", str(state), str(state / "i.txt")])
    assert e.value.code == 1


def test_onbellek_kapali_env(state, monkeypatch):
    monkeypatch.setenv("DAGIT_ONBELLEK", "0")
    with pytest.raises(SystemExit) as e:
        m.onbellek(["al", "ara", "orta", "m", str(state), str(state / "i.txt")])
    assert e.value.code == 1


def test_onbellek_al_yok(state, monkeypatch):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    monkeypatch.setattr(m, "_anahtar", lambda *a: "kez")
    istem = yaz(state / "istem.txt", "merhaba")
    with pytest.raises(SystemExit) as e:
        m.onbellek(["al", "ara", "orta", "m", str(state), str(istem)])
    assert e.value.code == 1


def test_onbellek_al_taze(state, monkeypatch, capsys):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    monkeypatch.setattr(m, "_anahtar", lambda *a: "kez")
    istem = yaz(state / "istem.txt", "merhaba")
    d = state / "onbellek"
    d.mkdir()
    yaz(d / "kez.txt", "ONBELLEKLI")
    m.onbellek(["al", "ara", "orta", "m", str(state), str(istem)])
    assert capsys.readouterr().out == "ONBELLEKLI"


def test_onbellek_al_bayat(state, monkeypatch):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    monkeypatch.setattr(m, "_anahtar", lambda *a: "kez")
    istem = yaz(state / "istem.txt", "merhaba")
    d = state / "onbellek"
    d.mkdir()
    p = yaz(d / "kez.txt", "ESKI")
    gecmis = time.time() - 8 * 86400
    os.utime(p, (gecmis, gecmis))
    with pytest.raises(SystemExit) as e:
        m.onbellek(["al", "ara", "orta", "m", str(state), str(istem)])
    assert e.value.code == 1


def test_onbellek_koy_ve_al(state, monkeypatch, capsys):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    monkeypatch.setattr(m, "_anahtar", lambda *a: "kez")
    istem = yaz(state / "istem.txt", "merhaba")
    cikti = yaz(state / "cikti.txt", "SONUC")
    m.onbellek(["koy", "ara", "orta", "m", str(state), str(istem), str(cikti)])
    assert (state / "onbellek" / "kez.txt").read_text() == "SONUC"
    m.onbellek(["al", "ara", "orta", "m", str(state), str(istem)])
    assert capsys.readouterr().out == "SONUC"


def test_onbellek_anahtar_none_kaydetmez(state, monkeypatch):
    monkeypatch.setenv("DAGIT_ONBELLEK", "1")
    monkeypatch.setattr(m, "_anahtar", lambda *a: None)
    istem = yaz(state / "istem.txt", "merhaba")
    with pytest.raises(SystemExit) as e:
        m.onbellek(["al", "ara", "orta", "m", str(state), str(istem)])
    assert e.value.code == 1


# ============================================================ _girdi_dosyalari
def test_girdi_dosyalari_temel():
    metin = "şuraya bak /tmp/a.py ve ./b.txt ve ~/c.md"
    assert m._girdi_dosyalari(metin) == ["/tmp/a.py", "./b.txt", "~/c.md"]


def test_girdi_dosyalari_uzantisiz_atlanir():
    assert m._girdi_dosyalari("/tmp/klasor ve /tmp/a.py") == ["/tmp/a.py"]


def test_girdi_dosyalari_tekrar_sayilmaz():
    assert m._girdi_dosyalari("/tmp/a.py /tmp/a.py") == ["/tmp/a.py"]


def test_girdi_dosyalari_azami():
    metin = " ".join(f"/tmp/f{i}.py" for i in range(10))
    assert len(m._girdi_dosyalari(metin, azami=3)) == 3


# ============================================================ _girdi_boyutu
def test_girdi_boyutu_toplam(tmp_path):
    p1 = yaz(tmp_path / "a.py", "x" * 100)
    p2 = yaz(tmp_path / "b.py", "y" * 50)
    assert m._girdi_boyutu(f"{p1} {p2}") == 150


def test_girdi_boyutu_yok_sayilir(tmp_path):
    p1 = yaz(tmp_path / "a.py", "x" * 10)
    assert m._girdi_boyutu(f"{p1} {tmp_path / 'yok.py'}") == 10


def test_girdi_boyutu_dizin_sayilmaz(tmp_path):
    yaz(tmp_path / "d" / "ic.py", "x")
    assert m._girdi_boyutu(str(tmp_path / "d")) == 0


# ============================================================ _buyuk_girdi_uyari
def test_buyuk_girdi_hedef_uygun_degil(tmp_path):
    assert m._buyuk_girdi_uyari("/tmp/a.py", "kod") is None


def test_buyuk_girdi_esik_alti(tmp_path):
    p = yaz(tmp_path / "a.py", "x" * 10)
    assert m._buyuk_girdi_uyari(str(p), "sonnet") is None


def test_buyuk_girdi_esik_ustu(tmp_path, monkeypatch):
    monkeypatch.setenv("DAGIT_GIRDI_KB", "1")
    p = yaz(tmp_path / "a.py", "x" * 2000)
    u = m._buyuk_girdi_uyari(str(p), "sonnet")
    assert u is not None and "girdi dosyaları" in u


def test_buyuk_girdi_gecersiz_esik_env(tmp_path, monkeypatch):
    monkeypatch.setenv("DAGIT_GIRDI_KB", "abc")
    p = yaz(tmp_path / "a.py", "x" * 2000)
    assert m._buyuk_girdi_uyari(str(p), "sonnet") is None


# ============================================================ istem_kontrol
def _istem(tmp_path, metin):
    return yaz(tmp_path / "istem.txt", metin)


IYI_ISTEM = ("Please do the task. Output: return a JSON report. Only touch a.py. "
             "Test: pytest must pass and the file a.py path is clear here.")


def test_istem_kontrol_iyi_istem(tmp_path, capsys):
    p = _istem(tmp_path, IYI_ISTEM)
    m.istem_kontrol([str(p), "kod"])
    assert "eksik görünmüyor" in capsys.readouterr().out


def test_istem_kontrol_kisa_istem(tmp_path, capsys):
    p = _istem(tmp_path, "yap")
    m.istem_kontrol([str(p), "kod"])
    assert "çok kısa" in capsys.readouterr().out


def test_istem_kontrol_eksik_cikti_ve_kisit(tmp_path, capsys):
    p = _istem(tmp_path, "Bu işi kısaca hallediver lütfen çok acil olsun hemen şimdi burada")
    m.istem_kontrol([str(p), "kod"])
    o = capsys.readouterr().out
    assert "çıktı biçimi" in o
    assert "kısıt/kapsam" in o


def test_istem_kontrol_kod_hedef_dogrulama_ve_yol(tmp_path, capsys):
    p = _istem(tmp_path, "Only do it. Output format json ve yalnız bu iş kapsam sınırı olsun")
    m.istem_kontrol([str(p), "kod"])
    out = capsys.readouterr().out
    assert "doğrulama ölçütü" in out
    assert "dosya/dizin yolu" in out


def test_istem_kontrol_yer_tutucu(tmp_path, capsys):
    p = _istem(tmp_path, IYI_ISTEM + " ${DEGISKEN}")
    m.istem_kontrol([str(p), "kod"])
    assert "yer tutucu" in capsys.readouterr().out


def test_istem_kontrol_sir_fallback(tmp_path, capsys, monkeypatch):
    monkeypatch.setitem(sys.modules, "sir_tara", None)   # sir_tara yokmuş gibi: Divan 0.2.0'dan beri FAIL-CLOSED (rc=66)
    p = _istem(tmp_path, IYI_ISTEM + " password: hunter2xyz")
    with pytest.raises(SystemExit) as cikis:
        m.istem_kontrol([str(p), "kod"])
    assert cikis.value.code == 66
    assert "sır tarayıcısı çalışamadı" in capsys.readouterr().err


def test_istem_kontrol_sir_tara_varken_ayrintili_uyari(tmp_path, capsys):
    p = _istem(tmp_path, IYI_ISTEM + " password: hunter2xyz")
    with pytest.raises(SystemExit) as cikis:  # 18 Kas 2026: sır içeren istem durdurulur
        m.istem_kontrol([str(p), "kod"])
    assert cikis.value.code == 65
    assert "gizli/kişisel veri" in capsys.readouterr().out


def test_istem_kontrol_sessiz_sir_fallback_bastirilir(tmp_path, capsys, monkeypatch):
    # Kaynak hatası (düzeltildi 18 Eki 2026): yedek dalda sir_bulundu atanmadığı için --sessiz uyarıyı yutuyordu.
    monkeypatch.setitem(sys.modules, "sir_tara", None)   # tarayıcı yok: --sessiz de olsa sevk durur (rc=66), uyarı yutulmaz
    p = _istem(tmp_path, IYI_ISTEM + " password: hunter2xyz")
    with pytest.raises(SystemExit) as cikis:
        m.istem_kontrol([str(p), "kod", "--sessiz"])
    assert cikis.value.code == 66
    assert "sır tarayıcısı çalışamadı" in capsys.readouterr().err


def test_istem_kontrol_stdin(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(IYI_ISTEM))
    m.istem_kontrol(["-", "kod"])
    assert "eksik görünmüyor" in capsys.readouterr().out


def test_istem_kontrol_sessiz_temiz_cikti_yok(tmp_path, capsys):
    p = _istem(tmp_path, IYI_ISTEM)
    m.istem_kontrol([str(p), "kod", "--sessiz"])
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_istem_kontrol_sessiz_buyuk_girdi_stderr(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("DAGIT_GIRDI_KB", "1")
    big = yaz(tmp_path / "big.py", "x" * 2000)
    p = _istem(tmp_path, IYI_ISTEM + f" {big}")
    m.istem_kontrol([str(p), "sonnet", "--sessiz"])
    out = capsys.readouterr()
    assert out.out == ""
    assert "uyarı" in out.err


# ============================================================ sablon
PROMPTS_CSV = (
    "act,type,prompt,for_devs\n"
    "Refactor this,text,Rework the given code for clarity,TRUE\n"
    "Summarize,text,Summarize the provided text briefly,FALSE\n"
)


def _sablon_kur(tmp_path, monkeypatch, csv=PROMPTS_CSV):
    root = tmp_path / "modul"
    yaz(root / "veri" / "prompts.csv", csv)
    monkeypatch.setattr(m, "__file__", str(root / "dagit_yardim.py"))


def test_sablon_csv_yok(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "__file__", str(tmp_path / "dagit_yardim.py"))
    with pytest.raises(SystemExit) as e:
        m.sablon(["refactor"])
    assert e.value.code == 1


def test_sablon_eslesme(tmp_path, monkeypatch, capsys):
    _sablon_kur(tmp_path, monkeypatch)
    m.sablon(["summarize"])
    out = capsys.readouterr().out
    assert "#1 Summarize" in out
    assert "eşleşme" in out


def test_sablon_dev_filtresi(tmp_path, monkeypatch, capsys):
    _sablon_kur(tmp_path, monkeypatch)
    m.sablon(["summarize", "--dev"])
    assert "eşleşme yok" in capsys.readouterr().out


def test_sablon_tam_index(tmp_path, monkeypatch, capsys):
    _sablon_kur(tmp_path, monkeypatch)
    m.sablon(["--tam", "0"])
    out = capsys.readouterr().out
    assert "#0 Refactor this" in out and "CC0" in out


def test_sablon_anahtar_yok_docstring(tmp_path, monkeypatch, capsys):
    _sablon_kur(tmp_path, monkeypatch)
    with pytest.raises(SystemExit) as e:
        m.sablon([])
    assert e.value.code == 64
    assert "sablon ANAHTAR" in capsys.readouterr().out


def test_sablon_n_siniri(tmp_path, monkeypatch, capsys):
    _sablon_kur(tmp_path, monkeypatch)
    m.sablon(["refactor", "-n", "1"])
    out = capsys.readouterr().out
    assert out.count("#") >= 1


# ============================================================ sir_tara_komut
def test_sir_tara_komut_cagirir(tmp_path, monkeypatch):
    yakalanan = {}

    def call(cmd, *a, **k):
        yakalanan["cmd"] = cmd
        return 3
    monkeypatch.setattr(m.subprocess, "call", call)
    monkeypatch.setattr(m, "__file__", str(tmp_path / "dagit_yardim.py"))
    with pytest.raises(SystemExit) as e:
        m.sir_tara_komut(["--yardim"])
    assert e.value.code == 3
    assert yakalanan["cmd"][1].endswith("sir_tara.py")
    assert yakalanan["cmd"][2:] == ["--yardim"]

# ----------------------------------------------------------------- 10 Kas 2026: bekçi sinyal/yaşam hattı, Claude sınıflandırma
def _pid_olu_mu(pid, bekle=5.0):
    son = time.time() + bekle
    while time.time() < son:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.1)
    return False


def _bekci_baslat(tmp_path, ortam_ek=None, toplam="60"):
    pidf = tmp_path / "cocuk.pid"
    env = dict(os.environ); env.pop("DAGIT_ANA_PID", None); env.update(ortam_ek or {})
    p = subprocess.Popen(
        [sys.executable, str(pathlib.Path(m.__file__)), "bekci", "--toplam", toplam,
         "--cikti", str(tmp_path / "c"), "--hata", str(tmp_path / "h"), "--neden", str(tmp_path / "n"), "--",
         "sh", "-c", f"echo $$ > {pidf}; exec sleep 60"],
        env=env, stdin=subprocess.DEVNULL)
    son = time.time() + 10
    while time.time() < son and not (pidf.exists() and pidf.read_text().strip()):
        time.sleep(0.05)
    return p, int(pidf.read_text().strip())


def test_bekci_sigterm_cocugu_oksuz_birakmaz(tmp_path):
    p, cocuk = _bekci_baslat(tmp_path)
    try:
        p.send_signal(signal.SIGTERM)
        assert p.wait(timeout=15) == 128 + signal.SIGTERM
        assert _pid_olu_mu(cocuk), "bekçi öldü ama model süreci yaşıyor (öksüz)"
        assert "sinyal" in (tmp_path / "n").read_text()
    finally:
        if p.poll() is None:
            p.kill()
        try:
            os.kill(cocuk, signal.SIGKILL)
        except ProcessLookupError:
            pass


def test_bekci_cagiran_olurse_cocugu_durdurur(tmp_path):
    ana = subprocess.Popen(["sleep", "60"])
    p, cocuk = _bekci_baslat(tmp_path, {"DAGIT_ANA_PID": str(ana.pid)})
    try:
        assert p.poll() is None
        ana.kill(); ana.wait()          # reap: zombi kalırsa kill(pid,0) başarılı görünür
        assert p.wait(timeout=15) == 129
        assert _pid_olu_mu(cocuk), "çağıran öldü ama model süreci yaşıyor"
        assert "sonlandı" in (tmp_path / "n").read_text()
    finally:
        for pid in (p.pid, cocuk):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_bekci_isleyicileri_geri_koyar(tmp_path, monkeypatch):
    monkeypatch.setattr(m.subprocess, "Popen", _fake_popen(ProcHemen(0)))
    once = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    with pytest.raises(SystemExit):
        m.bekci(["--toplam", "5", "--cikti", str(tmp_path / "c"), "--hata", str(tmp_path / "h"), "x"])
    assert {s: signal.getsignal(s) for s in once} == once


@pytest.mark.parametrize("metin,beklenen", [
    ("Credit balance is too low", 8),
    ("400 insufficient_quota: billing hard limit", 8),
    ("overloaded_error 529", 6),
    ("API Error 503 service unavailable", 6),
    ("rate limit 429 quota", 2),
    ("usage limit reached", 2),
    ("Failed to authenticate: OAuth session expired and could not be refreshed", 5),
    ("login required unauthorized 401", 5),
    ("[claude-code:unrecognized_model] {\"model\":\"claude-fable-5-2\"}", 7),
    # uyarı her çağrıda stderr'de olabilir: gerçek hata önce gelmeli
    ("[claude-code:unrecognized_model] ... Credit balance is too low", 8),
    ("[claude-code:unrecognized_model] ... OAuth session expired", 5),
    ("beklenmeyen ayrıştırma hatası", 3),
    ("", 3),
    (None, 3),
])
def test_siniflandir_claude_tablo(metin, beklenen):
    assert m.siniflandir_claude(metin) == beklenen


def test_devre_kodlari_121_122_tanimli(tmp_path, monkeypatch):
    assert m.KAPAMA[121] == 600 and m.KAPAMA[122] == 3600
    assert "tanınmadı" in m.NEDEN[121] and "bakiye" in m.NEDEN[122]
