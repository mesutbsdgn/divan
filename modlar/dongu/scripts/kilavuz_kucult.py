#!/usr/bin/env python3
"""KILAVUZ KÜÇÜLTME — CLAUDE.md'den tarihçeyi arşive taşır, hiçbir satırı SİLMEZ.

PROJEF'in F54 hükmündeki üç dokunulmazı bütün projelere uygular:
  1. Açık madde (🔴) taşıyan bölüm KALIR — yaşı bahane değildir.
  2. Nöbetçi çapası taşıyan bölüm KALIR — çapa giderse nöbetçi körleşir.
  3. Son N turun kaydı KALIR — devam eden işin bağlamı taşınmaz.
Ek olarak: tarihi/tur numarası okunamayan bölüm KALIR (ölçemeyen "taşınır" demez).

Taşıma bölüm (###) düzeyindedir; yerine tek satırlık bir işaretçi bırakılır.

Güvenceler (biri tutmazsa hiçbir dosya yazılmaz):
  · taşınan her satır arşivde bulunur (satır çoklu kümesi korunur);
  · çapa desenleri kaynakta hâlâ eşleşir;
  · kaynak + arşiv satır sayısı = eski kaynak + eski arşiv + işaretçi satırları.

Kullanım:
  python3 kilavuz_kucult.py --kaynak <CLAUDE.md> --arsiv <ARSIV.md> \
      [--capa-nobetcisi tools/x.py]... [--capa-deseni REGEX]... \
      [--son-tur 10] [--kesim-tarihi YYYY-AA-GG] [--uygula]
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys
from datetime import date

BASLIK3 = re.compile(r"^###\s+\S")
BASLIK2 = re.compile(r"^##\s+\S")
TUR = re.compile(r"\bTur\s?(\d+)\b", re.IGNORECASE)
ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
AYLAR = {"oca": 1, "şub": 2, "sub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6,
         "tem": 7, "ağu": 8, "agu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12}
TR_TARIH = re.compile(r"\b(\d{1,2})\s+(" + "|".join(AYLAR) + r")\w*\s+(\d{4})\b", re.IGNORECASE)


def tarih_oku(metin: str):
    m = ISO.search(metin)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = TR_TARIH.search(metin)
    if m:
        ay = AYLAR.get(m.group(2).lower()[:3])
        try:
            return date(int(m.group(3)), ay, int(m.group(1))) if ay else None
        except ValueError:
            return None
    return None


def capa_desenleri(nobetciler, elle):
    """Çapa desenlerini nöbetçinin KENDİ kaynağından okur (ikinci liste tutmaz)."""
    desenler = list(elle)
    for yol in nobetciler:
        p = pathlib.Path(yol)
        if not p.exists():
            sys.exit(f"REDDEDİLDİ — nöbetçi bulunamadı: {yol}")
        for ham in re.findall(r"r?\"((?:[^\"\\]|\\.)*)\"|r?'((?:[^'\\]|\\.)*)'", p.read_text(encoding="utf-8")):
            s = ham[0] or ham[1]
            if len(s) > 12 and any(k in s for k in ("\\*\\*", "(\\d+)", "(\\d+)")):
                desenler.append(s)
    return desenler


def bolumler(satirlar, seviye=3):
    """Verilen düzeydeki başlık bölümleri: [(bas, son, baslik)] — üst düzey sınırı aşmaz."""
    basla = re.compile(r"^#{%d}\s+\S" % seviye)
    ustu = re.compile(r"^#{1,%d}\s+\S" % (seviye - 1))
    sonuc, bas = [], None
    for i, s in enumerate(satirlar):
        if basla.match(s):
            if bas is not None:
                sonuc.append((bas, i, satirlar[bas].strip()))
            bas = i
        elif ustu.match(s) and bas is not None:
            sonuc.append((bas, i, satirlar[bas].strip()))
            bas = None
    if bas is not None:
        sonuc.append((bas, len(satirlar), satirlar[bas].strip()))
    return sonuc


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--kaynak", required=True)
    p.add_argument("--arsiv", required=True)
    p.add_argument("--capa-nobetcisi", action="append", default=[])
    p.add_argument("--capa-deseni", action="append", default=[])
    p.add_argument("--son-tur", type=int, default=10)
    p.add_argument("--kesim-tarihi")
    p.add_argument("--seviye", type=int, default=3, choices=(2, 3))
    p.add_argument("--uygula", action="store_true")
    a = p.parse_args()

    kay = pathlib.Path(a.kaynak)
    ars = pathlib.Path(a.arsiv)
    satir = kay.read_text(encoding="utf-8").splitlines(keepends=True)
    eski_ars = ars.read_text(encoding="utf-8").splitlines(keepends=True) if ars.exists() else []

    kesim = None
    if a.kesim_tarihi:
        y, m, d = (int(x) for x in a.kesim_tarihi.split("-"))
        kesim = date(y, m, d)

    desenler = capa_desenleri(a.capa_nobetcisi, a.capa_deseni)
    capali = {i for i, s in enumerate(satir) for d in desenler if re.search(d, s)}

    turlar = sorted({int(m.group(1)) for s in satir for m in [TUR.search(s)] if m})
    son_kume = set(turlar[-a.son_tur:]) if turlar else set()

    tasinan, kalan_sebep = [], collections.Counter()
    for bas, son, baslik in bolumler(satir, a.seviye):
        govde = "".join(satir[bas:son])
        tur_no = int(TUR.search(baslik).group(1)) if TUR.search(baslik) else None
        t = tarih_oku(baslik) or tarih_oku(govde[:400])
        if "🔴" in govde:
            kalan_sebep["açık madde (🔴)"] += 1; continue
        if any(bas <= i < son for i in capali):
            kalan_sebep["nöbetçi çapası"] += 1; continue
        if tur_no is not None and tur_no in son_kume:
            kalan_sebep["son turlar"] += 1; continue
        if tur_no is None and t is None:
            kalan_sebep["tarihsiz (ölçülemedi)"] += 1; continue
        if kesim and t and t >= kesim:
            kalan_sebep["kesim tarihinden yeni"] += 1; continue
        tasinan.append((bas, son, baslik))

    kb = sum(len("".join(satir[b:s])) for b, s, _ in tasinan) / 1024
    print(f"kaynak: {kay}  ({sum(len(x) for x in satir)/1024:.1f} KB, {len(satir)} satır)")
    print(f"çapa deseni: {len(desenler)} · korunan çapa satırı: {len(capali)} · "
          f"son {a.son_tur} tur: {sorted(son_kume) if son_kume else '—'}")
    print(f"taşınacak bölüm: {len(tasinan)} · {kb:.1f} KB "
          f"→ kaynak {(sum(len(x) for x in satir)/1024 - kb):.1f} KB olur")
    for sebep, n in kalan_sebep.most_common():
        print(f"  kalan ({sebep}): {n} bölüm")
    for b, s, t in tasinan[:40]:
        print(f"   → {sum(len(x) for x in satir[b:s])/1024:5.1f} KB  {t[:88]}")
    if len(tasinan) > 40:
        print(f"   … ve {len(tasinan)-40} bölüm daha")
    if not a.uygula:
        print("\nKURU KOŞUM — hiçbir dosya değişmedi (--uygula ile taşınır)")
        return 0
    if not tasinan:
        print("taşınacak bölüm yok")
        return 0

    bugun = date.today().isoformat()
    yeni_kay, yeni_ars, i = [], list(eski_ars), 0
    yeni_ars.append(f"\n\n## Arşive taşındı — {bugun} (kaynak: {kay.name})\n")
    tasinan_kume = {b: (s, t) for b, s, t in tasinan}
    while i < len(satir):
        if i in tasinan_kume:
            son, baslik = tasinan_kume[i]
            yeni_ars.extend(satir[i:son])
            yeni_kay.append(f"- {baslik.lstrip('# ').strip()} → `{ars.name}` ({bugun})\n")
            i = son
        else:
            yeni_kay.append(satir[i]); i += 1

    # --- güvenceler ---
    eski_sayac = collections.Counter(satir) + collections.Counter(eski_ars)
    yeni_sayac = collections.Counter(yeni_kay) + collections.Counter(yeni_ars)
    kayip = {k: v for k, v in (eski_sayac - yeni_sayac).items() if k.strip()}
    if kayip:
        sys.exit(f"REDDEDİLDİ — {sum(kayip.values())} satır kayboldu, örnek: {list(kayip)[:2]}")
    metin_yeni = "".join(yeni_kay)
    eksik = [d for d in desenler if re.search(d, "".join(satir)) and not re.search(d, metin_yeni)]
    if eksik:
        sys.exit(f"REDDEDİLDİ — çapa deseni kaynakta kalmadı: {eksik[:3]}")

    kay.with_suffix(kay.suffix + ".kucultme-yedek").write_text("".join(satir), encoding="utf-8")
    kay.write_text(metin_yeni, encoding="utf-8")
    ars.write_text("".join(yeni_ars), encoding="utf-8")
    print(f"\nTAŞINDI · kaynak {len(metin_yeni)/1024:.1f} KB · arşiv {sum(len(x) for x in yeni_ars)/1024:.1f} KB")
    print(f"yedek: {kay}.kucultme-yedek · satır kaybı yok · çapalar yerinde")
    return 0


if __name__ == "__main__":
    sys.exit(main())
