#!/usr/bin/env python3
"""dagit yardımcıları — bekçi, devre kesici, doğrulama, proje haritası, sağlık.

dagit.sh tarafından çağrılır; tek başına da çalışır:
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
import fcntl, json, os, shutil, re, signal, subprocess, sys, time, pathlib, datetime

KOK = pathlib.Path(__file__).resolve().parent
DURUM = KOK / "durum.json"
HARITALAR = KOK / "haritalar"

# rc -> devre kesici bekleme süresi (sn). 3 (görev hatası) ve 0 devreyi açık tutar.
KAPAMA = {2: 3600, 5: 6 * 3600, 6: 900, 125: 900, 126: 900}
NEDEN = {2: "kota", 5: "kimlik/oturum", 6: "süre aşımı", 125: "ilk olay gelmedi (takıldı)",
         126: "uzun süre çıktı yok (takıldı)"}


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
    bas = time.time(); son_boy = 0; son_degisim = bas; ilk_gordu = False; sebep = None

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
        simdi = time.time(); b = boy()
        if b != son_boy:
            son_boy, son_degisim = b, simdi
            if os.path.getsize(o.cikti) > 0:
                ilk_gordu = True
        if simdi - bas > o.toplam:
            sebep = (124, f"toplam süre aşıldı ({o.toplam} sn)")
        elif o.ilk and not ilk_gordu and simdi - bas > o.ilk:
            sebep = (125, f"{o.ilk} sn içinde ilk olay gelmedi")
        elif o.bos and ilk_gordu and simdi - son_degisim > o.bos:
            sebep = (126, f"{o.bos} sn boyunca yeni çıktı yok")
        if sebep:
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
            rc = sebep[0]
            break
    fout.close(); ferr.close()
    if o.neden:
        pathlib.Path(o.neden).write_text((sebep[1] if sebep else "") + "\n", encoding="utf-8")
    sys.exit(rc if rc >= 0 else 128 - rc)


# ----------------------------------------------------------------- devre kesici
def _durum_ac(yaz):
    """Kilit ayrı dosyada tutulur; yazım geçici dosya + os.replace ile atomiktir."""
    kilit = open(KOK / "durum.lock", "a")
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
            if len(aday) == 1:
                tam = aday[0]
            else:
                sorunlar.append(f"{yol}:{satir} — dosya bulunamadı"); continue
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
                    for m in re.finditer(r"\b" + ad + r"\b\s*(?::\s*[\w.<>\[\] |]+)?\s*[=:]\s*(-?\d+(?:\.\d+)?)", t):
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
                  f"çıkarılamadı; `dagit.sh harita -d {k} --yenile` önerilir", file=sys.stderr)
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
            print(f"dagit: harita eski ({len(degisen)} dosya değişti, {yas} gün) — `dagit.sh harita -d {k} --yenile` önerilir",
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
YENI_BASLIK = ["tarih", "hedef", "model", "dizin", "sure_sn", "rc", "girdi_tok", "cikti_tok", "ozet", "efor", "deneme", "not"]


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


if __name__ == "__main__":
    komut, arg = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    {"bekci": bekci, "durum": durum, "dogrula": dogrula, "harita": harita,
     "saglik": saglik, "kayit-gocu": kayit_gocu}.get(komut, lambda _: (print(__doc__), sys.exit(64)))(arg)
