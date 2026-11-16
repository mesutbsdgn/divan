#!/usr/bin/env python3
"""DEFTER TİK KORUMASI — uygulayıcı turunda değişen faz İŞARETLERİNİ geri alır, notlara dokunmaz.

    defter-tik-koru.py <tur öncesi kopya> <defter>

Çıkış: 0 = işaret değişmedi (defter yazılmadı) · 10 = işaret geri alındı (defter yazıldı,
stdout'ta değişen fazlar) · 2 = kullanım/okuma hatası (sürücü tam geri almaya düşer).

NİÇİN DARALTILDI (19 Eyl 2026, PROJEC Tur291). 5.33.0'daki koruma uygulayıcı turu boyunca
defterdeki HER değişikliği geri alıyordu. Aynı pencerede insanı yöneten oturum kullanıcı kararını
F06'ya `- not:` olarak yazdı; tur sonunda koruma bunu "uygulayıcı ihlali" sanıp sildi. Koruma
yazanı ayırt edemez, ama neyin korunması gerektiğini ayırt edebilir: mührü yalnız betik atar.
Korunan şey = faz başlığındaki durum işareti (`## [x] F12`) + tikle birlikte yazılan `- bitti:`
satırı. Notlar, engel gerekçeleri, yeni metin serbest.
"""
import pathlib
import re
import sys

# -I altında da yalnız fiziksel beceri kökünden içe aktar.
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from faz_kimlik import FAZ_KIMLIK_RE

BASLIK = re.compile(rf"^## \[(.)\] ({FAZ_KIMLIK_RE})\b")


def fazlar(satirlar):
    d, cur = {}, None
    for i, s in enumerate(satirlar):
        m = BASLIK.match(s)
        if m:
            cur = m.group(2)
            d[cur] = {"i": i, "im": m.group(1), "bitti": []}
        elif s.startswith("## "):
            cur = None
        elif cur and s.startswith("- bitti:"):
            d[cur]["bitti"].append((i, s.rstrip("\n")))
    return d


def main():
    if len(sys.argv) != 3:
        print("kullanım: defter-tik-koru.py <tur öncesi kopya> <defter>", file=sys.stderr)
        return 2
    try:
        once = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines(keepends=True)
        yol = pathlib.Path(sys.argv[2])
        sonra = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    except OSError as e:
        print(f"okunamadı: {e}", file=sys.stderr)
        return 2

    a, b = fazlar(once), fazlar(sonra)
    degisen, silinecek = [], set()
    for fid, yeni in b.items():
        eski = a.get(fid)
        if eski is None:
            continue                      # yeni faz bloğu tik değildir
        if yeni["im"] != eski["im"]:
            i = yeni["i"]
            sonra[i] = sonra[i].replace(f"## [{yeni['im']}] {fid}", f"## [{eski['im']}] {fid}", 1)
            degisen.append(f"{fid} [{yeni['im']}]→[{eski['im']}]")
        eski_bitti = {s for _, s in eski["bitti"]}
        eklenen = [(i, s) for i, s in yeni["bitti"] if s not in eski_bitti]
        if eklenen:
            silinecek.update(i for i, _ in eklenen)
            degisen.append(f"{fid} +{len(eklenen)} '- bitti:' satırı silindi")

    if not degisen:
        return 0
    yol.write_text("".join(s for i, s in enumerate(sonra) if i not in silinecek), encoding="utf-8")
    print(" · ".join(degisen))
    return 10


if __name__ == "__main__":
    sys.exit(main())
