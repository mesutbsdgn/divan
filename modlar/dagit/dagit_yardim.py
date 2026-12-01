#!/usr/bin/env python3
"""dagit yardımcıları — bekçi, devre kesici, doğrulama, proje haritası, sağlık.

divan dagit tarafından çağrılır; tek başına da çalışır:
  bekci    --toplam S [--ilk S] [--bos S] --cikti F --hata F [--girdi F] [--neden F] -- KOMUT...
  durum    oku KEY | yaz KEY RC | liste | sifirla
  dogrula  --dizin D --metin F
  harita   yol D | baglam D | basla D DOSYA
  saglik   [--derin]
  kayit-gocu KAYIT
Tasarım notları (25 Eyl 2026 ölçümleri):
- OpenCode bazen `init` adımında hiç olay üretmeden takılıyor (aralıklı, kök sebep bulunamadı; izin
  sorusu/eşzamanlılık/depo boyutu/kilit/model kataloğu ELENDİ). Bu yüzden sebebe değil belirtiye bakılır:
  ilk olay gelmezse ya da çıktı uzun süre büyümezse süreç grubu önce SIGTERM, sonra SIGKILL ile durdurulur.
- Eski `perl alarm` SIGALRM ile anında öldürüyordu (temizlik şansı yok).
"""
import json, os, shutil, re, signal, stat, subprocess, sys, time, pathlib, datetime
try:
    import fcntl          # Windows'ta yok: kilitler yalnız tek süreçli kullanımda no-op olur
except ImportError:
    fcntl = None

KOK = pathlib.Path(__file__).resolve().parent
# Durum KOD klasörüne değil DIVAN_DURUM/dagit altına yazılır (yoksa eski davranış: kod klasörü).
DURUM_KOK = (pathlib.Path(os.environ["DIVAN_DURUM"]).expanduser() / "dagit") if os.environ.get("DIVAN_DURUM") else KOK
DURUM_KOK.mkdir(parents=True, exist_ok=True)
DURUM = DURUM_KOK / "durum.json"
HARITALAR = DURUM_KOK / "haritalar"

# rc -> devre kesici bekleme süresi (sn). 3 (görev hatası) ve 0 devreyi açık tutar.
KAPAMA = {2: 3600, 5: 6 * 3600, 6: 900, 121: 600, 122: 3600, 125: 900, 126: 900}
NEDEN = {2: "kota", 5: "kimlik/oturum", 6: "süre aşımı", 121: "model kimliği CLI'da tanınmadı",
         122: "API bakiyesi bitti", 125: "ilk olay gelmedi (takıldı)",
         126: "uzun süre çıktı yok (takıldı)"}


# ----------------------------------------------------------------- Claude hata sınıflandırması
def siniflandir_claude(metin):
    """Claude CLI/API hata metnini heredoc çıkış koduna çevirir (tek kaynak).
    Dönüş: 8 = API bakiyesi bitti (divan dagit rc 2 + devre kodu 122), 6 = altyapı/aşırı yük,
    2 = kota/hız sınırı, 5 = kimlik/oturum, 7 = model kimliği CLI'da tanınmadı (rc 5 + devre kodu 121,
    yalnız 10 dk kapanır), 3 = görev hatası. Sıra önemli: 'unrecognized_model' uyarısı her çağrının
    stderr'inde bulunabilir; bu yüzden gerçek hata sözcükleri önce, tanınmama en sonda aranır."""
    h = (metin or "").lower()
    if any(w in h for w in ("credit balance", "insufficient credit", "insufficient_quota", "billing")):
        return 8
    if re.search(r'(?<!\d)(?:500|502|503|504|529)(?!\d)', h) or "overloaded" in h or "econnreset" in h:
        return 6
    if any(w in h for w in ("rate limit", "usage limit", "quota", "429", "at capacity")):
        return 2
    if any(w in h for w in ("login", "unauthorized", "401", "403", "permission_error", "api key",
                            "oauth", "authenticate", "session expired")):
        return 5
    if "unrecognized_model" in h:
        return 7
    return 3


