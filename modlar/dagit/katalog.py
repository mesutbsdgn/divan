#!/usr/bin/env python3
"""Hedef ve model kataloğu: tek okuyucu. Kaynaklar yan yana durur ve birbirini tamamlar:
  references/yonlendirme-kurallari.json  YÖNLENDİRME: hangi hedef hangi modele/yola gider, iş türü → aday sırası
  references/modeller.json              MODEL GERÇEKLERİ: aile, fiyat, eforlar, güçlü yönler, askeri içerik izni

Bu modül ikisini birleştirir; icerik_sinifi.py izinli hedefleri BURADAN türetir (elle ikinci liste yok), `divan hedefler`
tabloyu, `divan maliyet` fiyat hesabını buradan üretir. Tutarlılık testleri (tests/test_katalog.py) üç kaynağı
(JSON'lar + dagit.sh) birbiriyle karşılaştırır.

Kullanım:
  katalog.py hedefler [--md]                         model ve iş türü tabloları
  katalog.py maliyet [--gun N] [--hedef H]           kayit.tsv'den API eşdeğeri maliyet (yalnız istendiğinde)
  katalog.py maliyet --tahmin GIRDI CIKTI            aynı iş için modellerin tahmini maliyeti (jeton sayıları)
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
    satirlar = ["| Model | Aile | Fiyat $/1M (girdi / çıktı) | Askeri içerik | dagit hedefi | Güçlü yönler | Sınır |",
                "|---|---|---|---|---|---|---|"]
    for key, m in kat["modeller"].items():
        if m.get("durum") == "emekli":
            continue
        satirlar.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            m["ad"], m["aile"], _fiyat_metni(m["fiyat"]), "✅" if m["aile"] in izinli else "⛔",
            ", ".join(f"`{h}`" for h in hedefler.get(key, [])) or "—", "; ".join(m.get("gucler", [])) or "—", m.get("sinir", "—")))
    model_tablosu = "\n".join(satirlar)

    isler = ["| İş türü | Önce | Sonra | Yedek | Salt okunur |", "|---|---|---|---|---|"]
    for it in is_turleri():
        ad = [a["hedef"] for a in it["adaylar"]]
        isler.append("| {} | {} | {} | {} | {} |".format(it["kimlik"], f"`{ad[0]}`" if ad else "—",
                     ", ".join(f"`{a}`" for a in ad[1:]) or "—", ", ".join(f"`{y}`" for y in it.get("yedek_zinciri", [])) or "—",
                     "evet" if it["salt_okunur"] else "hayır"))
    return model_tablosu, "\n".join(isler)


def hedefler_md():
    mt, it = tablolar()
    return f"""# Görev–model tablosu

> `divan hedefler --md` ile ÜRETİLİR; elle düzenleme. Kaynak: `yonlendirme-kurallari.json` (yönlendirme) + `modeller.json` (model gerçekleri).
> Fiyat işaretleri: boş = üretici belgesi · ᵃ = abonelik/kota (API eşdeğeri, marjinal ücret yok) · ? = üçüncü taraf, doğrulanmadı · ~ = tahmin · — = bilinmiyor.
> Askeri/mevzuat içerik yalnız ✅ ailelerde (Claude, GPT, Gemini) işlenir; ⛔ olanlara gönderilmez (rc=67).

## Modeller

{mt}

## İş türüne göre aday sırası

{it}

## Karar kuralları
- Üst katmana yalnız alttaki yetmezse çık: hacimli/ucuz iş (DeepSeek, Qwen, Haiku) çizelgeyle değişmez.
- Haiku 5.5: kısa, yüksek hacimli iş (özet, sınıflandırma, SQL, hızlı web taraması, alt-ajan keşfi). Zor çok adımlı kod, mimari ve ince hata ayıklama için değil.
- Gemini 4: kota Google hesabındandır (Claude/GPT/Alibaba'dan ayrı). Carbon iş akışı otomasyonunda, Neon genel varsayılan, Hydrogen ucuz hacim; Argon bu makinede yok.
- Devredilen çıktı iddiadır: `git diff` ve testle doğrula.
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
        print(f"Tahmin: {_say(girdi)} girdi + {_say(cikti)} çıktı jetonu (API eşdeğeri, USD)")
        for c, ad, d in sorted(satir):
            print(f"  {c:8.4f}  {ad}" + ("  (abonelik: gerçek ücret yok)" if d == "abonelik" else ""))
        return 0
    gun = int(argv[argv.index("--gun") + 1]) if "--gun" in argv else 30
    hedef = argv[argv.index("--hedef") + 1] if "--hedef" in argv else None
    kayit = _durum_kok() / "dagit" / "kayit.tsv"
    if not kayit.is_file():
        print("kayıt yok: " + str(kayit)); return 0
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
    print(f"Son {gun} gün · API eşdeğeri tahmin (kayit.tsv; abonelik/kota işlerinde gerçek ücret yoktur)")
    aboneli = {k for k, m in kat["modeller"].items() if m["fiyat"].get("durum") == "abonelik"}
    adlar_abone = {kat["modeller"][k]["ad"] for k in aboneli}
    genel = abone = 0.0
    for etiket, (gi, ci, usd, n) in sorted(toplam.items(), key=lambda x: -x[1][2]):
        if usd == 0 and not gi and not ci:
            continue
        not_ = f"  ({fiyatsiz[etiket]} kayıt fiyatsız)" if fiyatsiz.get(etiket) else ""
        isaret = "ᵃ" if etiket in adlar_abone else " "
        print(f"  {usd:9.2f} $ {isaret} {n:4d} iş  {_say(gi):>14} gir  {_say(ci):>12} çık  {etiket}{not_}")
        genel += usd
        abone += usd if etiket in adlar_abone else 0
    print(f"  {genel:9.2f} $    TOPLAM eşdeğer · bunun {abone:.2f} $'ı abonelik/kota kapsamında (ᵃ: gerçek ücret yok), "
          f"{genel - abone:.2f} $'ı API fiyatıyla ölçülebilir")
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
