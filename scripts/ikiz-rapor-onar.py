#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ikiz-rapor-onar.py — geçmiş turların ikiz raporlarını onarır.

SORUN (ölçüldü, 9 Eyl 2026): prompt ajana raporu KONULU bir adla yazdırıyordu
(`PROJEA_FazB_Tur25_claude_md_dialog_test_bayatlik_raporu.md`), sürücü ise adaptöre
KANONİK adı veriyordu (`PROJEA_FazB_Tur25_raporu.md`). Adaptör sohbet metnini kanonik
dosyaya yazınca ortada iki dosya kalıyor ve inceleyici KISA olanı doğruluyordu.
Ölçüm: PROJEA Tur23'te 1.574 B özete karşı 13.910 B asıl rapor.

Adaptörler 4.3.0'da düzeltildi ama GEÇMİŞ turlar öyle kaldı. Bu betik onları onarır:
kanonik dosyanın gövdesini asıl raporla değiştirir, kanonik dosyadaki
"## Tur kullanımı (otomatik)" tablosunu KORUR — o tablo maliyet kaydıdır ve
yalnızca kanonik dosyada bulunur.

Varsayılan KURU ÇALIŞMADIR; hiçbir şey yazılmaz. Yazmak için --uygula ver.
Yazmadan önce her dosyanın kopyası reports/.ikiz-yedek/ altına alınır.

    ikiz-rapor-onar.py --kok DIZIN
    ikiz-rapor-onar.py --kok DIZIN --uygula
    ikiz-rapor-onar.py --proje PROJEA            (profilden dizini çözer)
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rapor_rolu import uygulayici_raporlari

KANONIK = re.compile(r"^(?P<proje>[A-Za-z0-9]+)_(?P<faz>[A-Za-z0-9]+)_Tur(?P<no>\d+)_raporu\.md$")
KONULU = re.compile(r"^(?P<proje>[A-Za-z0-9]+)_(?P<faz>[A-Za-z0-9]+)_Tur(?P<no>\d+)_(?P<konu>.+)_raporu\.md$")
ONARIM_DAMGASI = "_(ikiz rapor onarımı:"
KULLANIM = re.compile(r"\n---\n## Tur kullanımı \(otomatik\).*\Z", re.S)


def profil_koku(ad, profiller):
    p = pathlib.Path(profiller) / f"{ad}.env"
    if not p.is_file():
        sys.exit(f"profil yok: {p}")
    r = subprocess.run(
        ["bash", "-c", '. "$1"; tur_profil_yukle "$2" || exit 2; printf "%s" "$TUR_KOK"',
         "profil", str(pathlib.Path(__file__).resolve().with_name("profil-yukle.sh")), str(p)],
        capture_output=True, text=True)
    if r.stderr: print(r.stderr, end="", file=sys.stderr)
    if r.returncode: raise SystemExit(2)
    out = r.stdout.strip()
    return os.path.expandvars(out.replace("$HOME", os.path.expanduser("~")))


