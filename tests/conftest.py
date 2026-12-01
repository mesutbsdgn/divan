import os
import pathlib

import pytest

# YALITIM (bkz. modlar/dagit/tests/conftest.py): başlatıcıdan miras kalan durum değişkenleri gerçek klasöre yazdırmasın.
_GERCEK = pathlib.Path(os.environ.get("DIVAN_DURUM") or pathlib.Path.home() / ".local/state/divan")
_IZLENEN = [_GERCEK / "dagit/kayit.tsv", _GERCEK / "dagit/durum.json", _GERCEK / "guncelleme.json"]


def _imza():
    return [(p.stat().st_size, p.stat().st_mtime_ns) if p.exists() else None for p in _IZLENEN]


_ILK = _imza()
for _k in [k for k in os.environ if k.startswith(("DAGIT_", "TUR_"))]:
    os.environ.pop(_k)
for _k in ("DIVAN_DURUM", "DIVAN_YAPILANDIRMA"):
    os.environ.pop(_k, None)   # her test kendi ortamını (geçici HOME/DIVAN_DURUM) kurar; ortak ya da gerçek klasör yok


@pytest.fixture(scope="session", autouse=True)
def gercek_durum_degismedi():
    yield
    assert _imza() == _ILK, "test GERÇEK durum klasörüne yazdı: yalıtım bozuldu"
