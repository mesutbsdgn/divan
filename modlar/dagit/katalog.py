#!/usr/bin/env python3
"""Target and model catalog: one reader. Two sources complement each other:
  references/yonlendirme-kurallari.json  ROUTING: which target goes to which model/path; job type -> candidate order
  references/modeller.json              MODEL FACTS: family, price, efforts, strengths, military-content permission

This module merges both; icerik_sinifi.py derives the allowed targets FROM HERE (no hand-kept second list), `divan hedefler`
renders the table and `divan maliyet` the cost from here. Consistency tests (tests/test_katalog.py) compare the three sources
(the JSONs + dagit.sh) with each other.

Kullanım:
  katalog.py hedefler [--md]                         model and job-type tables
  katalog.py maliyet [--gun N] [--hedef H]           API-equivalent cost from kayit.tsv (only on request)
  katalog.py maliyet --tahmin GIRDI CIKTI            estimated cost of the same job per model (token counts)
"""
import json
import os
import pathlib
import re
import sys
from collections import defaultdict

REF = pathlib.Path(__file__).resolve().parent / "references"
EFOR_EKI = re.compile(r"-(low|medium|high|xhigh)$")


def _yukle(ad):
    return json.loads((REF / ad).read_text(encoding="utf-8"))


def kurallar():
    return _yukle("yonlendirme-kurallari.json")


def modeller():
    return _yukle("modeller.json")


def model_coz(ad, kat=None):
    """Hedefin/kaydın model adını katalog anahtarına çevirir; bulunamazsa None.
    'qwen-token-plan/deepseek-v4.1-flash' → deepseek-v4.1-flash; 'gemini-4-neon-high' → gemini-4-neon."""
    kat = kat or modeller()
    ad = (ad or "").strip()
    if ad in kat["modeller"]:
        return ad
    if ad in kat["model_takma_adlari"]:
        return kat["model_takma_adlari"][ad]
    temiz = EFOR_EKI.sub("", ad)
    if temiz in kat["modeller"]:
        return temiz
    kisa = temiz.split("/", 1)[-1]
    if kisa in kat["modeller"]:
        return kisa
    return None


def aile(model_adi, kat=None):
    kat = kat or modeller()
    k = model_coz(model_adi, kat)
    return kat["modeller"][k]["aile"] if k else None


def is_turleri():
    """Paylaşılan kuraldaki iş türleri + Divan'a özgü Gemini adayları (modeller.json: ek_is_adaylari / ek_is_turleri).
    Gemini adayları paylaşılan JSON'a girmez: CockpitLLM uygulaması Antigravity çalıştıramaz."""
    kur, kat = kurallar(), modeller()
    ek = kat.get("ek_is_adaylari", {})
    sonuc = []
    for it in kur["is_turleri"]:
        yeni = dict(it); yeni["adaylar"] = list(it["adaylar"]) + ek.get(it["kimlik"], [])
        sonuc.append(yeni)
    for it in kat.get("ek_is_turleri", []):
        sonuc.append(dict(it, kaynak="modeller.json"))
    return sonuc


def hedef_modelleri(hedef_kaydi):
    """Kural kaydındaki model alanı 'a | b' olabilir (oto-kod); her biri ayrı çözülür. Çözülemeyen -> None öğesi."""
    return [model_coz(p.strip()) for p in re.split(r"\s*\|\s*", hedef_kaydi.get("model", ""))]


def askeri_izinli_hedefler():
    """Askeri/mevzuat içeriğe AÇIK dagit hedefleri: yalnız modeli claude/gpt/gemini ailesinde olanlar (hepsi çözülmeli)."""
    kat, kur = modeller(), kurallar()
    izinli = set(kat["askeri_izinli_aileler"])
    sonuc = set()
    for ad, k in kur["hedefler"].items():
        if k.get("tur") != "dagit":
            continue
        ms = hedef_modelleri(k)
        if ms and all(m and kat["modeller"][m]["aile"] in izinli for m in ms):
            sonuc.add(ad)
    return sonuc


