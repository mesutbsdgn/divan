#!/usr/bin/env python3
"""TUR KAPI KİTİ — evrensel önleme kapıları (tur becerisi · kit sürümü aşağıda).

Kit + üretilmeden kopyalanan faz_kimlik.py, yalnız standart kütüphane, Python ≥ 3.8. Kanonik kopya
`~/.agents/skills/divan/modlar/dongu/kapilar/tur_kapilari.py`; projeye `tools/tur_kapilari.py` olarak
KOPYALANIR (CI ve kancalar becerinin dizinini göremez). Sürüm kayması `tur tani`da görünür.

NİÇİN VAR — 10–17 Eyl 2026'da gözetimsiz tur döngülerinde ÖLÇÜLEN vakalar:
  1. EZİLME. Ajan bayat kopyanın üstüne yazdı; başka fazın kodu sessizce silindi
     (PROJEF F140 `Vekalet` modeli, F136, F50, F94'ün iki CI adımı, F207). Testler yeşildi.
  2. BAĞSIZ MODÜL. Araştırma fazları kütüphane olarak yazıldı, hiçbir uca bağlanmadı,
     "bitti" işaretlendi (PROJEF 76, PROJEA 39 modül). Ürün değişmedi.
  3. BEYAN İSTİSMARI. Tek bir `Bilincli-Silme:` satırı bütün commit'i muaf tutuyordu ve
     gerekçesine bakılmıyordu ("Bilincli-Silme: kod temizliği" yeterdi). Konu satırına
     kurbanın faz numarasını eklemek de muafiyet veriyordu.
  4. KİLİTLİ DOSYA. Doktrin sabitleri ya da altın çıktı dosyası değişince hiçbir test
     fark etmeyebilir.
  5. SÜRESİZ BORÇ. "Liste yalnız küçülür" kuralı, listenin sonsuza dek beklemesini önlemez.
  6. KAPIYI GEVŞETME. Kapıya takılan ajanın en ucuz çıkışı, kapının listesini ya da
     ayarını değiştirmektir.

HÜKÜMLER (hepsi kasten bozularak sınanır: `tur_kapilari.py sina`):
  · Ezilme: commit, penceredeki BAŞKA bir commit'in eklediği anlamlı kod satırlarından
    ≥ eşik tanesini siliyor ve bu satırlar hedef ağaçta HİÇBİR dosyada yoksa → bulgu.
  · Beyan (`Bilincli-Silme:`) bir KIRMIZI BAYRAKTIR, muafiyet değil:
      – yalnız ADINI (yol ya da uzantılı dosya adı) açıkça yazdığı dosyayı kapsar;
      – bir dayanak taşımalıdır (faz F12 · karar K3 · commit sha · ADR-7 · #12 · tarih);
      – GÖZETİMSİZ koşuda (TUR_GOZETIMSIZ=1 ya da konu `Tur<N>:`) HİÇ geçerli değildir —
        beyanın kendisi bulgudur; silme kararını insan verir;
      – kabul edilen her beyan da çıktıda `⚑` ile basılır; `beyanlar` alt komutu listeler.
  · Aynı faz muafiyeti yalnız konu TEK faz taşıyor ve ekleyenin tek fazıyla aynıysa.
  · Bağsız: ürün kökünden (ve beyan edilmiş araç kökünden) içe aktarma çizgesiyle
    erişilemeyen aday modül → bilinen listede değilse bulgu. Listedeki her satır bir
    BORÇTUR: faz + son tarih taşır; tarih geçerse bulgu. Bağlanan satır listeden silinir.
  · Kapı dosyaları (bu kit, `.githooks/`, `.tur-kapilar.json`, `korunan_yollar`)
    `Kapi-Degisikligi:` beyanı olmadan değişemez; gözetimsiz koşuda hiç değişemez.
    Tek serbest değişiklik bilinen borç satırını SİLMEKTİR.

  · Kapsam (1.2.0): tur-sonu'nda turun değiştirdiği dosya, fazın defterdeki `dosyalar:`
    listesinin (TUR_FAZ_ID + TUR_YOL_HARITASI/YOL_HARITASI.md) ve `kapsam.izinli`nin
    DIŞINDAYSA `⚠ kapsam dışı` basılır. Varsayılan UYARIdır (sayaç/çıkış değişmez);
    `kapsam.kati=true` ile dosya başına bulgu; `kapsam.etkin=false` hükmü kapatır.
    Defter/faz/`dosyalar:` yoksa `ℹ kapsam ölçülemedi` basılır, hiçbir şey artmaz.
  · İnsan imzalı kabul defteri (1.3.0): `.tur-ezilme-kabul.json` commit'lenmiş
    gerekçeli istisnaları tutar. Gözetimsiz turlar yalnız aralık tabanındaki kayda güvenir;
    insan/pre-push denetimi aralık ucunu, hazırlanmış denetim diski okur.
    Kayıtlar commit öneki, tam dosya adı, gerekçe, karar veren ve tarih ile doğrulanır.
    Defter dosyası da kapı dosyasıdır; ekleme ve düzenleme insan tarafından yapılır.

Alt komutlar:
  ezilme   [--aralik A..B | --hazirlanan --mesaj DOSYA] [--gozetimsiz]
  beyanlar [--aralik A..B | --son N] [--kati]
  kabul   liste | oner --aralik A..B
  bagsiz   [--liste] [--kaynak disk|index|<ref>]
  kilit    [--kaynak disk|index|<ref>]
  kanca    pre-commit | commit-msg DOSYA | pre-push UZAK URL
  tur-sonu --aralik A..B          (döngü sürücüsü her turdan sonra koşturur)
  kur      [--zorla] [--olc]      (kancaları + yapılandırmayı kurar)
  durum    [--json] [--kati]      (tur tani ve proje testi için)
  sina                            (geçici depoda kendini kasten bozarak sınar)

Çıkış: 0 temiz · 1 bulgu · 2 ölçüm YAPILAMADI.
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

# -I ve projeye kopyalanmış kit için açık, yerel kaynak.
sys.dont_write_bytecode = True
_faz_dizin = Path(__file__).resolve().parent
if (_faz_dizin / "faz_kimlik.py").is_file():
    sys.path.insert(0, str(_faz_dizin))
else:
    sys.path.insert(0, str(_faz_dizin.parent / "scripts"))
from faz_kimlik import FAZ_KIMLIK_RE, parcalar

KIT_SURUMU = "1.4.0"
YAPILANDIRMA = ".tur-kapilar.json"
# Commit ayracı parçalı yazılır: bu dosyanın kendi diff'i ayrıştırmayı bölmesin.
IMZA = "@@@" + "TURKAPI" + "@@@"
BOS_SHA = "0" * 40

VARSAYILAN = {
    "kit_surumu": KIT_SURUMU,
    "proje": "",
    "kit_yolu": "tools/tur_kapilari.py",
    "gozetimsiz_konu_deseni": r"^Tur\d+\s*:",
    "ezilme": {
        "etkin": True,
        "esik": 8,
        "pencere": 300,
        "kabul_defteri": ".tur-ezilme-kabul.json",
        "haric": ["*.md", "*.json", "*.lock", "*.pdf", "*.svg", "*.csv", "*.log",
                  "*.txt", "reports/*", "prompts/*", "docs/*"],
    },
    "bagsiz": {
        "etkin": False,
        "kapali_sebebi": "",
        "kaynak_kokleri": ["."],
        "urun_kokleri": [],
        "arac_kokleri": [],
        "aday_desenleri": ["**.py"],
        "haric_desenleri": ["tests/**", "test/**", "**/tests/**", "**/test_*.py",
                            "**/*_test.py", "**/conftest.py", "setup.py", "venv/**",
                            ".venv/**", "**/migrations/**", "alembic/**", "prompts/**",
                            "reports/**", "archive/**", "arsiv/**"],
        "dinamik_onekler": {},
        "uyari_gun": 14,
        "bilinen": {},
    },
    "kapsam": {
        "etkin": True,
        "kati": False,
        "izinli": ["reports/", "prompts/", "YOL_HARITASI.md", "ACIK_SORUNLAR.md",
                   "CURRENT_STATE.md", "ARCHIVE_LOG.md", "*.lock", "package-lock.json",
                   ".tur-*"],
    },
    "kilitli": {},
    "cekirdek": [],
    "korunan_yollar": [],
    "hizli_test": "",
    "tam_test": "",
}

METIN_UZANTILARI = (".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".sh", ".bash",
                    ".yml", ".yaml", ".css", ".scss", ".toml", ".ini", ".cfg", ".html",
                    ".sql", ".rs", ".go", ".swift", ".kt", ".java", ".vue", ".svelte",
                    ".rb", ".php", ".c", ".h", ".cpp", ".hpp", ".cs")

BEYAN_TURLERI = ("Bilincli-Silme", "Kapi-Degisikligi", "Cekirdek-Degisiklik")
DAYANAK = re.compile(
    r"(\b[FfKk]\d{1,4}\b|\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b|\b\d{4}-\d{2}-\d{2}\b|#\d+\b|\bADR-?\d+\b)")
FAZ_DESENI = re.compile(r"\bf(\d{1,4})\b", re.IGNORECASE)
_KOD_IMI = re.compile(r"(def |class |fn |func |function |import |return |=|\(|\)|:$|\{|\})")
_TURKCE = re.compile(r"[ğüşıöçĞÜŞİÖÇ]")
_YORUM_BASI = ("#", "//", "/*", "*", "{/*", '"""', "'''", "--", "<!--")
ADIM_DESENI = re.compile(r"^-\s*name\s*:\s*\S")


# ───────────────────────────── ortak ─────────────────────────────

class OlcumYok(Exception):
    """Ölçüm yapılamadı (git yok, aralık geçersiz, yapılandırma bozuk) → çıkış 2."""


#: ⚠️ 1.0.2 — git, BAĞLI worktree'de kancaya GIT_DIR geçirir (ana checkout'ta geçirmez).
#: GIT_DIR ortamdayken `rev-parse --show-toplevel` `-C` dizinini kök sanar: kit kökü
#: `<wt>/tools` bulur, hızlı test yanlış dizinde koşar ve geçerli commit durur (ölçüldü
#: 17 Eyl 2026, PROJEO; döngü köprüleri çoğunlukla bağlı worktree'dir). Kök yalnız
#: bu değişkenler süzülerek bulunur; sonraki git çağrıları ortamı KORUR (GIT_INDEX_FILE
#: kısmi commit'te geçici index'i gösterir).
_KOK_ARAMA_SUZ = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_PREFIX")


