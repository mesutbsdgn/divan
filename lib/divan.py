#!/usr/bin/env python3
"""Divan (EN: Diwan) — taşınabilir Python arka ucu (macOS · Linux · Windows).

Başlatıcı (`divan`) modları (dagit/dongu/koru) kabukta çalıştırır; bu dosya kabuktan bağımsız işleri yapar:
  yollar · surum · bildirim · guncelle · kur · calistir (iş takibi) · isler · izle · bekle · doktor · karar · hakem

Kural: durum (log, önbellek, iş kayıtları) KOD klasörüne yazılmaz. Konumlar:
  kök        DIVAN_ROOT (bu dosyanın üst klasörü)
  durum      DIVAN_DURUM        (varsayılan: Linux/macOS ~/.local/state/divan · Windows %LOCALAPPDATA%\\divan)
  yapılandırma DIVAN_YAPILANDIRMA (varsayılan: ~/.config/divan · Windows %APPDATA%\\divan) — kişisel proje profilleri
"""
import json, os, re, shutil, signal, subprocess, sys, threading, time, uuid, platform, pathlib, datetime

ROOT = pathlib.Path(os.environ.get("DIVAN_ROOT") or pathlib.Path(__file__).resolve().parent.parent)
HOME = pathlib.Path.home()
WIN = os.name == "nt"


# ----------------------------------------------------------------------------- yollar
def durum_dizini():
    if os.environ.get("DIVAN_DURUM"):
        return pathlib.Path(os.environ["DIVAN_DURUM"]).expanduser()
    if WIN:
        return pathlib.Path(os.environ.get("LOCALAPPDATA") or HOME / "AppData/Local") / "divan"
    return pathlib.Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "divan"


def yapilandirma_dizini():
    if os.environ.get("DIVAN_YAPILANDIRMA"):
        return pathlib.Path(os.environ["DIVAN_YAPILANDIRMA"]).expanduser()
    if WIN:
        return pathlib.Path(os.environ.get("APPDATA") or HOME / "AppData/Roaming") / "divan"
    return pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "divan"


def surum():
    try:
        return (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "?"


def surum_tuple(s):
    parcalar = re.findall(r"\d+", s or "")
    return tuple(int(x) for x in parcalar[:3]) + (0,) * (3 - len(parcalar[:3]))


def isletim():
    ad = {"Darwin": "macOS", "Linux": "Linux", "Windows": "Windows"}.get(platform.system(), platform.system())
    return f"{ad} {platform.release()}"


def cagiran_ajan():
    """Divan'ı çağıran yapay zekâ ajanı (yalnız bilgi/ileti için; davranışı ŞARTLAMAZ)."""
    e = os.environ
    if e.get("DIVAN_CAGIRAN"):
        return e["DIVAN_CAGIRAN"]
    if e.get("CLAUDECODE") or e.get("CLAUDE_CODE_ENTRYPOINT"):
        return "claude"
    if any(k.startswith("CODEX_") for k in e):
        return "codex"
    if any(k.startswith(("GEMINI_", "ANTIGRAVITY_")) for k in e):
        return "gemini"
    if e.get("OPENCODE") or e.get("OPENCODE_SESSION"):
        return "opencode"
    return "bilinmiyor"


def yazilabilir(p):
    try:
        p.mkdir(parents=True, exist_ok=True)
        t = p / f".yaz-{uuid.uuid4().hex[:6]}"
        t.write_text("x")
        t.unlink()
        return True
    except OSError:
        return False


def yollar(a):
    d = {"kok": str(ROOT), "durum": str(durum_dizini()), "yapilandirma": str(yapilandirma_dizini()),
         "profiller": str(yapilandirma_dizini() / "profiller"), "isletim": isletim(), "python": sys.version.split()[0],
         "surum": surum(), "cagiran": cagiran_ajan()}
    if "--json" in a:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        for k, v in d.items():
            print(f"{k:13} {v}")


# ----------------------------------------------------------------------------- yardımcılar
def calistir(argv, zaman=15, cwd=None):
    """(rc, stdout, stderr); zaman aşımında rc=124."""
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=zaman, cwd=cwd)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "zaman aşımı"
    except OSError as e:
        return 127, "", str(e)


def git(*args, zaman=15):
    return calistir(["git", "-C", str(ROOT), *args], zaman=zaman)


def json_oku(p, varsayilan):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return varsayilan


def json_yaz(p, veri):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    gecici = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(gecici, p)


# ----------------------------------------------------------------------------- güncelleme bildirimi
def _guncelleme_onbellek():
    return durum_dizini() / "guncelleme.json"


def uzak_surum_yenile():
    """Uzaktan (git fetch) sürüm bilgisini yeniler; ağ yoksa sessizce eski kaydı korur. Dönüş: kayıt sözlüğü."""
    kayit = json_oku(_guncelleme_onbellek(), {})
    kayit["son_deneme"] = int(time.time())
    if not (ROOT / ".git").exists():
        # pip/pipx ile kurulum: git yok; uzak VERSION dosyası HTTP(S) ile okunur (DIVAN_VERSION_URL ile değiştirilebilir).
        url = os.environ.get("DIVAN_VERSION_URL", "https://raw.githubusercontent.com/mesutbsdgn/divan/main/VERSION")
        try:
            import urllib.request
            with urllib.request.urlopen(url, timeout=6) as r:   # noqa: S310 — sabit https adresi ya da kullanıcının verdiği
                uzak = r.read(64).decode("utf-8", "replace").strip()
        except Exception as e:  # noqa
            kayit.pop("uzak", None)
            kayit["not"] = "uzak sürüm okunamadı: " + str(e)[:100]
            json_yaz(_guncelleme_onbellek(), kayit)
            return kayit
        if re.fullmatch(r"\d+(\.\d+){1,3}", uzak):
            kayit.update({"uzak": uzak, "kontrol": int(time.time()), "dal": "main", "degisiklikler": [], "paket": True})
            kayit.pop("not", None)
        else:
            kayit.pop("uzak", None)
            kayit["not"] = "uzak VERSION geçerli değil"
        json_yaz(_guncelleme_onbellek(), kayit)
        return kayit
    rc, _, hata = git("fetch", "--quiet", "--tags", "origin", zaman=20)
    if rc != 0:
        kayit["not"] = "uzak depoya ulaşılamadı: " + (hata.strip().splitlines() or ["?"])[-1][:120]
        json_yaz(_guncelleme_onbellek(), kayit)
        return kayit
    dal = (git("rev-parse", "--abbrev-ref", "HEAD")[1].strip() or "main")
    rc, uzak, _ = git("show", f"origin/{dal}:VERSION")
    if rc == 0 and re.search(r"\d", uzak):
        kayit.update({"uzak": uzak.strip(), "kontrol": int(time.time()), "dal": dal})
        kayit.pop("not", None)
        rc2, gunluk, _ = git("log", "--format=%s", "-n", "5", f"HEAD..origin/{dal}")
        kayit["degisiklikler"] = [s for s in gunluk.splitlines() if s][:5] if rc2 == 0 else []
    else:   # uzak VERSION okunamadı: eski sürüm bilgisine dayanıp yanıltma
        kayit.pop("uzak", None)
        kayit["not"] = f"uzak dalda (origin/{dal}) VERSION okunamadı"
    json_yaz(_guncelleme_onbellek(), kayit)
    return kayit


