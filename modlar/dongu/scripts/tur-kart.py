#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tur-kart.py — projeye "bu proje nasıl sürdürülür" kartı yazar.

NİÇİN VAR: yol haritası, profil ve komutlar skill'in içinde yaşıyordu; PROJENİN
İÇİNDE bunlardan söz eden hiçbir şey yoktu. Yeni bir sohbet açan (ya da yeni bir
ajan) projeye bakıp ne yol haritasını, ne güncelleme usulünü, ne de hangi komutu
çalıştıracağını görebiliyordu. `ACIK_SORUNLAR.md`'ye sabitlenen ⚑ talimat yalnız
O KOŞUYA aittir ve her koşuda değişir; kalıcı usul değildir.

Bu betik proje köküne `TUR_KARTI.md` yazar ve varsa CLAUDE.md / AGENTS.md /
GEMINI.md dosyalarının tepesine ona işaret eden damgalı bir blok koyar.
Kart üretilmiş bilgidir: yeniden çalıştırmak günceller, elle düzenlenmez.

    tur-kart.py --proje PROJEA
    tur-kart.py --proje PROJEA --uygula
    tur-kart.py --hepsi --uygula
"""
import argparse
import datetime
import os
import pathlib
import re
import subprocess
import sys

BAS = "<!-- tur:kart BASLANGIC -->"
SON = "<!-- tur:kart SON -->"
SKILL = pathlib.Path(__file__).resolve().parent.parent
YH = SKILL / "scripts" / "yol-haritasi.py"


def profil_oku(ad, profiller):
    p = pathlib.Path(profiller) / f"{ad}.env"
    if not p.is_file():
        sys.exit(f"profil yok: {p}")
    alanlar = ["TUR_PROJE", "TUR_FAZ", "TUR_KOK", "TUR_IZINLI_YOLLAR", "TUR_MOD",
               "TUR_YOL_HARITASI", "TUR_UYGULAYICI_MODEL", "TUR_UYGULAYICI_RUNNER",
               "TUR_INCELEYICI_RUNNER", "TUR_INCELEYICI_MODEL", "TUR_INCELEYICI_MODEL_CLAUDE",
               "TUR_MAX", "TUR_ETKIN", "TUR_COMMIT"]
    kod = '. "$1"; tur_profil_yukle "$2" || exit 2; '
    # DIKKAT: f-string icinde %% kacisi YOKTUR; "%%s" literal "%s" olarak gider
    # ve printf her degeri "%s" diye basar (olculdu: butun alanlar bos dondu).
    kod += "; ".join('printf "%s\\n" "${' + a + ':-}"' for a in alanlar)
    r = subprocess.run(["bash", "-c", kod, "profil", str(SKILL / "scripts/profil-yukle.sh"), str(p)], capture_output=True, text=True)
    if r.stderr: print(r.stderr, end="", file=sys.stderr)
    if r.returncode: raise SystemExit(2)
    out = r.stdout.splitlines()
    d = dict(zip(alanlar, out + [""] * len(alanlar)))
    ev = os.path.expanduser("~")
    for k in ("TUR_KOK", "TUR_YOL_HARITASI"):
        d[k] = d[k].replace("$HOME", ev)
    return d


def harita_durumu(yol):
    if not yol or not pathlib.Path(yol).is_file():
        return None
    r = subprocess.run([str(YH), "--dosya", yol, "durum"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    satirlar = [s.strip() for s in r.stdout.splitlines() if s.strip()]
    ozet = next((s for s in satirlar if s.startswith("bitti:")), "")
    sira = next((s for s in satirlar if s.startswith("sıradaki")), "")
    return ozet, sira


def kart_metni(ad, d, kok):
    proje = d["TUR_PROJE"] or ad
    yolh = d["TUR_YOL_HARITASI"] or str(kok / "YOL_HARITASI.md")
    yolh_p = pathlib.Path(yolh)
    goreli = os.path.relpath(yolh, kok) if str(yolh_p).startswith(str(kok)) else yolh
    durum = harita_durumu(yolh)
    ev = os.path.expanduser("~")

    if durum:
        ozet, sira = durum
        harita_blok = (
            f"**Yol haritası:** `{goreli}`\n\n"
            f"Şu an: {ozet}\n\n"
            f"{sira}\n"
        )
        komut_blok = (
            f"```bash\n"
            f"divan dongu yol {ad}          # defteri oku, nerede kaldığını gör\n"
            f"divan dongu faz {ad} 4        # sıradaki 4 fazı kapat, sonra dur\n"
            f"divan dongu tani {ad}         # sağlık denetimi\n"
            f"```\n"
        )
    else:
        harita_blok = (
            "**Yol haritası:** yok.\n\n"
            "Bu proje henüz faz defteri kullanmıyor; turlar tek tek yürüyor.\n"
            "Kurmak için skill'deki hazır promptu bir plancı ajana ver:\n"
            f"`{SKILL}/resources/yol_haritasi_uretim_promptu.md`\n".replace(ev, "~")
        )
        komut_blok = (
            f"```bash\n"
            f"divan dongu baslat {ad} 3     # 3 tur koştur\n"
            f"divan dongu tani {ad}         # sağlık denetimi\n"
            f"```\n"
        )

    inc = pathlib.Path(d["TUR_INCELEYICI_RUNNER"]).name or "openclaw.sh"
    uyg = pathlib.Path(d["TUR_UYGULAYICI_RUNNER"]).name or "claude.sh"

    return f"""# {proje} — Tur Kartı

