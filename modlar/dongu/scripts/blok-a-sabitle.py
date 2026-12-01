#!/usr/bin/env python3
"""Blok A'yı donmuş dosyadan yerleştirir — model kopyalamaz, sürücü yapıştırır. 19 Eyl 2026.

NİÇİN: Blok A'yı her turda inceleyici modelin yeniden yazması kaymayı kaçınılmaz kılıyor.
Ölçüldü 19 Eyl 2026, PROJEF, bir günde üç kayma, üç farklı biçim: Tur336 fazladan boş
satır (Sonnet), Tur340 "tanımlanan"→"tanıanan" yazım bozulması (Qwen), Tur342 eski sürüme
dönüş (Qwen). "Bayt bayt kopyala" kuralı yazılıydı; kural modeli durdurmadı. Donmuş metni
betik koyunca kayma model seçiminden bağımsız olarak imkânsız olur.

Kullanım:
  blok-a-sabitle.py --donmus PROFIL.blok-a.md [--proje PROJEF] prompts/
      ACTIVE_TURN.md'yi ve ona BAYT BAYT eşit adlı promptları düzeltir (sürücü böyle çağırır;
      pointer_no() eşitliği bozulmasın diye ikisi birlikte yazılır). ACTIVE_TURN küçük bir
      işaretçiyse işaret ettiği dosya düzeltilir.
  blok-a-sabitle.py --donmus PROFIL.blok-a.md DOSYA.md [DOSYA.md ...]
      yalnız verilen dosyaları düzeltir (geçmiş promptları geri sabitlemek için).
  --kuru   hiçbir şey yazmaz, yalnız ne yapacağını söyler.

Çıkış: 0 sabit ya da geri yüklendi · 2 donmuş dosya yok/geçersiz · 3 ayraçsız prompt.
Tek satır özet basar; sürücü onu günlüğe yazar.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

AYRAC = re.compile(r"(?m)^=== BLOK B")


def md5(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def hedefler(yol: Path, proje: str | None) -> list[Path]:
    if yol.is_file():
        return [yol]
    aktif = yol / "ACTIVE_TURN.md"
    if not aktif.is_file():
        return []
    ham = aktif.read_bytes()
    if len(ham) < 2048 and not AYRAC.search(ham.decode("utf-8", "replace")):
        m = re.search(r"prompts/([A-Za-z0-9_.-]+\.md)", ham.decode("utf-8", "replace"))
        return [yol / m.group(1)] if m and (yol / m.group(1)).is_file() else []
    desen = f"{proje}_*_Tur*.md" if proje else "*_Tur*.md"
    esler = [f for f in yol.glob(desen) if f.name != "ACTIVE_TURN.md" and f.read_bytes() == ham]
    return [aktif, *sorted(esler)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--donmus", required=True)
    ap.add_argument("--proje")
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("yollar", nargs="+")
    a = ap.parse_args()

    donmus_yol = Path(a.donmus)
    if not donmus_yol.is_file():
        print(f"donmuş Blok A dosyası yok: {donmus_yol}")
        return 2
    donmus = donmus_yol.read_bytes()
    if AYRAC.search(donmus.decode("utf-8", "replace")) or b"=== BLOK A" not in donmus:
        print(f"donmuş dosya geçersiz (BLOK A başlığı yok ya da BLOK B ayracı içeriyor): {donmus_yol}")
        return 2
    imza = md5(donmus)[:10]

    dosyalar: list[Path] = []
    for y in a.yollar:
        dosyalar += hedefler(Path(y), a.proje)
    if not dosyalar:
        print("düzeltilecek prompt bulunamadı")
        return 0

    duzelen, ayracsiz = [], []
    for f in dict.fromkeys(dosyalar):
        ham = f.read_bytes()
        m = AYRAC.search(ham.decode("utf-8", "replace"))
        if not m:
            ayracsiz.append(f.name)
            continue
        kes = len(ham.decode("utf-8", "replace")[: m.start()].encode("utf-8"))
        eski = ham[:kes]
        if eski == donmus:
            continue
        duzelen.append(f"{f.name} ({md5(eski)[:10]}→{imza})")
        if not a.kuru:
            tmp = f.with_name(f".{f.name}.blok-a.tmp")
            tmp.write_bytes(donmus + ham[kes:])
            tmp.replace(f)

    if ayracsiz:
        print(f"'=== BLOK B' ayracı yok, dokunulmadı: {', '.join(ayracsiz)}")
        return 3
    if duzelen:
        fiil = "düzeltilecekti (kuru)" if a.kuru else "geri yüklendi"
        print(f"Blok A {fiil} ({imza}): {'; '.join(duzelen)}")
    else:
        print(f"Blok A sabit ({imza})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
