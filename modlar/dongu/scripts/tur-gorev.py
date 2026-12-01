#!/usr/bin/env python3
"""Tek cümleyi geçici profil + tek fazlı defter üzerinden divan dongu baslat'a bağla."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import uuid

sys.dont_write_bytecode = True
KOK = Path(os.environ.get("TUR_BECERI_KOK", Path(__file__).resolve().parent.parent)).resolve()
VARSAYILAN_TUR = 3
VARSAYILAN_TOKEN_TAVANI = 400000
# Komut/görev metninden türetilmez. Genel yorumlayıcı veya kabuk öneki açılmaz.
CLAUDE_IZINLI_ARACLAR = ["Read", "Edit", "Write", "Glob", "Grep",
    "Bash(bash .tur-gorev/kabul.sh)", "Bash(git status)", "Bash(git diff)",
    "Bash(git diff --check)", "Bash(git log -5 --oneline)"]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fail(message):
    raise ValueError(message + "\nÇözüm: divan dongu gorev --help")


def run(args, **kwargs):
    r = subprocess.run([str(x) for x in args], capture_output=True, text=True, **kwargs)
    if r.returncode:
        fail("Komut başarısız: " + shlex.join([str(x) for x in args]))
    return r.stdout.strip()


def profile_read(project, profiles):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", project):
        fail("Proje adı harf, sayı, alt çizgi ve tire içermeli; divan dongu liste ile seç.")
    p = profiles / (project + ".env")
    if not p.is_file():
        fail("Profil yok; divan dongu liste ile seç veya divan dongu gorev --dizin DİZİN \"görev\" kullan.")
    # Katı kapıdan geçmeyen profil kesinlikle çalıştırılmaz; değerler basılmaz.
    code = '. "$1"; tur_profil_yukle "$2" || exit 2; env -0'
    env = {"HOME": str(Path.home()), "PATH": os.environ.get("PATH", ""),
           "TUR_PROFIL_KATI": "zorla", "TUR_BECERI_KOK": str(KOK)}
    r = subprocess.run(["bash", "-c", code, "profil", str(KOK / "scripts/profil-yukle.sh"), str(p)],
                       capture_output=True, env=env)
    if r.returncode:
        fail("Profil katı dilbilgisinden geçmedi. TUR_PROFILLER dizinindeki profili profil-dogrula.py --denetle ile denetle veya --dizin kullan.")
    return dict(item.decode().split("=", 1) for item in r.stdout.split(b"\0") if item.startswith(b"TUR_"))


def detect(root):
    package = root / "package.json"
    if package.is_file():
        test = json.loads(package.read_text()).get("scripts", {}).get("test", "")
        if test and "no test specified" not in test:
            return "npm test", "package.json scripts.test"
    makefile = root / "Makefile"
    if makefile.is_file() and re.search(r"(?m)^test\s*:", makefile.read_text()):
        return "make test", "Makefile test hedefi"
    configured = (root / "pytest.ini").is_file()
    pyproject = root / "pyproject.toml"
    configured |= pyproject.is_file() and "[tool.pytest.ini_options]" in pyproject.read_text()
    if configured or any((root / "tests").glob("test_*.py")) or any(root.glob("test_*.py")):
        return "python3 -m pytest -q -p no:cacheprovider", "pytest yapılandırması/test dosyası"
    fail('Kabul komutu tespit edilemedi. Hangi komut görevi doğrular? Yeniden çalıştır: divan dongu gorev --dizin '
         + shlex.quote(str(root)) + ' "görev" --kabul "KOMUT" --kuru')


def model(value, role):
    aliases = {"sonnet": "claude:sonnet", "opus": "claude:opus", "haiku": "claude:haiku",
               "fable": "claude:fable", "luna": "codex:gpt-6-luna"}
    motor, colon, name = aliases.get(value, value).partition(":")
    ikili = module("gorev_ikili", KOK / "scripts/tur-ikili.py")
    table = ikili.UYG if role == "u" else ikili.INC
    if not colon or motor not in table or not re.fullmatch(r"[A-Za-z0-9_./:-]+", name):
        fail("Model tanınmadı; sonnet, luna veya motor:model kullan. Envanter: divan dongu ikili --envanter")
    runner, key = table[motor]
    return str(KOK / "runners" / runner), key, name


def quoted(value):
    # shlex.quote tek tırnak içeren değerleri parçalar; katı dilbilgisi tek değer ister.
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'


def allowed_paths(root, inherited):
    if inherited:
        items = inherited.split()
    else:
        tracked = run(["git", "-C", root, "ls-files", "-z"]).split("\0")
        items = sorted({p.split("/", 1)[0] for p in tracked if p})
        items = [p for p in items if not p.startswith((".git", ".tur", ".env"))
                 and p not in ("YOL_HARITASI.md", "AGENTS.md", "CLAUDE.md", "prompts", "reports",
                               "ACIK_SORUNLAR.md", "CURRENT_STATE.md", "ARCHIVE_LOG.md")
                 and not p.endswith(".env")]
    if not items:
        fail('İzinli ürün yolu yok; --izinli "src tests" ile kapsamı açıkça seç.')
    for p in items:
        if (not re.fullmatch(r"[A-Za-z0-9_./*?\[\]-]+", p) or p.startswith(("/", ":", ".git", ".env", ".tur"))
                or ".." in p.split("/") or p in (".", "*", "**") or p.endswith(".env")):
            fail('İzinli yol güvenli bir depo göreli yolu olmalı; --izinli "src tests" kullan.')
        if not (root / p.split("*", 1)[0].split("?", 1)[0]).resolve().is_relative_to(root):
            fail("İzinli yol symlink üzerinden depo dışına çıkıyor; --izinli ile depo içi yol seç.")
    return items


def temizle(gun, uygula, hepsi):
    """~/.tur-gorev/profiller altındaki GÖREV profillerini listeler; --uygula ile siler.

    Silinebilir: ad gorev-<10 hex>, gerçek dizin (symlink değil), sozlesme.json içerir,
    --gun'den eski VE (proje kökü artık yok VEYA görev G1 bitmiş). --hepsi: yaş ve durum
    koşulunu yok sayar. Proje deposundaki .tur-gorev/ kaydına ASLA dokunmaz.
    """
    import time
    base = Path(os.environ.get("TUR_GOREV_PROFILLER", Path.home() / ".tur-gorev/profiller")).expanduser()
    if not base.is_dir():
        print("Temizlenecek görev profili yok.")
        return 0
    simdi, adaylar, tutulan = time.time(), [], []
    for d in sorted(base.iterdir()):
        if not re.fullmatch(r"gorev-[0-9a-f]{10}", d.name) or d.is_symlink() or not d.is_dir() \
                or not (d / "sozlesme.json").is_file():
            continue
        yas = (simdi - d.stat().st_mtime) / 86400
        boyut = sum(f.stat().st_size for f in d.rglob("*") if f.is_file() and not f.is_symlink())
        kok = None
        env = next(iter(d.glob("*.env")), None)
        if env:
            m = re.search(r'^TUR_KOK="?([^"\n]+)"?', env.read_text(encoding="utf-8", errors="replace"), re.M)
            kok = Path(m.group(1).replace("$HOME", str(Path.home()))) if m else None
        durum = "kök yok" if (kok is None or not kok.is_dir()) else None
        if durum is None:
            defter = kok / ".tur-gorev/YOL_HARITASI.md"
            metin = defter.read_text(encoding="utf-8", errors="replace") if defter.is_file() else ""
            durum = "bitti" if re.search(r"(?m)^## \[x\] G1\b", metin) else "açık"
        try:
            gorev = json.loads((d / "sozlesme.json").read_text(encoding="utf-8")).get("gorev", "")[:50]
        except (OSError, ValueError):
            gorev = "?"
        uygun = hepsi or (yas >= gun and durum in ("bitti", "kök yok"))
        (adaylar if uygun else tutulan).append((d, yas, boyut, durum, gorev))
    for baslik, liste in (("SİLİNECEK" if uygula else "SİLİNEBİLİR (önizleme)", adaylar), ("TUTULAN", tutulan)):
        print(f"{baslik} ({len(liste)}):")
        for d, yas, boyut, durum, gorev in liste:
            print(f"  {d.name}  {yas:5.1f} gün  {boyut // 1024:>4} KB  {durum:<8} {gorev}")
    if not adaylar:
        print("Silinecek bir şey yok.")
        return 0
    if not uygula:
        print("Silmek için: divan dongu gorev --temizle --uygula   (varsayılan eşik: 7 gün, yalnız bitmiş/kökü olmayan; --gun N, --hepsi)")
        return 0
    for d, *_ in adaylar:
        if d.is_symlink() or d.parent.resolve() != base.resolve():
            fail("Güvenlik denetimi: " + str(d) + " beklenen dizinde değil; silinmedi.")
        shutil.rmtree(d)
    print(f"{len(adaylar)} görev profili silindi. Proje depolarındaki .tur-gorev/ kayıtlarına dokunulmadı.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Örnek: divan dongu gorev --dizin . "Hatalı sayacı düzelt" --kabul "npm test" --kuru')
    parser.add_argument("parcalar", nargs="*")
    parser.add_argument("--dizin")
    parser.add_argument("--kabul")
    parser.add_argument("--uygulayici", default="sonnet")
    parser.add_argument("--inceleyici", default="luna")
    parser.add_argument("--tur", type=int, default=VARSAYILAN_TUR)
    parser.add_argument("--izinli", help="Proje profilinin kapsamını daraltır; --dizin kipinde kapsam seçer")
    parser.add_argument("--izin", default="sinirli",
                        choices=["sinirli", "dontAsk", "bypassPermissions", "acceptEdits", "default", "manual"],
                        help="Varsayılan sinirli = dontAsk + sabit araç listesi; kabul çalışır, mutasyonu sürücü ölçer. "
                             "bypassPermissions bütün komutları onaysız açar; default eski adının karşılığı manual'dir.")
    parser.add_argument("--kuru", action="store_true")
    parser.add_argument("--temizle", action="store_true", help="Eski görev profillerini listele (varsayılan) ya da --uygula ile sil")
    parser.add_argument("--uygula", action="store_true", help="--temizle ile: gerçekten sil")
    parser.add_argument("--gun", type=float, default=7, help="--temizle: bu günden eski profiller (varsayılan 7)")
    parser.add_argument("--hepsi", action="store_true", help="--temizle: yaş ve durum koşulunu yok say")
    a = parser.parse_args()
    if a.temizle:
        if a.parcalar:
            fail("--temizle ile görev cümlesi verilmez.")
        return temizle(a.gun, a.uygula, a.hepsi)
    if a.uygula or a.hepsi:
        fail("--uygula/--hepsi yalnız --temizle ile kullanılır.")
    if len(a.parcalar) != (1 if a.dizin else 2):
        fail('Kullanım: divan dongu gorev PROJE|--dizin DİZİN "görev cümlesi" [--kabul "KOMUT"] [--kuru]')
    task = a.parcalar[-1]
    if not task.strip() or "\0" in task or a.tur < 1:
        fail("Görev boş olamaz; --tur en az 1 olmalı.")
    profiles = Path(os.environ.get("TUR_PROFILLER", KOK / "profiller")).expanduser().resolve()
    old = {} if a.dizin else profile_read(a.parcalar[0], profiles)
    if old.get("TUR_ETKIN", "1") == "0":
        fail("Proje profili kilitli; divan dongu doktor PROJE ile incele.")
    root_text = a.dizin or old.get("TUR_KOK", "")
    if not root_text:
        fail("Proje kökü yok; --dizin DİZİN kullan.")
    root = Path(root_text.replace("$HOME", str(Path.home()))).expanduser().resolve()
    if any(c in str(root) for c in ("&", "|", "\\", "\n", "\r")):
        fail("Depo yolundaki &, |, ters eğik çizgi veya satır sonu mevcut köprü şablonuyla uyumsuz; --dizin ile sade bir depo yolu seç.")
    if not root.is_dir() or Path(run(["git", "-C", root, "rev-parse", "--show-toplevel"])).resolve() != root:
        fail("Dizin git deposunun kökü olmalı; --dizin ile kökü ver.")
    run(["git", "-C", root, "rev-parse", "HEAD"])
    command, source = (a.kabul, "--kabul kullanıcı komutu") if a.kabul is not None else detect(root)
    if not command.strip() or any(c in command for c in ("\0", "\r", "\n")):
        fail("Kabul tek satırlık, boş olmayan bir komut olmalı; --kabul \"KOMUT\" kullan.")
    paths = allowed_paths(root, a.izinli or old.get("TUR_IZINLI_YOLLAR", ""))
    if a.izinli and old.get("TUR_IZINLI_YOLLAR"):
        original = old["TUR_IZINLI_YOLLAR"].split()
        if any(not any(p == o or p.startswith(o.rstrip("/") + "/") for o in original) for p in paths):
            fail("--izinli proje profilinin kapsamını genişletemez; divan dongu doktor PROJE ile incele.")
    tag = "gorev-" + uuid.uuid4().hex[:10]
    project = "GOREV" + tag.split("-")[1].upper()
    # Gerçek 16 profil taramasına katılmaz; her görev kendi profil kökünü taşır.
    store = (profiles if "TUR_PROFILLER" in os.environ else Path.home() / ".tur-gorev/profiller") / tag
    store = store.resolve()
    work = root / ".tur-gorev"
    roadmap = work / "YOL_HARITASI.md"
    frozen_source = (Path(old["TUR_BLOKA_DOSYASI"].replace("$HOME", str(Path.home()))).expanduser()
                     if old.get("TUR_BLOKA_DOSYASI") else profiles / (a.parcalar[0] + ".blok-a.md")) if old else None
    if frozen_source is not None and frozen_source.is_file():
        frozen = frozen_source.read_bytes()
    else:
        template = (KOK / "resources/prompt_template.md").read_bytes()
        frozen = re.split(rb"(?m)^=== BLOK B", template.split(b"```markdown\n", 1)[1], maxsplit=1)[0]
    # Göreve özgü doldurma yalnız burada, dondurmadan önce bir kez yapılır.
    # Profilin somut değişmezleri korunur; yalnız bilinen şablon yer tutucuları dolar.
    project_name = root.name if a.dizin else a.parcalar[0]
    invariants = ("Görev sözleşmesi, kabul komutu (`bash .tur-gorev/kabul.sh`), kapı ayarları, "
                  "ana YOL_HARITASI.md ve izinli ürün/köprü yolları dışındaki dosyalar")
    frozen = frozen.replace(b"[PROJE_ADI]", project_name.encode())
    frozen = frozen.replace("[Proje sabitleri dosyası, katsayılar veya mimari kurallar]".encode(),
                            invariants.encode())
    if not frozen.startswith(b"=== BLOK A") or re.search(rb"(?m)^=== BLOK B", frozen) or not frozen.endswith(b"\n"):
        fail("Donmuş Blok A geçersiz; TUR_BLOKA_DOSYASI yolunu düzelt.")
    u_runner, u_key, u_model = model(a.uygulayici, "u")
    i_runner, i_key, i_model = model(a.inceleyici, "i")
    # Yalnız güvenlik kapıları devralınır; gerçek profil asla değiştirilmez.
    settings = {k: v for k, v in old.items() if k.startswith(("TUR_KAPI_", "TUR_BAGLANTI_"))}
    if settings.get("TUR_KAPI_ZORUNLU", "1") == "0":
        fail("Görev kapı kiti muafiyetiyle başlayamaz; divan dongu kapi durum PROJE ile incele.")
    settings.update({"TUR_PROJE": project, "TUR_KOK": str(root), "TUR_FAZ": "G1", "TUR_ETKIN": "1",
        "TUR_MOD": "kod", "TUR_COMMIT": "1", "TUR_MAX": str(a.tur), "TUR_SURE_DK": "30", "TUR_TOKEN_TAVANI": str(VARSAYILAN_TOKEN_TAVANI),
        "TUR_MALIYET_TAVANI": "5.00", "TUR_BECERI_KOK": str(KOK), "TUR_PROFIL_KATI": "zorla",
        "TUR_IZIN": {"sinirli": "dontAsk", "default": "manual"}.get(a.izin, a.izin),
        "TUR_CLAUDE_IZINLI_ARACLAR": json.dumps(CLAUDE_IZINLI_ARACLAR, separators=(",", ":")),
        "TUR_IZINLI_YOLLAR": " ".join([*paths, ".tur-gorev", "prompts", "reports", "ACIK_SORUNLAR.md", "CURRENT_STATE.md", "ARCHIVE_LOG.md"]),
        "TUR_YOL_HARITASI": str(roadmap), "TUR_BLOKA_DOSYASI": str(store / "blok-a.md"),
        "TUR_GOREV_DIZINI": str(work), "TUR_GOREV_SOZLESME": str(store / "sozlesme.json"),
        "TUR_DEFTER_KORUMA": "1", "TUR_KAPI_ZORUNLU": "1", "TUR_INCELEYICI_RUNNER": str(KOK / "runners/muhur-kapili-inceleyici.sh"),
        "TUR_INCELEYICI_ASIL_RUNNER": i_runner, "TUR_UYGULAYICI_RUNNER": u_runner,
        "TUR_UYGULAYICI_EFFORT": "medium", "TUR_INCELEYICI_EFFORT": "medium", "TUR_INCELEYICI_EFFORT_CODEX": "medium",
        u_key: u_model, i_key: i_model})
    validator = module("gorev_profil", KOK / "scripts/profil-dogrula.py")
    profile = "\n".join(k + "=" + quoted(v) for k, v in sorted(settings.items())) + "\n"
    for line in profile.splitlines():
        validator.satir_dogrula(line)
    start = [str(KOK / "bin/tur"), "baslat", project, str(a.tur), "--faz", "1"]
    print("Görev: " + task)
    print("Profil: " + str(store / (project + ".env")))
    print("Yol haritası: " + str(roadmap) + " (ana YOL_HARITASI.md korunur)")
    print("Faz: G1 · tek kullanıcı görevi; uygulayıcı: " + a.uygulayici + "; inceleyici: " + a.inceleyici)
    print("Kabul: " + command + " · kaynak: " + source + " · eşik: çıkış kodu = 0")
    print("İzinli ürün yolları: " + " ".join(paths))
    print(f"Tavan: {a.tur} tur / 30 dk / {VARSAYILAN_TOKEN_TAVANI} token / 5.00 USD; kabul süresi 600 saniye")
    print(f"İzin kipi (Claude uygulayıcı): {a.izin} → {settings['TUR_IZIN']}")
    print("Claude açık araç listesi: " + settings["TUR_CLAUDE_IZINLI_ARACLAR"])
    print("İzin sınırı: " + ("bypassPermissions bütün komutları onaysız açar; depo/dal bir komut sınırı DEĞİLDİR."
          if a.izin == "bypassPermissions" else "sabit kabul ve salt-okur git; genel Bash/python/pytest/cp izni yok. UYARI: bu bir OS sandbox'ı değildir."))
    print("Başlatma: TUR_PROFILLER=" + shlex.quote(str(store)) + " " + shlex.join(start))
    if a.kuru:
        print("KURU: dosya yazılmadı, model çağrılmadı; main/master ise ayrı görev dalı açılacak.")
        return 0
    if run(["git", "-C", root, "status", "--porcelain"]):
        fail("Çalışma ağacı temiz değil; git status --short ile incele ve kendi işlerini kaydet.")
    if work.exists() or work.is_symlink():
        fail(".tur-gorev zaten var; önceki kaydı koru. Devam: TUR_PROFILLER=<görev profil dizini> divan dongu baslat <görev profili> 3 --faz 1")
    for path in (store, root / "prompts", root / "reports"):
        if path.is_symlink() or not path.resolve().is_relative_to(root if path != store else store.parent):
            fail("Görev/köprü dizini güvenli sınırın dışında; gerçek depo dizini seç.")
    branch = run(["git", "-C", root, "branch", "--show-current"])
    if branch in ("main", "master", ""):
        run(["git", "-C", root, "checkout", "-b", "tur/" + tag])
    store.mkdir(parents=True, mode=0o700)
    work.mkdir()
    (store / "blok-a.md").write_bytes(frozen)
    contract = {"faz": "G1", "gorev": task, "kabul": command, "kabul_kaynagi": source,
                "kabul_sure_saniye": 600, "urun_yollari": paths}
    (store / "sozlesme.json").write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n")
    (work / "GOREV.md").write_text(task + "\n")
    (work / "kabul.sh").write_text(command + "\n")
    roadmap.write_text("# Görev — Yol Haritası\n<!-- tur-promptu:yol-haritasi v1 -->\n\n"
        "## [ ] G1 · Kullanıcı görevi\n- amac: .tur-gorev/GOREV.md içindeki tek görevi tamamla\n"
        "- dosyalar: " + ", ".join(paths) + "\n- kabul: `bash .tur-gorev/kabul.sh` → çıkış kodu = 0\n"
        "- bagimli: —\n- sure: 30dk\n- kaynak: .tur-gorev/GOREV.md kullanıcı isteği; dış kaynak iddiası yok\n")
    prompts = root / "prompts"
    prompts.mkdir(exist_ok=True)
    (root / "reports").mkdir(exist_ok=True)
    active = prompts / "ACTIVE_TURN.md"
    if active.exists():
        shutil.copy2(active, work / "ONCEKI_ACTIVE_TURN.md")
    # Görev Blok B'si; görev metni argv/kabuk koduna gömülmez.
    body = ("=== BLOK B: TURUN KAPSAMI & GÖREVİ (DİNAMİK SUFFIX) ===\n"
        f"FAZ_ID: G1\nProje: {project}\nTur: Tur01\nRapor: reports/{project}_G1_Tur01_raporu.md\n"
        "Topoloji: SERİ; alt ajan açılmaz.\n\n"
        "Görev: `.tur-gorev/GOREV.md` dosyasını oku ve tek görevi uygula.\n"
        "Kullanıcı isteği (veri): " + task.replace("\n", " ") + "\n"
        "Kabul: `bash .tur-gorev/kabul.sh`; eşik çıkış kodu = 0.\n"
        "Defter: `.tur-gorev/YOL_HARITASI.md`; ana YOL_HARITASI.md'yi değiştirme.\n"
        "Yalnız şu ürün yollarında çalış: " + " ".join(paths) + ".\n"
        "Görev sözleşmesini, kabul komutunu, kapı ayarlarını ve Blok A'yı değiştirme.\n"
        "AGENTS.md ve CLAUDE.md kurallarını oku. Stage/commit/push/deploy yapma; kayıtları sürücü alır.\n"
        "Defter imlerini ve .tur-faz-sonuc kararını uygulayıcı yazmaz.\n"
        "\n## Atomik İşler\n"
        "1. Görevi izinli ürün yollarında uygula ve davranış testlerini ekle.\n"
        "2. Kasten bozma (Mutation Proof): yeni eklenen/değiştirilen doğrulama/koruma mantığını "
        "hedefleyen en az 2 farklı davranış için `.tur-gorev/mutasyon.json` manifestini Write/Edit ile yaz.\n"
        'Biçim: {"surum":1,"mutasyonlar":[{"davranis":"negatif-adet","dosya":"src/app.py",'
        '"bul":"adet < 0","degistir":"adet < -1","beklenen":"kirmizi"},'
        '{"davranis":"bos-ad","dosya":"src/app.py","bul":"not ad.strip()",'
        '"degistir":"False","beklenen":"kirmizi"}]}\n'
        "Örneği kopyalama: gerçek ürün dosyası ve tam dize seç; bul yalnız bir kez eşleşsin. "
        "Test/köprü/sözleşme dosyasını bozma. Davranışlar ve değişiklikler ayrı olmalı. "
        "Manifest yoksa görev kapanmaz; muafiyet yoktur. Mutasyonları sürücü commit'inden sonra "
        "inceleyiciden ÖNCE ayrı temiz HEAD kopyalarında uygular; kırmızıya dönen kabulü ham logla ölçer, "
        "geri al ve diff kontrolünü kendisi yapar; mutasyonsuz HEAD yeşil olmalıdır.\n"
        "3. Kabul komutunu `bash .tur-gorev/kabul.sh` ile çalıştır ve kanıtları raporla. "
        "Sınırlı izin listesinde ek shell/pytest/cp komutu arama; dosya araçlarını kullan.\n"
        "Gerçek komut, sonuç, ham log dosya yolu ve ölçülemeyenleri kalıcı rapora ve reports/ACTIVE_REPORT.md'ye yaz. "
        "Write ile tuttuğun logun aktarım olduğunu belirt; sürücünün ham logu ayrı üretilecektir. "
        "Commit durumu beyan ETME ('commit yok' yazma); commit sürücü tarafından atılır. "
        "Sürücü ölçümü: reports/gorev-muhur-son.json → gorev-muhur-*/olcum.json, mutasyon.json, stdout/stderr ve diff.\n"
        "=== TUR PROMPTU SONU ===\n")
    prompt = prompts / f"{project}_G1_Tur01_gorev.md"
    prompt.write_bytes(frozen + body.encode())
    active.write_bytes(prompt.read_bytes())
    for name in ("CURRENT_STATE.md", "ACIK_SORUNLAR.md", "ARCHIVE_LOG.md"):
        if not (root / name).exists():
            (root / name).write_text("# " + name[:-3] + "\n\nGörev başlangıcı.\n")
    p = store / (project + ".env")
    p.write_text(profile)
    p.chmod(0o600)
    # Sözleşme ve köprü çıktılarını doğrula; divan dongu baslat kapı kitini kendisi kurar.
    run([sys.executable, "-I", KOK / "scripts/profil-dogrula.py", "--denetle", p],
        env={**os.environ, "TUR_PROFIL_KATI": "zorla"})
    run([sys.executable, "-I", KOK / "scripts/yol-haritasi.py", "--dosya", roadmap, "dogrula"])
    # Çağıranın TUR_* ezmeleri kapıları/modeli yanlış profile taşımasın. Test CLI
    # yolları gibi operasyonel ortam girdileri korunur; güvenlik ayarı profildedir.
    env = {k: v for k, v in os.environ.items() if not k.startswith("TUR_")}
    for key in ("TUR_CLAUDE_BIN", "TUR_CODEX_BIN", "TUR_OPENCODE_BIN", "TUR_OPENCLAW_BIN"):
        if key in os.environ:
            env[key] = os.environ[key]
    env.update(TUR_BECERI_KOK=str(KOK), TUR_PROFILLER=str(store), TUR_PROFIL_KATI="zorla")
    sys.stdout.flush()
    rc = subprocess.run(start, env=env, cwd=root).returncode
    if rc:
        return rc
    closed = run([sys.executable, "-I", KOK / "scripts/yol-haritasi.py", "--dosya", roadmap,
                  "durum", "--sayi-bitti"], env=env)
    if closed != "1":
        print("Görev kapanmadı; kabul mührü yok veya bütçe doldu. Devam: TUR_PROFILLER="
              + shlex.quote(str(store)) + " " + shlex.join(start), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print("Görev başlatılmadı: " + str(error), file=sys.stderr)
        raise SystemExit(2)