> Bu dosya **üretilmiştir**, elle düzenleme. Güncellemek için: `divan dongu kart {ad} --uygula`
> Üretildi: {datetime.date.today().isoformat()} · tur {(SKILL / 'VERSION').read_text().strip()}

Bu proje **tur döngüsü** ile sürdürülüyor. İş turlara bölünür; bir ajan işi yapar,
başka bir ajan raporu doğrulayıp sıradaki turun promptunu yazar. İkisi sohbet
üzerinden değil, bu dizindeki dosyalar üzerinden konuşur.

## Nerede ne var

| | |
|---|---|
| Çalışma dizini | `{str(kok).replace(ev, '~')}` |
| Profil | `{SKILL}/profiller/{ad}.env` |
| Sıradaki tur promptu | `prompts/ACTIVE_TURN.md` |
| Son rapor | `reports/ACTIVE_REPORT.md` |
| Yaşayan durum | `CURRENT_STATE.md` |
| Açık sorunlar | `ACIK_SORUNLAR.md` |
| Dokunulabilir yollar | `{d['TUR_IZINLI_YOLLAR']}` |
| Uygulayıcı · İnceleyici | `{uyg}` · `{inc}` |

{harita_blok}
## Yeni bir sohbet açtığında ne diyeceksin

**1) Otomatik devam ettirmek için** — terminalde, sohbete değil:

{komut_blok}
**2) Elle bir tur yürütmek için** — herhangi bir ajana (Claude, Codex, ChatGPT,
Gemini, OpenCode) şunu yapıştır:

> `{SKILL}/SKILL.md` dosyasını oku. Ben `{proje}` projesindeyim.
> `prompts/ACTIVE_TURN.md` sıradaki turun promptu — onu yürüt, raporunu
> `reports/` altına yaz.

**3) Turu inceletip sıradaki promptu ürettirmek için** — **taze bir sohbette**:

> `{SKILL}/SKILL.md` dosyasını oku. Son rapor `reports/ACTIVE_REPORT.md`
> dosyasına yazıldı. `CURRENT_STATE.md`'yi güncelle, `ACIK_SORUNLAR.md`'yi taşı ve
> sıradaki turun promptunu hem adlandırılmış dosyaya hem `prompts/ACTIVE_TURN.md`'ye yaz.

Her tur için **taze sohbet** aç. Hafıza sohbette değil bu dosyalarda durur.

## Yol haritası nasıl güncellenir

Defter iki yazarlıdır; ikisi de aynı dosyaya yazar, bu yüzden süreç kesilmez.

| Kim | Ne zaman | Nasıl |
|---|---|---|
| Döngü | her turun sonunda | inceleyici `.tur-faz-sonuc` dosyasına tek satır karar yazar (`F03 bitti · kanıt`), tiki **betik** atar |
| Sen | bir fazı kendin bitirdiğinde | `divan dongu harita {ad} isaretle F03 --kanit "128 passed"` |
| Sen | yarım bıraktığında | `divan dongu harita {ad} not F03 "fixture hazır, ayrıştırıcı kaldı"` |
| Sen | faz eklemek/çıkarmak | dosyayı elle düzenle, sonra `divan dongu harita {ad} dogrula` |

