#!/usr/bin/env python3
"""8 Kas 2026 denetimi: api-bakiye ve ds_kayit düzeltmelerinin testleri (çevrimdışı, ağ yok)."""
import json
import os
import pathlib
import stat
import subprocess
import sys
import time

import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent


# ----------------------------------------------------------------- api-bakiye
def _bakiye(tmp_path, *args):
    env = dict(os.environ, HOME=str(tmp_path), DAGIT_CLAUDE_API_LEDGER=str(tmp_path / "defter.tsv"))
    return subprocess.run([sys.executable, "-I", str(KOK / "dagit_yardim.py"), "api-bakiye", *args],
                          env=env, capture_output=True, text=True, encoding="utf-8")


def test_api_bakiye_bilinen_model_tahmin(tmp_path):
    r = _bakiye(tmp_path, "kaydet", "claude-sonnet-5-5", "1000000", "0")
    assert r.returncode == 0, r.stderr
    harcama, kalan, kaynak = r.stdout.strip().split("\t")
    assert harcama == "2.00000000" and kalan == "96.00000000"
    assert "tahmini" in kaynak


def test_api_bakiye_bildirilen_maliyet_oncelikli(tmp_path):
    r = _bakiye(tmp_path, "kaydet", "claude-opus-5-5", "10", "10", "0.5")
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("0.50000000\t97.50000000\t")


def test_api_bakiye_bilinmeyen_model_bildirilen_maliyetle_kaydedilir(tmp_path):
    # haiku hedefi tam kimlik tanınmazsa "haiku" takma adına düşer; Claude Code maliyeti bildirdiyse
    # kayıt kaybolmamalı (eskiden rc=64 → "kaydedilemedi").
    r = _bakiye(tmp_path, "kaydet", "haiku", "10", "10", "0.01")
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("0.01000000\t97.99000000\t")


def test_api_bakiye_bilinmeyen_model_maliyetsiz_reddedilir(tmp_path):
    r = _bakiye(tmp_path, "kaydet", "haiku", "10", "10")
    assert r.returncode == 64
    assert "fiyatı tanımlı olmayan" in r.stderr


def test_api_bakiye_defter_izinleri(tmp_path):
    _bakiye(tmp_path, "durum")
    mod = stat.S_IMODE((tmp_path / "defter.tsv").stat().st_mode)
    assert mod == 0o600


# ----------------------------------------------------------------- ds_kayit
@pytest.fixture
def dsk(tmp_path, monkeypatch):
    monkeypatch.setenv("DAGIT_KAYIT_KOK", str(tmp_path / "kayit"))
    sys.modules.pop("ds_kayit", None)
    sys.path.insert(0, str(KOK))
    import ds_kayit
    yield ds_kayit
    sys.modules.pop("ds_kayit", None)


def test_ds_kayit_ornekleyici_kok_olunce_biter(dsk, tmp_path, monkeypatch):
    """dagit 'bitir' çağıramadan öldüyse örnekleyici yetim kalıp sonsuza dek dönmemeli."""
    monkeypatch.setattr(dsk, "SONRA_IZLE_SN", 0)
    monkeypatch.setattr(dsk, "ORNEK_SN", 0.01)
    kayit = tmp_path / "k"
    kayit.mkdir()
    p = subprocess.Popen(["true"]); p.wait()          # artık yaşamayan PID
    proje = tmp_path / "proje"; proje.mkdir()
    (kayit / "meta.json").write_text(json.dumps({"baslangic_epoch": time.time(), "dizin": str(proje)}))
    monkeypatch.setattr(dsk, "dis_degisim", lambda *a: [])
    t0 = time.time()
    dsk.ornekleyici(kayit, p.pid)                      # .bitti yok; eskiden burada sonsuz döngü
    assert time.time() - t0 < 10
    olaylar = [json.loads(s)["olay"] for s in (kayit / "surecler.jsonl").read_text().splitlines()]
    assert "izleme_sonu_hala_canli" in olaylar


def test_ds_kayit_kayit_dizini_yalniz_kullanici(dsk, tmp_path, monkeypatch):
    # fork'lu örnekleyiciyi çalıştırmadan dizin iznini sına
    monkeypatch.setattr(dsk.os, "fork", lambda: 1)
    monkeypatch.setattr(dsk, "git_durum", lambda d: {})   # subprocess, sahte waitpid ile çakışmasın
    monkeypatch.setattr(dsk.os, "waitpid", lambda *a: (1, 0))
    proje = tmp_path / "proje"; proje.mkdir()

    class A:
        dizin = str(proje); kok = os.getpid(); hedef = "kod"; arka = "opencode"; model = "m"
    dsk.k_basla(A)
    kosular = list((tmp_path / "kayit").iterdir())
    assert len(kosular) == 1
    assert stat.S_IMODE(kosular[0].stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "kayit").stat().st_mode) == 0o700
