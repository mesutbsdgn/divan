#!/usr/bin/env python3
"""yonlendirme_denetle — references/yonlendirme-kurallari.json şema denetimi (yalnız standart kütüphane).

Kullanım:
  python3 -I yonlendirme_denetle.py [KURAL_JSON] [--dagit DAGIT_SH] [--json]
Çıkış: 0 geçerli · 1 şema ihlali · 2 dosya okunamadı.
Hedef adları divan dagit içindeki gerçek `case "$HEDEF" in` etiketleriyle karşılaştırılır.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

BURASI = pathlib.Path(__file__).resolve().parent
VARSAYILAN_JSON = BURASI / "yonlendirme-kurallari.json"
VARSAYILAN_DAGIT = BURASI.parent / "dagit.sh"
DESTEKLENEN_ANA_SURUM = 1
YOLLAR = {"api", "cli", "agent"}
TURLER = {"dagit", "harici"}
HEDEF_ALANLARI = {"tur": str, "model": str, "yol": str, "komut": str, "salt_okunur": bool,
                  "yazma_kapsami": str, "faturalama": str, "kota_maliyet": str, "yasakli_is_turleri": list}
IS_ALANLARI = {"kimlik": str, "aciklama": str, "salt_okunur": bool, "kaynak": str,
               "adaylar": list, "yedek_zinciri": list, "dogrulama": dict}
KIMLIK_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def dagit_hedefleri(dagit_sh: pathlib.Path) -> set[str]:
    """dagit.sh'taki `case "$HEDEF" in … esac` etiketleri + `[ "$HEDEF" = X ] && HEDEF=` takma adları."""
    t = dagit_sh.read_text(encoding="utf-8", errors="replace")
    ad: set[str] = set()
    for m in re.finditer(r'case "\$HEDEF" in(.*?)\besac\b', t, re.S):
        for e in re.finditer(r'(?:^|\bin|;;)\s*([a-z][a-z0-9-]*(?:\|[a-z][a-z0-9-]*)*)\)', m.group(1), re.M):
            ad.update(e.group(1).split("|"))
    for m in re.finditer(r'\[ "\$HEDEF" = ([a-z][a-z0-9-]*) \] && HEDEF=', t):
        ad.add(m.group(1))
    return ad


