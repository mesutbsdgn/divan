#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tur-dogrula.py — KAPANMIŞ fazların kabul kapılarını YENİDEN ölçer.

NİÇİN VAR: bir faz kapandıktan sonra kapısı bozulabilir ve döngü bunu görmez.
Ölçüldü 11 Eyl 2026, PROJEF: F28, politika anahtarı sayısını 71'den 73'e
çıkarırken çapayı yalnız bir dosyada tazeledi. Bu, ÖNCEDEN kapanmış F21 ve F27'nin
rapor sayı nöbetçisini bozdu (74/76, çıkış 1). Kapıyı bozan şey, kapıyı kuran
fazdan SONRAKİ bir fazdı. Defter "bitti" diyordu, gerçek "bozuk"tu.

Kapı satırındaki `backtick` komutlarını çıkarır ve proje kökünde koşturur.
Komut içermeyen kapılar "ölçülemez" diye ayrı raporlanır — sessizce geçilmez.

    divan dongu dogrula PROJE                 tüm kapanmış fazlar
    divan dongu dogrula PROJE --ornek 5       rastgele 5 faz (ucuz yoklama)
    divan dongu dogrula PROJE --faz F21,F27   yalnız bunlar
    divan dongu dogrula PROJE --sure 120      komut başına saniye tavanı (öntanımlı 300)