def bildirim(a):
    """Her `divan` çağrısında çağrılır: önbellekteki yeni sürümü bildirir; eskiyse arka planda yeniler. 0 gecikme."""
    if os.environ.get("DIVAN_GUNCELLEME_KONTROL") == "0":
        return
    k = json_oku(_guncelleme_onbellek(), {})
    yerel, uzak = surum(), k.get("uzak")
    if uzak and surum_tuple(uzak) > surum_tuple(yerel):
        son_bildirim = k.get("bildirildi", 0)
        # Aynı bildirim günde bir kez; ajan kullanıcıya iletir (SKILL.md kuralı).
        if time.time() - son_bildirim > 6 * 3600:
            print(f"[DIVAN-GUNCELLEME] Yeni Divan sürümü var: {uzak} (kurulu: {yerel}). "
                  f"Kullanıcıya bildir ve onayıyla `divan guncelle` çalıştır. Ayrıntı: `divan guncelle --kontrol`.", file=sys.stderr)
            k["bildirildi"] = int(time.time())
            json_yaz(_guncelleme_onbellek(), k)
    saat = float(os.environ.get("DIVAN_GUNCELLEME_SAAT", "24"))
    if time.time() - k.get("son_deneme", 0) > saat * 3600:
        # ayrı süreçte yenile: bu çağrıyı yavaşlatmaz
        try:
            kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
            if WIN:
                kw["creationflags"] = 0x00000008  # DETACHED_PROCESS
            else:
                kw["start_new_session"] = True
            subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve()), "uzak-yenile"], **kw)
        except OSError:
            pass


def guncelle(a):
    """guncelle [--kontrol] [--doktorsuz] — kurulumu GitHub'daki son sürüme (git pull --ff-only) getirir; doktorla doğrular."""
    sadece_kontrol = "--kontrol" in a
    k = uzak_surum_yenile()
    yerel, uzak = surum(), k.get("uzak")
    if k.get("not"):   # bu denemede uzak depoya ulaşılamadı: eski önbelleğe dayanarak yanıltma
        son = f" (son bilinen uzak sürüm: {uzak})" if uzak else ""
        print(f"divan: güncelleme denetlenemedi — {k['not']}{son}", file=sys.stderr)
        sys.exit(2)
    if not uzak:
        print("divan: güncelleme denetlenemedi" + (f" — {k['not']}" if k.get("not") else ""), file=sys.stderr)
        sys.exit(2)
    if surum_tuple(uzak) <= surum_tuple(yerel):
        print(f"Divan güncel (sürüm {yerel}).")
        return
    print(f"Yeni sürüm: {uzak} (kurulu {yerel})")
    for s in k.get("degisiklikler", []):
        print(f"  · {s}")
    if sadece_kontrol:
        print("Güncellemek için: divan guncelle")
        return
    if not (ROOT / ".git").exists():
        print("Bu kurulum git deposu değil (pip/pipx paketi). Güncellemek için:\n"
              "  pipx upgrade divan-skill   # ya da: pipx install --force git+https://github.com/mesutbsdgn/divan.git\n"
              "  pip install --upgrade git+https://github.com/mesutbsdgn/divan.git")
        return
    rc, kirli, _ = git("status", "--porcelain", "--untracked-files=no")
    if kirli.strip():
        print("divan: kod klasöründe yerel değişiklik var; güncelleme durduruldu (elle birleştir):\n" + kirli, file=sys.stderr)
        sys.exit(3)
    eski = git("rev-parse", "HEAD")[1].strip()
    rc, _, hata = git("pull", "--ff-only", "--quiet", "origin", k.get("dal", "main"), zaman=120)
    if rc != 0:
        print("divan: git pull başarısız (ileri sarılamıyor ya da ağ yok):\n" + hata, file=sys.stderr)
        sys.exit(4)
    print(f"Güncellendi: {yerel} → {surum()}.")
    rc = 0
    if "--doktorsuz" not in a:
        print("Doğrulanıyor…")
        rc = doktor(["--hizli"], cikis=False)
    k = json_oku(_guncelleme_onbellek(), {})
    k.pop("bildirildi", None)
    json_yaz(_guncelleme_onbellek(), k)
    if rc:
        print(f"\ndivan: güncelleme sonrası doktor hata verdi. Geri almak için:\n  git -C {ROOT} reset --hard {eski}", file=sys.stderr)
        sys.exit(5)
    print("Tamam. Açık ajan oturumlarını yeniden başlat ki yeni SKILL.md okunsun.")