def denetle(veri, dagit_adlari: set[str] | None) -> tuple[list[str], list[str]]:
    hata: list[str] = []
    uyari: list[str] = []
    if not isinstance(veri, dict):
        return ["kök JSON nesnesi olmalı"], uyari

    s = veri.get("sema_surumu")
    if not isinstance(s, str) or not re.fullmatch(r"\d+\.\d+", s):
        hata.append("sema_surumu eksik ya da 'ANA.ALT' biçiminde değil")
    elif int(s.split(".")[0]) != DESTEKLENEN_ANA_SURUM:
        hata.append(f"desteklenmeyen sema_surumu {s} (beklenen {DESTEKLENEN_ANA_SURUM}.x)")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(veri.get("guncelleme", ""))):
        hata.append("guncelleme YYYY-AA-GG olmalı")

    hedefler = veri.get("hedefler")
    isler = veri.get("is_turleri")
    if not isinstance(hedefler, dict) or not hedefler:
        hata.append("hedefler boş olmayan nesne olmalı"); hedefler = {}
    if not isinstance(isler, list) or not isler:
        hata.append("is_turleri boş olmayan dizi olmalı"); isler = []

    is_kimlikleri = [i.get("kimlik") for i in isler if isinstance(i, dict)]
    is_kumesi = set(is_kimlikleri)
    for k in {k for k in is_kimlikleri if is_kimlikleri.count(k) > 1}:
        hata.append(f"is_turleri: yinelenen kimlik {k!r}")

    # ---- hedefler
    for ad, h in hedefler.items():
        yer = f"hedefler.{ad}"
        if not isinstance(h, dict):
            hata.append(f"{yer}: nesne olmalı"); continue
        for alan, tip in HEDEF_ALANLARI.items():
            if alan not in h:
                hata.append(f"{yer}: '{alan}' alanı eksik")
            elif not isinstance(h[alan], tip):
                hata.append(f"{yer}.{alan}: {tip.__name__} olmalı")
        if h.get("tur") not in TURLER:
            hata.append(f"{yer}.tur: {sorted(TURLER)} içinden olmalı")
        if h.get("yol") not in YOLLAR:
            hata.append(f"{yer}.yol: {sorted(YOLLAR)} içinden olmalı")
        if h.get("tur") == "dagit":
            dh = h.get("dagit_hedefi")
            if not isinstance(dh, str):
                hata.append(f"{yer}.dagit_hedefi: dagit türünde dize olmalı")
            elif dagit_adlari is not None and dh not in dagit_adlari:
                hata.append(f"{yer}.dagit_hedefi: bilinmeyen dagit hedefi {dh!r} (dagit.sh: {', '.join(sorted(dagit_adlari))})")
            z = h.get("dagit_yedek_zinciri")
            if not isinstance(z, list) or not z or not all(isinstance(x, str) and x for x in z):
                hata.append(f"{yer}.dagit_yedek_zinciri: boş olmayan dize dizisi olmalı (eksik yedek)")
        elif h.get("tur") == "harici" and h.get("dagit_hedefi") is not None:
            hata.append(f"{yer}.dagit_hedefi: harici hedefte null olmalı")
        for y in h.get("yasakli_is_turleri") or []:
            if y not in is_kumesi:
                hata.append(f"{yer}.yasakli_is_turleri: bilinmeyen iş türü {y!r}")

    if dagit_adlari is not None:
        kapsanan = {h.get("dagit_hedefi") for h in hedefler.values() if isinstance(h, dict)}
        for eksik in sorted(dagit_adlari - kapsanan - {"oto"}):   # oto = oto-kod'un eski adı
            uyari.append(f"divan dagit hedefi kurallarda yok: {eksik}")

    # ---- iş türleri
    for i, it in enumerate(isler):
        if not isinstance(it, dict):
            hata.append(f"is_turleri[{i}]: nesne olmalı"); continue
        kim = it.get("kimlik", f"#{i}")
        yer = f"is_turleri.{kim}"
        for alan, tip in IS_ALANLARI.items():
            if alan not in it:
                hata.append(f"{yer}: '{alan}' alanı eksik" + (" (eksik yedek)" if alan == "yedek_zinciri" else ""))
            elif not isinstance(it[alan], tip):
                hata.append(f"{yer}.{alan}: {tip.__name__} olmalı")
        if isinstance(kim, str) and not KIMLIK_RE.match(kim):
            hata.append(f"{yer}: kimlik küçük harf/rakam/tire olmalı")
        adaylar = it.get("adaylar") if isinstance(it.get("adaylar"), list) else []
        yedek = it.get("yedek_zinciri") if isinstance(it.get("yedek_zinciri"), list) else None
        if "adaylar" in it and not adaylar:
            hata.append(f"{yer}.adaylar: en az bir aday olmalı")
        if yedek is not None and not yedek and not str(it.get("yedek_yok_nedeni") or "").strip():
            hata.append(f"{yer}: yedek_zinciri boş; yedek_yok_nedeni yazılmalı (eksik yedek)")

        aday_hedefleri = []
        for j, a in enumerate(adaylar):
            if not isinstance(a, dict) or not isinstance(a.get("hedef"), str):
                hata.append(f"{yer}.adaylar[{j}]: 'hedef' dizesi olan nesne olmalı"); continue
            if not isinstance(a.get("kosul"), str):
                hata.append(f"{yer}.adaylar[{j}]: 'kosul' dizesi eksik")
            if "ek_bayraklar" in a and not (isinstance(a["ek_bayraklar"], list) and all(isinstance(x, str) for x in a["ek_bayraklar"])):
                hata.append(f"{yer}.adaylar[{j}].ek_bayraklar: dize dizisi olmalı")
            if "ortam" in a and not (isinstance(a["ortam"], dict) and all(isinstance(v, str) for v in a["ortam"].values())):
                hata.append(f"{yer}.adaylar[{j}].ortam: dize değerli nesne olmalı")
            aday_hedefleri.append(a["hedef"])

        tum = [(f"adaylar", x) for x in aday_hedefleri] + [("yedek_zinciri", x) for x in (yedek or [])]
        for kaynak, ad in tum:
            h = hedefler.get(ad)
            if not isinstance(h, dict):
                hata.append(f"{yer}.{kaynak}: bilinmeyen hedef {ad!r}"); continue
            if kim in (h.get("yasakli_is_turleri") or []):
                hata.append(f"{yer}.{kaynak}: {ad!r} bu iş türü için yasaklı")
            if it.get("salt_okunur") is True and h.get("salt_okunur") is not True:
                hata.append(f"{yer}.{kaynak}: salt okunur iş türüne yazabilen hedef {ad!r}")
            if h.get("genel_yonlendirmede_kullanma"):
                hata.append(f"{yer}.{kaynak}: {ad!r} genel yönlendirmede kullanılmaz")
        if aday_hedefleri and yedek and aday_hedefleri[0] in yedek:
            hata.append(f"{yer}.yedek_zinciri: ilk aday {aday_hedefleri[0]!r} kendi yedeği olamaz")
        if aday_hedefleri and not it.get("otomatik_secilmez"):
            ilk = hedefler.get(aday_hedefleri[0]) or {}
            if ilk.get("son_care"):
                hata.append(f"{yer}: son çare hedef {aday_hedefleri[0]!r} ilk aday olamaz (otomatik_secilmez işaretle)")

        d = it.get("dogrulama")
        if isinstance(d, dict):
            for alan in ("git_diff", "test", "kaynak_denetimi"):
                if not isinstance(d.get(alan), bool):
                    hata.append(f"{yer}.dogrulama.{alan}: bool olmalı")
            if not isinstance(d.get("aciklama"), str):
                hata.append(f"{yer}.dogrulama.aciklama: dize olmalı")
            yazan = any(isinstance(hedefler.get(x), dict) and hedefler[x].get("tur") == "dagit"
                        and hedefler[x].get("salt_okunur") is False for x in aday_hedefleri)
            if it.get("salt_okunur") is False and yazan and not (d.get("git_diff") is True and d.get("test") is True):
                hata.append(f"{yer}.dogrulama: yazan kod hedefinde git_diff ve test zorunlu")

    for k in veri.get("devredilmez") or []:
        if k in is_kumesi:
            hata.append(f"devredilmez: {k!r} aynı zamanda iş türü")
    return hata, uyari


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("kural", nargs="?", default=str(VARSAYILAN_JSON))
    ap.add_argument("--dagit", default=str(VARSAYILAN_DAGIT), help="hedef adlarının okunacağı dagit.sh")
    ap.add_argument("--json", action="store_true", help="sonucu JSON yaz")
    a = ap.parse_args(argv)
    try:
        veri = json.loads(pathlib.Path(a.kural).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"yonlendirme_denetle: okunamadı: {e}", file=sys.stderr); return 2
    try:
        adlar = dagit_hedefleri(pathlib.Path(a.dagit))
    except OSError as e:
        print(f"yonlendirme_denetle: divan dagit okunamadı: {e}", file=sys.stderr); return 2
    hata, uyari = denetle(veri, adlar)
    if a.json:
        print(json.dumps({"gecerli": not hata, "hatalar": hata, "uyarilar": uyari}, ensure_ascii=False, indent=1))
    else:
        for u in uyari:
            print(f"UYARI  {u}")
        for h in hata:
            print(f"HATA   {h}")
        if not hata:
            n_h = len(veri.get("hedefler", {})); n_i = len(veri.get("is_turleri", []))
            print(f"geçerli: {n_i} iş türü, {n_h} hedef (şema {veri.get('sema_surumu')})")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