⚠️ Ajan bu dosyayı **elle düzenlemez**. İmleri ve kanıt satırlarını betik yazar;
elle yazılan tik kanıtsız kalır ve defterin güvenilirliğini bitirir.

## Değişmez kurallar

- `main` / `master` üzerinde gözetimsiz döngü koşmaz.
- `{d['TUR_IZINLI_YOLLAR']}` dışına dokunulmaz, `git add -A` kullanılmaz.
- Deploy yok, `origin`'e push yok — bunlar insan kararıdır.
- `Bilincli-Silme:` / `Kapi-Degisikligi:` satırını ajan **yazmaz** (insan kararı; gözetimsiz
  koşuda geçersizdir, döngüyü durdurur). Kapı (ezilme · bağsız · kilit) commit'i durdurursa
  kapıyı değil kodu düzelt; `--no-verify` yok; bağsız borç listesine satır ekleme.
- Yeni modül, onu çağıran uç/iş/menü ile AYNI commit'te gelir.
- Durdurmak için: `divan dongu dur {ad}` (koşan tur biter, yenisi başlamaz).
- Kapı döngüyü durdurduysa (`.tur-KAPI-DUR`): `divan dongu kapi beyanlar {ad}` · kararı insan verir.

## Bir şey ters giderse

```bash
divan dongu tani {ad}          # neyin bozuk olduğunu ve düzeltme komutunu yazar
divan dongu devral {ad}        # işaretçi hizasızsa hizalar ve durur
```
"""


HEDEF_FAZ = 30


def brief_metni(ad, d, kok):
    """Yeni bir sohbete YAPISTIRILACAK acilis metni.

    Kart projede durur ve referanstir; bu metin tek seferlik bir GOREV bildirimidir:
    ajanin bu oturumda ne yapacagini soyler. Projenin o anki durumuna gore degisir —
    defter eksikse once defteri tamamlatir.
    """
    proje = d["TUR_PROJE"] or ad
    yolh = d["TUR_YOL_HARITASI"] or str(kok / "YOL_HARITASI.md")
    yp = pathlib.Path(yolh)
    goreli = os.path.relpath(yolh, kok) if str(yp).startswith(str(kok)) else yolh
    ev = os.path.expanduser("~")

    toplam = 0
    if yp.is_file():
        r = subprocess.run([str(YH), "--dosya", yolh, "durum"], capture_output=True, text=True)
        for s in r.stdout.splitlines():
            if s.strip().startswith("bitti:"):
                for par in s.strip().split("·"):
                    k, _, v = par.partition(":")
                    toplam += int(v.strip() or 0)
    eksik = max(0, HEDEF_FAZ - toplam)

    bas = (
        "Ben `" + proje + "` projesindeyim. Bu proje **tur döngüsü** ile sürdürülüyor.\n"
        "Önce şu iki dosyayı oku, ikisi de bağlayıcıdır:\n\n"
        "1. `TUR_KARTI.md` — bu projenin nasıl sürdürüldüğü, yol haritasının yeri,\n"
        "   defterin nasıl güncellendiği\n"
        f"2. `{SKILL}/SKILL.md` — sistemin kılavuzu\n")

    if not yp.is_file():
        gorev = (
            "\n## Bu oturumdaki görevin\n\n"
            "Bu projenin **yol haritası yok**. Onu kuracaksın: `" + goreli + "`\n\n"
            f"`{SKILL}/resources/yol_haritasi_uretim_promptu.md` dosyasını oku ve\n"
            "içindeki kurallara birebir uyarak **" + str(HEDEF_FAZ) + " faz** üret.\n")
    elif eksik:
        gorev = (
            "\n## Bu oturumdaki görevin\n\n"
            "Yol haritası `" + goreli + "` içinde ve şu an **" + str(toplam) + " faz** var;\n"
            "hedef **" + str(HEDEF_FAZ) + "**. Eksik **" + str(eksik) + " fazı** üreteceksin.\n\n"
            f"`{SKILL}/resources/yol_haritasi_uretim_promptu.md` dosyasını oku ve\n"
            "içindeki kurallara birebir uy. Mevcut fazlara DOKUNMA; yeni fazları sona ekle,\n"
            "kimlikler kaldığı yerden devam etsin.\n")
    else:
        gorev = (
            "\n## Bu oturumdaki görevin\n\n"
            "Yol haritası tam (" + str(toplam) + " faz). Sıradaki turu yürüteceksin:\n"
            "`prompts/ACTIVE_TURN.md` bu turun promptudur — uygula, raporunu `reports/` altına yaz.\n")

    # ── Bu projeye ozgu kusurlar ────────────────────────────────────────
    # Brief yalniz "kac faz uret" derse proje kusurlari kapanmadan kalir.
    # Kusurlari ikiye ayir: ajanin dosyayla kapatabilecegi vs senin
    # terminalde/git'te kapatacagin. Ajana yapamayacagi isi verme.
    OLCUM = re.compile(r"\d|pytest|npm|node|ruff|exit 0|passed|==|≥|<|>")
    olcusuz = []
    if yp.is_file():
        try:
            import importlib.util as _iu
            _s = _iu.spec_from_file_location("_yh", str(YH))
            _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m)
            h = _m.Harita(yolh)
            olcusuz = [f.fid for f in h.fazlar
                       if f.uygun and not OLCUM.search(f.meta.get("kabul", ""))]
        except Exception:
            pass

    dr = subprocess.run([str(SKILL / "scripts" / "tur-doktor.sh"), ad],
                        capture_output=True, text=True).stdout
    bulgular = [s.strip()[2:].strip() for s in dr.splitlines()
                if s.startswith("  ✗ ") or s.startswith("  ⚠ ")]
    SENIN = ("işaretçi", "anahtar", "dizin yok", "KİLİT", "köprü dizinleri",
             "dal", "detached", "kart")
    senin = [b for b in bulgular if any(k in b for k in SENIN)]
    ajanin = [b for b in bulgular if b not in senin]

    kusur = ""
    if olcusuz or ajanin:
        kusur = "\n## Önce şu kusurları kapat (görevden önce)\n\n"
        if olcusuz:
            kusur += (
                "- **Ölçülemeyen kabul kapıları: " + ", ".join(olcusuz) + "**. Bu fazların\n"
                "  `- kabul:` satırı döngünün doğrulayamayacağı ifadeler taşıyor. Her birini\n"
                "  çalıştırılabilir bir ölçüme çevir (komut + beklenen sayı). Fazın kapsamını\n"
                "  DEĞİŞTİRME, yalnız kapısını ölçülebilir yap.\n")
        for b in ajanin:
            kusur += "- " + b.split(": ", 1)[-1].replace("\n", " ") + "\n"

    benim = ""
    if senin:
        benim = ("\n## Bunlar sende — ajan yapamaz\n\n"
                 + "".join("- " + b + "\n" for b in senin))

    kural = (
        "\n## Uyacağın kurallar\n\n"
        "- Her fazın `- kabul:` satırı **ölçülebilir** olmak zorunda: \"pytest -q ≥120 passed\"\n"
        "  gibi. \"Çalışıyor\", \"iyileşti\", \"tutarlı\" kapı değildir; döngü onu doğrulayamaz\n"
        "  ve faz sonsuza kadar açık kalır.\n"
        "- Bir faz **tek oturumdur**: 20-30 dakika, en fazla 1-2 dosya, en fazla 3 atomik iş.\n"
        "  Büyük görüneni ikiye böl.\n"
        "- **Kanıtsız faz yazma.** Her faz projede bir şeye dayanmalı: açık borç maddesi, TODO,\n"
        "  düşen test, kapatılmamış kapı. Sayıyı doldurmak için iş uydurma — gözetimsiz\n"
        "  döngüde uydurma faz gerçek kod olarak yazılır.\n"
        "- Dış bağımlılık (API anahtarı, erişim, onay) `- kabul:` içine değil **ÖN KOŞUL**\n"
        "  satırına yazılır; öyle bir faz engellenirse koşu durmaz, sıradakine geçer.\n"
        "- `" + goreli + "` dosyasının durum imlerini **elle değiştirme**; tikleri betik atar.\n"
        "- Mevcut mimariyi bozan bir iş görürsen faz yazma; dosyanın sonuna\n"
        "  \"## Kullanıcı Kararı Bekleyenler\" başlığı açıp oraya yaz.\n"
        "\nBitince şunu çalıştır ve çıktısını bana göster:\n\n"
        "    "+str(SKILL / "scripts/yol-haritasi.py")+" --dosya " + yolh + " dogrula\n"
    )
    # Ev dizini KISALTMASI metnin tamamina uygulanir; yalniz kural blogunda
    # yapilinca gorev satirindaki tam yol uzun uzun goruntuleniyordu.
    sonra = (
        "\n## Bu oturum bittikten sonra (bunlar bende, sen yapma)\n\n"
        "1. `divan dongu tani " + ad + "` — denetim temiz mi\n"
        "2. `divan dongu faz " + ad + " 1` — TEK faz deneme koşusu, çıktıyı oku\n"
        "3. Temizse `divan dongu faz " + ad + " 4` gibi gerçek koşu\n\n"
        "Döngü fazları kapatır; `main`'e birleştirme, `origin`'e push ve deploy\n"
        "döngünün DIŞINDADIR ve insan kararıdır. Sen bunları önerme, yapma.\n")
    return (bas + kusur + gorev + kural + benim + sonra).replace(ev, "~")


def isaret_blogu(ad, kok):
    return (f"{BAS}\n"
            f"> **Bu proje tur döngüsü ile sürdürülüyor.** Nasıl devam edileceği, yol\n"
            f"> haritasının yeri ve güncelleme usulü `TUR_KARTI.md` dosyasında yazılıdır.\n"
            f"> Bir tur yürütmeden ya da yol haritasına dokunmadan önce onu oku.\n"
            f"> Kart üretilmiştir; güncellemek için `divan dongu kart {ad} --uygula`.\n"
            f"{SON}\n\n")


def blogu_yerlestir(yol: pathlib.Path, blok: str):
    metin = yol.read_text(encoding="utf-8") if yol.is_file() else ""
    temiz = re.sub(re.escape(BAS) + r".*?" + re.escape(SON) + r"\n*", "", metin, flags=re.S)
    yeni = blok + temiz.lstrip()
    if yeni == metin:
        return False
    yol.write_text(yeni, encoding="utf-8")
    return True


def bir_proje(ad, profiller, uygula):
    d = profil_oku(ad, profiller)
    kok = pathlib.Path(d["TUR_KOK"])
    if not kok.is_dir():
        print(f"  {ad}: dizin yok, atlandı")
        return 0
    kart = kok / "TUR_KARTI.md"
    metin = kart_metni(ad, d, kok)
    if not uygula:
        var = "güncellenecek" if kart.is_file() else "oluşturulacak"
        hedefler = [f.name for f in (kok / "CLAUDE.md", kok / "AGENTS.md", kok / "GEMINI.md")
                    if f.is_file()]
        print(f"  {ad}: TUR_KARTI.md {var} ({len(metin)} B)"
              + (f" · işaret: {', '.join(hedefler)}" if hedefler else " · işaret verilecek dosya yok"))
        return 0
    kart.write_text(metin, encoding="utf-8")
    yazilan = ["TUR_KARTI.md"]
    for f in (kok / "CLAUDE.md", kok / "AGENTS.md", kok / "GEMINI.md"):
        if f.is_file() and blogu_yerlestir(f, isaret_blogu(ad, kok)):
            yazilan.append(f.name)
    print(f"  {ad}: {' · '.join(yazilan)}")
    return 0


def brief(ad, profiller):
    d = profil_oku(ad, profiller)
    kok = pathlib.Path(d["TUR_KOK"])
    if not kok.is_dir():
        sys.exit(f"{ad}: dizin yok")
    print(brief_metni(ad, d, kok))
    return 0


def main():
    a = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--proje")
    g.add_argument("--hepsi", action="store_true", help="kurulu bütün projeler")
    a.add_argument("--profiller", default=os.environ.get("TUR_PROFILLER") or str(SKILL / "profiller"))
    a.add_argument("--uygula", action="store_true", help="gerçekten yaz (varsayılan: kuru çalışma)")
    a.add_argument("--brief", action="store_true",
                   help="yeni sohbete yapistirilacak acilis metnini yaz")
    o = a.parse_args()

    if o.brief:
        return brief(o.proje, o.profiller)

    adlar = ([p.stem for p in sorted(pathlib.Path(o.profiller).glob("*.env"))]
             if o.hepsi else [o.proje])
    print("tur kartı" + ("" if o.uygula else " — KURU ÇALIŞMA (yazmak için --uygula)"))
    for ad in adlar:
        bir_proje(ad, o.profiller, o.uygula)
    return 0


if __name__ == "__main__":
    sys.exit(main())