# ----------------------------------------------------------------------------- kurulum / bağlama
AJAN_DIZINLERI = {
    "Claude": ".claude/skills", "Codex": ".codex/skills", "OpenCode": ".config/opencode/skills",
    "OpenClaw": ".openclaw/skills", "Antigravity": ".gemini/antigravity/skills", "Gemini": ".gemini/config/skills",
    "Genel (~/.agents)": ".agents/skills",
}
ESKI_ADLAR = ("tur", "dongu", "yonlendir", "dagit", "skill-koru")


def _bagla(hedef_dizin, ad="divan"):
    """hedef_dizin/ad → ROOT sembolik bağı (Windows'ta bağ kurulamazsa bağlantı noktası, o da olmazsa kopya)."""
    bag = hedef_dizin / ad
    if bag.is_symlink() or bag.exists():
        if bag.is_symlink() and bag.resolve() == ROOT.resolve():
            return "zaten bağlı"
        if not bag.is_symlink():
            return f"ATLANDI: {bag} bir klasör/dosya (elle incele)"
        bag.unlink()
    try:
        os.symlink(ROOT, bag, target_is_directory=True)
        return "bağlandı"
    except OSError:
        if WIN:
            rc, _, _ = calistir(["cmd", "/c", "mklink", "/J", str(bag), str(ROOT)])
            if rc == 0:
                return "bağlandı (junction)"
        return "BAĞLANAMADI (yetki yok): Windows'ta Geliştirici Modu'nu aç ya da yönetici olarak çalıştır"


def kur(a):
    """kur [--kuru] — Divan'ı kurulu her ajan uygulamasının skill klasörüne bağlar ve PATH kısayollarını ekler."""
    kuru = "--kuru" in a
    for ad, rel in AJAN_DIZINLERI.items():
        d = HOME / rel
        if not d.is_dir():
            print(f"· {ad}: {rel} yok (uygulama kurulu değil) — atlandı")
            continue
        durum = "bağlanacak" if kuru else _bagla(d)
        print(f"{'✓' if not durum.startswith(('ATLANDI', 'BAĞLANAMADI')) else '!'} {ad}: {durum}")
        for eski in ESKI_ADLAR:
            p = d / eski
            if (p.is_symlink() or p.exists()) and not kuru:
                print(f"  ! eski ad '{eski}' hâlâ kayıtlı ({p}) — Divan'da kaldırıldı; kaldırmak için: divan kur --eski-sil")
    if "--eski-sil" in a and not kuru:
        for ad, rel in AJAN_DIZINLERI.items():
            for eski in ESKI_ADLAR:
                p = HOME / rel / eski
                if p.is_symlink():
                    p.unlink()
                    print(f"  eski bağlantı kaldırıldı: {p}")
    bindir = HOME / ".local" / "bin"
    if not kuru:
        bindir.mkdir(parents=True, exist_ok=True)
        for ad in ("divan", "diwan"):
            hedef = bindir / (ad + (".cmd" if WIN else ""))
            if WIN:
                hedef.write_text(f'@echo off\r\n"{ROOT}\\divan.cmd" %*\r\n', encoding="utf-8")
            else:
                if hedef.is_symlink() or hedef.exists():
                    hedef.unlink()
                os.symlink(ROOT / ad, hedef)
        print(f"✓ PATH kısayolları: {bindir}/divan, diwan")
        if str(bindir) not in os.environ.get("PATH", "").split(os.pathsep):
            print(f"  ! {bindir} PATH'te değil; kabuk ayarına ekle: export PATH=\"{bindir}:$PATH\"")


# ----------------------------------------------------------------------------- iş takibi
def _isler_dizini():
    return durum_dizini() / "isler"


def _pid_canli(pid):
    if not pid:
        return False
    if WIN:
        rc, out, _ = calistir(["tasklist", "/FI", f"PID eq {pid}", "/NH"], zaman=8)
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


KALP_ZAMANASIMI = 45   # sn; sarmal 5 sn'de bir damga yazar


def _is_oku(isid):
    return json_oku(_isler_dizini() / f"{isid}.json", None)


def _is_durum(j):
    """Kayıttaki durumu gerçekle düzeltir: bitiş kaydı yok ama süreçler ölmüşse 'dustu'."""
    if j.get("durum") == "calisiyor":
        if time.time() - j.get("kalp", j.get("baslangic", 0)) > KALP_ZAMANASIMI:
            return "dustu"      # damga bayat: süreç numarası başka bir süreçte yeniden kullanılsa bile düşmüş sayılır
        if not (_pid_canli(j.get("sarmal_pid")) or _pid_canli(j.get("pid"))):
            return "dustu"
    return j.get("durum", "?")


_HEDEF_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,24}$")
_MODEL_RE = re.compile(r"^[A-Za-z0-9._:/@+-]{1,80}$")


def _guvenli_ozet(argv):
    """İş kaydına yalnız DOĞRULANMIŞ alanlar yazılır: hedef adı, -e/-t/-m değerleri (biçim denetimli), -d klasörü.
    Serbest metin (istem) ve doğrulanamayan her şey kaydedilmez; tireyle başlayan bir istem bile hedef sanılmaz."""
    parca = []
    if argv and _HEDEF_RE.match(argv[0]):
        parca.append(argv[0])
    elif argv:
        parca.append("?")
    i = 1
    while i < len(argv):
        x = argv[i]
        v = argv[i + 1] if i + 1 < len(argv) else ""
        if x == "-e" and v in ("dusuk", "orta", "yuksek", "xhigh", "max"):
            parca += ["-e", v]; i += 2
        elif x == "-t" and v.isdigit():
            parca += ["-t", v]; i += 2
        elif x == "-m" and _MODEL_RE.match(v):
            parca += ["-m", v]; i += 2
        elif x == "-d" and v:
            parca += ["-d", os.path.basename(v.rstrip("/")) or "/"]; i += 2   # tam yol değil, klasör adı
        elif x in ("-H",):
            parca.append(x); i += 1
        elif x in ("-o",):
            i += 2
        else:
            i += 1
    return " ".join(parca)[:160]