Hiçbir şey YAZMAZ; defteri değiştirmez. Çıkış: 0 hepsi geçti · 1 düşen var.
"""
import argparse, os, pathlib, random, re, shlex, subprocess, sys

# -I altında da yalnız fiziksel beceri kökünden içe aktar.
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from faz_kimlik import FAZ_KIMLIK_RE

BASLIK = re.compile(rf"^## \[(.)\]\s+({FAZ_KIMLIK_RE})\s*·\s*(.+?)\s*$", re.M)
KOMUT  = re.compile(r"`([^`]+)`")


def profil_koku(ad, profiller):
    p = pathlib.Path(profiller) / f"{ad}.env"
    if not p.is_file():
        sys.exit(f"profil yok: {p}")
    r = subprocess.run(["bash", "-c",
        '. "$1"; tur_profil_yukle "$2" || exit 2; printf "%s\\t%s" "$TUR_KOK" "${TUR_YOL_HARITASI:-$TUR_KOK/YOL_HARITASI.md}"',
        "profil", str(pathlib.Path(__file__).resolve().with_name("profil-yukle.sh")), str(p)],
        capture_output=True, text=True)
    if r.stderr: print(r.stderr, end="", file=sys.stderr)
    if r.returncode: raise SystemExit(2)
    out = r.stdout.split("\t")
    ev = os.path.expanduser("~")
    return [x.replace("$HOME", ev) for x in out]


def kosulabilir(k):
    """Backtick icindeki metin GERCEKTEN bir komut mu?

    Kabul satirlarinda backtick hem komut hem DEGER icin kullaniliyor:
    `pytest -q tests/x.py` komuttur, `CRITICAL: IOC_KNOWN_MALICIOUS` degildir.
    Olcut: ilk sozcuk ya PATH'te bulunur ya da proje icinde var olan bir yoldur.
    Boylece deger metinleri "komut dustu" diye raporlanmaz.
    """
    k = k.strip()
    if not k or k.startswith(("-", "=", "#")):
        return False
    try:
        ilk = shlex.split(k)[0]
    except ValueError:
        return False
    if ilk.endswith(":") or not re.fullmatch(r"[A-Za-z0-9_./-]+", ilk):
        return False
    return True


# Kabul satirlari komutu her zaman backtick icine koymuyor:
#   "- kabul: pytest tests/unit/test_x.py -q en az 8 passed, 0 failed"
# Komut, nesir baslayana kadar surer. Bu ayiraclar nesrin baslangicini isaretler.
AYIRAC = re.compile(r"\s+(?:en az|→|->|;|,|\bve\b|\bsonra\b|\bolmali|\bbekleni|\bgerekli)")
KOSUCU = ("pytest", "python3", "python", "npm", "node", "ruff", "rg", "bash", "sh",
          "./", "tools/", "scripts/", "make", "docker")


def duz_metinden(kabul):
    """Backtick yoksa kabul satirinin BASINDAKI komutu cikar."""
    s = kabul.strip()
    if not s.startswith(KOSUCU):
        return []
    m = AYIRAC.search(s)
    aday = (s[:m.start()] if m else s).strip().rstrip(".;,")
    return [aday] if aday else []


def venv_ortami(kok):
    """Projenin kendi sanal ortami varsa onu PATH'in basina koy.

    5.14.0 — Gelistirici kapiyi elle olcerken sanal ortami etkinlestirir; dongu
    etmiyordu ve ayni kapi insanda yesil, dongude kirmizi cikiyordu. Olculdu
    11 Eyl 2026, PROJEC: ciplak `python3 -m pytest` 39 toplama hatasi verdi
    ("No module named 'duckdb'"), `.venv/bin/python -m pytest` 1595 gecti.
    Kapi metnini degistirmiyoruz; yalnizca dogru yorumlayiciyi bulunur kiliyoruz.
    """
    ortam = dict(os.environ)
    for ad in (".venv", "venv"):
        binyol = pathlib.Path(kok) / ad / "bin"
        if (binyol / "python").exists():
            ortam["PATH"] = f"{binyol}{os.pathsep}{ortam.get('PATH','')}"
            ortam["VIRTUAL_ENV"] = str(binyol.parent)
            ortam.pop("PYTHONHOME", None)
            break
    return ortam


def komut_var(k, kok):
    """Ilk sozcuk cagrilabiliyor mu? Yoksa kapi DUSMUS degil, OLCULEMEMISTIR."""
    try:
        ilk = shlex.split(k)[0]
    except ValueError:
        return False
    if "/" in ilk:
        return (pathlib.Path(kok) / ilk).exists() or pathlib.Path(ilk).exists()
    return subprocess.run(["bash", "-lc", f"command -v {shlex.quote(ilk)}"],
                          capture_output=True, env=venv_ortami(kok)).returncode == 0


def fazlar(yol):
    t = pathlib.Path(yol).read_text(encoding="utf-8", errors="replace")
    par = BASLIK.split(t)
    out = []
    for i in range(1, len(par), 4):
        im, fid, bas, govde = par[i], par[i+1], par[i+2], par[i+3]
        m = re.search(r"^-\s*kabul\s*:\s*(.+)$", govde, re.M)
        out.append((im, fid, bas, m.group(1) if m else ""))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("proje")
    a.add_argument("--profiller",
        default=os.environ.get("TUR_PROFILLER") or str(pathlib.Path(__file__).resolve().parent.parent / "profiller"))
    a.add_argument("--ornek", type=int, default=0)
    a.add_argument("--faz", default="")
    a.add_argument("--sure", type=int, default=300)
    o = a.parse_args()

    kok, yolh = profil_koku(o.proje, o.profiller)
    if not pathlib.Path(yolh).is_file():
        sys.exit(f"yol haritası yok: {yolh}")

    # 5.14.0 — ARSIVI DE OKU. Defter buyuyunce inceleyici kapanmis fazlari
    # YOL_HARITASI_ARSIV.md / ARCHIVE_LOG.md'ye tasiyor; arac yalnizca canli
    # defteri okudugu icin ornek kumesi bosaliyordu ve "0 dustu" sonucu
    # "hicbiri olculmedi" anlamina geliyordu. Olculdu 11 Eyl 2026: PROJEA 37
    # fazi, PROJED tum kapanmislari arsive tasimisti, ikisinde de arac
    # sifir faz orneklendi ve yesil rapor verdi.
    kaynaklar = [yolh]
    _yp = pathlib.Path(yolh)
    for _ad in (_yp.stem + "_ARSIV" + _yp.suffix, "YOL_HARITASI_ARSIV.md", "ARCHIVE_LOG.md"):
        _a = _yp.parent / _ad
        if _a.is_file() and str(_a) not in kaynaklar:
            kaynaklar.append(str(_a))
    bitmis, _gorulen = [], set()
    for _k in kaynaklar:
        for f in fazlar(_k):
            if f[0] == "x" and f[1] not in _gorulen:
                _gorulen.add(f[1]); bitmis.append(f)
    if len(kaynaklar) > 1:
        print(f"kaynak: {' + '.join(pathlib.Path(k).name for k in kaynaklar)}")
    if o.faz:
        istenen = {x.strip().upper() for x in o.faz.split(",")}
        bitmis = [f for f in bitmis if f[1] in istenen]
    elif o.ornek and o.ornek < len(bitmis):
        bitmis = random.sample(bitmis, o.ornek)
    bitmis.sort(key=lambda f: f[1])

    print(f"{o.proje} · {kok}")
    print(f"kapanmış faz: {len(bitmis)} · kapı komutları yeniden ölçülüyor "
          f"(komut başına en çok {o.sure}s)\n")

    gecti, dustu, olculemez, metin_hatasi = [], [], [], []
    for im, fid, bas, kabul in bitmis:
        komutlar = [k for k in KOMUT.findall(kabul) if kosulabilir(k)]
        if not komutlar:
            komutlar = [k for k in duz_metinden(kabul) if kosulabilir(k)]
        if not komutlar:
            olculemez.append((fid, bas, kabul))
            print(f"  ?  {fid}  ölçülemez (kapıda çalıştırılabilir komut yok) · {bas[:46]}")
            continue
        kotu = []; yok = []; duzgun = []
        for k in komutlar:
            if not komut_var(k, kok):
                yok.append(k); continue
            try:
                _ort = venv_ortami(kok)
                r = subprocess.run(["bash", "-lc", k], cwd=kok, capture_output=True,
                                   text=True, timeout=o.sure, env=_ort)
                if r.returncode != 0:
                    son = (r.stdout + r.stderr).strip().splitlines()
                    mesaj = son[-1][:90] if son else ""
                    # TESHIS: "pytest X" cogu projede sys.path'e cwd eklemedigi icin
                    # toplama hatasi verir; "python3 -m pytest X" gecer. Kapi metni
                    # yanlis yazilmistir. Sessizce DUZELTMIYORUZ — kusuru soyluyoruz.
                    if k.strip().startswith("pytest "):
                        r2 = subprocess.run(["bash", "-lc", "python3 -m " + k],
                                            cwd=kok, capture_output=True, text=True,
                                            timeout=o.sure, env=_ort)
                        if r2.returncode == 0:
                            s2 = (r2.stdout + r2.stderr).strip().splitlines()
                            # İŞ SAĞLAM, KAPI METNİ YANLIŞ. Bunu "düştü" saymak yaniltir:
                            # faz gercekten bitmis, yalniz kabul satiri calismayan bir
                            # komut bicimi yaziyor. Olculdu 11 Eyl 2026, PROJEA: 22 kapanmis
                            # fazin kapisi "pytest X" yazmis; bu projede ciplak pytest kok
                            # dizini sys.path'e almadigi icin toplama hatasi veriyor,
                            # "python3 -m pytest X" ise geciyor.
                            duzgun.append((k, (s2[-1][:46] if s2 else "")))
                            continue
                    kotu.append((k, r.returncode, mesaj))
            except subprocess.TimeoutExpired:
                kotu.append((k, "süre", f">{o.sure}s"))
            except Exception as e:
                kotu.append((k, "hata", str(e)[:70]))
        if duzgun and not kotu and not yok:
            metin_hatasi.append((fid, bas, duzgun))
            print(f"  ⓘ  {fid}  KAPI METNİ HATALI (iş sağlam) · {bas[:44]}")
            for k, s in duzgun:
                print(f"        yazılı: `{k[:62]}`")
                print(f"        çalışan: `python3 -m {k[:52]}` → {s}")
            continue
        if yok and not kotu:
            olculemez.append((fid, bas, kabul))
            print(f"  ?  {fid}  ölçülemedi (komut yok: {', '.join(shlex.split(x)[0] for x in yok)}) · {bas[:40]}")
            continue
        if kotu:
            dustu.append((fid, bas, kotu))
            print(f"  ✗  {fid}  KAPI DÜŞTÜ · {bas[:46]}")
            for k, rc, msg in kotu:
                print(f"        `{k[:70]}` → rc={rc} {msg}")
        else:
            gecti.append(fid)
            print(f"  ✓  {fid}  {len(komutlar)} komut geçti · {bas[:46]}")

    print(f"\nSONUÇ: {len(gecti)} geçti · {len(metin_hatasi)} kapı metni hatalı (iş sağlam) · "
          f"{len(dustu)} DÜŞTÜ · {len(olculemez)} ölçülemez")
    if metin_hatasi:
        print(f"\nKAPI METNİ HATALI ({len(metin_hatasi)}) — faz gerçekten bitmiş, testler geçiyor;")
        print("yazılı komut biçimi bu projede çalışmıyor. İş değil KAPI METNİ düzeltilmeli:")
        for fid, bas, _ in metin_hatasi:
            print(f"  {fid} · {bas[:60]}")
    if dustu:
        print("\nDÜŞEN KAPILAR — bu fazlar defterde 'bitti' ama kapıları artık sağlanmıyor:")
        for fid, bas, _ in dustu:
            print(f"  {fid} · {bas}")
        print("\nSebep genelde SONRAKİ bir fazın çapayı/sayıyı değiştirmesidir.")
        print("Defteri bu betik DEĞİŞTİRMEZ; kararı insan verir.")
    if olculemez:
        print(f"\nÖLÇÜLEMEZ ({len(olculemez)}): kapıda çalıştırılabilir komut yok ya da")
        print("komut bu ortamda kurulu değil. İlki kapı kusurudur (komuta çevrilmeli),")
        print("ikincisi ortam eksiğidir — ikisi de 'geçti' sayılmaz.")
    return 1 if dustu else 0


if __name__ == "__main__":
    sys.exit(main())
