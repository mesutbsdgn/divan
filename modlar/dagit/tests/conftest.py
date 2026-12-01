import os
import pathlib
import sys

import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

# YALITIM: `divan sinav` ya da başlatıcı DIVAN_DURUM/DAGIT_*/TUR_* değişkenlerini ihraç eder; testler bunları miras alırsa
# kullanıcının GERÇEK durum klasörüne (kayit.tsv, durum.json devre kesici, haritalar) yazar. 1 Ara 2026'da böyle 46 sahte kayıt
# ve kapalı devre kesici bırakıldı. Bu yüzden oturum başında bu değişkenler silinir; her test kendi geçici ortamını kurar.
_GERCEK = pathlib.Path(os.environ.get("DIVAN_DURUM") or pathlib.Path.home() / ".local/state/divan") / "dagit"
_IZLENEN = [_GERCEK / "kayit.tsv", _GERCEK / "durum.json", _GERCEK / "anthropic-api-bakiye.tsv"]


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
    assert _imza() == _ILK, "test GERÇEK durum klasörüne yazdı (kayit.tsv/durum.json/bakiye): yalıtım bozuldu"