def calistir_is(a):
    """calistir MOD -- ARG... — modu çalıştırır, iş kaydı tutar (başlangıç, bitiş, rc, süre, son stderr satırları).
    Bayrak/yol/hedef kaydedilir, İSTEM METNİ kaydedilmez (sır sızıntısı olmasın)."""
    mod = a[0]
    argv = a[a.index("--") + 1:] if "--" in a else a[1:]
    betik = {"dagit": ROOT / "modlar/dagit/dagit.sh", "koru": ROOT / "modlar/koru/scan.sh"}[mod]
    isid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    # kaydedilecek özet: ilk sözcük (hedef) + bayraklar; serbest metin değil
    ozet = _guvenli_ozet(argv)
    j = {"id": isid, "mod": mod, "ozet": ozet, "dizin": os.getcwd(), "baslangic": time.time(), "kalp": time.time(),
         "durum": "calisiyor", "sarmal_pid": os.getpid(), "pid": None, "cagiran": cagiran_ajan(), "son_satirlar": []}
    json_yaz(_isler_dizini() / f"{isid}.json", j)
    print(f"divan: iş {isid} başladı ({mod})", file=sys.stderr)
    komut = ["bash", str(betik), *argv]
    try:
        p = subprocess.Popen(komut, stderr=subprocess.PIPE, text=True, errors="replace")
    except OSError as e:
        j.update(durum="hata", rc=127, bitis=time.time(), not_=f"başlatılamadı: {e}")
        json_yaz(_isler_dizini() / f"{isid}.json", j)
        print(f"divan: {e} (Windows'ta Git Bash ya da WSL gerekir)", file=sys.stderr)
        sys.exit(127)
    j["pid"] = p.pid
    json_yaz(_isler_dizini() / f"{isid}.json", j)
    kesinti = {"sinyal": None}

    def ilet(signum, _):
        kesinti["sinyal"] = signum
        try:
            p.send_signal(signum)
        except OSError:
            pass

    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(s, ilet)
        except (ValueError, OSError):
            pass
    son = []
    durdur = threading.Event()

    def oku():
        for satir in p.stderr:
            sys.stderr.write(satir)
            sys.stderr.flush()
            # Kayda yalnız Divan/dagit'in kendi ölçüm ve durum satırları girer: sağlayıcı hata çıktıları istemi yansıtabilir.
            if re.match(r"^(dagit|divan)[:/]", satir):
                son.append(satir.rstrip("\n")[:200])
                del son[:-25]

    def kalp():
        # PID yeniden kullanımına dayanıksız canlılık: sarmal 5 sn'de bir damga yazar; damga bayatlarsa iş "dustu".
        while not durdur.wait(5):
            j["kalp"] = time.time()
            try:
                json_yaz(_isler_dizini() / f"{isid}.json", j)
            except OSError:
                pass

    t = threading.Thread(target=oku, daemon=True)
    t.start()
    threading.Thread(target=kalp, daemon=True).start()
    rc = p.wait()
    durdur.set()
    t.join(timeout=5)
    j.update(rc=rc, bitis=time.time(), son_satirlar=son[-12:])
    if kesinti["sinyal"]:
        j["durum"] = "kesildi"
    elif rc < 0:
        j["durum"] = "kesildi"
    elif rc == 0:
        j["durum"] = "bitti"
    else:
        j["durum"] = "hata"
        j["neden"] = {2: "kota", 3: "görev hatası", 5: "kimlik", 6: "süre aşımı/takılma", 64: "kullanım",
                      65: "gizli veri bulundu", 66: "sır tarayıcısı/sınıflandırıcı çalışamadı",
                      67: "içerik kısıtı (askeri içerik yalnız Claude/GPT/Gemini)"}.get(rc, f"rc={rc}")
    json_yaz(_isler_dizini() / f"{isid}.json", j)
    sys.exit(rc if rc >= 0 else 128 - rc)


def _sure(s):
    return f"{int(s // 60)}d{int(s % 60):02d}s" if s >= 60 else f"{s:.0f}s"


def isler(a):
    """isler [--tum] [--json] — son işler; 'dustu' = süreç ölmüş ama bitiş kaydı yok."""
    kayitlar = []
    d = _isler_dizini()
    if d.is_dir():
        for f in sorted(d.glob("*.json")):
            j = json_oku(f, None)
            if j:
                j["_durum"] = _is_durum(j)
                kayitlar.append(j)
    if "--json" in a:
        print(json.dumps(kayitlar, ensure_ascii=False, indent=1))
        return
    if "--tum" not in a:
        kayitlar = kayitlar[-15:]
    if not kayitlar:
        print("kayıtlı iş yok")
        return
    for j in kayitlar:
        bitis = j.get("bitis") or time.time()
        simge = {"calisiyor": "▶", "bitti": "✓", "hata": "✗", "kesildi": "■", "dustu": "⚠"}.get(j["_durum"], "?")
        ek = f" · {j['neden']}" if j.get("neden") else ""
        print(f"{simge} {j['id']}  {j['mod']:5} {j['_durum']:9} {_sure(bitis - j['baslangic']):>7}  {j.get('ozet', '')[:60]}{ek}")


def _bitti_mi(j):
    return j["_durum"] != "calisiyor"