def fiyat_hesapla(model_adi, girdi, cikti, kat=None):
    """USD (API eşdeğeri) ya da None (fiyat bilinmiyor). Girdi/çıktı jeton sayısı."""
    kat = kat or modeller()
    k = model_coz(model_adi, kat)
    if not k:
        return None
    f = kat["modeller"][k]["fiyat"]
    if f.get("girdi") is None or f.get("cikti") is None:
        return None
    return (girdi * f["girdi"] + cikti * f["cikti"]) / 1_000_000


# --------------------------------------------------------------------------- tablolar
def _fiyat_metni(f):
    if f.get("girdi") is None:
        return "—"
    s = f"{f['girdi']:g} / {f['cikti']:g}" if f.get("cikti") is not None else f"{f['girdi']:g} / ?"
    isaret = {"belge": "", "abonelik": " ᵃ", "ucuncu-taraf": " ?", "tahmin": " ~"}.get(f.get("durum"), " ?")
    return s + isaret


def tablolar():
    kat, kur = modeller(), kurallar()
    hedefler = defaultdict(list)
    for ad, k in kur["hedefler"].items():
        if k.get("tur") != "dagit" or ad.endswith("-oku") or ad in ("oto-kod", "agy", "hydra"):
            continue
        for m in hedef_modelleri(k):
            if m:
                hedefler[m].append(ad)
    izinli = set(kat["askeri_izinli_aileler"])
    satirlar = ["| Model | Family | Price $/1M (in / out) | Military content | dagit target | Strengths | Limits |",
                "|---|---|---|---|---|---|---|"]
    for key, m in kat["modeller"].items():
        if m.get("durum") == "emekli":
            continue
        satirlar.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            m["ad"], m["aile"], _fiyat_metni(m["fiyat"]), "✅" if m["aile"] in izinli else "⛔",
            ", ".join(f"`{h}`" for h in hedefler.get(key, [])) or "—", "; ".join(m.get("gucler", [])) or "—", m.get("sinir", "—")))
    model_tablosu = "\n".join(satirlar)

    isler = ["| Job type | First | Then | Fallback | Read-only |", "|---|---|---|---|---|"]
    for it in is_turleri():
        ad = [a["hedef"] for a in it["adaylar"]]
        isler.append("| {} | {} | {} | {} | {} |".format(it["kimlik"], f"`{ad[0]}`" if ad else "—",
                     ", ".join(f"`{a}`" for a in ad[1:]) or "—", ", ".join(f"`{y}`" for y in it.get("yedek_zinciri", [])) or "—",
                     "yes" if it["salt_okunur"] else "no"))
    return model_tablosu, "\n".join(isler)


def hedefler_md():
    mt, it = tablolar()
    return f"""# Task-model table

> GENERATED by `divan hedefler --md`; do not edit by hand. Sources: `yonlendirme-kurallari.json` (routing) + `modeller.json` (model facts).
> Price marks: none = vendor documentation · ᵃ = subscription/quota (API-equivalent, no marginal charge) · ? = third party, unverified · ~ = estimate · — = unknown.
> Military/regulatory content is processed only by ✅ families (Claude, GPT, Gemini); it is never sent to ⛔ ones (rc=67).

## Models

{mt}

## Candidate order per job type

{it}

## Decision rules
- Climb to a higher tier only when the lower one is not enough: high-volume/cheap work (DeepSeek, Qwen, Haiku) is not changed by benchmark charts.
- Haiku 5.5: short, high-volume work (summaries, classification, SQL, quick web scans, sub-agent discovery). Not for hard multi-step coding, architecture or subtle debugging.
- Gemini 4: READ-ONLY by default (`*-oku`); writing targets need DAGIT_GEMINI_YAZMA=1 (the user approved writing for the ACB lanes on 10 Dec 2026, one job per lane in its own worktree; a per-task decision, not a default). Quota comes from a Google account (separate from Claude/GPT/Alibaba). Carbon for workflow automation, Neon is the general default, Hydrogen for cheap volume; Argon is absent on some machines.
- Delegated output is a claim: verify with `git diff` and tests.
"""