def _grubu_durdur(pr):
    """Süreç grubunu önce SIGTERM, sonra SIGKILL ile durdurur; ayrı oturumdaki torunlar dahil."""
    for sig, bekle in ((signal.SIGTERM, 8), (signal.SIGKILL, 3)):
        try:
            os.killpg(pr.pid, sig)
        except ProcessLookupError:
            break
        try:
            pr.wait(timeout=bekle)
            break
        except subprocess.TimeoutExpired:
            continue
    try:  # doğrudan çocuk çıkmış olsa da gruptaki artıkları temizle
        os.killpg(pr.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _yasiyor(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# ----------------------------------------------------------------- bekçi
def bekci(a):
    import argparse
    p = argparse.ArgumentParser(prog="bekci")
    p.add_argument("--toplam", type=int, required=True)
    p.add_argument("--ilk", type=int, default=0)
    p.add_argument("--bos", type=int, default=0)
    p.add_argument("--cikti", required=True)
    p.add_argument("--hata", required=True)
    p.add_argument("--girdi")
    p.add_argument("--neden")
    p.add_argument("--izle", default="cikti", choices=["cikti", "ikisi"],
                   help="ilerleme ölçütü: yalnız stdout ya da stdout+stderr büyümesi")
    p.add_argument("komut", nargs=argparse.REMAINDER)
    o = p.parse_args(a)
    komut = o.komut[1:] if o.komut and o.komut[0] == "--" else o.komut
    fin = open(o.girdi, "rb") if o.girdi else subprocess.DEVNULL
    fout, ferr = open(o.cikti, "wb"), open(o.hata, "wb")
    pr = subprocess.Popen(komut, stdin=fin, stdout=fout, stderr=ferr, start_new_session=True)
    # monotonic: duvar saati ayarı/uyku süre hesabını bozmasın (macOS'ta uyku süresi sayılmaz).
    bas = time.monotonic(); son_boy = 0; son_degisim = bas; ilk_gordu = False; sebep = None
    # Çağıran (dagit.sh) bekçiyi öldürürse ayrı oturumdaki model CLI'ı öksüz kalıp `-d` içinde yazmaya
    # devam etmesin (10 Kas 2026 denetimi: bekçiye SIGTERM → çocuk yaşıyordu).
    ana = int(os.environ["DAGIT_ANA_PID"]) if os.environ.get("DAGIT_ANA_PID", "").isdigit() else 0

    def _kapat(rc, aciklama):
        _grubu_durdur(pr)
        fout.close(); ferr.close()
        if o.neden:
            pathlib.Path(o.neden).write_text(aciklama + "\n", encoding="utf-8")
        sys.exit(rc)

    def _sinyal(signum, _frame):
        _kapat(128 + signum, f"bekçi sinyal aldı ({signal.Signals(signum).name}); süreç grubu durduruldu")
    eski_isleyiciler = {s: signal.signal(s, _sinyal) for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}

    def boy():
        s = os.path.getsize(o.cikti)
        if o.izle == "ikisi":
            s += os.path.getsize(o.hata)
        return s

    while True:
        try:
            rc = pr.wait(timeout=1)
            break
        except subprocess.TimeoutExpired:
            pass
        simdi = time.monotonic(); b = boy()
        if b != son_boy:
            son_boy, son_degisim = b, simdi
            if os.path.getsize(o.cikti) > 0:
                ilk_gordu = True
        if ana and not _yasiyor(ana):
            sebep = (129, f"çağıran dagit.sh ({ana}) sonlandı; süreç grubu durduruldu")
        elif simdi - bas > o.toplam:
            sebep = (124, f"toplam süre aşıldı ({o.toplam} sn)")
        elif o.ilk and not ilk_gordu and simdi - bas > o.ilk:
            sebep = (125, f"{o.ilk} sn içinde ilk olay gelmedi")
        elif o.bos and ilk_gordu and simdi - son_degisim > o.bos:
            sebep = (126, f"{o.bos} sn boyunca yeni çıktı yok")
        if sebep:
            _grubu_durdur(pr)
            rc = sebep[0]
            break
    for sg, eski in eski_isleyiciler.items():
        signal.signal(sg, eski)
    fout.close(); ferr.close()
    if o.neden:
        pathlib.Path(o.neden).write_text((sebep[1] if sebep else "") + "\n", encoding="utf-8")
    sys.exit(rc if rc >= 0 else 128 - rc)


# ----------------------------------------------------------------- devre kesici
def _durum_ac(yaz):
    """Kilit ayrı dosyada tutulur; yazım geçici dosya + os.replace ile atomiktir."""
    kilit = open(DURUM_KOK / "durum.lock", "a")
    if fcntl:
        fcntl.flock(kilit, fcntl.LOCK_EX if yaz else fcntl.LOCK_SH)
    try:
        d = json.loads(DURUM.read_text(encoding="utf-8") or "{}") if DURUM.exists() else {}
    except json.JSONDecodeError:
        DURUM.replace(DURUM.with_suffix(".bozuk.json"))  # veri sessizce kaybolmasın
        d = {}
    return kilit, d


def _durum_yaz(d):
    tmp = DURUM.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DURUM)


def durum(a):
    if not a:
        print("kullanım: durum oku KEY | yaz KEY RC | liste | sifirla", file=sys.stderr); sys.exit(64)
    k = a[0]; simdi = time.time()
    if k == "oku":
        f, d = _durum_ac(False); f.close()
        e = d.get(a[1])
        if e and e["kadar"] > simdi:
            print(f"kapali {int(e['kadar'] - simdi)} {e['neden']}")
        else:
            print("acik")
    elif k == "yaz":
        key, rc = a[1], int(a[2])
        f, d = _durum_ac(True)
        if rc in KAPAMA:
            d[key] = {"kadar": simdi + KAPAMA[rc], "neden": NEDEN[rc], "rc": rc,
                      "zaman": datetime.datetime.now().strftime("%F %T")}
        elif rc == 0:
            d.pop(key, None)
        _durum_yaz(d); f.close()
    elif k == "liste":
        f, d = _durum_ac(False); f.close()
        acik = True
        for key, e in sorted(d.items()):
            if e["kadar"] > simdi:
                acik = False
                print(f"  KAPALI  {key:45} {e['neden']:28} {int((e['kadar'] - simdi) / 60)} dk daha (olay: {e['zaman']})")
        if acik:
            print("  tüm arka uçlar açık (devre kesici boş)")
    elif k == "sifirla":
        f, d = _durum_ac(True); _durum_yaz({}); f.close()
        print("devre kesici sıfırlandı")


# ----------------------------------------------------------------- doğrulama
KOD_UZ = r"(?:py|ts|tsx|js|jsx|mjs|cjs|kt|swift|java|go|rs|rb|sh|zsh|json|yaml|yml|toml|md|gradle|m|mm|h|c|cc|cpp|css|scss|html|sql)"
REF_RE = re.compile(r"(?<![\w/.-])((?:/[\w.@+ -]+)+\." + KOD_UZ + r"|[\w.@+-]+(?:/[\w.@+-]+)*\." + KOD_UZ + r")[:#L](\d{1,6})")
SABIT_RE = re.compile(r"`?\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\b`?\s*(?:=|:|→|->)\s*`?(-?\d+(?:[.,]\d+)?)")


def _dosyalar(dizin):
    try:
        r = subprocess.run(["git", "-C", dizin, "ls-files", "-co", "--exclude-standard"],
                           capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            return [os.path.join(dizin, x) for x in r.stdout.splitlines()]
    except Exception:
        pass
    out = []
    for kok, dirs, files in os.walk(dizin):
        dirs[:] = [d for d in dirs if d not in {"node_modules", ".git", ".venv", "venv", "build", "dist", "Pods", "__pycache__"}]
        out += [os.path.join(kok, f) for f in files]
        if len(out) > 20000:
            break
    return out


def dogrula(a):
    import argparse
    p = argparse.ArgumentParser(prog="dogrula")
    p.add_argument("--dizin", required=True); p.add_argument("--metin", required=True)
    o = p.parse_args(a)
    metin = pathlib.Path(o.metin).read_text(encoding="utf-8", errors="replace")
    sorunlar, kontrol = [], 0
    # 1) dosya:satır referansları
    goruldu = set()
    for yol, satir in REF_RE.findall(metin):
        if (yol, satir) in goruldu:
            continue
        goruldu.add((yol, satir)); kontrol += 1
        tam = yol if os.path.isabs(yol) else os.path.join(o.dizin, yol)
        if not os.path.isfile(tam):
            # göreli yol bazen alt klasörden verilir: bir kez bul-dene
            aday = [f for f in _dosyalar(o.dizin) if f.endswith("/" + yol.lstrip("./")) and os.path.isfile(f)]
            if not aday:
                sorunlar.append(f"{yol}:{satir} — dosya bulunamadı"); continue
            if len(aday) > 1:  # aynı adda birden çok dosya: satır en az birinde varsa kabul
                def _n(p):
                    try: return sum(1 for _ in open(p, "rb"))
                    except OSError: return 0
                if not any(1 <= int(satir) <= _n(p) for p in aday):
                    sorunlar.append(f"{yol}:{satir} — {len(aday)} aynı adlı dosyanın hiçbirinde bu satır yok")
                continue
            tam = aday[0]
        try:
            n = sum(1 for _ in open(tam, "rb"))
        except OSError:
            sorunlar.append(f"{yol}:{satir} — okunamadı"); continue
        if int(satir) < 1 or int(satir) > n:
            sorunlar.append(f"{yol}:{satir} — dosya {n} satır, satır yok")
    # 2) SABİT = değer iddiaları
    iddialar = {}
    for ad, deger in SABIT_RE.findall(metin):
        iddialar.setdefault(ad, set()).add(deger.replace(",", "."))
    if iddialar:
        dosyalar = []
        for f in _dosyalar(o.dizin):  # bozuk kısayol/silinmiş izli dosya çökertmesin
            try:
                if (re.search(r"\." + KOD_UZ + r"$", f) and not re.search(r"\.(md|html)$", f)
                        and os.path.isfile(f) and os.path.getsize(f) < 2_000_000):
                    dosyalar.append(f)
            except OSError:
                continue
        tanim = {}
        for f in dosyalar:
            try:
                t = open(f, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for ad in iddialar:
                if ad in t:
                    # `:` ayracı bash varsayılan işleçlerinin parçası değildir (`${X:-10}` → 10, -10 DEĞİL);
                    # varsayılan değer ayrıca aşağıda tanım olarak okunur.
                    for m in re.finditer(r"\b" + ad + r"\b\s*(?::\s*[\w.<>\[\] |]+)?\s*(?:=|:(?![-=+?]))\s*(-?\d+(?:\.\d+)?)", t):
                        sat = t.count("\n", 0, m.start()) + 1
                        tanim.setdefault(ad, []).append((m.group(1), os.path.relpath(f, o.dizin), sat))
                    for m in re.finditer(r"\$\{" + ad + r":[-=](-?\d+(?:\.\d+)?)\}", t):
                        sat = t.count("\n", 0, m.start()) + 1
                        tanim.setdefault(ad, []).append((m.group(1), os.path.relpath(f, o.dizin), sat))
        for ad, degerler in iddialar.items():
            kontrol += 1
            if ad not in tanim:
                sorunlar.append(f"{ad} — kodda tanımı bulunamadı (iddia: {', '.join(sorted(degerler))})"); continue
            gercek = {float(v) for v, _, _ in tanim[ad]}
            for d in degerler:
                if float(d) not in gercek:
                    yer = ", ".join(f"{v} @ {f}:{s}" for v, f, s in tanim[ad][:2])
                    sorunlar.append(f"{ad} = {d} iddiası TUTMUYOR — kodda {yer}")
    if kontrol == 0:
        return
    print(f"\n--- dagit doğrulama: {kontrol} iddia/referans denetlendi, {len(sorunlar)} sorun ---")
    for s in sorunlar[:25]:
        print(f"⚠ {s}")
    if not sorunlar:
        print("✓ tüm dosya:satır referansları ve SABİT=değer iddiaları kodla tutarlı")


# ----------------------------------------------------------------- proje haritası
def _depo_koku(d):
    r = subprocess.run(["git", "-C", d, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else os.path.realpath(d)


def _head(k):
    r = subprocess.run(["git", "-C", k, "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _harita_yolu(d):
    k = _depo_koku(d)
    slug = re.sub(r"[^\w.-]+", "_", k.strip("/"))[-120:]
    return k, HARITALAR / f"{slug}.md"


def harita(a):
    if len(a) < 2:
        print("kullanım: harita yol|baglam|basla DİZİN [DOSYA]", file=sys.stderr); sys.exit(64)
    k, yol = _harita_yolu(a[1])
    if a[0] == "yol":
        print(yol)
    elif a[0] == "basla":  # ham çıktıya başlık ekleyip kaydet
        HARITALAR.mkdir(exist_ok=True)
        govde = pathlib.Path(a[2]).read_text(encoding="utf-8")
        bas = {"kok": k, "head": _head(k), "tarih": datetime.datetime.now().strftime("%F %T")}
        yol.write_text(f"<!-- dagit-harita {json.dumps(bas, ensure_ascii=False)} -->\n{govde}", encoding="utf-8")
        print(yol)
    elif a[0] == "baglam":
        if not yol.exists():
            return
        t = yol.read_text(encoding="utf-8")
        m = re.match(r"<!-- dagit-harita (\{.*?\}) -->\n", t)
        bas = json.loads(m.group(1)) if m else {}
        govde = t[m.end():] if m else t
        degisen, taban_yok = [], False
        if bas.get("head"):
            r = subprocess.run(["git", "-C", k, "diff", "--name-only", bas["head"], "HEAD"], capture_output=True, text=True)
            if r.returncode == 0:
                degisen += r.stdout.split()
            else:
                taban_yok = True
        r = subprocess.run(["git", "-C", k, "status", "--porcelain"], capture_output=True, text=True)
        degisen += [s[3:] for s in r.stdout.splitlines() if len(s) > 3]
        degisen = sorted(set(degisen))
        yas = 0
        try:
            yas = (datetime.datetime.now() - datetime.datetime.strptime(bas["tarih"], "%Y-%m-%d %H:%M:%S")).days
        except Exception:
            pass
        alt = os.path.relpath(os.path.realpath(a[1]), k)
        if taban_yok:
            print(f"dagit: haritanın commit'i ({bas['head'][:10]}) depoda yok (rebase/silme) — değişiklik listesi "
                  f"çıkarılamadı; `divan dagit harita -d {k} --yenile` önerilir", file=sys.stderr)
        print("[PROJE HARİTASI — dagit tarafından önceden çıkarıldı. Önce bunu kullan; yalnız görevin gerektirdiği "
              "ve aşağıda 'değişen' listesinde olan dosyaları aç. Depoyu baştan tarama.]")
        print(f"Harita tarihi: {bas.get('tarih', '?')} · commit {bas.get('head', '?')[:10]} · depo kökü {k}"
              + (f" · senin çalışma alt klasörün: {alt}" if alt != "." else ""))
        if taban_yok:
            print("UYARI: haritanın dayandığı commit bulunamadı; harita eskimiş olabilir, kritik bilgiyi dosyadan doğrula.")
        if degisen:
            print(f"Haritadan sonra değişen {len(degisen)} dosya (bunlarda harita eskimiş olabilir):")
            for f in degisen[:40]:
                print(f"  - {f}")
            if len(degisen) > 40:
                print(f"  … ve {len(degisen) - 40} dosya daha")
        print(govde.strip())
        print("[HARİTA SONU]\n")
        if len(degisen) > 60 or yas > 21:
            print(f"dagit: harita eski ({len(degisen)} dosya değişti, {yas} gün) — `divan dagit harita -d {k} --yenile` önerilir",
                  file=sys.stderr)


# ----------------------------------------------------------------- sağlık
def _alibaba_anahtarlari():
    anahtar = {}
    v = os.environ.get("QWEN_TOKEN_PLAN_API_KEY")
    for ad in (".config/ai-anahtarlar.env", ".config/ai-keys.env"):
        env = pathlib.Path.home() / ad
        if v or not env.exists():
            continue
        m = re.search(r"QWEN_TOKEN_PLAN_API_KEY=['\"]?([^'\"\n]+)", env.read_text())
        v = m.group(1) if m else None
    if v:
        anahtar["qwen-token-plan"] = v
    try:
        cfg = json.loads((pathlib.Path.home() / ".openclaw/openclaw.json").read_text())
        for ad, pr in cfg.get("models", {}).get("providers", {}).items():
            if ad.startswith("qwen") and isinstance(pr.get("apiKey"), str) and pr.get("baseUrl"):
                anahtar.setdefault(ad, pr["apiKey"])
                anahtar[ad + "#url"] = pr["baseUrl"]
    except Exception:
        pass
    return anahtar


def _http(url, anahtar, govde=None, zaman=12):
    import urllib.request
    istek = urllib.request.Request(url, data=json.dumps(govde).encode() if govde else None,
                                   headers={"Authorization": f"Bearer {anahtar}", "Content-Type": "application/json"})
    t = time.time()
    try:
        with urllib.request.urlopen(istek, timeout=zaman) as r:
            return r.status, time.time() - t, r.read()[:4000]
    except urllib.error.HTTPError as e:
        return e.code, time.time() - t, e.read()[:500]
    except Exception as e:
        return 0, time.time() - t, str(e).encode()[:200]


def saglik(a):
    derin = "--derin" in a
    print("dagit sağlık" + (" (derin: sağlayıcı başına ~15 token)" if derin else " (token harcamaz)"))
    anahtar = _alibaba_anahtarlari()
    varsayilan_url = "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    for ad in ("qwen-token-plan", "qwen-ek-saglayici"):
        k = anahtar.get(ad)
        if not k:
            print(f"  ?      {ad:18} anahtar bulunamadı"); continue
        url = anahtar.get(ad + "#url", varsayilan_url).rstrip("/")
        kod, sn, _ = _http(url + "/models", k)
        durum_ = "OK" if kod == 200 else f"HATA {kod}"
        satir = f"  {'✓' if kod == 200 else '✗'}      {ad:18} uç nokta {durum_} ({sn:.1f} sn)"
        if derin and kod == 200:
            kod2, sn2, g = _http(url + "/chat/completions", k,
                                 {"model": "deepseek-v4.1-flash", "max_tokens": 1,
                                  "messages": [{"role": "user", "content": "1"}]}, zaman=30)
            ek = "üretim OK" if kod2 == 200 else ("KOTA DOLU" if kod2 == 429 else f"üretim HATA {kod2}")
            satir += f" · {ek} ({sn2:.1f} sn)"
            rc = 0 if kod2 == 200 else (2 if kod2 == 429 else 6)
            for hedef in ("openclaw", "opencode"):
                durum(["yaz", f"{hedef}:{ad}/deepseek-v4.1-flash", str(rc)])
        print(satir)
    # OpenClaw ağ geçidi
    try:
        r = subprocess.run(["openclaw", "gateway", "status"], capture_output=True, text=True, timeout=int(os.environ.get("DAGIT_GECIT_SN", "60")))
        ok = "running" in r.stdout
        print(f"  {'✓' if ok else '✗'}      openclaw ağ geçidi  {'çalışıyor' if ok else 'ÇALIŞMIYOR — openclaw gateway status'}")
    except Exception as e:
        print(f"  ✗      openclaw ağ geçidi  {e}")
    # OpenCode ikilisi
    r = subprocess.run(["which", "opencode"], capture_output=True, text=True)
    print(f"  {'✓' if r.returncode == 0 else '✗'}      opencode            {r.stdout.strip() or 'bulunamadı'}")
    # Codex girişi
    cx = os.environ.get("DAGIT_CODEX_BIN") or next(
        (y for y in (os.path.expanduser("~/.local/bin/codex-app"), shutil.which("codex") or "")
         if y and os.access(y, os.X_OK)), os.path.expanduser("~/.local/bin/codex"))
    try:
        r = subprocess.run([cx, "login", "status"], capture_output=True, text=True, timeout=20)
        ok = "Logged in" in (r.stdout + r.stderr)
        print(f"  {'✓' if ok else '✗'}      codex girişi        {(r.stdout + r.stderr).strip().splitlines()[0] if (r.stdout + r.stderr).strip() else r.returncode}")
    except Exception as e:
        print(f"  ✗      codex girişi        {e}")
    print("Devre kesici:")
    durum(["liste"])


# ----------------------------------------------------------------- kayıt göçü
YENI_BASLIK = ["tarih", "hedef", "model", "dizin", "sure_sn", "rc", "girdi_tok", "cikti_tok", "ozet", "efor", "deneme", "not", "arka"]


def kayit_gocu(a):
    yol = pathlib.Path(a[0])
    if not yol.exists():
        yol.write_text("\t".join(YENI_BASLIK) + "\n", encoding="utf-8"); return
    satirlar = yol.read_text(encoding="utf-8", errors="replace").splitlines()
    if satirlar and satirlar[0].split("\t") == YENI_BASLIK:
        return
    eski = satirlar[0].split("\t")
    yeni = ["\t".join(YENI_BASLIK)]
    for s in satirlar[1:]:
        p = s.split("\t")
        d = dict(zip(eski, p))
        yeni.append("\t".join(d.get(h, "") for h in YENI_BASLIK))
    tmp = yol.with_suffix(".tsv.tmp")
    tmp.write_text("\n".join(yeni) + "\n", encoding="utf-8"); tmp.replace(yol)



# ----------------------------------------------------------------- otomatik efor (Ruflo "complexity" fikri, sadeleştirilmiş)
YUKSEK_KELIME = re.compile(r"refakt|refactor|mimari|eşzaman|concurren|race|deadlock|kilitlen|hata ayıkla|debug|kök sebep|"
                           r"root cause|güvenlik|security|performans|optimiz|algoritma|çok dosya|tüm proje|bütün proje|"
                           r"migration|göç|tersine|reverse|sayısal doğruluk|ince hata", re.I)
DUSUK_KELIME = re.compile(r"özetle|özet çıkar|listele|çevir|translate|yeniden adlandır|rename|biçimlendir|format|"
                          r"yorum ekle|typo|yazım hatası|tek satır|basit|sadece .{0,20}yaz|web araması|ara:|bul:", re.I)
YOL_RE = re.compile(r"[\w./-]+\.(?:py|ts|tsx|js|jsx|kt|swift|java|go|rs|rb|sh|json|ya?ml|toml|md|c|cpp|h|m)\b")


def efor(a):
    """efor PROMPT_DOSYASI HEDEF → dusuk|orta|yuksek (+ gerekçe stderr)."""
    metin = pathlib.Path(a[0]).read_text(encoding="utf-8", errors="replace"); hedef = a[1]
    puan, neden = 0, []
    yuksek = YUKSEK_KELIME.findall(metin); dusuk = DUSUK_KELIME.findall(metin)
    dosya = len(set(YOL_RE.findall(metin)))
    if yuksek: puan += 2; neden.append("zor-iş kelimesi: " + ", ".join(sorted(set(k.lower() for k in yuksek))[:3]))
    if dosya > 10: puan += 2; neden.append(f"{dosya} dosya")
    elif dosya > 4: puan += 1; neden.append(f"{dosya} dosya")
    if len(metin) > 6000: puan += 1; neden.append(f"uzun istem ({len(metin)} karakter)")
    if dusuk and not yuksek: puan -= 1; neden.append("basit-iş kelimesi")
    taban = {"ara": 0, "kod": 0, "kod-oku": 0, "codex": 1, "codex-oku": 1}.get(hedef, 0)
    toplam = taban + puan
    sonuc = "yuksek" if toplam >= 2 else ("orta" if toplam >= 1 else "dusuk")
    print(sonuc)
    print(f"dagit: otomatik efor={sonuc} ({'; '.join(neden) or 'nötr, hedef varsayılanı'})", file=sys.stderr)


# ----------------------------------------------------------------- geçmişten öğrenen yönlendirme (Ruflo "route" fikri)
def _arka_tahmin(r):
    if r.get("arka"): return r["arka"]
    m, h = r.get("model", ""), r.get("hedef", "")
    if "gpt" in m: return "codex"
    return "openclaw" if h == "ara" else "opencode"


def yonlendir(a):
    """yonlendir KAYIT ADIM1 ADIM2 ... → (yeniden sıralanmış) adımlar, her satıra bir.
    Son 3 günde en az 4 koşusu olan bir arka ucun ALTYAPI başarısı (rc 0 / rc 0,2,5,6) %40'ın altındaysa
    ve zincirde ondan belirgin iyi bir arka uç varsa sırayı değiştirir. Görev hatası (3) sayılmaz."""
    kayit, adimlar = pathlib.Path(a[0]), a[1:]
    istat = {}
    if kayit.exists() and len(adimlar) > 1:
        import csv
        sinir = datetime.datetime.now() - datetime.timedelta(days=3)
        with open(kayit, encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                try:
                    if datetime.datetime.strptime(r["tarih"], "%Y-%m-%d %H:%M:%S") < sinir: continue
                except Exception:
                    continue
                if r.get("not", "").startswith("önbellek"): continue
                rc = r.get("rc", "")
                if rc not in ("0", "2", "5", "6"): continue
                k = f"{_arka_tahmin(r)}:{r.get('model', '')}"
                s = istat.setdefault(k, [0, 0]); s[1] += 1; s[0] += rc == "0"
    def oran(adim):
        arka, m = adim.split("|", 1); s = istat.get(f"{arka.replace('-oku', '')}:{m}")
        return (s[0] / s[1], s[1]) if s and s[1] >= 4 else (None, s[1] if s else 0)
    ilk_o, ilk_n = oran(adimlar[0]) if adimlar else (None, 0)
    if ilk_o is not None and ilk_o < 0.4:
        adaylar = [(oran(x)[0], x) for x in adimlar[1:]]
        iyi = [x for o, x in adaylar if o is None or o >= ilk_o + 0.3]
        if iyi:
            yeni = [iyi[0]] + [x for x in adimlar if x != iyi[0]]
            print(f"dagit: yönlendirme — {adimlar[0]} son 3 günde %{ilk_o*100:.0f} başarılı ({ilk_n} koşu); "
                  f"{iyi[0]} öne alındı", file=sys.stderr)
            adimlar = yeni
    print("\n".join(adimlar))


# ----------------------------------------------------------------- sonuç önbelleği (yalnız salt okunur hedefler)
ONBELLEK = DURUM_KOK / "onbellek"


def _anahtar(hedef, efor_, model, dizin, istem):
    import hashlib
    h = hashlib.sha256()
    for p in (hedef, efor_, model, istem):
        h.update(p.encode()); h.update(b"\0")
    if hedef == "ara":
        h.update(datetime.date.today().isoformat().encode())  # web sonuçları günlük değişir
        return h.hexdigest()[:32]
    r = subprocess.run(["git", "-C", dizin, "rev-parse", "HEAD"], capture_output=True, text=True)
    if r.returncode != 0:
        return None  # git dışı dizinde değişikliği izleyemeyiz → önbellek yok
    h.update(os.path.realpath(dizin).encode()); h.update(r.stdout.encode())
    for kom in (["diff", "HEAD"], ["status", "--porcelain", "-uall"]):  # kaydedilmemiş değişiklikler de anahtara girer
        r = subprocess.run(["git", "-C", dizin] + kom, capture_output=True)
        h.update(r.stdout)
    return h.hexdigest()[:32]


def onbellek(a):
    """onbellek al|koy HEDEF EFOR MODEL DIZIN ISTEM_DOSYASI [CIKTI_DOSYASI] · onbellek temizle"""
    ONBELLEK.mkdir(exist_ok=True)
    if a[0] == "temizle":
        esik = time.time() - 7 * 86400
        for p in ONBELLEK.glob("*.txt"):
            if p.stat().st_mtime < esik: p.unlink(missing_ok=True)
        return
    kom, hedef, efor_, model, dizin, istem = a[:6]
    if hedef not in ("ara", "kod-oku", "codex-oku") or os.environ.get("DAGIT_ONBELLEK", "1") == "0":
        sys.exit(1)
    k = _anahtar(hedef, efor_, model, dizin, pathlib.Path(istem).read_text(encoding="utf-8", errors="replace"))
    if not k: sys.exit(1)
    p = ONBELLEK / f"{k}.txt"
    if kom == "al":
        if p.exists() and time.time() - p.stat().st_mtime < 7 * 86400:
            sys.stdout.write(p.read_text(encoding="utf-8")); return
        sys.exit(1)
    if kom == "koy":
        tmp = p.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(pathlib.Path(a[6]).read_text(encoding="utf-8"), encoding="utf-8")
        os.replace(tmp, p)

# ----------------------------------------------------------------- istem büyük girdi denetimi
GIRDI_YOL_RE = re.compile(r"(?<![\w.@+/-])(?:~/|\./|/)[^\s`\"'<>|*?]+")
GIRDI_UZ_RE = re.compile(r"\.[A-Za-z0-9]{1,10}$")
GIRDI_HEDEF = ("sonnet", "sonnet-oku", "opus", "opus-oku", "kod-oku", "codex-oku", "sol-oku", "agy-oku")


def _girdi_dosyalari(metin, azami=40):
    """İstemde geçen dosya yolları (mutlak /…, ~/…, ./…; uzantılı; en çok `azami`). Tekrar sayılmaz.
    Yalnız yol listesi çıkarır; içerik okunmaz."""
    yollar, gorulen = [], set()
    for m in GIRDI_YOL_RE.finditer(metin):
        yol = m.group(0).rstrip(".,;:!?)]}'\"")
        if not GIRDI_UZ_RE.search(yol) or yol in gorulen:
            continue
        gorulen.add(yol); yollar.append(yol)
        if len(yollar) >= azami:
            break
    return yollar


def _girdi_boyutu(metin):
    """Var olan yolların toplam baytı; yalnız os.stat ile boyut, içerik OKUNMAZ."""
    toplam = 0
    for yol in _girdi_dosyalari(metin):
        try:
            st = os.stat(os.path.expanduser(yol))
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode):
            toplam += st.st_size
    return toplam


def _buyuk_girdi_uyari(metin, hedef):
    """Hedef büyük-korpus okuyucusuysa ve toplam girdi eşiği aşarsa uyarı metni döndürür."""
    if hedef not in GIRDI_HEDEF:
        return None
    try:
        esik_kb = int(os.environ.get("DAGIT_GIRDI_KB", "60"))
    except ValueError:
        esik_kb = 60
    toplam = _girdi_boyutu(metin)
    if toplam > esik_kb * 1000:
        return (f"girdi dosyaları ≈{round(toplam / 1000)} KB: tek çağrıda süre aşımı riski "
                f"(rc 6 → devre kesici 15 dk); ≤~30 KB'lık gruplara bölmeyi düşün")
    return None


KISISEL_ETIKETLER = {"tr-tc-kimlik", "credit-card", "tr-iban", "tr-mobile"}


def istem_kontrol(a):
    """istem-kontrol DOSYA|- HEDEF [--sessiz] — devredilen istemin eksiklerini yerelde yoklar (0 token, engellemez)."""
    sessiz = "--sessiz" in a
    yalniz_sir = "--yalniz-sir" in a   # DAGIT_ISTEM_KONTROL=0: eksik/uyarı çıktısı kapanır, SIR TARAMASI kapanmaz
    a = [x for x in a if x not in ("--sessiz", "--yalniz-sir")]
    t = sys.stdin.read() if a and a[0] == "-" else pathlib.Path(a[0]).read_text(encoding="utf-8", errors="replace")
    hedef = a[1] if len(a) > 1 else ""
    k = t.lower(); eksik, uyari = [], []
    kelime = len(t.split())
    if kelime < 8: uyari.append("istem çok kısa (<8 sözcük): görev belirsiz kalabilir")
    if not re.search(r"çıktı|biçim|format|tablo|json|madde|rapor|döndür|listele|output|return|yanıt", k):
        eksik.append("çıktı biçimi (ne, hangi formatta dönecek)")
    if not re.search(r"yalnız|yalnızca|sadece|dışında|dokunma|yasak|yapma|değiştirme|only|do not|don't|never|must not", k):
        eksik.append("kısıt/kapsam (neye dokunulmaz)")
    if hedef in ("kod", "codex", "sol", "sonnet", "opus", "oto", "agy"):
        if not re.search(r"test|doğrula|kontrol et|çalıştır|başarı|ölçüt|geçmeli|verify|assert|pytest|build", k):
            eksik.append("doğrulama ölçütü (nasıl biter, hangi test geçmeli)")
        if not re.search(r"[\w./-]+\.(py|sh|js|ts|swift|md|json|yml|yaml|rs|go|html|css|tsx|jsx)\b|/[\w.-]+/", t):
            eksik.append("dosya/dizin yolu (nerede çalışılacak)")
    if re.search(r"\$\{[^}]+\}|\[[^\]]*(buraya|here|doldur)[^\]]*\]", t, re.I):
        uyari.append("doldurulmamış yer tutucu var (${…} / [… buraya])")
    sir_bulundu = False
    anahtar_bulundu = False   # API anahtarı/parola/belirteç türü: HİÇBİR ortam değişkeniyle aşılamaz
    try:
        import sir_tara       # içe aktarma hatası da dahil HER arıza fail-closed (rc=66); sessiz yedek yok
        eslesmeler = sir_tara.tara(t, izin_isareti=False)
        if eslesmeler:
            sayilar = {}
            for etiket, _, _ in eslesmeler:
                sayilar[etiket] = sayilar.get(etiket, 0) + 1
            uyari.append("istemde gizli/kişisel veri görünüyor: " + ", ".join(
                f"{etiket}×{adet}" for etiket, adet in sorted(sayilar.items())) + " — çıkar")
            sir_bulundu = True
            anahtar_bulundu = any(e not in KISISEL_ETIKETLER for e in sayilar)
    except Exception as e:  # tarayıcı çalışamadı (ImportError dahil): SESSİZCE GEÇME, sevki durdur
        print(f"dagit/istem-kontrol: DURDURULDU → sır tarayıcısı çalışamadı ({type(e).__name__}: {e}); "
              "istem denetlenemeden modele gönderilmez.", file=sys.stderr)
        sys.exit(66)
    buyuk = _buyuk_girdi_uyari(t, hedef)
    if yalniz_sir:
        eksik = []; buyuk = None
        uyari = [u for u in uyari if u.startswith("istemde")]
    if sessiz and len(eksik) + len(uyari) < 2 and not sir_bulundu:
        if not buyuk:
            return
        # Büyük girdi uyarısı eşiği yalnız kendisi atlar; diğer uyarıların eşik davranışı korunur.
        print("dagit/istem-kontrol: uyarı → " + buyuk, file=sys.stderr)
        return
    if not eksik and not uyari and not buyuk:
        print("dagit/istem-kontrol: eksik görünmüyor"); return
    pre = "dagit/istem-kontrol: " if sessiz else ""
    out = sys.stderr if sessiz else sys.stdout
    if buyuk: print(pre + "uyarı → " + buyuk, file=out)
    if eksik: print(pre + "eksik olabilir → " + "; ".join(eksik), file=out)
    for u in uyari: print(pre + "uyarı → " + u, file=out)
    # 18 Kas 2026: sır/kişisel veri içeren istem dış modele GİTMEZ; bilinçli atlama DAGIT_SIR_IZIN=1.
    # Anahtar/parola/belirteç bulunursa koşulsuz durur. DAGIT_SIR_IZIN=1 yalnız KİŞİSEL VERİ türleri (TC, kart, IBAN,
    # telefon) için geçerlidir; kullanıcı kendi belgesini bilerek işletiyorsa.
    if anahtar_bulundu:
        print("dagit/istem-kontrol: DURDURULDU → istemde anahtar/parola/belirteç var; değeri çıkar (bu bulgu hiçbir ayarla aşılamaz).", file=sys.stderr)
        sys.exit(65)
    if sir_bulundu and os.environ.get("DAGIT_SIR_IZIN") != "1":
        print("dagit/istem-kontrol: DURDURULDU → istemde kişisel veri var; değeri çıkar "
              "ya da bilerek göndermek için DAGIT_SIR_IZIN=1 kullan.", file=sys.stderr)
        sys.exit(65)

def icerik_sinifi(a):
    """icerik-sinifi PROMPT_DOSYASI DIZIN [HEDEF [MODEL]] — askeri/normal sınıf; HEDEF verilmişse askeri içeriğe
    kapalı hedefte rc=67 ile durur. Sınıflandırıcı çalışamazsa rc=66 (fail-closed)."""
    try:
        import icerik_sinifi as ic   # içe aktarma da fail-closed: bozuk modül sessizce geçirmez (rc=66)
        t = pathlib.Path(a[0]).read_text(encoding="utf-8", errors="replace")
        sinif, neden = ic.sinifla(t, a[1] if len(a) > 1 and a[1] else None)
    except Exception as e:
        print(f"dagit/icerik: içerik sınıfı belirlenemedi ({type(e).__name__}: {e}) — sevk durduruldu", file=sys.stderr)
        sys.exit(66)
    print(f"{sinif}\t{neden}")
    if sinif == "askeri" and len(a) > 2 and a[2]:
        ok, ned = ic.hedef_izinli(a[2], a[3] if len(a) > 3 else "")
        if not ok:
            print("dagit/icerik: DURDURULDU → askeri/mevzuat içerik yalnız Claude, GPT ya da Gemini ile işlenir; "
                  f"{ned}. Kullan: divan dagit codex|sol|opus|sonnet|neon ...", file=sys.stderr)
            sys.exit(67)


def icerik_zincir(a):
    """icerik-zincir ADIM... — askeri içerikte yedek zincirinden kapalı adımları çıkarır (her satıra bir adım)."""
    try:
        import icerik_sinifi as ic
        kalan, atlanan = ic.zincir_suz(a)
    except Exception as e:
        print(f"dagit/icerik: yedek zinciri süzülemedi ({type(e).__name__}: {e}) — sevk durduruldu", file=sys.stderr)
        sys.exit(66)
    for x in atlanan:
        print(f"dagit/icerik: yedek adım atlandı (askeri içeriğe kapalı): {x}", file=sys.stderr)
    for x in kalan:
        print(x)
    if not kalan:
        sys.exit(67)


def sablon(a):
    """sablon ANAHTAR... [--dev] [-n N] | sablon --tam NO — yerel prompts.csv araması (0 token; çıktı sert sınırlı, otomatik çağrılmaz)."""
    import csv
    csv.field_size_limit(sys.maxsize)
    f = pathlib.Path(__file__).resolve().parent / "veri" / "prompts.csv"
    if not f.is_file(): print("dagit/sablon: veri/prompts.csv yok", file=sys.stderr); sys.exit(1)
    satir = list(csv.DictReader(open(f, encoding="utf-8")))
    if a and a[0] == "--tam":
        i = int(a[1]); r = satir[i]
        print(f"#{i} {r['act']} [{r['type']}] — CC0 prompts.chat\n{r['prompt'][:2000]}" + ("\n…(kesildi, 2000 karakter sınırı)" if len(r['prompt']) > 2000 else ""))
        return
    n, dev, kel = 5, False, []
    it = iter(a)
    for x in it:
        if x == "--dev": dev = True
        elif x == "-n": n = min(int(next(it)), 8)
        else: kel.append(x.lower())
    if not kel: print(sablon.__doc__); sys.exit(64)
    puan = []
    for i, r in enumerate(satir):
        if dev and r["for_devs"] != "TRUE": continue
        ad, tm = r["act"].lower(), r["prompt"].lower()
        p = sum((3 if k in ad else 0) + (1 if k in tm else 0) for k in kel)
        if all(k in ad or k in tm for k in kel): puan.append((p, -len(r["prompt"]), i))
    puan.sort(reverse=True)
    if not puan: print("dagit/sablon: eşleşme yok"); return
    for p, _, i in puan[:n]:
        r = satir[i]; ozet = " ".join(r["prompt"].split())[:110]
        print(f"#{i} {r['act'][:40]} [{r['type']}] {ozet}…")
    print(f"({len(puan)} eşleşme; ilk {min(n, len(puan))} gösterildi · tamamı: divan dagit sablon --tam NO)")

def sir_tara_komut(a):
    """sir-tara [seçenekler] YOL... — yerel sır/PII taraması."""
    sys.exit(subprocess.call([sys.executable, str(pathlib.Path(__file__).resolve().with_name("sir_tara.py")), *a]))


# ----------------------------------------------------------------- Anthropic API tahmini bakiye
API_LEDGER_HEADER = ["event", "timestamp", "model", "input_tokens", "output_tokens",
                     "cost_usd", "balance_usd", "source"]
API_LEDGER_START_USD = "98.00"
API_RATES_USD_PER_MTOK = {
    "claude-haiku-5-5": ("0.10", "0.50"),
    "claude-sonnet-5-5": ("2.00", "10.00"),
    "claude-opus-5-5": ("4.00", "20.00"),
}


def api_bakiye(a):
    """api-bakiye kaydet MODEL INPUT OUTPUT [TOTAL_COST_USD] | durum | rapor."""
    import csv
    from decimal import Decimal, InvalidOperation

    eylem = a[0] if a else "rapor"
    varsayilan = DURUM_KOK / "anthropic-api-bakiye.tsv"
    yol = pathlib.Path(os.environ.get("DAGIT_CLAUDE_API_LEDGER", str(varsayilan))).expanduser()
    kilit = yol.with_suffix(yol.suffix + ".lock")
    yol.parent.mkdir(mode=0o700, parents=True, exist_ok=True)

    def para(s):
        return Decimal(str(s or "0")).quantize(Decimal("0.00000001"))

    def ilk_satir():
        if yol.exists():
            return
        with yol.open("x", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(API_LEDGER_HEADER)
            w.writerow(["START", datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                        "", "0", "0", "0.00000000", API_LEDGER_START_USD,
                        "user-provided starting balance"])
        os.chmod(yol, 0o600)

    def oku():
        with yol.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        start = next((para(r.get("balance_usd")) for r in rows if r.get("event") == "START"),
                     Decimal(API_LEDGER_START_USD))
        calls = [r for r in rows if r.get("event") == "CALL"]
        spent = sum((para(r.get("cost_usd")) for r in calls), Decimal("0"))
        return start, spent, start - spent, calls

    with kilit.open("a", encoding="utf-8") as lf:
        os.chmod(kilit, 0o600)
        if fcntl:
            fcntl.flock(lf, fcntl.LOCK_EX)
        ilk_satir()
        start, spent, kalan, calls = oku()

        if eylem == "kaydet":
            if len(a) < 4:
                print(api_bakiye.__doc__, file=sys.stderr); sys.exit(64)
            model = a[1]
            try:
                gir, cik = int(a[2]), int(a[3])
                if gir < 0 or cik < 0: raise ValueError()
            except ValueError:
                print("dagit/api-bakiye: token sayısı geçersiz", file=sys.stderr); sys.exit(64)
            bildirilen = a[4].strip() if len(a) > 4 else ""
            # Claude Code gerçek maliyeti bildirdiyse fiyat tablosu gerekmez (ör. haiku takma adı yedeği).
            if model not in API_RATES_USD_PER_MTOK and not bildirilen:
                print(f"dagit/api-bakiye: fiyatı tanımlı olmayan Claude API modeli: {model}", file=sys.stderr)
                sys.exit(64)
            try:
                if bildirilen:
                    maliyet = para(bildirilen); kaynak = "Claude Code reported cost"
                else:
                    fiyat_girdi, fiyat_cikti = map(Decimal, API_RATES_USD_PER_MTOK[model])
                    # Haiku fiyatı 100K üstü promptlarda artar; sayaçtan görülen girdi eşiğini uygula.
                    if model == "claude-haiku-5-5" and gir > 100_000:
                        fiyat_girdi, fiyat_cikti = Decimal("0.50"), Decimal("2.50")
                    maliyet = para((Decimal(gir) * fiyat_girdi + Decimal(cik) * fiyat_cikti) / Decimal(1_000_000))
                    kaynak = "token tahmini; önbellek/ek ücret farkı olabilir"
                if maliyet < 0: raise InvalidOperation()
            except (InvalidOperation, ValueError):
                print("dagit/api-bakiye: bildirilen maliyet geçersiz", file=sys.stderr); sys.exit(64)
            kalan = para(kalan - maliyet)
            with yol.open("a", encoding="utf-8", newline="") as f:
                csv.writer(f, delimiter="\t", lineterminator="\n").writerow([
                    "CALL", datetime.datetime.now().astimezone().isoformat(timespec="seconds"), model,
                    gir, cik, f"{maliyet:.8f}", f"{kalan:.8f}", kaynak])
            print(f"{maliyet:.8f}\t{kalan:.8f}\t{kaynak}")
            return

        if eylem == "durum":
            print(f"0.00000000\t{kalan:.8f}\tmevcut bakiye")
            return
        if eylem != "rapor":
            print(api_bakiye.__doc__, file=sys.stderr); sys.exit(64)
        print("Claude API — yerel bakiye tahmini")
        print(f"Başlangıç bakiyesi: ${start:.8f}")
        print(f"Kaydedilen API çağrısı: {len(calls)}")
        print(f"Tahmini toplam harcama: ${spent:.8f}")
        print(f"Tahmini kalan bakiye: ${kalan:.8f}")
        by_model = {}
        for row in calls:
            item = by_model.setdefault(row.get("model") or "bilinmeyen", [0, Decimal("0")])
            item[0] += 1
            item[1] += para(row.get("cost_usd"))
        if by_model:
            print("Model bazında tahmini kullanım:")
            for model, (count, cost) in sorted(by_model.items()):
                print(f"  {model}: {count} çağrı, ${cost:.8f}")
        print(f"Yerel kayıt: {yol}")
        print("Not: Anthropic Console bakiyesi değildir. Claude Code maliyet alanı varsa onu, yoksa token ve model fiyatından tahmini kullanır; dagit dışındaki çağrılar dahil değildir.")

if __name__ == "__main__":
    komut, arg = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    {"bekci": bekci, "durum": durum, "dogrula": dogrula, "harita": harita,
     "saglik": saglik, "kayit-gocu": kayit_gocu, "efor": efor, "yonlendir": yonlendir,
     "onbellek": onbellek, "istem-kontrol": istem_kontrol, "sablon": sablon,
     "icerik-sinifi": icerik_sinifi, "icerik-zincir": icerik_zincir,
     "sir-tara": sir_tara_komut, "api-bakiye": api_bakiye}.get(komut, lambda _: (print(__doc__), sys.exit(64)))(arg)