def izle(a, bekle_modu=False):
    """izle ID — iş bitene ya da düşene kadar durumu akıtır. bekle ID [--sure SN] — sessizce bekler; rc = işin rc'si
    (124 süre doldu, 125 iş düştü/kayıt yok)."""
    if not a:
        print("kullanım: divan izle|bekle ID [--sure SN]", file=sys.stderr)
        sys.exit(64)
    isid = a[0]
    sinir = None
    if "--sure" in a:
        sinir = time.time() + float(a[a.index("--sure") + 1])
    son_gorulen = None
    while True:
        j = _is_oku(isid)
        if not j:
            print(f"divan: iş bulunamadı: {isid}", file=sys.stderr)
            sys.exit(125)
        j["_durum"] = _is_durum(j)
        if j["_durum"] != son_gorulen and not bekle_modu:
            print(f"[{time.strftime('%H:%M:%S')}] {j['id']} → {j['_durum']}" + (f" (rc={j.get('rc')})" if "rc" in j else ""))
            son_gorulen = j["_durum"]
        if _bitti_mi(j):
            if j["_durum"] == "dustu":
                print(f"divan: iş DÜŞTÜ — süreç öldü ama bitiş kaydı yok: {isid}. Günlük: divan isler --json", file=sys.stderr)
                sys.exit(125)
            for s in j.get("son_satirlar", [])[-4:]:
                if not bekle_modu:
                    print("  " + s)
            sys.exit(int(j.get("rc", 0)) if j.get("rc", 0) >= 0 else 1)
        if sinir and time.time() > sinir:
            print(f"divan: bekleme süresi doldu ({isid} hâlâ çalışıyor)", file=sys.stderr)
            sys.exit(124)
        time.sleep(1.0)


# ----------------------------------------------------------------------------- karar defteri
KARAR_DOSYASI = ROOT / "kararlar" / "kararlar.jsonl"
KARAR_MD = ROOT / "kararlar" / "KARARLAR.md"


def _kararlar():
    out = []
    if KARAR_DOSYASI.is_file():
        for l in KARAR_DOSYASI.read_text(encoding="utf-8").splitlines():
            if l.strip():
                try:
                    out.append(json.loads(l))
                except ValueError:
                    pass
    return out


def _karar_md_yaz():
    satirlar = ["# Divan karar defteri", "",
                "Modeller ya da kaynaklar birbiriyle çeliştiğinde verilen KALICI kararlar. Bir konuyu yeniden açmadan önce "
                "`divan karar ara KONU` çalıştır; yeni kanıt yoksa kararı değiştirme. Ekleme: `divan karar ekle`. Bu dosya "
                "`kararlar.jsonl`'dan üretilir; elle düzenleme.", ""]
    for k in _kararlar():
        satirlar += [f"## {k['id']} · {k['konu']}  ({k['tarih']}, {k.get('durum', 'kesin')})", "",
                     f"**Karar:** {k['karar']}", "", f"**Gerekçe:** {k['gerekce']}", ""]
        if k.get("taraflar"):
            satirlar += [f"**Çelişen taraflar:** {k['taraflar']}", ""]
        if k.get("kanit"):
            satirlar += [f"**Kanıt/doğrulama:** {k['kanit']}", ""]
    KARAR_MD.write_text("\n".join(satirlar), encoding="utf-8")


