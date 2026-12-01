#!/usr/bin/env python3
"""divan dongu ikili — uygulayıcı/inceleyici kombinasyonunu güvenle seç ve denetle (5.35.0).

NİÇİN VAR (23 Eyl 2026): her adaptör modeli FARKLI bir değişkenden okur —
claude-inceleyici `TUR_INCELEYICI_MODEL_CLAUDE`, codex-inceleyici `TUR_INCELEYICI_MODEL_CODEX`,
openclaw/opencode düz `TUR_*_MODEL`. Kombinasyon elle değiştirilirken model yanlış
değişkene yazılıyor, runner hiç seçilmiyor (varsayılan openclaw.sh dosya yazamaz),
doktor da "model bu motorda koşar mı" diye bakmıyordu. PROJEG/PROJEI/PROJEB/PROJEO
profilleri "sonnet" modelini runner'sız, yani OpenClaw'a veriyordu.

Kullanım:
  divan dongu ikili                         bütün profillerin kombinasyonu + uyum denetimi
  divan dongu ikili PROJE                   tek profil
  divan dongu ikili PROJE UYG INC           kuru koşu: yazılacak bloğu göster
  divan dongu ikili PROJE UYG INC --uygula  profili yedekle, bloğu yaz
  divan dongu ikili --envanter              motor başına kullanılabilir modeller
  divan dongu ikili --denetle [PROJE...]    yalnız uyum hataları (doktor çağırır); hata varsa rc=1
  divan dongu ikili --satir PROJE           rolleri tek satır (paket ekranı)

UYG / INC yazımı  motor:model
  claude:sonnet · claude:opus · codex:gpt-5.6-luna · codex:gpt-6-luna
  openclaw:qwen-token-plan/deepseek-v4.1-flash  (uygulayıcıda TUR_OPENCLAW_AJAN şart)
  opencode:ollama/glm-5.3:cloud · opencode:bailian-cli/qwen3.8-max
  opencode:qwen-token-plan/qwen4-max-preview (önizleme, 25 Kas 2026'ya dek) · openclaw:qwen-token-plan/qwen4-max-preview
  ollama:<model>  = opencode:ollama/<model>  (Ollama üzerinden herhangi bir model)
Kısayollar: sonnet · opus · fable · haiku → claude:<ad>

Blok profilin SONUNA yazılır (bash'te son atama kazanır); eski satırlara dokunulmaz.
Profil mühür kapısı (muhur-kapili-inceleyici.sh) kullanıyorsa kapı korunur, gerçek
inceleyici TUR_INCELEYICI_ASIL_RUNNER'a yazılır.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

KOK = Path(os.environ.get("TUR_BECERI_KOK", Path(__file__).resolve().parent.parent))
PROF = Path(os.environ.get("TUR_PROFILLER", KOK / "profiller"))
RUN = KOK / "runners"
HOME = Path.home()
BAS, SON = "# >>> tur ikili (elle düzenleme; `tur ikili` yeniden yazar) >>>", "# <<< tur ikili <<<"

# motor → (uygulayıcı runner, model değişkeni) · (inceleyici runner, model değişkeni)
UYG = {"claude": ("claude.sh", "TUR_UYGULAYICI_MODEL"),
       "codex": ("codex-uygulayici.sh", "TUR_UYGULAYICI_MODEL"),
       "openclaw": ("openclaw-uygulayici.sh", "TUR_UYGULAYICI_MODEL"),
       "opencode": ("opencode.sh", "TUR_UYGULAYICI_MODEL")}
INC = {"claude": ("claude-inceleyici.sh", "TUR_INCELEYICI_MODEL_CLAUDE"),
       "codex": ("codex-inceleyici.sh", "TUR_INCELEYICI_MODEL_CODEX"),
       "opencode": ("opencode-inceleyici.sh", "TUR_INCELEYICI_MODEL"),
       "openclaw": ("openclaw-inceleyici.sh", "TUR_INCELEYICI_MODEL")}
# runner dosyası → motor (profil okurken)
R2M_U = {v[0]: k for k, v in UYG.items()}
R2M_I = {v[0]: k for k, v in INC.items()}
# adaptör varsayılanları (değişken boşsa adaptörün kendisi ne kullanır)
VARSAYILAN = {("u", "claude"): "sonnet", ("u", "codex"): "gpt-5.6-terra",
              ("u", "openclaw"): "qwen-token-plan/deepseek-v4.1-flash",
              ("u", "opencode"): "bailian-cli/qwen3.8-flash",
              ("i", "claude"): "sonnet", ("i", "codex"): "gpt-5.6-terra",
              ("i", "opencode"): "bailian-cli/qwen3.8-max", ("i", "openclaw"): "qwen3.8-max"}
KISAYOL = {"sonnet": "claude:sonnet", "opus": "claude:opus", "fable": "claude:fable", "haiku": "claude:haiku"}
CLAUDE_ALIAS = {"sonnet", "opus", "haiku", "fable", "opusplan", "default"}


# ── envanter ────────────────────────────────────────────────────────────────
def _json(p):
    try:
        t = Path(p).read_text()
    except OSError:
        return None
    t = re.sub(r'^\s*//.*$', '', t, flags=re.M)
    try:
        return json.loads(t)
    except ValueError:
        return None


def envanter():
    e = {"claude": set(CLAUDE_ALIAS), "codex": set(), "openclaw": set(), "opencode": set(),
         "_openclaw_ajan": set(), "_ollama": set(), "_eksik": []}
    d = _json(HOME / ".codex/models_cache.json")
    if d:
        for m in (d.get("models", d) if isinstance(d, dict) else d):
            s = m.get("slug") or m.get("id")
            if s:
                e["codex"].add(s)
    else:
        e["_eksik"].append("codex model önbelleği (~/.codex/models_cache.json)")
    d = _json(HOME / ".openclaw/openclaw.json")
    if d:
        for pk, pv in d.get("models", {}).get("providers", {}).items():
            for m in pv.get("models", []):
                e["openclaw"].add(f"{pk}/{m.get('id')}")
        for ak in (d.get("agents", {}).get("entries") or {}):
            e["_openclaw_ajan"].add(ak)
    else:
        e["_eksik"].append("openclaw yapılandırması (~/.openclaw/openclaw.json)")
    for f in (".config/opencode/opencode.json", ".config/opencode/opencode.jsonc"):
        d = _json(HOME / f)
        for pk, pv in (d or {}).get("provider", {}).items():
            for mk in (pv.get("models") or {}):
                e["opencode"].add(f"{pk}/{mk}")
    try:
        out = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=10).stdout
        e["_ollama"] = {ln.split()[0] for ln in out.splitlines()[1:] if ln.strip()}
    except (OSError, subprocess.SubprocessError):
        e["_eksik"].append("ollama (komut yok ya da yanıt vermedi)")
    return e


def model_var_mi(env, motor, model):
    """(tamam, açıklama)"""
    if not model:
        return False, "model boş"
    if motor == "claude":
        ok = model in CLAUDE_ALIAS or model.startswith("claude-")
        return ok, "" if ok else f"'{model}' Claude takma adı ya da claude-* kimliği değil"
    havuz = env.get(motor, set())
    if model not in havuz:
        yakin = sorted(m for m in havuz if model.split("/")[-1].split(":")[0] in m)[:3]
        ek = f" (yakın: {', '.join(yakin)})" if yakin else ""
        return False, f"'{model}' {motor} envanterinde yok{ek}"
    if "/" in model and model.split("/", 1)[0].startswith("ollama") and env["_ollama"]:
        om = model.split("/", 1)[1]
        if om not in env["_ollama"]:
            return False, f"'{om}' yapılandırmada var ama `ollama list`te yok (ollama pull {om})"
    return True, ""


# ── profil okuma ────────────────────────────────────────────────────────────
def profil_oku(ad):
    """Profili alt kabukta source et; son değerleri döndür."""
    f = PROF / f"{ad}.env"
    kod = '. "$1"; tur_profil_yukle "$2" || exit 2; env -0'
    r = subprocess.run(["bash", "-c", kod, "profil", str(KOK / "scripts/profil-yukle.sh"), str(f)], capture_output=True, env={"HOME": str(HOME), "PATH": os.environ.get("PATH", ""), "TUR_BECERI_KOK": str(KOK), "TUR_PROFIL_KATI": os.environ.get("TUR_PROFIL_KATI", "zorla")})
    if r.stderr: print(r.stderr.decode(errors="replace"), end="", file=sys.stderr)
    if r.returncode: raise SystemExit(2)
    out = r.stdout
    v = {}
    for kv in out.split(b"\0"):
        if b"=" in kv:
            k, _, val = kv.decode(errors="replace").partition("=")
            if k.startswith("TUR_"):
                v[k] = val
    return v


def rol_coz(v, rol):
    """(motor, runner adı, model, sarmal) — sarmal: mühür kapısı varsa True."""
    if rol == "u":
        r = Path(v.get("TUR_UYGULAYICI_RUNNER") or RUN / "claude.sh").name
        m = R2M_U.get(r)
        model = v.get(UYG[m][1]) if m else None
        return m, r, model or (VARSAYILAN.get(("u", m)) if m else None), False
    r = Path(v.get("TUR_INCELEYICI_RUNNER") or RUN / "claude-inceleyici.sh").name
    sarmal = False
    if r == "muhur-kapili-inceleyici.sh":
        sarmal = True
        r = Path(v.get("TUR_INCELEYICI_ASIL_RUNNER") or "").name or "?"
    m = R2M_I.get(r)
    model = v.get(INC[m][1]) if m else None
    return m, r, model or (VARSAYILAN.get(("i", m)) if m else None), sarmal


def denetle(ad, v, env):
    hata, uyari = [], []
    um, ur, umodel, _ = rol_coz(v, "u")
    im, ir, imodel, sarmal = rol_coz(v, "i")
    if um is None:
        # Özel adaptör (ssh, bekle, sınavın sahtesi) meşrudur: model denetlenemez, yalnız not.
        uyari.append(f"uygulayıcı runner '{ur}' tanımlı motorlardan değil — model denetlenmedi")
    else:
        ok, neden = model_var_mi(env, um, umodel)
        if not ok:
            hata.append(f"uygulayıcı {um}: {neden}")
        if um == "openclaw":
            aj = v.get("TUR_OPENCLAW_AJAN", "")
            if not aj:
                hata.append("uygulayıcı openclaw: TUR_OPENCLAW_AJAN yok — izole ajan olmadan depoya yazamaz")
            elif env["_openclaw_ajan"] and aj not in env["_openclaw_ajan"]:
                hata.append(f"uygulayıcı openclaw: ajan '{aj}' openclaw'da tanımlı değil")
            y = v.get("TUR_UYGULAYICI_YEDEK", "")
            if y:
                ok, neden = model_var_mi(env, "openclaw", y)
                if not ok:
                    uyari.append(f"uygulayıcı yedeği: {neden}")
        if um in ("claude", "codex") and v.get("TUR_UYGULAYICI_MODEL", "") and "/" in v["TUR_UYGULAYICI_MODEL"] and um == "claude":
            hata.append("uygulayıcı claude: model sağlayıcı/model biçiminde — başka motor için yazılmış")
    if ir == "openclaw.sh":
        hata.append("inceleyici openclaw.sh — dosya YAZAMAZ, sonraki promptu üretemez (claude/codex/opencode seç)")
    elif im is None:
        uyari.append(f"inceleyici runner '{ir}' tanımlı motorlardan değil — model denetlenmedi")
    else:
        ok, neden = model_var_mi(env, im, imodel)
        if not ok:
            hata.append(f"inceleyici {im}: {neden}")
        if im == "openclaw":
            y = v.get("TUR_INCELEYICI_YEDEK", "")
            if y:
                ok, neden = model_var_mi(env, "openclaw", y)
                if not ok:
                    uyari.append(f"inceleyici yedeği: {neden}")
    # Kullanılmayan, başka motora ait model değişkeni kafa karıştırır — yalnız uyarı.
    if im != "opencode" and im != "openclaw" and v.get("TUR_INCELEYICI_MODEL"):
        uyari.append(f"TUR_INCELEYICI_MODEL='{v['TUR_INCELEYICI_MODEL']}' {im or ir} tarafından OKUNMUYOR (ölü ayar)")
    return (um, umodel, im, imodel, sarmal), hata, uyari


# ── yazım ───────────────────────────────────────────────────────────────────
def spec_coz(s):
    s = KISAYOL.get(s, s)
    if s.startswith("ollama:"):
        s = "opencode:ollama/" + s[len("ollama:"):]
    if ":" not in s:
        sys.exit(f"geçersiz yazım '{s}' — motor:model bekleniyor (ör. codex:gpt-5.6-luna)")
    motor, model = s.split(":", 1)
    return motor, model


def blok_uret(v, u, i):
    um, umodel = u
    im, imodel = i
    if um not in UYG:
        sys.exit(f"uygulayıcı motoru '{um}' bilinmiyor — {', '.join(UYG)}")
    if im not in INC:
        sys.exit(f"inceleyici motoru '{im}' bilinmiyor — {', '.join(INC)}")
    if im == "openclaw":
        sys.exit("inceleyici openclaw seçilemez: openclaw-inceleyici metin döndürür, dosya yazamaz "
                 "(sonraki promptu üretemez). Ucuz inceleyici için ollama:<model> kullan.")
    ts = time.strftime("%Y-%m-%d %H:%M")
    s = [BAS, f"# {ts} · uygulayıcı {um}:{umodel} · inceleyici {im}:{imodel}"]
    s.append(f'TUR_UYGULAYICI_RUNNER="${{TUR_BECERI_KOK:-{KOK}}}/runners/{UYG[um][0]}"')
    s.append(f'{UYG[um][1]}="{umodel}"')
    if um == "openclaw" and not v.get("TUR_OPENCLAW_AJAN"):
        s.append('# ⚠ TUR_OPENCLAW_AJAN tanımlı değil: `openclaw agents add <ad> --workspace <depo> --model <model> --non-interactive` ile aç, sonra buraya yaz')
    sarmal = Path(v.get("TUR_INCELEYICI_RUNNER", "")).name == "muhur-kapili-inceleyici.sh"
    if sarmal:
        s.append(f'TUR_INCELEYICI_ASIL_RUNNER="${{TUR_BECERI_KOK:-{KOK}}}/runners/{INC[im][0]}"   # mühür kapısı korunur')
    else:
        s.append(f'TUR_INCELEYICI_RUNNER="${{TUR_BECERI_KOK:-{KOK}}}/runners/{INC[im][0]}"')
    s.append(f'{INC[im][1]}="{imodel}"')
    if not v.get("TUR_IZIN"):
        s.append('TUR_IZIN="bypassPermissions"   # gözetimsiz koşuda onay bekleyen araç döngüyü askıya alır')
    s.append(SON)
    return "\n".join(s) + "\n"


def uygula(ad, blok):
    f = PROF / f"{ad}.env"
    eski = f.read_text()
    govde = re.sub(re.escape(BAS) + r".*?" + re.escape(SON) + r"\n?", "", eski, flags=re.S).rstrip("\n")
    yeni = govde + "\n\n" + blok
    yedek = f.with_name(f"{f.name}.yedek-{time.strftime('%Y%m%d-%H%M%S')}-ikili")
    yedek.write_text(eski)
    tmp = f.with_name(f".{f.name}.tmp")
    tmp.write_text(yeni)
    os.replace(tmp, f)  # atomik: koşan döngü eski ya da yeni dosyayı görür, yarımını değil
    return yedek


# ── çıktı ───────────────────────────────────────────────────────────────────
def profiller(secili):
    hepsi = sorted(p.stem for p in PROF.glob("*.env"))
    if secili:
        yok = [s for s in secili if s not in hepsi]
        if yok:
            sys.exit(f"profil yok: {', '.join(yok)}")
        return secili
    return hepsi


def goster(adlar, env, yalniz_hata=False):
    toplam = 0
    for ad in adlar:
        v = profil_oku(ad)
        (um, umodel, im, imodel, sarmal), hata, uyari = denetle(ad, v, env)
        kilit = " [KİLİTLİ]" if v.get("TUR_ETKIN", "1") == "0" else ""
        toplam += len(hata)
        if yalniz_hata:
            for h in hata:
                print(f"{ad}: {h}")
            continue
        durum = "✗" if hata else ("⚠" if uyari else "✓")
        print(f"{durum} {ad}{kilit}")
        print(f"    uygulayıcı : {um or '?'}:{umodel or '?'}")
        print(f"    inceleyici : {im or '?'}:{imodel or '?'}{'  (mühür kapılı)' if sarmal else ''}")
        for h in hata:
            print(f"    ✗ {h}")
        for w in uyari:
            print(f"    ⚠ {w}")
    return toplam


def main(a):
    if a[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    env = envanter()
    if a[:1] == ["--envanter"]:
        for k in ("claude", "codex", "openclaw", "opencode"):
            print(f"{k:9} {', '.join(sorted(env[k]))}")
        print(f"{'ollama':9} {', '.join(sorted(env['_ollama']))}")
        print(f"{'ajanlar':9} {', '.join(sorted(env['_openclaw_ajan']))}  (openclaw izole ajanları)")
        for x in env["_eksik"]:
            print(f"⚠ okunamadı: {x}")
        return 0
    if a[:1] == ["--satir"] and len(a) == 2:   # paket/bant ekranları için tek satır
        v = profil_oku(profiller([a[1]])[0])
        um, ur, umodel, _ = rol_coz(v, "u")
        im, ir, imodel, sarmal = rol_coz(v, "i")
        print(f"uygulayıcı {um or ur}:{umodel or '?'} │ inceleyici {im or ir}:{imodel or '?'}"
              f"{' + mühür' if sarmal else ''}")
        return 0
    if a[:1] == ["--denetle"]:
        return 1 if goster(profiller(a[1:]), env, yalniz_hata=True) else 0
    if len(a) <= 1:
        return 1 if goster(profiller(a), env) else 0
    uygula_mi = "--uygula" in a
    a = [x for x in a if x != "--uygula"]
    if len(a) != 3:
        print(__doc__)
        return 2
    ad, us, is_ = a
    profiller([ad])
    v = profil_oku(ad)
    u, i = spec_coz(us), spec_coz(is_)
    for rol, (m, mod) in (("uygulayıcı", u), ("inceleyici", i)):
        ok, neden = model_var_mi(env, m, mod)
        if not ok:
            print(f"✗ {rol}: {neden}\n  mevcut modeller: divan dongu ikili --envanter", file=sys.stderr)
            return 1
    blok = blok_uret(v, u, i)
    print(blok, end="")
    if not uygula_mi:
        print("\n(kuru koşu — yazmak için sonuna --uygula ekle)")
        return 0
    y = uygula(ad, blok)
    print(f"\n✓ {PROF / (ad + '.env')} güncellendi · yedek: {y.name}")
    return 1 if goster([ad], env) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