def main():
    a = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--kok", help="proje dizini (içinde reports/ olan)")
    g.add_argument("--proje", help="profil adı — dizini profilden çözer")
    a.add_argument("--profiller",
                   default=str(pathlib.Path(__file__).resolve().parent.parent / "profiller"))
    a.add_argument("--uygula", action="store_true", help="gerçekten yaz (varsayılan: kuru çalışma)")
    a.add_argument("--esik", type=int, default=200,
                   help="kanonik dosya asıl rapordan bu kadar bayt kısaysa onar (öntanımlı 200)")
    o = a.parse_args()

    kok = pathlib.Path(o.kok or profil_koku(o.proje, o.profiller))
    rd = kok / "reports"
    if not rd.is_dir():
        sys.exit(f"reports/ yok: {rd}")

    # Ikiz IKI SEKILDE olusuyor, ikisi de ayni hatanin urunu:
    #   (a) kanonik ad + konulu ad   → PROJEA_FazB_Tur25_raporu.md + ..._dialog_test_raporu.md
    #   (b) ayni tur, IKI FARKLI FAZ → PROJED_Faz75_Tur76_... + PROJED_Faz76_Tur76_...
    #       (surucu fazi prompttan turetince kendi kanonik adini degistiriyor)
    # Ayrac model-bagimsiz: SURUCUNUN yazdigi dosyada "Tur kullanimi (otomatik)"
    # tablosu vardir, ajanin yazdiginda yoktur. Onarilacak hedef surucunun dosyasidir.
    gruplar = {}
    for f in uygulayici_raporlari(rd):
        m = KANONIK.match(f.name) or KONULU.match(f.name)
        if m:
            gruplar.setdefault((m["proje"], int(m["no"])), []).append(f)

    def tabloyu_tasiyor(f):
        try:
            return "Tur kullanımı (otomatik)" in f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return False

    def onarilmis(f):
        # Onarim sonrasi HER IKI dosya da kullanim tablosu tasiyabilir; o zaman
        # "kim surucunun dosyasi" olcutu tersine doner ve betik ileri geri onarir.
        # Damga tek yonlu ve kesindir.
        try:
            return ONARIM_DAMGASI in f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return False

    onarilacak = []
    for anahtar, dosyalar in sorted(gruplar.items()):
        if len(dosyalar) < 2 or any(onarilmis(f) for f in dosyalar):
            continue
        surucununkiler = [f for f in dosyalar if tabloyu_tasiyor(f)]
        hedef = (surucununkiler[0] if len(surucununkiler) == 1
                 else min(dosyalar, key=lambda f: f.stat().st_size))
        kaynak = max((f for f in dosyalar if f != hedef), key=lambda f: f.stat().st_size)
        fark = kaynak.stat().st_size - hedef.stat().st_size
        if fark >= o.esik:
            onarilacak.append((anahtar, hedef, kaynak, fark))

    print(f"{kok}")
    print(f"  rapor dosyası: {sum(len(v) for v in gruplar.values())} · "
          f"ikiz taşıyan tur: {sum(1 for v in gruplar.values() if len(v) > 1)}")
    if not onarilacak:
        print("  ✓ onarılacak ikiz yok")
        return 0

    print(f"  onarılacak: {len(onarilacak)} tur\n")
    print(f"  {'tur':>5}  {'sürücü':>9}  {'ajan':>9}  {'kazanç':>9}  dosya")
    yazildi = 0
    for (proje, no), kan, uzun, fark in onarilacak:
        print(f"  {no:>5}  {kan.stat().st_size:>9,}  {uzun.stat().st_size:>9,}  "
              f"{fark:>9,}  {uzun.name[:52]}")
        if not o.uygula:
            continue
        eski = kan.read_text(encoding="utf-8", errors="replace")
        yeni_govde = uzun.read_text(encoding="utf-8", errors="replace").rstrip()
        # Maliyet tablosu YALNIZ kanonik dosyada var; kaybolmamalı.
        m = KULLANIM.search(eski)
        kuyruk = m.group(0) if m else ""
        if not kuyruk:
            kuyruk = ("\n\n---\n_(onarım notu: bu turun kullanım tablosu kanonik dosyada "
                      "bulunamadı)_\n")
        yedek_d = rd / ".ikiz-yedek"
        yedek_d.mkdir(exist_ok=True)
        shutil.copy2(kan, yedek_d / kan.name)
        kan.write_text(
            yeni_govde
            + f"\n\n---\n_(ikiz rapor onarımı: gövde `{uzun.name}` dosyasından alındı; "
              f"önceki kısa özet `reports/.ikiz-yedek/{kan.name}` içinde)_\n"
            + kuyruk, encoding="utf-8")
        yazildi += 1

    print()
    if o.uygula:
        print(f"  ✓ {yazildi} dosya onarıldı · yedekler: reports/.ikiz-yedek/")
        print("  Not: bunlar git'te izlenen dosyalarsa değişikliği gözden geçirip commit et.")
    else:
        print("  KURU ÇALIŞMA — hiçbir şey yazılmadı. Yazmak için: --uygula")
    return 0


if __name__ == "__main__":
    sys.exit(main())
