#!/usr/bin/env python3
r"""MADDE ARŞİVLEME — bir ## bölümündeki KAPANMIŞ tur maddelerini arşive taşır.

kilavuz_kucult.py bölüm (###) düzeyinde çalışır; bazı kılavuzlarda tarihçe ### bölümü
değil, tek bir "## Güncel durum" bölümünün altındaki madde listesidir. Bu betik o
maddeleri (alt satırlarıyla birlikte) taşır, yerine tek satırlık işaretçi bırakır.

Dokunulmazlar (kilavuz_kucult.py ile aynı hüküm):
  · içinde 🔴 geçen madde KALIR;
  · çapa deseni eşleşen madde KALIR (nöbetçi/kapı o satırı okuyor olabilir);
  · --tut deseni eşleşen madde KALIR (açık iş, "Yapılmadı" gibi).

Güvenceler (biri tutmazsa hiçbir dosya yazılmaz):
  · satır çoklu kümesi korunur (taşınan her satır arşivde bulunur);
  · çapa desenleri kaynakta hâlâ eşleşir.

Kullanım:
  python3 madde_arsivle.py --kaynak CLAUDE.md --arsiv docs/CLAUDE_ARSIV.md \
      --bolum '## 8. Güncel durum' --tasi '^- \*\*PROJEC_F0_Tur01' ... [--uygula]
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys
from datetime import date

BASLIK2 = re.compile(r"^##\s+\S")
MADDE = re.compile(r"^-\s+\S")


def maddeler(satirlar, bas, son):
    """[(bas, son)] — üst düzey '- ' maddeleri, alt satırları (girintili) dahil."""
    sonuc, m = [], None
    for i in range(bas, son):
        if MADDE.match(satirlar[i]):
            if m is not None:
                sonuc.append((m, i))
            m = i
        elif satirlar[i].strip() and not satirlar[i].startswith((" ", "\t")):
            if m is not None:
                sonuc.append((m, i))
                m = None
    if m is not None:
        sonuc.append((m, son))
    return sonuc


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--kaynak", required=True)
    p.add_argument("--arsiv", required=True)
    p.add_argument("--bolum", required=True, help="## başlığının başı")
    p.add_argument("--tasi", action="append", default=[], help="taşınacak maddenin ilk satırı (regex)")
    p.add_argument("--capa-deseni", action="append", default=[])
    p.add_argument("--tut", action="append", default=[], help="eşleşen madde KALIR")
    p.add_argument("--uygula", action="store_true")
    a = p.parse_args()

    kay, ars = pathlib.Path(a.kaynak), pathlib.Path(a.arsiv)
    satir = kay.read_text(encoding="utf-8").splitlines(keepends=True)
    eski_ars = ars.read_text(encoding="utf-8").splitlines(keepends=True) if ars.exists() else []

    idx = [i for i, s in enumerate(satir) if s.startswith(a.bolum)]
    if len(idx) != 1:
        sys.exit(f"REDDEDİLDİ — '{a.bolum}' {len(idx)} kez bulundu (tam 1 olmalı)")
    bas = idx[0]
    son = next((i for i in range(bas + 1, len(satir)) if BASLIK2.match(satir[i])), len(satir))

    tasinan = []
    for mb, ms in maddeler(satir, bas, son):
        govde = "".join(satir[mb:ms])
        if not any(re.search(d, satir[mb]) for d in a.tasi):
            continue
        if "🔴" in govde:
            print(f"  kalır (🔴): {satir[mb][:70].strip()}"); continue
        if any(re.search(d, govde) for d in a.capa_deseni):
            print(f"  kalır (çapa): {satir[mb][:70].strip()}"); continue
        if any(re.search(d, govde) for d in a.tut):
            print(f"  kalır (--tut): {satir[mb][:70].strip()}"); continue
        tasinan.append((mb, ms))

    kb = sum(len("".join(satir[b:s])) for b, s in tasinan) / 1024
    print(f"kaynak: {kay} ({sum(len(x) for x in satir)/1024:.1f} KB) · bölüm satır {bas+1}-{son}")
    print(f"taşınacak madde: {len(tasinan)} · {kb:.1f} KB")
    for b, s in tasinan:
        print(f"   → {sum(len(x) for x in satir[b:s])/1024:5.1f} KB  {satir[b][:82].strip()}")
    if not a.uygula:
        print("\nKURU KOŞUM — hiçbir dosya değişmedi (--uygula ile taşınır)")
        return 0
    if not tasinan:
        return 0

    bugun = date.today().isoformat()
    kume = dict(tasinan)
    yeni_kay, yeni_ars, i = [], list(eski_ars), 0
    yeni_ars.append(f"\n\n## Arşive taşındı — {bugun} ({kay.name} · {a.bolum.strip('# ')})\n")
    while i < len(satir):
        if i in kume:
            yeni_ars.extend(satir[i:kume[i]])
            i = kume[i]
        else:
            yeni_kay.append(satir[i]); i += 1
    # işaretçi: bölümün sonuna tek satır
    yer = next((j for j in range(len(yeni_kay) - 1, -1, -1)
                if yeni_kay[j].startswith(a.bolum)), None)
    yer_son = next((j for j in range(yer + 1, len(yeni_kay)) if BASLIK2.match(yeni_kay[j])), len(yeni_kay))
    yeni_kay.insert(yer_son, f"- Kapanmış tur kayıtları ({len(tasinan)} madde) → `{ars.name}` ({bugun})\n")

    eski = collections.Counter(satir) + collections.Counter(eski_ars)
    yeni = collections.Counter(yeni_kay) + collections.Counter(yeni_ars)
    kayip = {k: v for k, v in (eski - yeni).items() if k.strip()}
    if kayip:
        sys.exit(f"REDDEDİLDİ — {sum(kayip.values())} satır kayboldu: {list(kayip)[:2]}")
    metin = "".join(yeni_kay)
    eksik = [d for d in a.capa_deseni if re.search(d, "".join(satir)) and not re.search(d, metin)]
    if eksik:
        sys.exit(f"REDDEDİLDİ — çapa kaynakta kalmadı: {eksik[:3]}")

    kay.with_suffix(kay.suffix + ".kucultme-yedek").write_text("".join(satir), encoding="utf-8")
    kay.write_text(metin, encoding="utf-8")
    ars.write_text("".join(yeni_ars), encoding="utf-8")
    print(f"\nTAŞINDI · kaynak {len(metin)/1024:.1f} KB · arşiv {sum(len(x) for x in yeni_ars)/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