def karar(a):
    """karar liste | ara TERİM | ekle --konu K --karar K --gerekce G [--taraflar T] [--kanit K] [--durum kesin|gecici]"""
    alt = a[0] if a else "liste"
    if alt == "liste":
        for k in _kararlar():
            print(f"{k['id']}  {k['tarih']}  {k['konu']} → {k['karar'][:90]}")
    elif alt == "ara":
        terim = " ".join(a[1:]).lower()
        bulundu = False
        for k in _kararlar():
            if terim and terim in json.dumps(k, ensure_ascii=False).lower():
                bulundu = True
                print(f"{k['id']} · {k['konu']} ({k['tarih']}, {k.get('durum','kesin')})\n  KARAR: {k['karar']}\n  GEREKÇE: {k['gerekce']}"
                      + (f"\n  TARAFLAR: {k['taraflar']}" if k.get("taraflar") else ""))
        if not bulundu:
            print("kayıtlı karar yok (bu konu daha önce çözülmemiş).")
            sys.exit(1)
    elif alt == "ekle":
        alan = {"konu": None, "karar": None, "gerekce": None, "taraflar": "", "kanit": "", "durum": "kesin"}
        it = iter(a[1:])
        for x in it:
            if x.startswith("--") and x[2:] in alan:
                alan[x[2:]] = next(it, "")
        if not (alan["konu"] and alan["karar"] and alan["gerekce"]):
            print("kullanım: divan karar ekle --konu K --karar K --gerekce G [--taraflar T] [--kanit K] [--durum kesin|gecici]", file=sys.stderr)
            sys.exit(64)
        KARAR_DOSYASI.parent.mkdir(parents=True, exist_ok=True)
        kilit = KARAR_DOSYASI.with_suffix(".lock")
        # basit süreçler arası kilit (O_EXCL): aynı K numarasını iki süreç alamasın; bayat kilit 30 sn sonra düşer
        for _ in range(100):
            try:
                fd = os.open(kilit, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                break
            except FileExistsError:
                try:
                    if time.time() - kilit.stat().st_mtime > 30:
                        kilit.unlink()
                except OSError:
                    pass
                time.sleep(0.1)
        try:
            mevcut = _kararlar()
            kayit = {"id": f"K{len(mevcut) + 1}", "tarih": datetime.date.today().isoformat(), **alan}
            with open(KARAR_DOSYASI, "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
            _karar_md_yaz()
        finally:
            try:
                kilit.unlink()
            except OSError:
                pass
        print(f"{kayit['id']} kaydedildi: {kayit['konu']}")
    elif alt == "yenile":
        _karar_md_yaz()
        print("KARARLAR.md yenilendi")
    else:
        print(karar.__doc__)
        sys.exit(64)


def hakem(a):
    """hakem DOSYA... [--model opus-oku|sol-oku|...] — modeller arası ÇELİŞKİLERİ bulup doğrulama komutuyla birlikte listeler.
    Çıktı hüküm değil çalışma kâğıdıdır: önce deterministik doğrulama (grep/test/komut), olmazsa kullanıcı kararı;
    sonuç `divan karar ekle` ile deftere yazılır. Oy çokluğu kanıt değildir."""
    model = "opus-oku"
    if "--model" in a:
        i = a.index("--model")
        model = a[i + 1]
        a = a[:i] + a[i + 2:]
    if not a:
        print(hakem.__doc__)
        sys.exit(64)
    parcalar = []
    for f in a:
        p = pathlib.Path(f)
        if not p.is_file():
            print(f"divan: dosya yok: {f}", file=sys.stderr)
            sys.exit(64)
        parcalar.append(f"=== KAYNAK: {p.name} ===\n{p.read_text(encoding='utf-8', errors='replace')[:60000]}")
    kosul = ("Aşağıdaki kaynaklar aynı sistemi inceleyen farklı modellerin çıktılarıdır. GÖREVİN HAKEMLİK: yalnız birbiriyle ÇELİŞEN "
             "iddiaları ve öneri çatışmalarını bul. Çıktın SADECE geçerli JSON dizisi olsun; her öğe: "
             '{"konu":"","taraf_a":{"kaynak":"","iddia":""},"taraf_b":{"kaynak":"","iddia":""},'
             '"dogrulama_komutu":"salt okunur, kısa komut ya da dosya:satır; yoksa null","onerilen_karar":"","gerekce":"",'
             '"kullanici_karari_gerekli":true|false}. Kural: oy çokluğu kanıt değildir; doğrulanabilir iddia doğrulanmadan hüküm verme; '
             "uydurma dosya/satır yazma. Çelişki yoksa boş dizi [] döndür.\n\n")
    istem = kosul + "\n\n".join(parcalar)
    gecici = pathlib.Path(os.environ.get("TMPDIR") or os.environ.get("TEMP") or "/tmp") / f"divan-hakem-{uuid.uuid4().hex[:6]}.txt"
    gecici.write_text(istem, encoding="utf-8")
    try:
        rc = subprocess.call(["bash", str(ROOT / "modlar/dagit/dagit.sh"), model, "-d", str(ROOT), "-e", "yuksek", "-t", "600", str(gecici)])
    finally:
        try:
            gecici.unlink()
        except OSError:
            pass
    sys.exit(rc)


# ----------------------------------------------------------------------------- doktor
class Rapor:
    def __init__(self):
        self.satirlar, self.hata, self.uyari = [], 0, 0

    def ok(self, m):
        self.satirlar.append(("ok", m, None, None))

    def bilgi(self, m):
        self.satirlar.append(("bilgi", m, None, None))

    def uyar(self, m, neden=None, cozum=None):
        self.uyari += 1
        self.satirlar.append(("uyari", m, neden, cozum))

    def hata_(self, m, neden=None, cozum=None):
        self.hata += 1
        self.satirlar.append(("hata", m, neden, cozum))

    def bolum(self, b):
        self.satirlar.append(("bolum", b, None, None))


def doktor(a, cikis=True):
    """doktor [--hizli|--derin] [--json] — Divan sağlık denetimi.
    HATA yalnız kullandığın bir işlevi gerçekten bozan durumdur; eksik isteğe bağlı CLI/uygulama UYARI ya da BİLGİ'dir
    (başka makinede o araç olmayabilir). Her HATA/UYARI nedeni ve çözümüyle gelir."""
    derin = "--derin" in a
    r = Rapor()
    r.bolum("Ortam")
    r.bilgi(f"Divan {surum()} · {isletim()} · Python {sys.version.split()[0]} · çağıran ajan: {cagiran_ajan()}")
    r.bilgi(f"kök: {ROOT}")
    for ad, p, ortam in (("durum", durum_dizini(), "DIVAN_DURUM"), ("yapılandırma", yapilandirma_dizini(), "DIVAN_YAPILANDIRMA")):
        if yazilabilir(p):
            r.ok(f"{ad} klasörü yazılabilir: {p}")
        else:
            r.hata_(f"{ad} klasörüne yazılamıyor: {p}", "iş kaydı, önbellek ve profiller buraya yazılır", f"{ortam} ile yazılabilir bir yol ver")
    if shutil.which("bash"):
        r.ok("bash bulundu")
    else:
        r.hata_("bash yok", "dagit/dongu/koru modları kabuk betiğidir", "Windows: Git for Windows (Git Bash) ya da WSL kur; macOS/Linux'ta zaten vardır")
    if (ROOT / ".git").exists() and shutil.which("git"):
        r.ok("kurulum bir git deposu (güncellenebilir)")
    else:
        r.bilgi("kurulum git deposu değil (pip/pipx paketi olabilir): yeni sürüm bildirilir, güncelleme pipx upgrade divan-skill ile yapılır")

    r.bolum("Kurulum (ajan uygulamaları)")
    bagli = 0
    for ad, rel in AJAN_DIZINLERI.items():
        d = HOME / rel
        if not d.is_dir():
            continue
        bag = d / "divan"
        if bag.exists() and bag.resolve() == ROOT.resolve():
            r.ok(f"{ad}: divan bağlı")
            bagli += 1
        elif bag.exists() or bag.is_symlink():
            r.hata_(f"{ad}: 'divan' başka yere bakıyor ({bag.resolve()})", "ajan eski/yanlış kopyayı okur", "divan kur")
        else:
            r.uyar(f"{ad}: divan bağlı değil", "bu uygulamadaki ajan Divan'ı göremez", "divan kur")
        for eski in ESKI_ADLAR:
            if (d / eski).is_symlink() or (d / eski).exists():
                r.uyar(f"{ad}: eski ad '{eski}' hâlâ kayıtlı", "aynı skill iki adla görünür; eski komutlar çalışmaz", "divan kur --eski-sil")
    if bagli == 0:
        r.uyar("hiçbir ajan uygulamasına bağlı değil", "ajanlar Divan'ı otomatik bulamaz", "divan kur")
    yol = shutil.which("divan")
    (r.ok(f"PATH'te divan: {yol}") if yol else r.uyar("divan PATH'te değil", "komut satırından doğrudan çağrılamaz", "divan kur (PATH kısayolu ekler)"))
    for eski in ("dagit", "tur", "tur-baslat", "skill-koru"):
        if shutil.which(eski):
            r.uyar(f"PATH'te eski komut: {eski}", "Divan'da kaldırıldı; yanıltıcı", f"kısayolu sil: {shutil.which(eski)}")

    r.bolum("Güvenlik kapıları (kendi kendine sınama)")
    sys.path.insert(0, str(ROOT / "modlar/dagit"))
    try:
        import icerik_sinifi as ic
        s1 = ic.sinifla("Karargâh talimname özeti çıkar; harekât emri taslağı", None, {})[0]
        s2 = ic.sinifla("Python'da slugify fonksiyonu yaz", None, {})[0]
        kapali = ic.hedef_izinli("kod")[0] is False and ic.hedef_izinli("codex", "qwen3.8-max")[0] is False
        acik = ic.hedef_izinli("codex", "gpt-6-luna")[0] and ic.hedef_izinli("opus-oku")[0] and ic.hedef_izinli("agy-oku")[0]
        if s1 == "askeri" and s2 == "normal" and kapali and acik:
            r.ok("askeri içerik kapısı: sınıflandırma ve sağlayıcı kısıtı doğru çalışıyor")
        else:
            r.hata_("askeri içerik kapısı beklenen sonucu vermedi", f"örnek sınıfları: {s1}/{s2}, kapalı={kapali}, açık={acik}", "modlar/dagit/icerik_sinifi.py değişmiş olabilir; git diff bak")
    except Exception as e:  # noqa
        r.hata_("askeri içerik kapısı yüklenemedi", f"{type(e).__name__}: {e}", "git -C KÖK status; divan guncelle")
    try:
        import sir_tara
        ornek = "AK" + "IA" + "Q7ZXM3TN5HK9P2LW"   # çalışma anında birleştirilir; depoda sır biçimli sabit dize durmaz
        bulundu = bool(sir_tara.tara(ornek))
        isaretli = bool(sir_tara.tara(ornek + "  # sir-tara:izin", izin_isareti=False))
        (r.ok("sır tarayıcısı: örnek anahtarı yakalıyor, izin işareti modele giden istemde yok sayılıyor")
         if bulundu and isaretli else
         r.hata_("sır tarayıcısı örnek anahtarı yakalamadı", f"düz={bulundu}, işaretli={isaretli}", "modlar/dagit/sir_tara.py bozulmuş olabilir"))
    except Exception as e:  # noqa
        r.hata_("sır tarayıcısı yüklenemedi", f"{type(e).__name__}: {e}", "git -C KÖK status; divan guncelle")

    r.bolum("dagit (görev yönlendirme)")
    dagit = ROOT / "modlar/dagit/dagit.sh"
    (r.ok("dagit.sh mevcut") if dagit.is_file() else r.hata_("dagit.sh yok", "görev devri çalışmaz", "divan guncelle ya da yeniden klonla"))
    kural = ROOT / "modlar/dagit/references/yonlendirme-kurallari.json"
    try:
        json.loads(kural.read_text(encoding="utf-8"))
        r.ok("yönlendirme kuralları geçerli JSON")
    except Exception as e:  # noqa
        r.hata_("yönlendirme kuralları okunamadı", str(e)[:100], "git checkout -- modlar/dagit/references")
    # Katalog tutarlılığı: kural JSON şeması + dagit.sh hedefleri, her hedefin modeli modeller.json'da çözülüyor mu
    rc, out, err = calistir([sys.executable, "-I", str(ROOT / "modlar/dagit/references/yonlendirme_denetle.py")], zaman=20)
    (r.ok("hedef kataloğu: kurallar dagit.sh ile uyumlu") if rc == 0 else
     r.hata_("hedef kataloğu tutarsız", (out + err).strip().splitlines()[-1][:140] if (out + err).strip() else f"rc={rc}",
             "modlar/dagit/references/yonlendirme_denetle.py çıktısına bak; dagit.sh ile yonlendirme-kurallari.json'u eşitle"))
    try:
        sys.path.insert(0, str(ROOT / "modlar/dagit"))
        import katalog
        kur = katalog.kurallar()
        cozulmeyen = [ad for ad, k in kur["hedefler"].items() if k.get("tur") == "dagit" and not all(katalog.hedef_modelleri(k))]
        (r.ok(f"model kataloğu: {len(kur['hedefler'])} hedefin modeli çözülüyor, askeri izinli {len(katalog.askeri_izinli_hedefler())} hedef")
         if not cozulmeyen else r.hata_("modeli katalogda olmayan hedefler: " + ", ".join(cozulmeyen[:5]),
                                         "fiyat/askeri içerik izni bilinemez; icerik kapısı bu hedefi KAPALI sayar",
                                         "modlar/dagit/references/modeller.json içine ekle"))
    except Exception as e:  # noqa
        r.hata_("model kataloğu yüklenemedi", f"{type(e).__name__}: {e}", "git -C KÖK status; divan guncelle")
    rc, _, _ = calistir([sys.executable, str(ROOT / "modlar/dagit/dagit_yardim.py")], zaman=10)
    (r.ok("dagit_yardim.py çalışıyor") if rc in (0, 64) else r.hata_("dagit_yardim.py çalışmıyor", f"rc={rc}", "python3 modlar/dagit/dagit_yardim.py komutunu elle çalıştır"))
    arka = {"bl": ("Alibaba CLI (DeepSeek/Qwen hedefleri)", ["bl"]), "codex": ("GPT hedefleri (codex/sol)", ["codex-app", "codex"]),
            "claude": ("Claude hedefleri (opus/sonnet/haiku)", ["claude"]), "agy": ("Gemini hedefleri (neon/hidrojen)", ["agy"]),
            "opencode": ("kod/kod-oku hedefleri", ["opencode"]), "openclaw": ("ara hedefi", ["openclaw"])}
    def bul(x):
        for yer in (shutil.which(x), HOME / ".local/bin" / x, HOME / ".gemini/bin" / x):
            if yer and pathlib.Path(str(yer)).exists():
                return str(yer)
        return None

    eksik = []
    for k, (ne, adaylar) in arka.items():
        bulunan = next((b for b in (bul(x) for x in adaylar) if b), None)
        if bulunan:
            r.ok(f"{k}: {bulunan}")
        else:
            eksik.append(k)
            r.bilgi(f"{k} bu makinede yok → {ne} çalışmaz (başka hedefler etkilenmez)")
    if len(eksik) == len(arka):
        r.hata_("hiçbir model CLI'ı kurulu değil", "dagit hiçbir hedefe görev gönderemez", "en az birini kur: claude, codex, agy, opencode ya da bl")

    agy_yolu = bul("agy")
    if derin and agy_yolu:
        rc, out, _ = calistir([agy_yolu, "models"], zaman=40)
        if rc == 0:
            for aile in ("neon", "carbon", "hydrogen", "argon"):
                var = f"gemini-4-{aile}" in out
                if not var and aile == "argon":   # bilinen durum (karar K3): Argon yok, dagit Neon'a düşer
                    r.bilgi("agy: Gemini 4 Argon model listesinde yok (bilinen; divan dagit argon Neon'a düşer, karar K3)")
                    continue
                (r.ok(f"agy: Gemini 4 {aile.capitalize()} listede") if var else
                 r.uyar(f"agy: Gemini 4 {aile.capitalize()} model listesinde yok", f"divan dagit {aile if aile != 'hydrogen' else 'hidrojen'} hedefi Neon'a düşer",
                        "Antigravity'yi güncelle ya da bu hedefi kullanma"))
        else:
            r.bilgi(f"agy models çalışmadı (rc={rc}); Gemini model listesi denetlenemedi")

    r.bolum("dongu (geliştirme döngüsü)")
    tur = ROOT / "modlar/dongu/bin/tur"
    (r.ok("tur giriş betiği mevcut") if tur.is_file() else r.hata_("modlar/dongu/bin/tur yok", "döngü modu çalışmaz", "divan guncelle"))
    prof = pathlib.Path(os.environ.get("TUR_PROFILLER") or (yapilandirma_dizini() / "profiller"))
    n = len(list(prof.glob("*.env"))) if prof.is_dir() else 0
    r.bilgi(f"proje profilleri: {n} ({prof})")
    if derin and tur.is_file():
        rc, out, _ = calistir(["bash", str(ROOT / "modlar/dongu/scripts/tur-doktor.sh"), "--json"], zaman=120)
        try:
            d = json.loads(out)
            r.bilgi(f"proje durumu (proje kaynaklıdır, Divan'ı bozmaz): {d.get('hata', '?')} hata, {d.get('uyari', '?')} uyarı — ayrıntı: divan dongu doktor")
        except ValueError:
            r.uyar("dongu doktoru JSON üretmedi", f"rc={rc}", "divan dongu doktor çıktısına bak")

    r.bolum("koru (skill taraması)")
    sp = ROOT / "modlar/koru/.venv/bin/skillspector"
    if WIN:
        sp = ROOT / "modlar/koru/.venv/Scripts/skillspector.exe"
    if sp.exists():
        r.ok("SkillSpector kurulu")
        if derin:
            rc, out, _ = calistir(["bash", str(ROOT / "modlar/koru/selftest.sh")], zaman=120)
            (r.ok("öz-test geçti (zehirli örnek yakalandı)") if rc == 0 else r.hata_("koru öz-testi başarısız", out.strip()[-120:], "divan koru kur"))
    else:
        r.bilgi("SkillSpector kurulu değil → `divan koru` çalışmaz; ihtiyaç olursa: divan koru kur (uv gerekir)")

    r.bolum("İşler ve güncelleme")
    d = _isler_dizini()
    dusen = [j for j in (json_oku(f, None) for f in d.glob("*.json")) if j and _is_durum(j) == "dustu"] if d.is_dir() else []
    (r.uyar(f"{len(dusen)} iş düşmüş (bitiş kaydı yok)", "süreç beklenmedik ölmüş: " + ", ".join(j['id'] for j in dusen[:3]), "divan isler ile incele") if dusen else r.ok("düşmüş iş yok"))
    k = json_oku(_guncelleme_onbellek(), {})
    if k.get("uzak") and surum_tuple(k["uzak"]) > surum_tuple(surum()):
        r.uyar(f"yeni sürüm var: {k['uzak']} (kurulu {surum()})", "hata düzeltmeleri/özellikler eksik", "divan guncelle")
    elif k.get("uzak"):
        r.ok(f"güncel (uzak {k['uzak']})")
    else:
        r.bilgi("güncelleme henüz denetlenmedi (ilk denetim arka planda yapılır)")

    if "--json" in a:
        print(json.dumps({"hata": r.hata, "uyari": r.uyari, "satirlar": [dict(zip(("tur", "mesaj", "neden", "cozum"), x)) for x in r.satirlar]}, ensure_ascii=False, indent=1))
    else:
        simge = {"ok": "✓", "bilgi": "·", "uyari": "!", "hata": "✗"}
        for tur_, m, neden, cozum in r.satirlar:
            if tur_ == "bolum":
                print(f"\n{m}")
                continue
            print(f"  {simge[tur_]} {m}")
            if neden:
                print(f"      neden : {neden}")
            if cozum:
                print(f"      çözüm : {cozum}")
        print(f"\nSonuç: {r.hata} hata, {r.uyari} uyarı" + ("  — Divan sağlıklı" if not r.hata else ""))
    if cikis:
        sys.exit(1 if r.hata else 0)
    return 1 if r.hata else 0


# ----------------------------------------------------------------------------- giriş
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    k, a = sys.argv[1], sys.argv[2:]
    tablo = {
        "yollar": yollar, "bildirim": bildirim, "uzak-yenile": lambda _: uzak_surum_yenile(), "guncelle": guncelle,
        "kur": kur, "calistir": calistir_is, "isler": isler, "izle": izle, "bekle": lambda x: izle(x, True),
        "doktor": doktor, "karar": karar, "hakem": hakem,
        "surum": lambda x: print(f"divan {surum()}" + (f" · {isletim()} · python {sys.version.split()[0]}" if "--ayrinti" in x else "")),
    }
    if k not in tablo:
        print(f"divan: bilinmeyen komut '{k}'", file=sys.stderr)
        sys.exit(64)
    tablo[k](a)


if __name__ == "__main__":
    main()