# --------------------------------------------------------------------------- maliyet
def _durum_kok():
    return pathlib.Path(os.environ.get("DIVAN_DURUM") or pathlib.Path.home() / ".local/state/divan")


def _say(n):
    return f"{n:,}".replace(",", ".")


def maliyet(argv):
    kat = modeller()
    if "--tahmin" in argv:
        i = argv.index("--tahmin")
        girdi, cikti = int(argv[i + 1]), int(argv[i + 2])
        satir = []
        for key, m in kat["modeller"].items():
            c = fiyat_hesapla(key, girdi, cikti, kat)
            if c is not None:
                satir.append((c, m["ad"], m["fiyat"].get("durum", "")))
        print(f"Estimate: {_say(girdi)} input + {_say(cikti)} output tokens (API-equivalent, USD)")
        for c, ad, d in sorted(satir):
            print(f"  {c:8.4f}  {ad}" + ("  (subscription: no real charge)" if d == "abonelik" else ""))
        return 0
    gun = int(argv[argv.index("--gun") + 1]) if "--gun" in argv else 30
    hedef = argv[argv.index("--hedef") + 1] if "--hedef" in argv else None
    kayit = _durum_kok() / "dagit" / "kayit.tsv"
    if not kayit.is_file():
        print("no records: " + str(kayit)); return 0
    import datetime
    sinir = datetime.datetime.now() - datetime.timedelta(days=gun)
    toplam = defaultdict(lambda: [0, 0, 0.0, 0])   # girdi, çıktı, usd, adet
    fiyatsiz = defaultdict(int)
    for i, s in enumerate(kayit.read_text(encoding="utf-8", errors="replace").splitlines()):
        a = s.split("\t")
        if i == 0 or len(a) < 8:
            continue
        try:
            t = datetime.datetime.strptime(a[0], "%Y-%m-%d %H:%M:%S")
            gi, ci = int(a[6] or 0), int(a[7] or 0)
        except ValueError:
            continue
        if t < sinir or (hedef and a[1] != hedef):
            continue
        k = model_coz(a[2], kat)
        etiket = kat["modeller"][k]["ad"] if k else a[2]
        c = fiyat_hesapla(a[2], gi, ci, kat)
        toplam[etiket][0] += gi; toplam[etiket][1] += ci; toplam[etiket][3] += 1
        if c is None:
            fiyatsiz[etiket] += 1
        else:
            toplam[etiket][2] += c
    print(f"Last {gun} days · API-equivalent estimate, an UPPER bound (kayit.tsv; input counts cache reads at full price; subscription/quota work has no real charge)")
    aboneli = {k for k, m in kat["modeller"].items() if m["fiyat"].get("durum") == "abonelik"}
    adlar_abone = {kat["modeller"][k]["ad"] for k in aboneli}
    genel = abone = 0.0
    for etiket, (gi, ci, usd, n) in sorted(toplam.items(), key=lambda x: -x[1][2]):
        if usd == 0 and not gi and not ci:
            continue
        not_ = f"  ({fiyatsiz[etiket]} records without price)" if fiyatsiz.get(etiket) else ""
        isaret = "ᵃ" if etiket in adlar_abone else " "
        print(f"  {usd:9.2f} $ {isaret} {n:4d} jobs  {_say(gi):>14} in  {_say(ci):>12} out  {etiket}{not_}")
        genel += usd
        abone += usd if etiket in adlar_abone else 0
    print(f"  {genel:9.2f} $    TOTAL equivalent · {abone:.2f} $ of it under subscription/quota (ᵃ: no real charge), "
          f"{genel - abone:.2f} $ measurable at API prices")
    return 0


def main(argv):
    if not argv:
        print(__doc__); return 0
    if argv[0] == "hedefler":
        if "--md" in argv:
            print(hedefler_md(), end="")
        else:
            mt, it = tablolar()
            print(mt + "\n\n" + it)
        return 0
    if argv[0] == "maliyet":
        return maliyet(argv[1:])
    print(__doc__); return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