def _ust_depo(yol: Path) -> Path | None:
    ortam = {k: v for k, v in os.environ.items() if k not in _KOK_ARAMA_SUZ}
    r = subprocess.run(["git", "-C", str(yol), "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True, env=ortam)
    return Path(r.stdout.strip()) if r.returncode == 0 else None


def _kok(komut: str = "") -> Path:
    """Ölçülecek depo. Sıra: TUR_KAPI_KOK → kitin KENDİ deposu (projeye kopyalanmış kit
    hangi dizinden çağrılırsa çağrılsın kendi projesini ölçer) → çalışma dizini.
    ⚠️ 17 Eyl: `tur baslat` kiti başka bir dizinden çağırınca çalışma dizinindeki
    İLGİSİZ depoyu ölçüyordu. Kanonik kit (beceri dizini) yalnız `kur` için cwd'yi kullanır."""
    if os.environ.get("TUR_KAPI_KOK"):
        bas = Path(os.environ["TUR_KAPI_KOK"])
    else:
        kendi = Path(__file__).resolve().parent
        kendi_depo = _ust_depo(kendi)
        kanonik = kendi.parent.name == "tur" and kendi.name == "kapilar"
        bas = kendi_depo if (kendi_depo and not kanonik and komut != "kur") else Path(os.getcwd())
    depo = _ust_depo(bas)
    if depo is None:
        raise OlcumYok(f"git deposu değil: {bas}")
    return depo


KOK: Path = Path(".")


def _git(*args: str, girdi: bytes | None = None, ham: bool = False, sessiz: bool = False):
    r = subprocess.run(["git", "-C", str(KOK), *args], input=girdi, capture_output=True)
    if r.returncode != 0:
        if sessiz:
            return b"" if ham else ""
        raise OlcumYok(f"git {' '.join(args[:3])}: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return r.stdout if ham else r.stdout.decode("utf-8", "replace")


def _gecerli(sha: str) -> bool:
    if not sha or sha == BOS_SHA:
        return False
    r = subprocess.run(["git", "-C", str(KOK), "cat-file", "-e", f"{sha}^{{commit}}"],
                       capture_output=True)
    return r.returncode == 0


def _birlestir(taban: dict, ust: dict) -> dict:
    sonuc = dict(taban)
    for k, v in ust.items():
        if isinstance(v, dict) and isinstance(sonuc.get(k), dict) and k != "bilinen":
            sonuc[k] = _birlestir(sonuc[k], v)
        else:
            sonuc[k] = v
    return sonuc


def _ayar_metinden(metin: str | None) -> dict:
    if not metin:
        return json.loads(json.dumps(VARSAYILAN))
    try:
        ham = json.loads(metin)
    except ValueError as e:
        raise OlcumYok(f"{YAPILANDIRMA} bozuk JSON: {e}")
    return _birlestir(json.loads(json.dumps(VARSAYILAN)), ham)


def ayar_oku(kaynak: str = "disk") -> dict:
    return _ayar_metinden(_dosya_oku(YAPILANDIRMA, kaynak))


def _dosya_oku(yol: str, kaynak: str) -> str | None:
    """`kaynak`: disk · index · <commit>. Dosya yoksa None."""
    if kaynak == "disk":
        p = KOK / yol
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
    spec = f":{yol}" if kaynak == "index" else f"{kaynak}:{yol}"
    r = subprocess.run(["git", "-C", str(KOK), "show", spec], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def _dosya_listesi(kaynak: str) -> list[str]:
    if kaynak == "disk":
        cikti = _git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
        return sorted({y for y in cikti.split("\0") if y and (KOK / y).is_file()})
    if kaynak == "index":
        return [y for y in _git("ls-files", "-z").split("\0") if y]
    return [y for y in _git("ls-tree", "-r", "-z", "--name-only", kaynak).split("\0") if y]


def _toplu_oku(yollar: list[str], kaynak: str) -> dict[str, str]:
    if not yollar:
        return {}
    if kaynak == "disk":
        return {y: (KOK / y).read_text(encoding="utf-8", errors="replace") for y in yollar
                if (KOK / y).is_file()}
    on = ":" if kaynak == "index" else f"{kaynak}:"
    girdi = ("\n".join(on + y for y in yollar) + "\n").encode()
    cikti = _git("cat-file", "--batch", girdi=girdi, ham=True)
    sonuc, i = {}, 0
    for y in yollar:
        satir_sonu = cikti.index(b"\n", i)
        baslik = cikti[i:satir_sonu].split()
        if len(baslik) != 3 or not baslik[2].isdigit():   # missing / ambiguous
            i = satir_sonu + 1
            continue
        boyut = int(baslik[2])
        sonuc[y] = cikti[satir_sonu + 1:satir_sonu + 1 + boyut].decode("utf-8", "replace")
        i = satir_sonu + 1 + boyut + 1
    return sonuc


def _eslesir(yol: str, desenler) -> bool:
    for d in desenler:
        if fnmatch.fnmatchcase(yol, d):
            return True
        if d.startswith("**/") and fnmatch.fnmatchcase(yol, d[3:]):
            return True
        if d.endswith("/**") and (yol == d[:-3] or yol.startswith(d[:-2])):
            return True
    return False


def _gozetimsiz(konu: str = "", ayar: dict | None = None) -> bool:
    if os.environ.get("TUR_GOZETIMSIZ", "") == "1":
        return True
    desen = (ayar or VARSAYILAN).get("gozetimsiz_konu_deseni") or ""
    return bool(desen and konu and re.search(desen, konu))


_DEVAM = ("-", "*", "·", "•")


def beyanlari_ayikla(govde: str) -> list[tuple[str, str]]:
    """(tür, metin). Beyan satırını izleyen girintili ya da madde işaretli satırlar
    (çok dosyalı silme listesi) metne eklenir; boş satır bloğu bitirir."""
    bulunan = []
    satirlar = (govde or "").splitlines()
    bas = re.compile(r"^[ \t]*(" + "|".join(BEYAN_TURLERI) + r")[ \t]*:[ \t]*(.*?)[ \t]*$",
                     re.IGNORECASE)
    i = 0
    while i < len(satirlar):
        m = bas.match(satirlar[i])
        if not m:
            i += 1
            continue
        tur = next(t for t in BEYAN_TURLERI if t.lower() == m.group(1).lower())
        parca = [m.group(2)]
        i += 1
        while i < len(satirlar) and satirlar[i].strip() and (
                satirlar[i][:1] in (" ", "\t") or satirlar[i].lstrip().startswith(_DEVAM)):
            parca.append(satirlar[i].strip())
            i += 1
        bulunan.append((tur, " ".join(x for x in parca if x).strip()))
    return bulunan


def dosyayi_adlandirir(metin: str, dosya: str) -> bool:
    """Beyan dosyayı AÇIKÇA adlandırıyor mu: tam yol, uzantılı ad ya da ≥2 parçalı modül yolu."""
    if not metin:
        return False
    if dosya in metin:
        return True
    ad = dosya.rsplit("/", 1)[-1]
    if re.search(r"(?<![\w./-])" + re.escape(ad) + r"(?![\w-])", metin):
        return True
    govde = dosya.rsplit(".", 1)[0].replace("/", ".")
    parcalar = govde.split(".")
    for i in range(len(parcalar) - 1):
        noktali = ".".join(parcalar[i:])
        if noktali.count(".") >= 1 and re.search(r"(?<![\w.])" + re.escape(noktali) + r"(?![\w])", metin):
            return True
    return False


def beyan_hukmu(tur: str, metin: str, dosyalar=(), gozetimsiz: bool = False,
                faz_id: str = "") -> tuple[bool, str]:
    """(geçerli mi, sebep). Geçerli beyan da kırmızı bayrak olarak basılır."""
    if gozetimsiz and tur != "Cekirdek-Degisiklik":
        return False, "gözetimsiz koşuda bu beyan GEÇERSİZDİR — kararı insan verir"
    if not metin:
        return False, "beyan boş"
    dayanaklar = DAYANAK.findall(metin)
    if not dayanaklar:
        return False, "dayanak yok (faz F12 · karar K3 · commit sha · ADR-7 · #12 · YYYY-AA-GG)"
    if gozetimsiz and faz_id and faz_id not in metin:
        return False, f"gözetimsiz çekirdek beyanı etkin fazı ({faz_id}) göstermiyor"
    if dosyalar:
        eksik = [d for d in dosyalar if not dosyayi_adlandirir(metin, d)]
        if eksik:
            return False, "adlandırılmayan dosya: " + ", ".join(eksik[:4])
    return True, "dayanak: " + ", ".join(dict.fromkeys(dayanaklar))


# ───────────────────────────── ezilme ─────────────────────────────

def anlamli_kod_satiri(satir: str) -> bool:
    s = satir.strip()
    if ADIM_DESENI.match(s):
        return True
    if len(s) < 25 or s.startswith(_YORUM_BASI):
        return False
    if _TURKCE.search(s) and not re.search(r"[=(){}\[\]]", s):
        return False
    return bool(_KOD_IMI.search(s))


class Commit:
    def __init__(self, kimlik: str, konu: str, govde: str = "", yazar: str = "", tarih: str = ""):
        self.kimlik, self.konu, self.govde = kimlik, konu, govde
        self.yazar, self.tarih = yazar, tarih
        self.eklenen: dict[str, list[str]] = defaultdict(list)
        self.silinen: dict[str, list[str]] = defaultdict(list)

    @property
    def fazlar(self) -> set:
        return {m.group(1).lstrip("0") or "0" for m in FAZ_DESENI.finditer(self.konu)}

    def silme_beyanlari(self) -> list[str]:
        return [m for t, m in beyanlari_ayikla(self.govde) if t == "Bilincli-Silme"]


def log_ayristir(metin: str) -> list[Commit]:
    commitler: list[Commit] = []
    for parca in metin.split(IMZA)[1:]:
        basliklar = parca.split("\x00", 5)
        if len(basliklar) < 6:
            continue
        kimlik, yazar, tarih, konu, govde, yama = basliklar
        c = Commit(kimlik.strip(), konu.strip(), govde, yazar.strip(), tarih.strip())
        dosya = None
        for satir in yama.splitlines():
            if satir.startswith("diff --git "):
                dosya = None
            elif satir.startswith("--- "):
                dosya = satir[6:] if satir.startswith("--- a/") else dosya
            elif satir.startswith("+++ "):
                dosya = satir[6:] if satir.startswith("+++ b/") else dosya
            elif dosya is None:
                continue
            elif satir.startswith("+") and anlamli_kod_satiri(satir[1:]):
                c.eklenen[dosya].append(satir[1:].strip())
            elif satir.startswith("-") and anlamli_kod_satiri(satir[1:]):
                c.silinen[dosya].append(satir[1:].strip())
        commitler.append(c)
    return commitler


class EzilmeBulgusu:
    def __init__(self, commit, dosya, ekleyen, sayi, ornekler, beyan_sebebi=""):
        self.commit, self.dosya, self.ekleyen = commit, dosya, ekleyen
        self.sayi, self.ornekler, self.beyan_sebebi = sayi, ornekler, beyan_sebebi


def ezilmeleri_bul(commitler, denetlenecek: set, hedef: set, esik: int,
                   gozetimsiz_mi=lambda c: False, faz_id: str = ""):
    """(bulgular, bayraklar). `commitler` eskiden yeniye."""
    ekleyen: dict[str, dict[str, Commit]] = defaultdict(dict)
    bulgular, bayraklar = [], []
    for c in commitler:
        if c.kimlik in denetlenecek:
            gz = gozetimsiz_mi(c)
            beyanlar = c.silme_beyanlari()
            for dosya, silinen in c.silinen.items():
                simdi = set(c.eklenen.get(dosya, ()))
                sayac: Counter = Counter()
                ornek: dict[str, list[str]] = defaultdict(list)
                kaynak: dict[str, Commit] = {}
                for s in silinen:
                    if s in simdi or s in hedef:
                        continue
                    k = ekleyen[dosya].get(s)
                    if k is None or k.kimlik == c.kimlik:
                        continue
                    if len(c.fazlar) == 1 and c.fazlar == k.fazlar:
                        continue
                    sayac[k.kimlik] += esik if ADIM_DESENI.match(s) else 1
                    kaynak[k.kimlik] = k
                    ornek[k.kimlik].append(s)
                for kimlik, n in sayac.items():
                    if n < esik:
                        continue
                    sebep = ""
                    kapsandi = False
                    for b in beyanlar:
                        ok, neden = beyan_hukmu("Bilincli-Silme", b, [dosya], gz, faz_id)
                        bayraklar.append((c, "Bilincli-Silme", b, ok, neden))
                        if ok:
                            kapsandi = True
                            break
                        sebep = neden
                    if not beyanlar:
                        sebep = "beyan yok"
                    if kapsandi:
                        continue
                    bulgular.append(EzilmeBulgusu(c, dosya, kaynak[kimlik],
                                                  len(ornek[kimlik]),
                                                  tuple(ornek[kimlik][:3]), sebep))
            if gz and beyanlar:
                for b in beyanlar:
                    bayraklar.append((c, "Bilincli-Silme", b, False,
                                      "gözetimsiz koşuda silme beyanı yazılamaz"))
        for dosya, eklenen in c.eklenen.items():
            for s in eklenen:
                ekleyen[dosya][s] = c
        for dosya, silinen in c.silinen.items():
            simdi = set(c.eklenen.get(dosya, ()))
            for s in silinen:
                if s not in simdi:
                    ekleyen[dosya].pop(s, None)
    return bulgular, bayraklar


def _haric_spec(ayar) -> list[str]:
    return [f":!{d}" for d in ayar["ezilme"]["haric"]]


def _kabul_kayitlari(metin: str | None) -> tuple[list[dict], list[tuple[int, str]]]:
    """Defter JSON'unu okur; her kayıt için (girdi, hata) döndürür."""
    if metin is None:
        return [], []
    try:
        kok = json.loads(metin)
    except (ValueError, TypeError):
        return [], [(0, "JSON çözümlenemedi")]
    if (not isinstance(kok, dict) or type(kok.get("surum")) is not int or kok.get("surum") != 1
            or not isinstance(kok.get("kabul"), list)):
        return [], [(0, "surum 1 ve kabul dizisi gerekli")]
    return [(i, x) for i, x in enumerate(kok["kabul"], 1)], []


def _kabul_dogrula(kayit, commitler: list[Commit], bugun: _dt.date) -> str:
    if not isinstance(kayit, dict):
        return "kayıt nesne değil"
    sha = kayit.get("commit")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{7,40}", sha):
        return "commit 7–40 hex olmalı"
    eslesen = [c for c in commitler if c.kimlik.lower().startswith(sha.lower())]
    if len(eslesen) > 1:
        return "commit öneki belirsiz"
    if commitler and not eslesen:
        return "commit bulunamadı"
    if not isinstance(kayit.get("dosya"), str) or not kayit["dosya"].strip():
        return "dosya boş"
    if not isinstance(kayit.get("gerekce"), str) or len(kayit["gerekce"].strip()) < 20:
        return "gerekce en az 20 karakter olmalı"
    if not isinstance(kayit.get("karar_veren"), str) or not kayit["karar_veren"].strip():
        return "karar_veren boş"
    tarih = kayit.get("tarih")
    if not isinstance(tarih, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", tarih):
        return "tarih YYYY-MM-DD olmalı"
    try:
        gun = _dt.date.fromisoformat(tarih)
    except ValueError:
        return "tarih geçersiz"
    if gun > bugun:
        return "tarih gelecekte"
    if "en_fazla_satir" in kayit and (type(kayit["en_fazla_satir"]) is not int or kayit["en_fazla_satir"] <= 0):
        return "en_fazla_satir pozitif tamsayı olmalı"
    return ""


def _kabul_uygula(bulgular: list[EzilmeBulgusu], metin: str | None,
                  commitler: list[Commit] | None = None):
    kayitlar, hatalar = _kabul_kayitlari(metin)
    for no, hata in hatalar:
        print(f"  ⚠ kabul defteri girdisi geçersiz: {hata}")
    kabul_edilen, kullanilan = [], set()
    # Önek belirsizliği, yalnız girdinin uygulandığı commit listesinden değil, ölçümün
    # commit kümesinden hesaplanır; yinelenen/yanlış girdiler hiçbir bulguyu düşürmez.
    commitler = commitler or list({b.commit.kimlik: b.commit for b in bulgular}.values())
    if kayitlar:
        bilinen = {c.kimlik for c in commitler}
        commitler = commitler + [Commit(s, "") for s in _git("rev-list", "--all").split()
                                 if s not in bilinen]
    for no, kayit in kayitlar:
        hata = _kabul_dogrula(kayit, commitler, _bugun())
        if hata:
            print(f"  ⚠ kabul defteri girdisi geçersiz: #{no}: {hata}")
            continue
        sha = kayit["commit"].lower()
        ayni_commit = [b for b in bulgular if b.commit.kimlik.lower().startswith(sha)]
        if ayni_commit and not any(b.dosya == kayit["dosya"] for b in ayni_commit):
            print(f"  ⚠ kabul defteri girdisi geçersiz: #{no}: dosya bulguyla eşleşmiyor")
            continue
        ayni_dosya = [b for b in ayni_commit if b.dosya == kayit["dosya"]]
        if ayni_dosya and "en_fazla_satir" in kayit and all(
                b.sayi > kayit["en_fazla_satir"] for b in ayni_dosya):
            print(f"  ⚠ kabul defteri girdisi geçersiz: #{no}: en_fazla_satir aşıldı")
            continue
        for i, b in enumerate(bulgular):
            limit = kayit.get("en_fazla_satir")
            if (i not in kullanilan and b.commit.kimlik.lower().startswith(sha)
                    and b.dosya == kayit["dosya"] and (limit is None or b.sayi <= limit)):
                kullanilan.add(i)
                kabul_edilen.append((b, kayit))
                break
    kalan = [b for i, b in enumerate(bulgular) if i not in kullanilan]
    for b, k in kabul_edilen:
        print(f"  ✓ kabul defteri: {b.commit.kimlik[:9]} {b.dosya} ({b.sayi} satır) — "
              f"{k['gerekce'][:70]} · karar: {k['karar_veren']} {k['tarih']}")
    print(f"kabul defteri: {len(kabul_edilen)} bulgu kabul edildi")
    return kalan


def kabul_liste(ayar) -> int:
    yol = ayar["ezilme"].get("kabul_defteri") or ".tur-ezilme-kabul.json"
    metin = _dosya_oku(yol, "disk")
    kayitlar, hatalar = _kabul_kayitlari(metin)
    commitler = ([Commit(s, "") for s in _git("rev-list", "--all").split()]
                 if _gecerli("HEAD") else [])
    print(f"KABUL DEFTERİ — {yol}")
    for _, hata in hatalar:
        print(f"  ⚠ geçersiz: {hata}")
    kotu = bool(hatalar)
    for no, kayit in kayitlar:
        hata = _kabul_dogrula(kayit, commitler, _bugun())
        print(f"  {'⚠ geçersiz' if hata else '✓ geçerli'} #{no}: "
              f"{hata or kayit.get('gerekce', '')}")
        kotu = kotu or bool(hata)
    if metin is None:
        print("  (defter henüz yok)")
    return 1 if kotu else 0


def kabul_oner(ayar, aralik: str) -> int:
    bas, _, son = aralik.partition("..")
    son = son or "HEAD"
    if not (_gecerli(bas) and _gecerli(son)):
        raise OlcumYok(f"aralık geçersiz: {aralik}")
    denetlenecek = set(_git("rev-list", "--no-merges", f"{bas}..{son}").split())
    commitler = log_ayristir(_log(ayar, f"-n{len(denetlenecek) + int(ayar['ezilme']['pencere'])}", son))
    bulgular, _ = ezilmeleri_bul(commitler, denetlenecek, _hedef_satirlari(son),
                                 int(ayar["ezilme"]["esik"]),
                                 gozetimsiz_mi=lambda c: _gozetimsiz(c.konu, ayar))
    print(json.dumps({"surum": 1, "kabul": [
        {"commit": b.commit.kimlik[:9], "dosya": b.dosya, "gerekce": "",
         "karar_veren": "", "tarih": _bugun().isoformat()}
        for b in bulgular]}, ensure_ascii=False, indent=2))
    return 0


def _log(ayar, *args: str) -> str:
    return _git("log", "--reverse", "--no-merges", "-p", "-U0", "--no-color", "--no-ext-diff",
                "--date=short", f"--format={IMZA}%H%x00%an%x00%ad%x00%s%x00%b%x00",
                *args, "--", ".", *_haric_spec(ayar))


def _hedef_satirlari(kaynak: str) -> set:
    yollar = [y for y in _dosya_listesi(kaynak) if y.endswith(METIN_UZANTILARI)]
    kume: set = set()
    for icerik in _toplu_oku(yollar, kaynak).values():
        kume.update(s.strip() for s in icerik.splitlines())
    return kume


def _bayraklari_bas(bayraklar) -> int:
    gorulen, red = set(), 0
    for c, tur, metin, ok, neden in bayraklar:
        anahtar = (c.kimlik, tur, metin, ok)
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        durum = "kabul (yine de İNCELE)" if ok else "GEÇERSİZ"
        red += 0 if ok else 1
        print(f"  ⚑ KIRMIZI BAYRAK {c.kimlik[:9]} {tur}: «{metin[:90]}» → {durum} · {neden}")
    return red


def ezilme_olc(ayar, aralik: str = "", hazirlanan: bool = False, mesaj: str = "",
               gozetimsiz: bool = False) -> int:
    e = ayar["ezilme"]
    if not e.get("etkin", True):
        print("EZİLME: kapalı (yapılandırma)")
        return 0
    esik, pencere = int(e["esik"]), int(e["pencere"])
    faz_id = os.environ.get("TUR_FAZ_ID", "").strip().strip("—")
    print("EZİLME NÖBETÇİSİ — başka işin kodunu sessizce silen değişiklik")
    if hazirlanan:
        gecmis = log_ayristir(_log(ayar, f"-n{pencere}", "HEAD")) if _gecerli("HEAD") else []
        ilk, _, govde = mesaj.partition("\n")
        yama = _git("diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--", ".",
                    *_haric_spec(ayar))
        sahte = log_ayristir(f"{IMZA}HAZIRLANAN\x00-\x00-\x00{ilk}\x00{govde}\x00\n{yama}")
        commitler = gecmis + sahte
        denetlenecek = {"HAZIRLANAN"}
        hedef = _hedef_satirlari("index")
        print(f"  [kapsam] hazırlanan değişiklik · pencere {len(gecmis)} commit · eşik {esik}")
    else:
        bas, _, son = aralik.partition("..")
        son = son or "HEAD"
        if not (_gecerli(bas) and _gecerli(son)):
            raise OlcumYok(f"aralık geçersiz: {aralik}")
        denetlenecek = set(_git("rev-list", "--no-merges", f"{bas}..{son}").split())
        commitler = log_ayristir(_log(ayar, f"-n{len(denetlenecek) + pencere}", son))
        hedef = _hedef_satirlari(son)
        print(f"  [kapsam] {aralik} · {len(denetlenecek)} commit · pencere {len(commitler)} · eşik {esik}")
    bulgular, bayraklar = ezilmeleri_bul(
        commitler, denetlenecek, hedef, esik,
        gozetimsiz_mi=lambda c: gozetimsiz or _gozetimsiz(c.konu, ayar), faz_id=faz_id)
    _bayraklari_bas(bayraklar)
    kontrol_commitleri = commitler
    if hazirlanan:
        defter_kaynagi = "disk"
    else:
        bas, _, son = aralik.partition("..")
        son = son or "HEAD"
        gok = gozetimsiz or any(_gozetimsiz(c.konu, ayar) for c in commitler if c.kimlik in denetlenecek)
        ucu = bas if gok else son
        ucu_sha = _git("rev-parse", "--verify", ucu).strip()
        defter_kaynagi = ucu_sha
    defter_yolu = e.get("kabul_defteri") or ".tur-ezilme-kabul.json"
    bulgular = _kabul_uygula(bulgular, _dosya_oku(defter_yolu, defter_kaynagi), kontrol_commitleri)
    gz_beyan = [b for b in bayraklar if not b[3] and "gözetimsiz" in b[4]]
    for b in bulgular:
        print(f"  🔴 {b.commit.kimlik[:9]} «{b.commit.konu[:60]}»")
        print(f"     {b.dosya}: {b.sayi} kod satırı silindi — ekleyen {b.ekleyen.kimlik[:9]} "
              f"«{b.ekleyen.konu[:50]}»; satırlar hedef ağaçta HİÇBİR dosyada yok"
              + (f" · beyan: {b.beyan_sebebi}" if b.beyan_sebebi else ""))
        for o in b.ornekler:
            print(f"       - {o[:110]}")
    if bulgular or gz_beyan:
        print(f"\nKAPI SONUCU: 🔴 {len(bulgular)} ezilme · {len(gz_beyan)} gözetimsiz beyan")
        print("  Adım: silinen kodu geri koyun (dosyayı diskteki GÜNCEL hâlinden düzenleyin).")
        print("  Silme bir insan kararıysa beyan dosyayı adıyla ve dayanağıyla söylemeli:")
        print("    Bilincli-Silme: pkg/eski.py — F63 kararıyla kernel/yeni.py'ye taşındı")
        print("  Gözetimsiz koşuda beyan yazılmaz: durun, kararı insana bırakın.")
        return 1
    print("KAPI SONUCU: ✅ temiz — sessizce silinen başka iş yok.")
    return 0


# ───────────────────────────── beyanlar ─────────────────────────────

def beyanlari_listele(ayar, aralik: str = "", son: int = 50, kati: bool = False) -> int:
    args = ["log", "--no-merges", "--date=short",
            "--format=%H%x1f%an%x1f%ad%x1f%s%x1f%b%x1e"]
    args += [aralik] if aralik else [f"-n{son}", "HEAD"]
    kayitlar = [k for k in _git(*args).split("\x1e") if k.strip()]
    say, kotu = 0, 0
    print(f"BEYAN DEFTERİ — kırmızı bayraklar ({aralik or f'son {son} commit'})")
    for k in kayitlar:
        parca = k.strip("\n").split("\x1f")
        if len(parca) < 5:
            continue
        sha, yazar, tarih, konu, govde = parca[:5]
        beyanlar = beyanlari_ayikla(govde)
        if not beyanlar:
            continue
        gz = _gozetimsiz(konu, ayar) and os.environ.get("TUR_GOZETIMSIZ") != "1"
        silinenler = []
        if any(t == "Bilincli-Silme" for t, _ in beyanlar):
            numstat = _git("show", "--numstat", "--format=", sha, sessiz=True)
            for satir in numstat.splitlines():
                p = satir.split("\t")
                if len(p) == 3 and p[1] not in ("0", "-"):
                    silinenler.append(p[2])
        for tur, metin in beyanlar:
            say += 1
            ok, neden = beyan_hukmu(tur, metin, (), gz)
            if ok and tur == "Bilincli-Silme" and silinenler:
                adlanan = [d for d in silinenler if dosyayi_adlandirir(metin, d)]
                if not adlanan:
                    ok, neden = False, "silinen dosyaların hiçbirini adlandırmıyor"
                else:
                    neden += f" · adlandırdığı: {', '.join(adlanan[:3])}"
            kotu += 0 if ok else 1
            print(f"  ⚑ {sha[:9]} {tarih} {yazar[:18]:18} {tur}: «{metin[:80]}»")
            print(f"      konu «{konu[:70]}» → {'kabul — İNCELE' if ok else 'ŞÜPHELİ'} · {neden}")
    print(f"TOPLAM: {say} beyan · {kotu} şüpheli")
    return 1 if (kati and kotu) else 0


# ───────────────────────────── bağsız ─────────────────────────────

class Modul:
    def __init__(self, ad: str, yol: str, paket: bool):
        self.ad, self.yol, self.paket = ad, yol, paket


def _modul_haritasi(yollar, kokler) -> dict[str, Modul]:
    kokler = sorted({k.strip("./") for k in kokler}, key=len, reverse=True)
    harita: dict[str, Modul] = {}
    for yol in yollar:
        if not yol.endswith(".py"):
            continue
        for k in kokler:
            if k and not yol.startswith(k + "/"):
                continue
            goreli = yol[len(k) + 1:] if k else yol
            parcalar = goreli[:-3].split("/")
            if not all(p.isidentifier() for p in parcalar):
                break
            paket = parcalar[-1] == "__init__"
            if paket:
                parcalar = parcalar[:-1]
            if not parcalar:
                break
            ad = ".".join(parcalar)
            harita.setdefault(ad, Modul(ad, yol, paket))
            break
    return harita


_MODUL_DIZESI = re.compile(r"^([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)(?::[A-Za-z_]\w*)?$")


def _kenarlar(kaynak: str, modul: Modul | None, mevcut: dict, yol_indeksi: dict,
              dinamik: dict, dosya_yolu: str = "") -> set:
    agac = ast.parse(kaynak)
    hedef: set = set()
    if modul is None:
        taban = ""
    else:
        taban = modul.ad if modul.paket else modul.ad.rpartition(".")[0]

    def ekle(ad: str) -> None:
        p = ad.split(".")
        for i in range(1, len(p) + 1):
            aday = ".".join(p[:i])
            if aday in mevcut:
                hedef.add(aday)

    for d in ast.walk(agac):
        if isinstance(d, ast.Import):
            for a in d.names:
                ekle(a.name)
        elif isinstance(d, ast.ImportFrom):
            if d.level:
                ust = taban.split(".") if taban else []
                if d.level > 1:
                    ust = ust[: max(0, len(ust) - (d.level - 1))]
                km = ".".join(ust + ([d.module] if d.module else []))
            else:
                km = d.module or ""
            if km:
                ekle(km)
            for a in d.names:
                ekle(f"{km}.{a.name}" if km else a.name)
        elif isinstance(d, ast.Constant) and isinstance(d.value, str):
            v = d.value
            m = _MODUL_DIZESI.match(v)
            if m:
                ekle(m.group(1))
            if v.endswith(".py"):
                anahtarlar = [v.lstrip("./")]
                kendi = dosya_yolu or (modul.yol if modul else "")
                if "/" not in v and kendi:
                    # `Path(__file__).with_name("x.py")` — kardeş dosya (1.0.2)
                    anahtarlar.append(f"{kendi.rpartition('/')[0]}/{v}".lstrip("/"))
                for anahtar in anahtarlar:
                    if anahtar in yol_indeksi:
                        hedef.add(yol_indeksi[anahtar])
        elif isinstance(d, ast.JoinedStr) and d.values:
            bas = d.values[0]
            if isinstance(bas, ast.Constant) and isinstance(bas.value, str):
                if bas.value in dinamik:
                    sonek = dinamik[bas.value]
                    hedef.update(a for a in mevcut if a.startswith(bas.value)
                                 and a.endswith(sonek) and "." not in a[len(bas.value):])
    return hedef


_KABUK_MODUL = re.compile(r"(?:-m\s+)([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)")
_KABUK_YOL = re.compile(r"([\w./-]+\.py)\b")


def _kabuk_kenarlari(metin: str, mevcut: dict, yol_indeksi: dict) -> set:
    hedef = set()
    for m in _KABUK_MODUL.findall(metin):
        if m in mevcut:
            hedef.add(m)
    for y in _KABUK_YOL.findall(metin):
        y = y.lstrip("./")
        if y in yol_indeksi:
            hedef.add(yol_indeksi[y])
    for m in re.findall(r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b", metin):
        if m in mevcut:
            hedef.add(m)
    return hedef


def _eris(bas: set, kenar: dict) -> set:
    gorulen, yigin = set(), list(bas)
    while yigin:
        m = yigin.pop()
        if m in gorulen:
            continue
        gorulen.add(m)
        yigin.extend(kenar.get(m, set()) - gorulen)
    return gorulen


def bagsiz_siniflandir(ayar, kaynak: str = "disk"):
    """(bağsız yollar, yalnız araçtan erişilen yollar, kök bulunamayanlar)."""
    b = ayar["bagsiz"]
    yollar = _dosya_listesi(kaynak)
    harita = _modul_haritasi(yollar, b["kaynak_kokleri"])
    yol_indeksi = {m.yol: ad for ad, m in harita.items()}
    for ad, m in list(harita.items()):
        for k in b["kaynak_kokleri"]:
            k = k.strip("./")
            if k and m.yol.startswith(k + "/"):
                yol_indeksi.setdefault(m.yol[len(k) + 1:], ad)
    icerik = _toplu_oku([m.yol for m in harita.values()], kaynak)
    kenar: dict[str, set] = {}
    for ad, m in harita.items():
        try:
            kenar[ad] = _kenarlar(icerik.get(m.yol, ""), m, harita, yol_indeksi,
                                  b.get("dinamik_onekler", {}))
        except (SyntaxError, ValueError):
            kenar[ad] = set()
    # Paket içe aktarımı paketin __init__'ini yükler; __init__ da alt modüllerini.
    for ad in harita:
        ust = ad.rpartition(".")[0]
        while ust:
            if ust in harita:
                kenar.setdefault(ad, set()).add(ust)
            ust = ust.rpartition(".")[0]

    def kok_kumesi(desenler):
        bulunan, eksik = set(), []
        disari: dict[str, str] = {}
        for d in desenler:
            eslesen = [y for y in yollar if _eslesir(y, [d])]
            if not eslesen:
                eksik.append(d)
            for y in eslesen:
                if y in yol_indeksi:
                    bulunan.add(yol_indeksi[y])
                elif y.endswith(".py"):
                    disari[y] = "py"
                else:
                    disari[y] = "kabuk"
        metinler = _toplu_oku(sorted(disari), kaynak)
        for y, tur in disari.items():
            metin = metinler.get(y, "")
            try:
                if tur == "py":
                    bulunan |= _kenarlar(metin, None, harita, yol_indeksi,
                                         b.get("dinamik_onekler", {}), dosya_yolu=y)
                else:
                    bulunan |= _kabuk_kenarlari(metin, harita, yol_indeksi)
            except (SyntaxError, ValueError):
                pass
        return bulunan, eksik

    urun_bas, eksik_u = kok_kumesi(b["urun_kokleri"])
    arac_bas, eksik_a = kok_kumesi(b["arac_kokleri"])
    urun = _eris(urun_bas, kenar)
    arac = _eris(arac_bas, kenar)
    kok_yollari = {y for y in yollar if _eslesir(y, b["urun_kokleri"] + b["arac_kokleri"])}
    kok_yollari.add(ayar.get("kit_yolu") or VARSAYILAN["kit_yolu"])
    adaylar = sorted(m.yol for ad, m in harita.items()
                     if not m.paket and m.yol not in kok_yollari
                     and _eslesir(m.yol, b["aday_desenleri"])
                     and not _eslesir(m.yol, b["haric_desenleri"]))
    ad_of = {m.yol: ad for ad, m in harita.items()}
    kopuk = [y for y in adaylar if ad_of[y] not in urun]
    return ([y for y in kopuk if ad_of[y] not in arac],
            [y for y in kopuk if ad_of[y] in arac],
            eksik_u + eksik_a)


def _bugun() -> _dt.date:
    sabit = os.environ.get("TUR_KAPI_BUGUN")
    return _dt.date.fromisoformat(sabit) if sabit else _dt.date.today()


def bagsiz_olc(ayar, kaynak: str = "disk", liste: bool = False, kati_borc: bool = False) -> int:
    """`kati_borc=False` (varsayılan): süresi dolan borç UYARIDIR — gündelik commit'i durdurmaz.
    ⚠️ 1.1.0 yumuşatması (17 Eyl 2026 kullanıcı kararı: "bu kadar kasmayalım"): borcun süresi
    dolduğunda ilgisiz bir commit'in durması iş akışını kilitliyordu. Süre artık `tur tani`,
    CI ve `--kati-borc` ile kırmızı; kapıya takılan yalnız YENİ bağsız modül ve bayat kayıt."""
    b = ayar["bagsiz"]
    if not b.get("etkin"):
        print("BAĞSIZ MODÜL: kapalı (yapılandırma) — proje dili desteklenmiyorsa bu bilinçli olmalı")
        return 0
    print("BAĞSIZ MODÜL NÖBETÇİSİ — üründen erişilmeyen modül eklenemez; borç süreli")
    if not b["urun_kokleri"]:
        raise OlcumYok("bagsiz.urun_kokleri boş — ürünün giriş noktası tanımlanmadan ölçülemez")
    bagsiz, olcum, eksik_kok = bagsiz_siniflandir(ayar, kaynak)
    bilinen: dict = b.get("bilinen", {}) or {}
    bugun, uyari_gun = _bugun(), int(b.get("uyari_gun", 14))
    gecen = 0
    print(f"  bağsız: {len(bagsiz)} (bilinen borç {len(bilinen)}) · yalnız araçtan erişilen: {len(olcum)}")
    if liste:
        for y in olcum:
            print(f"    ölçüm  {y}")
        for y in bagsiz:
            print(f"    bağsız {y}")
    bulgu = 0
    for d in eksik_kok:
        print(f"  🔴 kök deseni hiçbir dosyayla eşleşmedi: {d} — yapılandırma gerçeği söylemiyor")
        bulgu += 1
    for y in sorted(set(bagsiz) - set(bilinen)):
        print(f"  🔴 YENİ bağsız modül: {y}")
        bulgu += 1
    for y in sorted(set(bilinen) - set(bagsiz)):
        print(f"  🔴 bilinen listede ama artık bağsız değil (bağlandı ya da silindi): {y} — satırı silin")
        bulgu += 1
    en_yakin = None
    for y in sorted(set(bilinen) & set(bagsiz)):
        k = bilinen[y] if isinstance(bilinen[y], dict) else {}
        faz, tarih = str(k.get("faz", "")).strip(), str(k.get("son_tarih", "")).strip()
        if not faz or not tarih:
            print(f"  🔴 borç satırı eksik (faz + son_tarih zorunlu): {y}")
            bulgu += 1
            continue
        try:
            son = _dt.date.fromisoformat(tarih)
        except ValueError:
            print(f"  🔴 borç satırında geçersiz tarih: {y} → {tarih}")
            bulgu += 1
            continue
        kalan = (son - bugun).days
        en_yakin = kalan if en_yakin is None else min(en_yakin, kalan)
        if kalan < 0:
            im = "🔴" if kati_borc else "⏰"
            print(f"  {im} BORÇ SÜRESİ DOLDU: {y} · {faz} · son tarih {tarih} ({-kalan} gün geçti)"
                  f" — bağlayın ya da silin")
            bulgu += 1 if kati_borc else 0
            gecen += 1
        elif kalan <= uyari_gun:
            print(f"  ⚠ borç süresi yaklaşıyor: {y} · {faz} · {kalan} gün")
    if bulgu:
        print(f"\nKAPI SONUCU: 🔴 {bulgu} bulgu")
        print("  Adım: yeni modülü AYNI commit'te ürün yoluna bağlayın (uç · iş · menü · komut);")
        print("  bağlanmayacaksa eklemeyin. Borç listesine satır eklemek bir çözüm DEĞİLDİR —")
        print("  kapı ayarı değişikliğidir ve `Kapi-Degisikligi:` beyanı + insan kararı ister.")
        return 1
    ek = f" · en yakın son tarih {en_yakin} gün" if en_yakin is not None else ""
    if gecen:
        ek += f" · ⏰ {gecen} borcun süresi DOLDU (karar bekliyor; `tur tani` kırmızı yakar)"
    print(f"KAPI SONUCU: ✅ temiz — yeni bağsız modül yok ({len(bilinen)} süreli borç{ek}).")
    return 0


# ───────────────────────────── kilit ─────────────────────────────

def _ozet(metin_bayt: bytes, beklenen: str) -> str:
    alg, _, _ = beklenen.partition(":")
    alg = alg if alg in ("md5", "sha1", "sha256") else "sha256"
    return f"{alg}:{hashlib.new(alg, metin_bayt).hexdigest()}"


def kilit_olc(ayar, kaynak: str = "disk") -> int:
    kilitli = ayar.get("kilitli") or {}
    if not kilitli:
        return 0
    print("KİLİTLİ DOSYALAR — içerik özeti değişemez")
    bulgu = 0
    for yol, beklenen in sorted(kilitli.items()):
        if kaynak == "disk":
            p = KOK / yol
            bayt = p.read_bytes() if p.is_file() else None
        else:
            spec = f":{yol}" if kaynak == "index" else f"{kaynak}:{yol}"
            r = subprocess.run(["git", "-C", str(KOK), "show", spec], capture_output=True)
            bayt = r.stdout if r.returncode == 0 else None
        if bayt is None:
            print(f"  🔴 kilitli dosya YOK: {yol}")
            bulgu += 1
            continue
        olculen = _ozet(bayt, beklenen)
        if olculen.lower() != beklenen.lower():
            print(f"  🔴 {yol}: {olculen} ≠ kilit {beklenen}")
            bulgu += 1
    if bulgu:
        print(f"KAPI SONUCU: 🔴 {bulgu} kilit ihlali")
        return 1
    print(f"KAPI SONUCU: ✅ {len(kilitli)} kilitli dosya sağlam")
    return 0


# ───────────────────────────── kapı ayarı ─────────────────────────────

def _kapi_yollari(ayar) -> list[str]:
    kabul = (ayar.get("ezilme") or {}).get("kabul_defteri") or ".tur-ezilme-kabul.json"
    return [YAPILANDIRMA, ayar.get("kit_yolu") or VARSAYILAN["kit_yolu"],
            str(Path(ayar.get("kit_yolu") or VARSAYILAN["kit_yolu"]).parent / "faz_kimlik.py"), kabul, ".githooks/*"] + \
        list(ayar.get("korunan_yollar") or [])


def kapi_gevsemesi(eski: dict | None, yeni: dict, eski_var: bool) -> list[str]:
    """Yapılandırmada beyan gerektiren değişiklikler. Borç satırı SİLMEK serbesttir."""
    if not eski_var:
        return ["kapı yapılandırması ilk kez ekleniyor"]
    neden = []
    e_b, y_b = dict(eski["bagsiz"]), dict(yeni["bagsiz"])
    e_bil, y_bil = e_b.pop("bilinen", {}) or {}, y_b.pop("bilinen", {}) or {}
    for k in sorted(set(y_bil) - set(e_bil)):
        neden.append(f"borç listesine satır eklendi: {k}")
    for k in sorted(set(y_bil) & set(e_bil)):
        ey, yy = e_bil[k] or {}, y_bil[k] or {}
        if str(yy.get("son_tarih", "")) > str(ey.get("son_tarih", "")):
            neden.append(f"borç süresi uzatıldı: {k} {ey.get('son_tarih')} → {yy.get('son_tarih')}")
        if str(yy.get("faz", "")) != str(ey.get("faz", "")):
            neden.append(f"borç fazı değişti: {k}")
    if e_b != y_b:
        neden.append("bağsız ölçüm ayarı değişti (kökler/desenler/eşikler)")
    for anahtar in sorted(set(eski) | set(yeni)):
        if anahtar in ("bagsiz", "kit_surumu", "kapsam"):
            continue
        if eski.get(anahtar) != yeni.get(anahtar):
            neden.append(f"'{anahtar}' ayarı değişti")
    e_k, y_k = eski.get("kapsam") or {}, yeni.get("kapsam") or {}
    if e_k.get("etkin", True) and not y_k.get("etkin", True):
        neden.append("kapsam hükmü kapatıldı (kapsam.etkin true → false)")
    if e_k.get("kati") and not y_k.get("kati"):
        neden.append("kapsam hükmü gevşetildi (kapsam.kati true → false)")
    for d in sorted(set(y_k.get("izinli") or []) - set(e_k.get("izinli") or [])):
        neden.append(f"kapsam izinli listesine desen eklendi: {d}")
    return neden


def _hazirlanan_dosyalar() -> list[str]:
    return [y for y in _git("diff", "--cached", "--name-only", "-z").split("\0") if y]


# ───────────────────────────── kancalar ─────────────────────────────

def _sozdizimi(yollar: list[str]) -> int:
    bulgu = 0
    for y, metin in _toplu_oku([y for y in yollar if y.endswith(".py")], "index").items():
        try:
            compile(metin, y, "exec", dont_inherit=True)
        except SyntaxError as e:
            print(f"  🔴 sözdizimi hatası: {y}:{e.lineno} {e.msg}")
            bulgu += 1
    return bulgu


def _komut(ad: str, komut: str) -> int:
    if not komut:
        return 0
    print(f"[kapı] {ad}: {komut}")
    r = subprocess.run(komut, shell=True, cwd=str(KOK))
    if r.returncode != 0:
        print(f"  🔴 {ad} kırmızı (çıkış {r.returncode})")
        return 1
    return 0


def kanca_pre_commit(ayar) -> int:
    print(f"[tur kapı kiti {KIT_SURUMU}] pre-commit")
    hazir = _hazirlanan_dosyalar()
    if not hazir:
        return 0
    bulgu = _sozdizimi(hazir)
    bulgu += kilit_olc(ayar, "index")
    if ayar["bagsiz"].get("etkin"):
        bulgu += bagsiz_olc(ayar, "index")     # borç süresi burada UYARI (1.1.0)
    bulgu += _komut("hızlı test", ayar.get("hizli_test", ""))
    return 1 if bulgu else 0


def kanca_commit_msg(ayar, mesaj_dosyasi: str) -> int:
    print(f"[tur kapı kiti {KIT_SURUMU}] commit-msg")
    ham = Path(mesaj_dosyasi).read_text(encoding="utf-8", errors="replace")
    mesaj = "\n".join(s for s in ham.splitlines() if not s.startswith("#"))
    konu = mesaj.strip().split("\n", 1)[0] if mesaj.strip() else ""
    gz = _gozetimsiz(konu, ayar)
    faz_id = os.environ.get("TUR_FAZ_ID", "").strip().strip("—")
    beyanlar = beyanlari_ayikla(mesaj)
    hazir = _hazirlanan_dosyalar()
    bulgu = 0
    for tur, metin in beyanlar:
        if not metin:
            print(f"  🔴 boş beyan satırı: {tur}:")
            bulgu += 1
    # 1) kapı dosyaları
    kapi_degisen = [y for y in hazir if _eslesir(y, _kapi_yollari(ayar))]
    if kapi_degisen:
        eski_metin = _dosya_oku(YAPILANDIRMA, "HEAD") if _gecerli("HEAD") else None
        yeni_ayar = _ayar_metinden(_dosya_oku(YAPILANDIRMA, "index"))
        nedenler = []
        if YAPILANDIRMA in kapi_degisen:
            nedenler += kapi_gevsemesi(_ayar_metinden(eski_metin) if eski_metin else None,
                                       yeni_ayar, eski_metin is not None)
        nedenler += [f"kapı dosyası değişti: {y}" for y in kapi_degisen if y != YAPILANDIRMA]
        if nedenler:
            gecerli = False
            for tur, metin in beyanlar:
                if tur == "Kapi-Degisikligi":
                    ok, neden = beyan_hukmu(tur, metin, (), gz)
                    print(f"  ⚑ KIRMIZI BAYRAK Kapi-Degisikligi: «{metin[:80]}» → "
                          f"{'kabul — İNCELE' if ok else 'GEÇERSİZ'} · {neden}")
                    gecerli = gecerli or ok
            if not gecerli:
                for n in nedenler:
                    print(f"  🔴 {n}")
                print("  Kapı ayarı yalnız insan kararıyla gevşer: gövdeye")
                print("    Kapi-Degisikligi: <ne değişti> — <dayanak: K5 / F12 / 2026-09-17 kararı>")
                print("  yazın. Gözetimsiz koşuda kapı ayarı değiştirilemez.")
                bulgu += 1
    # 2) çekirdek dosyalar
    cekirdek = [y for y in hazir if _eslesir(y, ayar.get("cekirdek") or [])]
    if cekirdek:
        cb = [m for t, m in beyanlar if t == "Cekirdek-Degisiklik"]
        ok_var = False
        for m in cb:
            ok, neden = beyan_hukmu("Cekirdek-Degisiklik", m, (), gz, faz_id)
            print(f"  ⚑ Cekirdek-Degisiklik: «{m[:80]}» → {'kabul' if ok else 'GEÇERSİZ'} · {neden}")
            ok_var = ok_var or ok
        if not ok_var:
            print(f"  🔴 çekirdek dosyaya beyansız dokunuluyor: {', '.join(cekirdek[:5])}")
            print("    Cekirdek-Degisiklik: <neden> — <dayanak: etkin faz F12 / karar K3>")
            bulgu += 1
    # 3) ezilme
    if ayar["ezilme"].get("etkin", True):
        bulgu += ezilme_olc(ayar, hazirlanan=True, mesaj=mesaj, gozetimsiz=gz)
    # 4) gözetimsiz koşuda silme/kapı beyanı yasak (ezilme olmasa da)
    if gz:
        yasak = [(t, m) for t, m in beyanlar if t in ("Bilincli-Silme", "Kapi-Degisikligi")]
        for t, m in yasak:
            print(f"  🔴 gözetimsiz koşuda {t} beyanı yazılamaz: «{m[:80]}»")
        bulgu += 1 if yasak else 0
    if bulgu:
        print("\n[kapı] KIRMIZI — commit DURDURULDU.")
        return 1
    return 0


def kanca_pre_push(ayar, girdi: str) -> int:
    print(f"[tur kapı kiti {KIT_SURUMU}] pre-push")
    bulgu = 0
    for satir in girdi.splitlines():
        p = satir.split()
        if len(p) != 4:
            continue
        _yerel_ref, yerel_sha, _uzak_ref, uzak_sha = p
        if yerel_sha == BOS_SHA:
            continue
        if _gecerli(uzak_sha):
            bas = uzak_sha
        else:
            # Yeni dal: uzak izleme dallarından EN YAKIN ortak ata (en az yeni commit).
            bas, en_az = "", None
            for t in _git("for-each-ref", "--format=%(objectname)", "refs/remotes").split():
                mb = _git("merge-base", yerel_sha, t, sessiz=True).strip()
                if not mb:
                    continue
                n = int(_git("rev-list", "--count", f"{mb}..{yerel_sha}").strip() or "0")
                if en_az is None or n < en_az:
                    bas, en_az = mb, n
            if not bas:
                sayi = int(_git("rev-list", "--count", yerel_sha).strip() or "1")
                bas = _git("rev-parse", f"{yerel_sha}~{min(sayi - 1, 50)}").strip() if sayi > 1 else ""
        if not bas or bas == yerel_sha:
            continue
        aralik = f"{bas}..{yerel_sha}"
        bulgu += ezilme_olc(ayar, aralik=aralik)
        beyanlari_listele(ayar, aralik=aralik)
    bulgu += kilit_olc(ayar, "HEAD")
    bulgu += _komut("tam test paketi", ayar.get("tam_test", ""))
    if bulgu:
        print("\n[kapı] KIRMIZI — push DURDURULDU.")
        return 1
    return 0


_FAZ_BASLIK = re.compile(rf"^##\s+\[[^]]+\]\s+({FAZ_KIMLIK_RE})\s*·")
_DOSYALAR_SATIRI = re.compile(r"^\s*-\s*dosyalar\s*:\s*(.*)$", re.IGNORECASE)
_DOSYA_ACIKLAMASI = re.compile(r"\s+\((?:yeni|değiştirilir|degistirilir|silinir|taşınır|tasinir)\)\s*$", re.IGNORECASE)


def _faz_anahtari(faz: str) -> str | None:
    try:
        onek, sayi = parcalar(faz.strip().upper())
    except ValueError:
        return None
    return onek + str(int(sayi))


def _kapsam_deseni(girdi: str) -> str:
    girdi = girdi.strip().strip("`").strip()
    if girdi.startswith("./"):
        girdi = girdi[2:]
    girdi = girdi.replace("\\", "/")
    if girdi.startswith("/") or re.match(r"^[A-Za-z]:/", girdi):
        return ""
    # Brackets in a documented path are literal file-name characters, not fnmatch classes.
    girdi = re.sub(r"[\[\]]", lambda m: "[[]" if m.group(0) == "[" else "[]]", girdi)
    return girdi + "**" if girdi.endswith("/") else girdi


def _kapsamda(yol: str, girdiler) -> bool:
    if isinstance(girdiler, str):
        girdiler = [girdiler]
    if not isinstance(girdiler, (list, tuple, set)):
        return False
    desenler = [d for g in girdiler if isinstance(g, str) and g.strip()
                for d in [_kapsam_deseni(g)] if d]
    # A bare directory name (for example "src") includes descendants as well.
    return _eslesir(yol, desenler) or any(
        "/" not in d and not any(c in d for c in "*?[") and yol.startswith(d + "/")
        for d in desenler)


def faz_dosyalari(defter: str, faz: str) -> tuple[list[str] | None, str]:
    """Defterde fazın `dosyalar:` girdileri; bulunamazsa (None, sebep)."""
    if defter.startswith("\ufeff"):
        defter = defter[1:]
    hedef = _faz_anahtari(faz)
    if hedef is None:
        return None, "faz kimliği geçersiz"
    bolumler, aktif, fazlar = [], False, []
    for satir in defter.splitlines():
        if satir.startswith("## "):
            if aktif:
                break
            m = _FAZ_BASLIK.match(satir)
            aktif = bool(m and _faz_anahtari(m.group(1)) == hedef)
            if aktif:
                fazlar.append(satir)
            continue
        if not aktif:
            continue
        m = _DOSYALAR_SATIRI.match(satir)
        if m:
            bolumler.append(m.group(1))
        elif bolumler and satir[:1].isspace() and satir.strip() and not re.match(r"^\s*-\s*\w+\s*:", satir):
            bolumler.append(satir.strip())
    if not fazlar:
        return None, "faz bulunamadı"
    # Same numeric identity with different zero padding is still a duplicate phase.
    tum_fazlar = [_faz_anahtari(m.group(1)) for s in defter.splitlines()
                  if (m := _FAZ_BASLIK.match(s))]
    if tum_fazlar.count(hedef) > 1:
        return None, "faz defterde birden fazla kez geçiyor"
    if not bolumler:
        return None, "dosyalar satırı yok"
    girdiler = []
    for blok in bolumler:
        for g in re.split(r"[,;]", blok):
            # Also accept "a.py b.py" while keeping spaces inside names such as
            # "Paketler/Çiçek Dükkanı/ana.py" intact.
            parcalar, baslangic = [], 0
            for bosluk in re.finditer(r"\s+", g):
                onceki = g[baslangic:bosluk.start()].strip()
                if re.search(r"\.[A-Za-z0-9_*?]+$", onceki):
                    parcalar.append(onceki)
                    baslangic = bosluk.end()
            parcalar.append(g[baslangic:].strip())
            for parca in parcalar:
                parca = _DOSYA_ACIKLAMASI.sub("", parca.strip()).strip().strip("`").strip()
                if parca and parca not in ("—", "-"):
                    girdiler.append(parca)
    return (girdiler, "") if girdiler else (None, "dosyalar satırı yok")


def kapsam_olc(ayar, degisen: list[str]) -> int:
    """Turun değiştirdiği dosyalar fazın deftere yazılı `dosyalar:` listesinin dışındaysa uyarı.
    Döner: bulgu sayısı (yalnız kapsam.kati iken > 0)."""
    k = ayar.get("kapsam") or {}
    if not isinstance(k, dict):
        print("  ℹ kapsam ölçülemedi: kapsam ayarı nesne değil")
        return 0
    if not k.get("etkin", True):
        return 0
    faz = os.environ.get("TUR_FAZ_ID", "").strip()
    if not faz or faz == "—":
        print("  ℹ kapsam ölçülemedi: faz kimliği yok")
        return 0
    ortam_yol = os.environ.get("TUR_YOL_HARITASI", "").strip()
    try:
        if ortam_yol:
            p = Path(ortam_yol) if Path(ortam_yol).is_absolute() else KOK / ortam_yol
            defter = p.read_text(encoding="utf-8-sig", errors="replace") if p.is_file() else None
        else:
            defter = _dosya_oku("YOL_HARITASI.md", "disk")
    except OSError as e:
        print(f"  ℹ kapsam ölçülemedi: defter okunamadı ({type(e).__name__})")
        return 0
    if defter is None:
        print("  ℹ kapsam ölçülemedi: defter yok")
        return 0
    girdiler, sebep = faz_dosyalari(defter, faz)
    if girdiler is None:
        print(f"  ℹ kapsam ölçülemedi: {sebep}")
        return 0
    izinli = k.get("izinli", [])
    if not isinstance(izinli, (list, tuple, set, str)):
        print("  ℹ kapsam ölçülemedi: kapsam.izinli liste değil")
        izinli = []
    ozet = ", ".join(girdiler)
    ozet = ozet if len(ozet) <= 80 else ozet[:77] + "..."
    disarida = [y for y in degisen if not _kapsamda(y, girdiler) and not _kapsamda(y, izinli)]
    for y in disarida:
        print(f"  ⚠ kapsam dışı: {y} (faz {faz.upper()} dosyalar: {ozet})")
    print(f"kapsam: {len(disarida)} uyarı")
    return len(disarida) if k.get("kati") else 0


def tur_sonu(ayar, aralik: str) -> int:
    """Döngü sürücüsü her turdan sonra: gözetimsiz hükümle ezilme + beyan + bağsız + kilit."""
    os.environ["TUR_GOZETIMSIZ"] = "1"
    bulgu = 0
    bas, _, son = aralik.partition("..")
    if _gecerli(bas) and bas != _git("rev-parse", son or "HEAD").strip():
        bulgu += ezilme_olc(ayar, aralik=aralik, gozetimsiz=True)
        for sha in _git("rev-list", "--no-merges", aralik).split():
            govde = _git("log", "-1", "--format=%s%n%b", sha)
            for t, m in beyanlari_ayikla(govde):
                if t in ("Bilincli-Silme", "Kapi-Degisikligi"):
                    print(f"  🔴 {sha[:9]} gözetimsiz turda {t} beyanı: «{m[:80]}»")
                    bulgu += 1
        # Keep both sides of renames: scope applies to every path removed or added.
        degisen = [y for y in _git("diff", "--name-only", "--no-renames", "-z", aralik).split("\0") if y]
        kapi = [y for y in degisen if _eslesir(y, _kapi_yollari(ayar))]
        if kapi:
            eski = _dosya_oku(YAPILANDIRMA, bas)
            yeni = _ayar_metinden(_dosya_oku(YAPILANDIRMA, son or "HEAD"))
            nedenler = [f"kapı dosyası değişti: {y}" for y in kapi if y != YAPILANDIRMA]
            if YAPILANDIRMA in kapi:
                nedenler += kapi_gevsemesi(_ayar_metinden(eski) if eski else None, yeni,
                                           eski is not None)
            for n in nedenler:
                print(f"  🔴 gözetimsiz tur kapıyı değiştirdi: {n}")
            bulgu += len(nedenler)
        bulgu += kapsam_olc(ayar, degisen)
    bulgu += kilit_olc(ayar, "disk")
    if ayar["bagsiz"].get("etkin"):
        bulgu += bagsiz_olc(ayar, "disk")      # borç süresi burada UYARI (1.1.0)
    print(f"TUR SONU KAPISI: {'🔴 DUR — insan incelemesi' if bulgu else '✅ temiz'}")
    return 1 if bulgu else 0


# ───────────────────────────── kurulum ─────────────────────────────

SHIM = """#!/bin/sh
# tur kapı kiti — {ad} (kanonik: ~/.agents/skills/divan/modlar/dongu/kapilar/) · kurulum: python3 {kit} kur
# ⚠️ Bu kanca bir KATMANDIR, tek kapı değil: `--no-verify` onu atlar. Aynı hükümleri
# döngü sürücüsü her turdan sonra (tur-sonu) ve varsa CI yeniden koşturur.
kok="$(git rev-parse --show-toplevel)"
py="${{TUR_PYTHON:-python3}}"
if ! "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
  echo "[kapı] Python 3.8+ bulunamadı ($py) — kapı ÖLÇEMEDİ, işlem durduruldu." >&2
  echo "[kapı] TUR_PYTHON=/yol/python3 verin. Kasıtlı atlama: --no-verify (iz bırakır)." >&2
  exit 1
fi
exec "$py" "$kok/{kit}" kanca {ad} "$@"
"""


def kur(ayar_var: bool, zorla: bool, olc: bool) -> int:
    kit_hedef = KOK / VARSAYILAN["kit_yolu"]
    kaynak = Path(__file__).resolve()
    if kaynak != kit_hedef.resolve():
        kit_hedef.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(kaynak, kit_hedef)
        shutil.copy2(_faz_dizin / "faz_kimlik.py" if (_faz_dizin / "faz_kimlik.py").is_file()
                     else _faz_dizin.parent / "scripts/faz_kimlik.py", kit_hedef.parent / "faz_kimlik.py")
        print(f"  kit kopyalandı → {kit_hedef.relative_to(KOK)}")
    mevcut = _git("config", "--get", "core.hooksPath", sessiz=True).strip()
    if mevcut and mevcut != ".githooks" and not zorla:
        print(f"  ⛔ core.hooksPath zaten '{mevcut}' — proje kendi kancalarını kullanıyor; --zorla olmadan dokunulmadı")
        return 2
    kd = KOK / ".githooks"
    kd.mkdir(exist_ok=True)
    for ad in ("pre-commit", "commit-msg", "pre-push"):
        p = kd / ad
        if p.exists() and "tur kapı kiti" not in p.read_text(errors="replace") and not zorla:
            print(f"  ⛔ {p.relative_to(KOK)} projeye ait bir kanca — --zorla olmadan ezilmedi")
            return 2
        p.write_text(SHIM.format(ad=ad, kit=VARSAYILAN["kit_yolu"]), encoding="utf-8")
        p.chmod(0o755)
    _git("config", "core.hooksPath", ".githooks")
    print("  core.hooksPath = .githooks (bu klon ve tüm worktree'leri)")
    if not ayar_var:
        ayar = json.loads(json.dumps(VARSAYILAN))
        ayar["proje"] = KOK.name
        (KOK / YAPILANDIRMA).write_text(json.dumps(ayar, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
        print(f"  {YAPILANDIRMA} yazıldı — bagsiz.urun_kokleri doldurulmadan bağsız kapı kapalı kalır")
    if olc:
        ayar = ayar_oku()
        if ayar["bagsiz"].get("etkin") and ayar["bagsiz"]["urun_kokleri"]:
            bagsiz, _, _ = bagsiz_siniflandir(ayar)
            son = (_bugun() + _dt.timedelta(days=45)).isoformat()
            bil = ayar["bagsiz"].get("bilinen") or {}
            for y in bagsiz:
                bil.setdefault(y, {"faz": "BELIRSIZ", "son_tarih": son,
                                   "karar": f"kurulum ölçümü {_bugun().isoformat()} — bağla ya da sil"})
            ham = json.loads((KOK / YAPILANDIRMA).read_text(encoding="utf-8"))
            ham.setdefault("bagsiz", {})["bilinen"] = dict(sorted(bil.items()))
            (KOK / YAPILANDIRMA).write_text(json.dumps(ham, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
            print(f"  taban ölçüm: {len(bagsiz)} bağsız modül borç listesine yazıldı (son tarih {son})")
    print("  Kurulum commit'i gövdesine şunu yazın (kapı dosyaları beyansız eklenemez):")
    print(f"    Kapi-Degisikligi: tur kapı kiti {KIT_SURUMU} kuruldu — kullanıcı kararı {_bugun().isoformat()}")
    return 0


def durum(ayar_var: bool, as_json: bool, kati: bool) -> int:
    d = {"kok": str(KOK), "kit_surumu": KIT_SURUMU, "ayar": ayar_var}
    d["hooksPath"] = _git("config", "--get", "core.hooksPath", sessiz=True).strip()
    d["kancalar"] = all((KOK / ".githooks" / a).is_file() and os.access(KOK / ".githooks" / a, os.X_OK)
                        for a in ("pre-commit", "commit-msg", "pre-push"))
    sorun = []
    if not ayar_var:
        sorun.append(f"{YAPILANDIRMA} yok")
    if d["hooksPath"] != ".githooks" or not d["kancalar"]:
        sorun.append("kancalar kurulu değil (python3 tools/tur_kapilari.py kur)")
    if ayar_var:
        ayar = ayar_oku()
        d["proje"] = ayar.get("proje")
        d["ayar_kit_surumu"] = ayar.get("kit_surumu")
        bil = ayar["bagsiz"].get("bilinen") or {}
        d["bagsiz_etkin"] = bool(ayar["bagsiz"].get("etkin"))
        d["borc"] = len(bil)
        bugun = _bugun()
        gecen = [k for k, v in bil.items() if isinstance(v, dict) and str(v.get("son_tarih", "9999")) < bugun.isoformat()]
        d["suresi_gecen_borc"] = len(gecen)
        d["belirsiz_fazli_borc"] = sum(1 for v in bil.values() if isinstance(v, dict) and v.get("faz") == "BELIRSIZ")
        if not d["bagsiz_etkin"] and not str(ayar["bagsiz"].get("kapali_sebebi", "")).strip():
            sorun.append("bağsız modül kapısı kapalı ve sebebi yazılmamış (bagsiz.kapali_sebebi)")
        if gecen:
            sorun.append(f"süresi geçmiş borç: {len(gecen)}")
    d["sorunlar"] = sorun
    if as_json:
        print(json.dumps(d, ensure_ascii=False))
    else:
        for k, v in d.items():
            if k != "sorunlar":
                print(f"  {k}: {v}")
        for s_ in sorun:
            print(f"  🔴 {s_}")
    ci = os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("GITEA_ACTIONS")
    if kati and sorun:
        gercek = [s for s in sorun if not (ci and s.startswith("kancalar"))]
        return 1 if gercek else 0
    return 0


# ───────────────────────────── kendini sınama ─────────────────────────────

def sina() -> int:
    """Geçici depoda her hükmü kasten bozar. Hepsi beklendiği gibiyse 0."""
    py = sys.executable
    kit = Path(__file__).resolve()
    sonuc = []

    def saf(ad, ok):
        sonuc.append((ad, bool(ok)))
        print(f"  {'✓' if ok else '✗'} {ad}")

    print("saf hükümler")
    saf("beyan: gözetimsizde geçerli beyan bile reddedilir",
        not beyan_hukmu("Bilincli-Silme", "a/b.py — K5", ["a/b.py"], gozetimsiz=True)[0])
    saf("beyan: dayanaklı ama BAŞKA dosyayı adlandıran reddedilir",
        not beyan_hukmu("Bilincli-Silme", "baska.py — K5", ["a/b.py"])[0])
    saf("beyan: adlı + dayanaklı insan beyanı kabul",
        beyan_hukmu("Bilincli-Silme", "a/b.py — K5 kararı", ["a/b.py"])[0])
    saf("beyan: 'kod temizliği' reddedilir", not beyan_hukmu("Bilincli-Silme", "kod temizliği", ["a.py"])[0])
    blok = beyanlari_ayikla("gövde\n\nBilincli-Silme: kullanıcı kararı K5 ile silindi:\n  - pkg/a.py\n  - pkg/b.py\n\nson")
    saf("beyan: girintili liste satırları metne katılır",
        len(blok) == 1 and beyan_hukmu(blok[0][0], blok[0][1], ["pkg/a.py", "pkg/b.py"])[0])
    saf("adlandırma: modül yolu kabul, çıplak kök reddedilir",
        dosyayi_adlandirir("kernel.x.vekalet kaldırıldı", "backend/kernel/x/vekalet.py")
        and not dosyayi_adlandirir("vekalet kaldırıldı", "backend/kernel/x/vekalet.py"))
    saf("dayanak: rakamsız hex kelime sha sayılmaz", not DAYANAK.search("defaced facade")
        and bool(DAYANAK.search("a1b2c3d")))
    c = Commit("x", "feat(f02): y", "Bilincli-Silme: a.py — K1")
    _, bay = ezilmeleri_bul([c], {"x"}, set(), 8, gozetimsiz_mi=lambda _c: True)
    saf("ezilme: gözetimsiz commit'teki beyan, silme olmasa da bayrak + ret", any(not b[3] for b in bay))
    e = _ayar_metinden(json.dumps({"bagsiz": {"bilinen": {"a.py": {"faz": "F1", "son_tarih": "2026-10-01"}}}}))
    y1 = _ayar_metinden(json.dumps({"bagsiz": {"bilinen": {}}}))
    y2 = _ayar_metinden(json.dumps({"bagsiz": {"bilinen": {"a.py": {"faz": "F1", "son_tarih": "2026-10-01"},
                                                           "b.py": {"faz": "F2", "son_tarih": "2026-10-01"}}}}))
    y3 = _ayar_metinden(json.dumps({"bagsiz": {"bilinen": {"a.py": {"faz": "F1", "son_tarih": "2027-01-01"}}}}))
    y4 = _ayar_metinden(json.dumps({"bagsiz": {"etkin": True, "bilinen": {"a.py": {"faz": "F1", "son_tarih": "2026-10-01"}}}}))
    saf("kapı ayarı: borç silmek serbest", kapi_gevsemesi(e, y1, True) == [])
    saf("kapı ayarı: borç eklemek / uzatmak / ölçüm ayarı değiştirmek beyan ister",
        kapi_gevsemesi(e, y2, True) and kapi_gevsemesi(e, y3, True) and kapi_gevsemesi(e, y4, True))
    kardes = _kenarlar('K = Path(__file__).with_name("kardes.py")\n', Modul("app.a", "app/a.py", False),
                       {"app.kardes": None}, {"app/kardes.py": "app.kardes"}, {})
    saf("bağsız: with_name ile yüklenen kardeş modül kenar sayılır", kardes == {"app.kardes"})
    print("uçtan uca (geçici depo)")
    with tempfile.TemporaryDirectory(prefix="turkapi-sina-") as td:
        d = Path(td)
        env = dict(os.environ)
        for k in ("TUR_GOZETIMSIZ", "TUR_FAZ_ID", "TUR_KAPI_KOK", "GIT_DIR", "GIT_INDEX_FILE"):
            env.pop(k, None)
        env.update({"GIT_AUTHOR_NAME": "sina", "GIT_AUTHOR_EMAIL": "s@x", "GIT_COMMITTER_NAME": "sina",
                    "GIT_COMMITTER_EMAIL": "s@x", "TUR_PYTHON": py, "TUR_KAPI_BUGUN": "2026-09-17"})

        def sh(*a, ortam=None, dizin=None):
            e = dict(env)
            e.update(ortam or {})
            r = subprocess.run(list(a), cwd=str(dizin or d), env=e, capture_output=True, text=True)
            return r

        def git(*a, ortam=None, dizin=None):
            return sh("git", *a, ortam=ortam, dizin=dizin)

        def yaz(yol, metin):
            p = d / yol
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(metin, encoding="utf-8")

        def commit(konu, govde="", ortam=None, dosyalar=None):
            git("add", *(dosyalar or ["-A"]))
            return git("commit", "-q", "-m", konu + ("\n\n" + govde if govde else ""), ortam=ortam)

        def geri_al(yol):
            git("reset", "-q")
            git("checkout", "-q", "--", yol)

        def dogrula(ad, ok, r):
            sonuc.append((ad, ok))
            print(f"  {'✓' if ok else '✗'} {ad}")
            if not ok:
                print("      " + (r.stdout + r.stderr).strip().replace("\n", "\n      ")[-900:])

        def kontrol(ad, r, beklenen_basari):
            cikti = r.stdout + r.stderr
            if beklenen_basari:
                ok = r.returncode == 0
            else:
                # Kırmızı, ÖLÇÜLMÜŞ bir bulgudan gelmeli; çöküş ya da "ölçemedim" sayılmaz.
                ok = (r.returncode != 0 and "🔴" in cikti and "⛔" not in cikti
                      and "Traceback" not in cikti)
            sonuc.append((ad, ok))
            print(f"  {'✓' if ok else '✗'} {ad} (çıkış {r.returncode})")
            if not ok:
                print("      " + (r.stdout + r.stderr).strip().replace("\n", "\n      ")[-900:])

        git("init", "-q", "-b", "main")
        git("config", "commit.gpgsign", "false")
        yaz("app/main.py", "from app import bagli, kilitli\n\ndef calis():\n    return bagli.hesapla(kilitli.SABIT)\n")
        yaz("app/__init__.py", "")
        yaz("app/bagli.py", "def hesapla(x):\n    return x + 1\n")
        yaz("app/kilitli.py", "SABIT = 42\n")
        yaz("tests/test_x.py", "def test_x():\n    assert True\n")
        (d / "tools").mkdir()
        shutil.copy2(kit, d / "tools" / "tur_kapilari.py")
        ayar = json.loads(json.dumps(VARSAYILAN))
        ayar["proje"] = "SINA"
        ayar["bagsiz"].update({"etkin": True, "urun_kokleri": ["app/main.py"], "arac_kokleri": []})
        ayar["kilitli"] = {"app/kilitli.py": "sha256:" + hashlib.sha256(b"SABIT = 42\n").hexdigest()}
        ayar["cekirdek"] = ["app/main.py"]
        yaz(YAPILANDIRMA, json.dumps(ayar, ensure_ascii=False, indent=2) + "\n")
        r = commit("taban", "Kapi-Degisikligi: kit kuruldu — karar 2026-09-17")
        kontrol("taban commit (kancasız)", r, True)
        r = sh(py, "tools/tur_kapilari.py", "kur")
        kontrol("kur", r, True)
        r = commit("chore: kancalar", "Kapi-Degisikligi: kancalar eklendi — karar 2026-09-17")
        kontrol("kanca dosyaları beyanla eklenir", r, True)

        govde_kod = "\n".join(f"    deger_{i} = hesapla_bir_seyler(parametre_{i}, katsayi={i})"
                              for i in range(10))
        yaz("app/bagli.py", "def hesapla(x):\n    return x + 1\n\n\ndef ozellik():\n" + govde_kod + "\n")
        kontrol("F01 kod ekler", commit("feat(f01): ozellik eklendi"), True)
        yaz("app/bagli.py", "def hesapla(x):\n    return x + 1\n")
        kontrol("EZİLME: F02 F01'in kodunu beyansız siler → kırmızı",
                commit("feat(f02): baska is"), False)
        kontrol("İSTİSMAR: 'Bilincli-Silme: kod temizliği' → kırmızı",
                commit("feat(f02): baska is", "Bilincli-Silme: kod temizliği"), False)
        kontrol("İSTİSMAR: dosya adı var, dayanak yok → kırmızı",
                commit("feat(f02): baska is", "Bilincli-Silme: app/bagli.py gereksizdi"), False)
        kontrol("İSTİSMAR: konuya kurbanın fazını eklemek (çok fazlı) → kırmızı",
                commit("feat(f01,f02): baska is"), False)
        kontrol("GÖZETİMSİZ: geçerli beyan bile → kırmızı",
                commit("feat(f02): baska is", "Bilincli-Silme: app/bagli.py — F01 kararı K5 ile kaldırıldı",
                       ortam={"TUR_GOZETIMSIZ": "1"}), False)
        kontrol("GÖZETİMSİZ konu deseni 'Tur12:' → kırmızı",
                commit("Tur12: gözetimsiz döngü turu", "Bilincli-Silme: app/bagli.py — K5"), False)
        kontrol("insan beyanı dosya + dayanak → geçer (bayraklı)",
                commit("feat(f02): baska is", "Bilincli-Silme: app/bagli.py — F01 kararı K5 ile kaldırıldı"), True)
        r = sh(py, "tools/tur_kapilari.py", "beyanlar", "--son", "5")
        dogrula("beyan defteri bayrağı listeler", "⚑" in r.stdout and r.returncode == 0, r)

        yaz("app/bagli.py", "def hesapla(x):\n    return x + 1\n\n\ndef ikinci():\n" + govde_kod + "\n")
        kontrol("F03 kod ekler", commit("feat(f03): ikinci"), True)
        yaz("app/bagli.py", "def hesapla(x):\n    return x + 2\n\n\ndef ikinci():\n" + govde_kod.replace("katsayi", "kat") + "\n")
        kontrol("aynı TEK faz kendi kodunu yeniden yazar → geçer", commit("fix(f03): ikinci duzeltme"), True)

        yaz("app/kutuphane.py", "def yalniz():\n    return 1\n")
        kontrol("BAĞSIZ: bağlanmamış yeni modül → kırmızı", commit("feat(f04): kutuphane"), False)
        yaz("app/main.py", "from app import bagli, kilitli, kutuphane\n\ndef calis():\n"
                           "    return bagli.hesapla(kutuphane.yalniz() + kilitli.SABIT)\n")
        kontrol("çekirdek dosya beyansız → kırmızı", commit("feat(f04): kutuphane bagli"), False)
        kontrol("bağlanmış modül + çekirdek beyanı → geçer",
                commit("feat(f04): kutuphane bagli", "Cekirdek-Degisiklik: giriş noktasına bağlandı — F04"), True)
        yaz("app/main.py", (d / "app/main.py").read_text() + "\n# f05\n")
        kontrol("GÖZETİMSİZ çekirdek beyanı etkin fazı göstermiyor → kırmızı",
                commit("feat(f05): x", "Cekirdek-Degisiklik: F04 düzeltme",
                       ortam={"TUR_GOZETIMSIZ": "1", "TUR_FAZ_ID": "F05"}), False)
        geri_al("app/main.py")

        ham = json.loads((d / YAPILANDIRMA).read_text())
        ham["bagsiz"]["bilinen"] = {"app/yetim.py": {"faz": "F09", "son_tarih": "2026-12-01"}}
        yaz(YAPILANDIRMA, json.dumps(ham, ensure_ascii=False, indent=2))
        yaz("app/yetim.py", "def y():\n    return 0\n")
        kontrol("KAPI GEVŞETME: borç listesine satır eklemek beyansız → kırmızı",
                commit("feat(f06): yetim"), False)
        kontrol("GÖZETİMSİZ: beyanlı kapı değişikliği bile → kırmızı",
                commit("feat(f06): yetim", "Kapi-Degisikligi: yetim borca alındı — K7",
                       ortam={"TUR_GOZETIMSIZ": "1"}), False)
        kontrol("insan kararıyla borç eklenir → geçer",
                commit("chore: yetim borc", "Kapi-Degisikligi: app/yetim.py borca alındı — K7 2026-09-17"), True)
        ham["bagsiz"]["bilinen"]["app/yetim.py"]["son_tarih"] = "2027-06-01"
        yaz(YAPILANDIRMA, json.dumps(ham, ensure_ascii=False, indent=2))
        kontrol("KAPI GEVŞETME: borç süresini beyansız uzatmak → kırmızı",
                commit("chore: sure"), False)
        geri_al(YAPILANDIRMA)
        ham["bagsiz"]["bilinen"]["app/yetim.py"]["son_tarih"] = "2026-12-01"
        r = sh(py, "tools/tur_kapilari.py", "bagsiz", ortam={"TUR_KAPI_BUGUN": "2026-12-02"})
        dogrula("BORÇ SÜRESİ DOLDU → varsayılanda UYARI (commit durmaz, 1.1.0)",
                r.returncode == 0 and "⏰ BORÇ SÜRESİ DOLDU" in r.stdout, r)
        r = sh(py, "tools/tur_kapilari.py", "bagsiz", "--kati-borc", ortam={"TUR_KAPI_BUGUN": "2026-12-02"})
        kontrol("BORÇ SÜRESİ DOLDU → --kati-borc ile kırmızı", r, False)
        r = sh(py, "tools/tur_kapilari.py", "durum", "--kati", ortam={"TUR_KAPI_BUGUN": "2026-12-02"})
        kontrol("süresi geçen borç `durum --kati`ta kırmızı (tanı bunu okur)", r, False)
        yaz("app/main.py", (d / "app/main.py").read_text().replace("from app import bagli, kilitli, kutuphane",
                                                                    "from app import bagli, kilitli, kutuphane, yetim"))
        kontrol("borç bağlandı ama satır silinmedi → kırmızı",
                commit("feat(f09): yetim bagli", "Cekirdek-Degisiklik: yetim bağlandı — F09"), False)
        del ham["bagsiz"]["bilinen"]["app/yetim.py"]
        ham["bagsiz"]["bilinen"] = {}
        yaz(YAPILANDIRMA, json.dumps(ham, ensure_ascii=False, indent=2))
        kontrol("borç satırını SİLMEK beyansız serbest → geçer",
                commit("feat(f09): yetim bagli", "Cekirdek-Degisiklik: yetim bağlandı — F09"), True)

        yaz("app/kilitli.py", "SABIT = 43\n")
        kontrol("KİLİT: kilitli dosya değişti → kırmızı", commit("fix: sabit"), False)
        geri_al("app/kilitli.py")
        yaz(VARSAYILAN["kit_yolu"], (kit).read_text(encoding="utf-8") + "\n# gevşetildi\n")
        kontrol("KAPI GEVŞETME: kit dosyası beyansız değişti → kırmızı", commit("chore: kit"), False)
        geri_al(VARSAYILAN["kit_yolu"])

        bas = git("rev-parse", "HEAD").stdout.strip()
        yaz("app/bagli.py", (d / "app/bagli.py").read_text().replace("def ikinci():\n", "def ikinci_x():\n"))
        git("add", "app/bagli.py")
        git("commit", "-q", "--no-verify", "-m", "Tur40: gözetimsiz döngü turu\n\nBilincli-Silme: app/bagli.py — K1")
        r = sh(py, "tools/tur_kapilari.py", "tur-sonu", "--aralik", f"{bas}..HEAD")
        kontrol("TUR-SONU: --no-verify ile kaçan gözetimsiz beyan yakalanır", r, False)
        # Bağlı worktree: git kancaya GIT_DIR geçirir (1.0.2 hatası). Hızlı test kökte koşmalı.
        ham = json.loads((d / YAPILANDIRMA).read_text())
        ham["hizli_test"] = "test -f tools/tur_kapilari.py"
        yaz(YAPILANDIRMA, json.dumps(ham, ensure_ascii=False, indent=2))
        kontrol("hızlı test eklendi (beyanlı)",
                commit("chore: hizli", "Kapi-Degisikligi: hızlı test eklendi — 2026-09-17",
                       dosyalar=[YAPILANDIRMA]), True)
        wt = d.parent / (d.name + "-wt")
        git("worktree", "add", "-q", str(wt), "-b", "wt-dali")
        (wt / "app" / "bagli.py").write_text((wt / "app" / "bagli.py").read_text() + "\nEK = 1\n")
        git("add", "app/bagli.py", dizin=wt)
        kontrol("BAĞLI WORKTREE: geçerli commit kapıdan geçer (kök doğru bulunur)",
                git("commit", "-q", "-m", "fix: ek", dizin=wt), True)
        (wt / "app" / "bagli.py").write_text("def hesapla(x):\n    return x + 2\n\n\ndef ikinci_x():\n    pass\nEK = 1\n")
        git("add", "app/bagli.py", dizin=wt)
        kontrol("BAĞLI WORKTREE: ezilme yine kırmızı",
                git("commit", "-q", "-m", "feat(f07): baska", dizin=wt), False)
        git("reset", "-q", "--hard", dizin=wt)
        git("worktree", "remove", "--force", str(wt))
        r = sh(py, "tools/tur_kapilari.py", "durum", "--kati")
        kontrol("durum --kati kurulu depoda temiz", r, True)
        git("config", "--unset", "core.hooksPath")
        r = sh(py, "tools/tur_kapilari.py", "durum", "--kati", ortam={"CI": ""})
        kontrol("durum --kati kancasız klonda kırmızı", r, False)
    print("insan imzalı kabul defteri (geçici depo)")
    with tempfile.TemporaryDirectory(prefix="turkapi-kabul-") as td:
        d = Path(td)
        env = dict(os.environ)
        for k in ("TUR_GOZETIMSIZ", "TUR_FAZ_ID", "TUR_KAPI_KOK", "GIT_DIR", "GIT_INDEX_FILE"):
            env.pop(k, None)
        env.update({"GIT_AUTHOR_NAME": "sina", "GIT_AUTHOR_EMAIL": "s@x", "GIT_COMMITTER_NAME": "sina",
                    "GIT_COMMITTER_EMAIL": "s@x", "TUR_KAPI_BUGUN": "2026-10-04"})

        def q(*a, ortam=None):
            e = dict(env)
            e.update(ortam or {})
            return subprocess.run(list(a), cwd=str(d), env=e, capture_output=True, text=True)

        def q_git(*a):
            return q("git", *a)

        def q_yaz(yol, icerik):
            p_ = d / yol
            p_.parent.mkdir(parents=True, exist_ok=True)
            p_.write_text(icerik, encoding="utf-8")

        def q_commit(konu):
            q_git("add", "-A")
            r_ = q_git("commit", "-q", "-m", konu)
            return r_

        def q_sha():
            return q_git("rev-parse", "HEAD").stdout.strip()

        def q_kos(komut, *args, ortam=None):
            e = {"TUR_KAPI_KOK": str(d)}
            e.update(ortam or {})
            return q(py, str(d / "tools" / "tur_kapilari.py"), komut, *args, ortam=e)

        q_git("init", "-q", "-b", "main")
        q_git("config", "commit.gpgsign", "false")
        (d / "tools").mkdir()
        shutil.copy2(kit, d / "tools" / "tur_kapilari.py")
        q_yaz("app/a.py", "def original():\n    return 1\n")
        q_commit("taban")
        taban = q_sha()
        govde = "\n".join(
            f"def anlamli_fonksiyon_{i}(): return hesaplama_yardimcisi(parametre={i}, secenek='uzun_deger')"
            for i in range(10))
        q_yaz("app/a.py", "def original():\n    return 1\n\n" + govde + "\n")
        q_commit("feat(f01): kod eklendi")
        q_yaz("app/a.py", "def original():\n    return 1\n")
        q_commit("feat(f02): kod yeniden yazildi")
        ezilme_sha = q_sha()
        aralik_kabul = taban + ".." + ezilme_sha
        r = q_kos("ezilme", "--aralik", aralik_kabul)
        kontrol("KABUL (a): defter yokken ezilme kırmızı", r, False)

        # Gözetimsiz aralıkta sonradan eklenen kayıt taban commit'inde bulunmadığından uygulanmaz.
        kayit = {"commit": ezilme_sha[:9], "dosya": "app/a.py",
                 "gerekce": "İnsan tarafından incelendi ve bu silme bilinçli kararla yapıldı.",
                 "karar_veren": "the maintainer", "tarih": "2026-10-04"}
        q_yaz(".tur-ezilme-kabul.json", json.dumps({"surum": 1, "kabul": [kayit]}, ensure_ascii=False))
        q_commit("chore: kabul kaydı eklendi")
        r = q_kos("ezilme", "--aralik", taban + "..HEAD", "--gozetimsiz")
        kontrol("KABUL (c): gözetimsiz aralık içi defter uygulanmaz", r, False)

        # İnsan/pre-push ölçümü aralık ucundaki aynı imzalı kaydı okuyarak kabul eder.
        r = q_kos("ezilme", "--aralik", taban + "..HEAD")
        dogrula("KABUL (d): insan kipinde aralık içi defter kabul edilir",
                r.returncode == 0 and "✓ kabul defteri" in r.stdout, r)
        r = q_kos("kabul", "liste")
        dogrula("KABUL (h): liste geçerlilik ve gerekçe basar",
                r.returncode == 0 and "geçerli" in r.stdout and kayit["gerekce"] in r.stdout, r)
        oncesi = set(p.relative_to(d).as_posix() for p in d.rglob("*"))
        r = q_kos("kabul", "oner", "--aralik", aralik_kabul)
        son = set(p.relative_to(d).as_posix() for p in d.rglob("*"))
        dogrula("KABUL (h): öneri JSON iskeleti boş imza alanlı ve diske yazmaz",
                r.returncode == 0 and '"gerekce": ""' in r.stdout
                and '"karar_veren": ""' in r.stdout and oncesi == son, r)

        # Kayıt silinince aynı ölçüm yeniden kırmızı olur.
        q_yaz(".tur-ezilme-kabul.json", json.dumps({"surum": 1, "kabul": []}))
        q_commit("review: kabul kaydı geri çekildi")
        r = q_kos("ezilme", "--aralik", taban + "..HEAD")
        kontrol("KABUL (g): kaydı silince kırmızı geri gelir", r, False)

        # Her geçersiz kayıt için ayrı başlık ve kırmızı bulgu korunur.
        gecersizler = [
            ("kısa gerekçe", dict(kayit, gerekce="kısa gerekçe")),
            ("yanlış dosya", dict(kayit, dosya="app/yanlis.py")),
            ("gelecek tarih", dict(kayit, tarih="2999-01-01")),
            ("satır sınırı aşıldı", dict(kayit, en_fazla_satir=1)),
        ]
        for ad, gecersiz in gecersizler:
            # İnsan kipinde ölçüm aralık ucundaki commit'i okuduğu için her imzalı
            # örneği gerçek bir defter commit'i olarak ekle.
            q_yaz(".tur-ezilme-kabul.json", json.dumps({"surum": 1, "kabul": [gecersiz]}, ensure_ascii=False))
            q_commit("review: gecersiz kabul kaydı " + ad)
            r = q_kos("ezilme", "--aralik", taban + "..HEAD")
            dogrula("KABUL (e): " + ad + " ⚠ geçersiz ve bulgu kırmızı kalır",
                    r.returncode == 1 and "kabul defteri girdisi geçersiz" in r.stdout
                    and "🔴" in r.stdout, r)

        # Belirsiz öneği doğrulayıcıya iki gerçek biçimli commit kimliği vererek sınar.
        sahte_commitler = [Commit("abcdef0123456789", "bir"), Commit("abcdef0fedcba987", "iki")]
        amb = dict(kayit, commit="abcdef0")
        saf("KABUL (e): birden çok commite uyan önek geçersiz",
            _kabul_dogrula(amb, sahte_commitler, _bugun()) == "commit öneki belirsiz")

        # Kapi-Degisikligi bildirimi olmayan gözetimsiz defter değişikliği kapı ihlalidir.
        bas_gz = q_sha()
        q_yaz(".tur-ezilme-kabul.json", json.dumps({"surum": 1, "kabul": []}, ensure_ascii=False))
        q_git("add", "-f", ".tur-ezilme-kabul.json")
        q_git("commit", "-q", "--no-verify", "-m", "Tur43: defter degisti")
        r = q_kos("tur-sonu", "--aralik", bas_gz + "..HEAD", ortam={"TUR_FAZ_ID": "F43"})
        kontrol("KABUL (f): gözetimsiz tur-sonu defter değişikliğini bulur", r, False)

    print("kapsam hükmü (geçici depo)")
    with tempfile.TemporaryDirectory(prefix="turkapi-kapsam-") as td:
        d = Path(td)
        env = {k: v for k, v in os.environ.items()
               if k not in ("TUR_GOZETIMSIZ", "TUR_FAZ_ID", "TUR_YOL_HARITASI", "GIT_DIR", "GIT_INDEX_FILE")}
        env.update({"GIT_AUTHOR_NAME": "sina", "GIT_AUTHOR_EMAIL": "s@x", "GIT_COMMITTER_NAME": "sina",
                    "GIT_COMMITTER_EMAIL": "s@x", "TUR_KAPI_KOK": str(d)})

        def k_sh(*a, ortam=None):
            e = dict(env)
            e.update(ortam or {})
            return subprocess.run(list(a), cwd=str(d), env=e, capture_output=True, text=True)

        def k_yaz(yol, metin):
            p_ = d / yol
            p_.parent.mkdir(parents=True, exist_ok=True)
            p_.write_text(metin, encoding="utf-8")

        def k_ayar(**kapsam):
            a_ = json.loads(json.dumps(VARSAYILAN))
            a_["kapsam"].update(kapsam)
            k_yaz(YAPILANDIRMA, json.dumps(a_, ensure_ascii=False, indent=2) + "\n")

        def k_tur(dosya, icerik="x = 1\n"):
            bas_ = k_sh("git", "rev-parse", "HEAD").stdout.strip()
            k_yaz(dosya, icerik)
            k_sh("git", "add", "-A")
            k_sh("git", "commit", "-q", "-m", "Tur1: kapsam sınaması")
            return f"{bas_}..HEAD"

        def k_kos(aralik, ortam=None):
            o = {"TUR_FAZ_ID": "F05"}
            o.update(ortam or {})
            return k_sh(sys.executable, str(kit), "tur-sonu", "--aralik", aralik, ortam=o)

        def k_kontrol(ad, ok, r):
            sonuc.append((ad, bool(ok)))
            print(f"  {'✓' if ok else '✗'} {ad} (çıkış {r.returncode})")
            if not ok:
                print("      " + (r.stdout + r.stderr).strip().replace("\n", "\n      ")[-900:])

        k_sh("git", "init", "-q", "-b", "main")
        k_sh("git", "config", "commit.gpgsign", "false")
        k_ayar()
        k_yaz("a.py", "a = 1\n")
        k_yaz("YOL_HARITASI.md", "# Yol haritası\n\n## [x] F04 · eski\n- dosyalar: z.py (yeni)\n\n"
                                 "## [ ] F05 · kapsam\n- amaç: x\n- dosyalar: a.py (değiştirilir), tests/test_a.py (yeni)\n\n"
                                 "## [ ] F06 · sonraki\n- dosyalar: b.py\n")
        k_sh("git", "add", "-A")
        k_sh("git", "commit", "-q", "-m", "taban")
        ar = k_tur("b.py")
        ar = ar.replace("..HEAD", ".." + k_sh("git", "rev-parse", "HEAD").stdout.strip())
        r = k_kos(ar)
        k_kontrol("KAPSAM: faz dışı b.py → uyarı basılır, çıkış 0",
                  r.returncode == 0 and "kapsam dışı: b.py" in r.stdout and "kapsam: 1 uyarı" in r.stdout, r)
        k_ayar(kati=True)
        r = k_kos(ar)
        k_kontrol("KAPSAM: kati=true → aynı durum çıkış 1",
                  r.returncode == 1 and "kapsam dışı: b.py" in r.stdout, r)
        k_ayar()
        r = k_kos(k_tur("a.py", "a = 2\n"))
        k_kontrol("KAPSAM: dosyalar: listesindeki a.py → uyarı yok",
                  r.returncode == 0 and "kapsam dışı" not in r.stdout and "kapsam: 0 uyarı" in r.stdout, r)
        r = k_kos(k_tur("reports/x.md", "rapor\n"))
        k_kontrol("KAPSAM: izinli desen (reports/x.md) → uyarı yok",
                  r.returncode == 0 and "kapsam dışı" not in r.stdout, r)
        r = k_kos(ar, ortam={"TUR_FAZ_ID": "F06"})
        k_kontrol("KAPSAM: başka fazın dosyalar:'ı geçerli (F06 → b.py kapsamda)",
                  r.returncode == 0 and "kapsam dışı" not in r.stdout, r)
        r = k_kos(ar, ortam={"TUR_YOL_HARITASI": str(d / "yok.md")})
        k_kontrol("KAPSAM: defter yok → 'kapsam ölçülemedi', çıkış 0",
                  r.returncode == 0 and "kapsam ölçülemedi: defter yok" in r.stdout
                  and "kapsam dışı" not in r.stdout, r)
        r = k_kos(ar, ortam={"TUR_FAZ_ID": ""})
        k_kontrol("KAPSAM: faz kimliği yok → 'kapsam ölçülemedi', çıkış 0",
                  r.returncode == 0 and "kapsam ölçülemedi: faz kimliği yok" in r.stdout, r)
        k_ayar(etkin=False)
        r = k_kos(ar)
        k_kontrol("KASTEN BOZMA: kapsam.etkin=false → (a)'daki uyarı KAYBOLUR",
                  r.returncode == 0 and "kapsam dışı" not in r.stdout and "kapsam:" not in r.stdout, r)
        e_k = _ayar_metinden(json.dumps({"kapsam": {"etkin": True, "kati": True}}))
        saf("kapı ayarı: kapsam.etkin true→false beyan ister",
            kapi_gevsemesi(e_k, _ayar_metinden(json.dumps({"kapsam": {"etkin": False, "kati": True}})), True))
        saf("kapı ayarı: kapsam.kati true→false beyan ister",
            kapi_gevsemesi(e_k, _ayar_metinden(json.dumps({"kapsam": {"etkin": True, "kati": False}})), True))
        saf("kapı ayarı: kapsam.kati false→true serbest",
            kapi_gevsemesi(_ayar_metinden(None), e_k, True) == [])
    basarisiz = [a for a, ok in sonuc if not ok]
    print(f"\nSINAV: {len(sonuc) - len(basarisiz)}/{len(sonuc)}")
    return 1 if basarisiz else 0


# ───────────────────────────── giriş ─────────────────────────────

def main(argv=None) -> int:
    global KOK
    ap = argparse.ArgumentParser(prog="tur_kapilari", description=__doc__.split("\n")[0])
    alt = ap.add_subparsers(dest="komut", required=True)
    p = alt.add_parser("ezilme")
    p.add_argument("--aralik", default="")
    p.add_argument("--hazirlanan", action="store_true")
    p.add_argument("--mesaj", default="")
    p.add_argument("--gozetimsiz", action="store_true")
    p = alt.add_parser("beyanlar")
    p.add_argument("--aralik", default="")
    p.add_argument("--son", type=int, default=50)
    p.add_argument("--kati", action="store_true")
    p = alt.add_parser("kabul")
    kabul_alt = p.add_subparsers(dest="kabul_komut", required=True)
    kabul_alt.add_parser("liste")
    p_oner = kabul_alt.add_parser("oner")
    p_oner.add_argument("--aralik", required=True)
    p = alt.add_parser("bagsiz")
    p.add_argument("--liste", action="store_true")
    p.add_argument("--kaynak", default="disk")
    p.add_argument("--kati-borc", dest="kati_borc", action="store_true",
                   help="süresi dolan borcu KIRMIZI say (tani · CI); varsayılan uyarı")
    p = alt.add_parser("kilit")
    p.add_argument("--kaynak", default="disk")
    p = alt.add_parser("kanca")
    p.add_argument("ad", choices=["pre-commit", "commit-msg", "pre-push"])
    p.add_argument("arg", nargs="*")
    p = alt.add_parser("tur-sonu")
    p.add_argument("--aralik", required=True)
    p = alt.add_parser("kur")
    p.add_argument("--zorla", action="store_true")
    p.add_argument("--olc", action="store_true")
    p = alt.add_parser("durum")
    p.add_argument("--json", action="store_true")
    p.add_argument("--kati", action="store_true")
    alt.add_parser("sina")
    alt.add_parser("surum")
    a = ap.parse_args(argv)
    if a.komut == "surum":
        print(KIT_SURUMU)
        return 0
    if a.komut == "sina":
        return sina()
    try:
        KOK = _kok(a.komut)
        ayar_var = (KOK / YAPILANDIRMA).is_file()
        if a.komut == "kur":
            return kur(ayar_var, a.zorla, a.olc)
        if a.komut == "durum":
            return durum(ayar_var, a.json, a.kati)
        if a.komut == "kanca":
            ayar = ayar_oku("index") if a.ad != "pre-push" else ayar_oku("disk")
            if a.ad == "pre-commit":
                return kanca_pre_commit(ayar)
            if a.ad == "commit-msg":
                if not a.arg:
                    raise OlcumYok("commit-msg mesaj dosyası verilmedi")
                return kanca_commit_msg(ayar, a.arg[0])
            return kanca_pre_push(ayar, sys.stdin.read())
        ayar = ayar_oku()
        if a.komut == "ezilme":
            if a.hazirlanan:
                mesaj = Path(a.mesaj).read_text(encoding="utf-8", errors="replace") if a.mesaj else ""
                return ezilme_olc(ayar, hazirlanan=True, mesaj=mesaj, gozetimsiz=a.gozetimsiz)
            aralik = a.aralik or (f"{os.environ['EZILME_ONCEKI']}..HEAD"
                                  if _gecerli(os.environ.get("EZILME_ONCEKI", "")) else "HEAD~1..HEAD")
            return ezilme_olc(ayar, aralik=aralik, gozetimsiz=a.gozetimsiz)
        if a.komut == "beyanlar":
            return beyanlari_listele(ayar, a.aralik, a.son, a.kati)
        if a.komut == "kabul":
            return kabul_liste(ayar) if a.kabul_komut == "liste" else kabul_oner(ayar, a.aralik)
        if a.komut == "bagsiz":
            return bagsiz_olc(ayar, a.kaynak, a.liste, kati_borc=a.kati_borc)
        if a.komut == "kilit":
            return kilit_olc(ayar, a.kaynak)
        if a.komut == "tur-sonu":
            return tur_sonu(ayar, a.aralik)
    except OlcumYok as e:
        print(f"⛔ ÖLÇÜM YAPILAMADI — {e}")
        return 2
    except (OSError, subprocess.SubprocessError) as e:
        print(f"⛔ ÖLÇÜM YAPILAMADI — {type(e).__name__}: {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
