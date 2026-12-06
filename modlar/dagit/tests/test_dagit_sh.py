#!/usr/bin/env python3
"""Hermetik test harness for dagit.sh (kaynaklar DEĞİŞTİRİLMEZ).

Her test: kaynak dosyalarını geçici dizine kopyalar, HOME'u geçici dizine
yönlendirir, PATH'in başına sahte CLI'lar koyar (argv'yi JSONL'e kaydeder).
Gerçek ağ/model çağrısı olmaz; ssh/curl/gh çağrılırsa rc 97 ile yakalanır.
"""
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent
KAYNAKLAR = ("dagit.sh", "dagit_yardim.py", "sir_tara.py", "icerik_sinifi.py", "hata_sinifi.py", "katalog.py")
REFERANSLAR = ("yonlendirme-kurallari.json", "modeller.json")

# dagit_yardim.py YENI_BASLIK ile birebir aynı olmalı (kayit-gocu bozulmasın).
YENI_BASLIK = ["tarih", "hedef", "model", "dizin", "sure_sn", "rc",
               "girdi_tok", "cikti_tok", "ozet", "efor", "deneme", "not", "arka"]

# --------------------------------------------------------------- sahte CLI
# Tek betik; adına göre davranır. Model çağrısı sınıflaması:
#   opencode run … | codex exec … | claude -p … | openclaw agent …
# Davranış planı SAHTE_PLAN (virgüllü): ok | kota | kimlik | ariza | bos | timeout
SAHTE_KAYNAK = r'''#!/usr/bin/env python3
import json, os, sys, time

NAME = os.path.basename(sys.argv[0])
ARGV = sys.argv[1:]
LOG = os.environ.get("SAHTE_LOG")
SAYAC = os.environ.get("SAHTE_SAYAC")
PLAN = os.environ.get("SAHTE_PLAN", "ok")
CIKTI = os.environ.get("SAHTE_CIKTI", "SAHTE-YANIT-OK")


def J(o):
    return json.dumps(o, separators=(",", ":"), ensure_ascii=False)


def log(kayit):
    if LOG:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(J(kayit) + "\n")


def sayac_artir():
    n = 0
    if SAYAC and os.path.exists(SAYAC):
        try:
            n = int(open(SAYAC).read().strip() or "0")
        except Exception:
            n = 0
    if SAYAC:
        open(SAYAC, "w").write(str(n + 1))
    return n


def davranis(n):
    parca = [x for x in PLAN.split(",") if x]
    if not parca:
        return "ok"
    return parca[n] if n < len(parca) else parca[-1]


def log_probe():
    log({"ad": NAME, "argv": ARGV, "model": False, "cwd": os.getcwd(), "stdin": "", "msg": ""})


# --- model-dışı yoklamalar (sayaç tüketmez) ---
if NAME == "opencode" and "run" in ARGV and any(a in ("--help", "-h") for a in ARGV):
    log_probe(); sys.stdout.write("--standalone\n"); sys.exit(0)
if NAME == "codex" and "login" in ARGV:
    log_probe(); sys.stdout.write("Logged in as test\n"); sys.exit(0)
if NAME == "openclaw" and ARGV[:2] == ["gateway", "status"]:
    log_probe(); sys.stdout.write("gateway running (test)\n"); sys.exit(0)
if NAME in ("ssh", "curl", "gh"):
    log({"ad": NAME, "argv": ARGV, "model": False, "cwd": os.getcwd(), "ag": True})
    sys.stderr.write("AG KOMUTU YASAK: %s\n" % NAME)
    sys.exit(97)

model = (NAME == "opencode" and ARGV[:1] == ["run"]) or \
        (NAME == "codex" and ARGV[:1] == ["exec"]) or \
        (NAME == "claude" and "-p" in ARGV) or \
        (NAME == "openclaw" and ARGV[:1] == ["agent"])

stdin_veri = ""
msg = ""
if model:
    try:
        stdin_veri = sys.stdin.buffer.read().decode("utf-8", "replace") if sys.stdin else ""
    except Exception:
        stdin_veri = ""
    if NAME == "openclaw" and "--message-file" in ARGV:
        try:
            msg = open(ARGV[ARGV.index("--message-file") + 1],
                       encoding="utf-8", errors="replace").read()
        except Exception:
            msg = ""

n = sayac_artir() if model else -1
d = davranis(n) if model else "ok"
log({"ad": NAME, "argv": ARGV, "model": model, "cwd": os.getcwd(),
     "stdin": stdin_veri[:20000], "msg": msg[:20000], "ana": os.environ.get("DAGIT_ANA_PID", "")})
if not model:
    sys.exit(0)

if d == "timeout":
    time.sleep(120)
    sys.exit(0)

if os.environ.get("SAHTE_BEKLE"):   # model "düşünürken" bekletir (iş sürerken dagit.sh düzenleme testi)
    time.sleep(float(os.environ["SAHTE_BEKLE"]))


def yaz(s):
    sys.stdout.write(s)


if NAME == "openclaw":
    if d == "gecit":
        sys.stderr.write("error: gateway connection refused\n")
        sys.exit(1)
    if d == "kota":
        yaz(J({"status": "error", "error": {"message": "429 rate limit quota exceeded"}}) + "\n")
    elif d == "kimlik":
        yaz(J({"status": "error", "error": {"message": "401 unauthorized api key"}}) + "\n")
    elif d == "ariza":
        yaz(J({"status": "error", "error": {"message": "529 overloaded_error"}}) + "\n")
    elif d == "bos":
        yaz(J({"status": "ok", "result": {"payloads": [],
                                          "meta": {"agentMeta": {"usage": {"input": 0, "output": 0}}}}}) + "\n")
    elif d == "kesik":
        yaz(J({"status": "ok", "result": {"payloads": [{"text": CIKTI}],
                                          "meta": {"incomplete_turn": True,
                                                   "agentMeta": {"usage": {"input": 1, "output": 1}}}}}) + "\n")
    else:
        yaz(J({"status": "ok", "result": {"payloads": [{"text": CIKTI}],
                                          "meta": {"agentMeta": {"usage": {"input": 5, "output": 3}}}}}) + "\n")
    sys.exit(0)

if NAME == "opencode":
    if d == "kota":
        yaz(J({"type": "error", "error": {"message": "429 rate limit quota exceeded"}}) + "\n")
    elif d == "kimlik":
        yaz(J({"type": "error", "error": {"message": "401 unauthorized api key"}}) + "\n")
    elif d == "ariza":
        yaz(J({"type": "error", "error": {"message": "500 internal overloaded_error"}}) + "\n")
    elif d == "bos":
        yaz(J({"type": "step_finish", "part": {"tokens": {"input": 1, "output": 0}}}) + "\n")
    else:
        yaz(J({"type": "text", "part": {"text": CIKTI}}) + "\n")
        yaz(J({"type": "step_finish", "part": {"tokens": {"input": 5, "output": 3}}}) + "\n")
    sys.exit(0)

if NAME == "codex":
    if "-o" in ARGV:
        try:
            open(ARGV[ARGV.index("-o") + 1], "w", encoding="utf-8").write("" if d == "bos" else CIKTI + "\n")
        except Exception:
            pass
    if d == "kota":
        yaz(J({"type": "error", "message": "usage limit quota 429"}) + "\n")
        sys.stderr.write("error: usage limit\n")
    elif d == "kimlik":
        yaz(J({"type": "error", "message": "not logged in unauthorized 401"}) + "\n")
        sys.stderr.write("error: not logged in\n")
    elif d == "ariza":
        yaz(J({"type": "error", "message": "stream disconnected overloaded 529"}) + "\n")
        sys.stderr.write("error: stream disconnected\n")
    elif d == "bos":
        yaz(J({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 0}}) + "\n")
    else:
        yaz(J({"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 3}}) + "\n")
    sys.exit(0 if d in ("ok", "bos") else 1)

if NAME == "claude":
    if d == "kota":
        yaz(J({"is_error": True, "result": "rate limit 429 quota"}) + "\n")
    elif d == "kimlik":
        yaz(J({"is_error": True, "result": "login required unauthorized 401"}) + "\n")
    elif d == "bakiye":
        yaz(J({"is_error": True, "result": "Credit balance is too low", "api_error_status": 400}) + "\n")
    elif d == "modeltanimsiz":
        sys.stderr.write('[claude-code:unrecognized_model] {"model":"claude-fable-5-2"}\n')
        sys.exit(1)
    elif d == "ariza":
        yaz(J({"is_error": True, "result": "overloaded 529"}) + "\n")
    elif d == "bos":
        yaz(J({"result": "", "usage": {}}) + "\n")
    else:
        yaz(J({"result": CIKTI, "usage": {"input_tokens": 5, "output_tokens": 3},
               "modelUsage": {"test-model": {}}}) + "\n")
    sys.exit(0)

sys.exit(0)
'''


class Ortam:
    def __init__(self, tmp_path):
        self.tmp = pathlib.Path(tmp_path)
        self.repo = self.tmp / "repo"
        self.bin = self.tmp / "bin"
        self.home = self.tmp / "home"
        self.proje = self.tmp / "proje"
        for d in (self.repo, self.bin, self.home, self.proje):
            d.mkdir(parents=True, exist_ok=True)
        for ad in KAYNAKLAR:
            shutil.copy2(KOK / ad, self.repo / ad)
        (self.repo / "references").mkdir(exist_ok=True)
        for ad in REFERANSLAR:
            shutil.copy2(KOK / "references" / ad, self.repo / "references" / ad)
        self.fake = self.bin / "_sahte.py"
        self.fake.write_text(SAHTE_KAYNAK, encoding="utf-8")
        self.fake.chmod(0o755)
        for ad in ("opencode", "codex", "claude", "openclaw", "bl",
                   "ollama", "ssh", "curl", "gh"):
            hedef = self.bin / ad
            if not hedef.exists():
                os.symlink(self.fake, hedef)
        # macOS yeni çalıştırılabilir dosyanın İLK exec'ini değerlendirir (ölçüm: ~95 ms; yeni-dosya exec yükünde
        # ~350 ms; Xcode derlemesinde >1 sn). opencode bunu bekçi dışındaki `run --help` yoklamasıyla öder, codex
        # bekçinin 1 sn'lik --ilk penceresi İÇİNDE öderdi → kesikli test. Model sayılmayan yoklamayla ısıt.
        subprocess.run([str(self.bin / "codex"), "login", "status"], env={**os.environ, "SAHTE_LOG": ""},
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        self.log = self.tmp / "sahte.jsonl"
        self.sayac = self.tmp / "sayac.txt"
        self.env = dict(os.environ)
        self.env.update({
            "HOME": str(self.home),
            "PATH": str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
            "DAGIT_CODEX_BIN": str(self.bin / "codex"),
            "QWEN_TOKEN_PLAN_API_KEY": "",
            "SAHTE_LOG": str(self.log),
            "SAHTE_SAYAC": str(self.sayac),
            "SAHTE_PLAN": "ok",
            "DAGIT_OGREN": "0",
            "DAGIT_HARITA": "0",
            "DAGIT_OTO_EFOR": "0",
            # 125/126 mantığı test_dagit_yardim.py'de birim olarak sınanır; burada yalnız takılmayı sınırlar.
            "DAGIT_ILK_SN": "15",
            "DAGIT_BOS_SN": "15",
        })

    # ---- çalıştırma ----
    def dagit(self, *args, plan=None, stdin=None, cwd=None, env=None, timeout=120):
        e = dict(self.env)
        if plan is not None:
            e["SAHTE_PLAN"] = plan
            self.sayac.write_text("0")
        if env:
            e.update(env)
        kw = dict(cwd=str(cwd or self.tmp), env=e,
                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                  text=True, encoding="utf-8", errors="replace", timeout=timeout)
        if stdin is None:
            kw["stdin"] = subprocess.DEVNULL
        else:
            kw["input"] = stdin
        return subprocess.run(["bash", str(self.repo / "dagit.sh"), *map(str, args)], **kw)

    def python_yardim(self, *args):
        return subprocess.run([sys.executable, str(self.repo / "dagit_yardim.py"), *map(str, args)],
                              cwd=str(self.tmp), env=self.env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")

    # ---- kayıt okuma ----
    def kayitlar(self):
        if not self.log.exists():
            return []
        out = []
        for l in self.log.read_text(encoding="utf-8").splitlines():
            if l.strip():
                out.append(json.loads(l))
        return out

    def model_cagrilari(self):
        return [k for k in self.kayitlar() if k["model"]]

    def ag_cagrilari(self):
        return [k for k in self.kayitlar() if k.get("ag")]

    def sonraki(self, ad=None):
        return [k for k in self.model_cagrilari() if ad is None or k["ad"] == ad]

    # ---- yardımcılar ----
    def kayit_yaz(self, satirlar):
        yol = self.repo / "kayit.tsv"
        yol.write_text("\t".join(YENI_BASLIK) + "\n" + "".join(
            "\t".join(r) + "\n" for r in satirlar), encoding="utf-8")

    def sol_kaydi(self, adet, t=None):
        t = t or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        r = [""] * len(YENI_BASLIK)
        r[0], r[1], r[5] = t, "codex", "0"
        r[10], r[12] = "1", "codex"
        satirlar = []
        for _ in range(adet):
            rr = list(r)
            rr[2] = "gpt-6.1-sol"
            satirlar.append(rr)
        self.kayit_yaz(satirlar)

    def harita_yolu(self):
        r = self.python_yardim("harita", "yol", str(self.proje))
        return pathlib.Path(r.stdout.strip())

    def durum_metni(self):
        p = self.repo / "durum.json"
        return p.read_text(encoding="utf-8") if p.exists() else ""


@pytest.fixture
def ortam(tmp_path):
    return Ortam(tmp_path)


@pytest.fixture(autouse=True)
def _ag_kapisi(ortam):
    yield
    ag = ortam.ag_cagrilari()
    assert not ag, f"ağ komutu çağrıldı (rc 97 olmalıydı): {ag}"


def argv_iceriyor(rec, *parcalar):
    return all(p in rec["argv"] for p in parcalar)


def deger(rec, bayrak):
    """bayrak=X (tek belirteç) veya bayrak X (ayrı) biçimini bul."""
    a = rec["argv"]
    for i, x in enumerate(a):
        if x == bayrak and i + 1 < len(a):
            return a[i + 1]
    for x in a:
        if x.startswith(bayrak + "="):
            return x[len(bayrak) + 1:]
    return None


# =====================================================================
# 1) Kullanım / yanlış hedef / bayrak doğrulama
# =====================================================================
def test_argsiz_kullanim_rc64(ortam):
    r = ortam.dagit()
    assert r.returncode == 64
    assert "Kullanım" in r.stderr


def test_bilinmeyen_hedef_rc64(ortam):
    r = ortam.dagit("zzz", "metin", plan="ok")
    assert r.returncode == 64


def test_bilinmeyen_hedef_promptsuz_rc64(ortam):
    r = ortam.dagit("zzz")
    assert r.returncode == 64


def test_gecersiz_efor_rc64(ortam):
    r = ortam.dagit("kod", "-e", "cok", "metin")
    assert r.returncode == 64
    assert "-e" in r.stderr


def test_xhigh_kod_rc64(ortam):
    r = ortam.dagit("kod", "-e", "xhigh", "metin")
    assert r.returncode == 64
    assert not ortam.model_cagrilari()


def test_xhigh_sonnet_rc64(ortam):
    r = ortam.dagit("sonnet", "-e", "max", "metin")
    assert r.returncode == 64


def test_xhigh_oto_izinli(ortam):
    r = ortam.dagit("oto-kod", "-e", "xhigh", "güvenlik incelemesi app.py")
    assert r.returncode == 0
    assert ortam.sonraki("codex"), "xhigh oto codex seçmeli"


def test_olmayan_dizin_rc64(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.tmp / "yok-bu"), "metin")
    assert r.returncode == 64
    assert "dizin yok" in r.stderr


def test_bos_prompt_dosyasi_rc64(ortam):
    p = ortam.tmp / "bos.md"
    p.write_text("")
    r = ortam.dagit("kod", str(p))
    assert r.returncode == 64
    assert "prompt boş" in r.stderr


def test_bos_prompt_stdin_rc64(ortam):
    r = ortam.dagit("kod", "-", stdin="")
    assert r.returncode == 64


def test_her_hedef_icin_kullanim_ok(ortam):
    # geçerli hedefler kullanım hatası vermemeli (model çağrısı başarılı)
    for h in ("ara", "kod", "codex", "codex-oku", "sol", "sol-oku",
              "sonnet", "sonnet-oku", "haiku", "glm", "kimi", "k3", "oto", "oto-kod"):
        r = ortam.dagit(h, "özetle: kısa bir metin döndür", "-d", str(ortam.proje))
        assert r.returncode == 0, (h, r.returncode, r.stderr[-300:])


# =====================================================================
# 2) Hedef -> doğru arka uç ve bayraklar
# =====================================================================
def test_kod_opencode_argv(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "test yaz")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "opencode"
    assert argv_iceriyor(rec, "run", "--standalone", "--auto", "--format", "json")
    assert deger(rec, "--model") == "qwen-token-plan/deepseek-v4.1-flash"


def test_kod_opencode_cwd_dizin(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "test yaz")
    rec = ortam.model_cagrilari()[0]
    assert pathlib.Path(rec["cwd"]).resolve() == ortam.proje.resolve()


def test_kod_opencode_yazma_hedefi_agent_plan_yok(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "test yaz")
    rec = ortam.model_cagrilari()[0]
    assert "plan" not in rec["argv"], "yazma hedefi plan ajanı kullanmamalı"


def test_ara_openclaw_argv(ortam):
    r = ortam.dagit("ara", "özetle")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "openclaw"
    assert argv_iceriyor(rec, "agent", "--agent", "main", "--json", "--message-file")
    assert deger(rec, "--model") == "qwen-token-plan/deepseek-v4.1-flash"
    assert deger(rec, "--thinking") == "low"


def test_ara_openclaw_cerceve_msg_dosyada(ortam):
    ortam.dagit("ara", "özetle")
    rec = ortam.model_cagrilari()[0]
    assert "DEVİR ÇERÇEVESİ" in rec["msg"]


def test_codex_sandbox_workspace_write(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), "zor kod")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "codex"
    assert argv_iceriyor(rec, "exec", "--json", "--skip-git-repo-check")
    assert deger(rec, "--sandbox") == "workspace-write"
    assert deger(rec, "-C").endswith("proje")
    assert deger(rec, "-m") == "gpt-6-luna"


def test_codex_oku_readonly(ortam):
    r = ortam.dagit("codex-oku", "-d", str(ortam.proje), "incele")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert deger(rec, "--sandbox") == "read-only"
    assert "workspace-write" not in rec["argv"]


def test_sol_model_ve_sandbox(ortam):
    r = ortam.dagit("sol", "-d", str(ortam.proje), "mimari karar")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "codex"
    assert deger(rec, "-m") == "gpt-6.1-sol"
    assert deger(rec, "--sandbox") == "workspace-write"


def test_sol_oku_readonly(ortam):
    r = ortam.dagit("sol-oku", "-d", str(ortam.proje), "kritik inceleme")
    rec = ortam.model_cagrilari()[0]
    assert deger(rec, "--sandbox") == "read-only"


def test_sonnet_argv_bypass(ortam):
    r = ortam.dagit("sonnet", "-d", str(ortam.proje), "arayüz düzelt")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "claude"
    assert argv_iceriyor(rec, "-p", "--output-format", "json")
    assert deger(rec, "--model") == "claude-sonnet-5-5"
    assert deger(rec, "--permission-mode") == "bypassPermissions"
    assert deger(rec, "--effort") == "medium"


def test_sonnet_oku_salt_okur(ortam):
    r = ortam.dagit("sonnet-oku", "-d", str(ortam.proje), "ikinci görüş")
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "claude"
    assert deger(rec, "--permission-mode") == "default"
    assert "bypassPermissions" not in rec["argv"]
    dt = deger(rec, "--disallowedTools")
    assert "Edit" in rec["argv"] and "Write" in rec["argv"]
    assert "Read" in rec["argv"]


def test_haiku_web_araci_argv(ortam):
    r = ortam.dagit("haiku", "ara: bir şey bul")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "claude"
    assert deger(rec, "--model") == "claude-haiku-5-5"
    assert "WebSearch" in rec["argv"] and "WebFetch" in rec["argv"]
    assert "Bash" in rec["argv"] and "Edit" in rec["argv"]
    assert deger(rec, "--effort") is None, "haiku'ya --effort gönderilmemeli"


def test_glm_opencode_ollama(ortam):
    r = ortam.dagit("glm", "-d", str(ortam.proje), "kod düzelt")
    rec = ortam.model_cagrilari()[0]
    assert rec["ad"] == "opencode"
    assert deger(rec, "--model") == "ollama/glm-5.3-flash:cloud"


def test_kimi_model(ortam):
    ortam.dagit("kimi", "-d", str(ortam.proje), "kod düzelt")
    assert deger(ortam.model_cagrilari()[0], "--model") == "ollama/kimi-k2.7-code:cloud"


def test_k3_model(ortam):
    ortam.dagit("k3", "-d", str(ortam.proje), "kod düzelt")
    assert deger(ortam.model_cagrilari()[0], "--model") == "ollama/kimi-k3:cloud"


def test_glm_varyant_yok(ortam):
    # Ollama modellerinde OpenCode varyantı tanımlı değil
    ortam.dagit("glm", "-e", "yuksek", "-d", str(ortam.proje), "kod")
    m = deger(ortam.model_cagrilari()[0], "--model")
    assert m == "ollama/glm-5.3-flash:cloud"
    assert "#" not in m


def test_oto_guvenlik_codex(ortam):
    r = ortam.dagit("oto-kod", "güvenlik açığı ve migration incele app.py")
    assert r.returncode == 0
    assert ortam.sonraki("codex")


def test_oto_basit_kod(ortam):
    r = ortam.dagit("oto-kod", "dosyaları listele")
    assert r.returncode == 0
    cagrilar = ortam.model_cagrilari()
    assert cagrilar and cagrilar[0]["ad"] == "opencode"


def test_oto_alias(ortam):
    r = ortam.dagit("oto", "güvenlik denetimi app.py")
    assert ortam.sonraki("codex")


# =====================================================================
# 3) -e efor eşlemesi
# =====================================================================
@pytest.mark.parametrize("ef,thinking", [("dusuk", "low"), ("orta", "medium"), ("yuksek", "high")])
def test_ara_efor_thinking(ortam, ef, thinking):
    ortam.dagit("ara", "-e", ef, "özetle")
    assert deger(ortam.model_cagrilari()[0], "--thinking") == thinking


@pytest.mark.parametrize("ef,varyant", [("dusuk", None), ("orta", "orta"), ("yuksek", "yuksek")])
def test_kod_efor_varyant(ortam, ef, varyant):
    ortam.dagit("kod", "-e", ef, "-d", str(ortam.proje), "kod")
    m = deger(ortam.model_cagrilari()[0], "--model")
    if varyant is None:
        assert "#" not in m
    else:
        assert m.endswith("#" + varyant)


@pytest.mark.parametrize("ef,re_", [("dusuk", "low"), ("orta", "medium"),
                                    ("yuksek", "high"), ("xhigh", "xhigh"), ("max", "max")])
def test_codex_efor_reasoning(ortam, ef, re_):
    ortam.dagit("codex", "-e", ef, "-d", str(ortam.proje), "zor kod")
    rec = ortam.model_cagrilari()[0]
    assert f"model_reasoning_effort={re_}" in rec["argv"]


@pytest.mark.parametrize("ef,ce", [("dusuk", "low"), ("orta", "medium"), ("yuksek", "high")])
def test_sonnet_efor_effort(ortam, ef, ce):
    ortam.dagit("sonnet", "-e", ef, "-d", str(ortam.proje), "arayüz")
    assert deger(ortam.model_cagrilari()[0], "--effort") == ce


# =====================================================================
# 4) -o çıktı dosyası
# =====================================================================
def test_cikti_dosyasi_kod(ortam):
    out = ortam.tmp / "cikti.txt"
    ortam.env["SAHTE_CIKTI"] = "BENIM-CIKTIM"
    r = ortam.dagit("kod", "-o", str(out), "-d", str(ortam.proje), "kod")
    assert r.returncode == 0
    assert out.exists() and "BENIM-CIKTIM" in out.read_text(encoding="utf-8")


def test_cikti_dosyasi_ara(ortam):
    out = ortam.tmp / "ara.txt"
    ortam.env["SAHTE_CIKTI"] = "ARA-CIKTIM"
    r = ortam.dagit("ara", "-o", str(out), "özetle")
    assert r.returncode == 0
    assert "ARA-CIKTIM" in out.read_text(encoding="utf-8")


# =====================================================================
# 5) Prompt kaynağı: dosya / stdin / satır içi
# =====================================================================
def test_prompt_satir_ici(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "BENZERSIZ_METIN_XYZ")
    assert r.returncode == 0
    assert "BENZERSIZ_METIN_XYZ" in ortam.model_cagrilari()[0]["argv"][-1]


def test_prompt_dosyadan(ortam):
    p = ortam.tmp / "prompt.md"
    p.write_text("DOSYA_PROMPT_ABC test yaz")
    r = ortam.dagit("kod", "-d", str(ortam.proje), str(p))
    assert r.returncode == 0
    assert "DOSYA_PROMPT_ABC" in ortam.model_cagrilari()[0]["argv"][-1]


def test_prompt_stdinden(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "-", stdin="STDIN_PROMPT_DEF")
    assert r.returncode == 0
    assert "STDIN_PROMPT_DEF" in ortam.model_cagrilari()[0]["argv"][-1]


def test_cerceve_kod_promptunda(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "test")
    assert "DEVİR ÇERÇEVESİ" in ortam.model_cagrilari()[0]["argv"][-1]


def test_cerceve_sonnet_stdinde(ortam):
    ortam.dagit("sonnet", "-d", str(ortam.proje), "test")
    assert "DEVİR ÇERÇEVESİ" in ortam.model_cagrilari()[0]["stdin"]


# =====================================================================
# 6) Sır içeren istem
# =====================================================================
# Sahte anahtar parçalardan kurulur: tam anahtar biçimli bir literal dosyada durmaz,
# ama çalışma anında sir_tara desenini tetikler (gerçek sır değildir).
SIR = "sk-" + "ant-api03-" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def test_sir_istem_durdurur(ortam):
    # 18 Kas 2026 (güvenlik denetimi): sır içeren istem artık dış modele gitmez (eski davranış: yalnız uyarı).
    r = ortam.dagit("kod", "-d", str(ortam.proje), f"şu anahtarı kullan: {SIR}")
    assert r.returncode == 65, "sır içeren istem durdurulmalı"
    assert "DURDURULDU" in r.stderr
    assert not ortam.model_cagrilari(), "sır içeren istemle model çağrılmamalı"


def test_sir_istem_anahtar_izinle_bile_gitmez(ortam):
    """Divan 0.2.0: API anahtarı/parola/belirteç bulgusu hiçbir ortam değişkeniyle aşılamaz (Sol B2)."""
    r = ortam.dagit("kod", "-d", str(ortam.proje), f"şu anahtarı kullan: {SIR}", env={"DAGIT_SIR_IZIN": "1"})
    assert r.returncode == 65 and "aşılamaz" in r.stderr
    assert not ortam.model_cagrilari()


def test_sir_istem_kisisel_veri_bilincli_izinle_gider(ortam):
    """DAGIT_SIR_IZIN=1 yalnız KİŞİSEL VERİ türleri (TC, kart, IBAN, telefon) içindir."""
    r = ortam.dagit("kod", "-d", str(ortam.proje), "müşteri telefonu 0532 123 45 67 olarak kayıtlı; bunu yalnız tablo olarak özetle, dosyaya dokunma.",
                    env={"DAGIT_SIR_IZIN": "1"})
    assert r.returncode == 0, r.stderr
    assert ortam.model_cagrilari()


def test_istem_kontrol_alt_komut_sir(ortam):
    p = ortam.tmp / "p.md"
    p.write_text(f"token={SIR}")
    r = ortam.dagit("istem-kontrol", str(p), "kod")
    assert r.returncode == 65
    assert "gizli" in r.stdout or "uyarı" in r.stdout


def test_istem_kontrol_kisa_prompt(ortam):
    p = ortam.tmp / "p.md"
    p.write_text("kısa")
    r = ortam.dagit("istem-kontrol", str(p), "kod")
    assert "eksik" in r.stdout


# =====================================================================
# 7) Yedek zinciri (DAGIT_YEDEK)
# =====================================================================
def test_yedek_kota_rc2(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,ok")
    assert r.returncode == 0
    adlar = [k["ad"] for k in ortam.model_cagrilari()]
    assert adlar == ["opencode", "codex"]


def test_yedek_kimlik_rc5(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kimlik,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["opencode", "codex"]


def test_yedek_sure_rc6(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="ariza,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["opencode", "codex"]


def test_yedek_kapali(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod",
                    plan="kota", env={"DAGIT_YEDEK": "0"})
    assert r.returncode == 2
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["opencode"]


def test_yedek_hepsi_basarisiz_rc(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,kota")
    assert r.returncode == 2
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["opencode", "codex"]


def test_yedek_ara_zinciri(ortam):
    # ara: openclaw→openclaw→openclaw; kota sonra ok
    r = ortam.dagit("ara", "özetle", plan="kota,ok")
    assert r.returncode == 0
    adlar = [k["ad"] for k in ortam.model_cagrilari()]
    assert adlar == ["openclaw", "openclaw"]


def test_yedek_codex_oku_opencode_oku(ortam):
    # codex-oku kota → opencode-oku (salt okur, plan ajanı)
    r = ortam.dagit("codex-oku", "-d", str(ortam.proje), "incele", plan="kota,ok")
    assert r.returncode == 0
    adlar = [k["ad"] for k in ortam.model_cagrilari()]
    assert adlar == ["codex", "opencode"]
    assert "plan" in ortam.sonraki("opencode")[0]["argv"]


# =====================================================================
# 8) Devre kesici (durum.json)
# =====================================================================
def test_devre_kapali_durum_json(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,kota")
    d = json.loads(ortam.durum_metni())
    assert any(k.startswith("opencode:") for k in d)
    assert any(k.startswith("codex:") for k in d)


def test_durum_liste_kapali(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,kota")
    r = ortam.dagit("durum")
    assert "KAPALI" in r.stdout
    assert r.returncode == 0


def test_durum_sifirla(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,kota")
    r = ortam.dagit("durum", "sifirla")
    assert "sıfırlandı" in r.stdout
    assert json.loads(ortam.durum_metni()) == {}


def test_devre_kapali_atlanir(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,ok")
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="ok")
    assert "atlandı" in r.stderr and "devre kesici kapalı" in r.stderr
    c = ortam.model_cagrilari()
    # 1. koşu: opencode(kota)+codex(ok); 2. koşu: opencode atlandı, codex(ok)
    assert [k["ad"] for k in c] == ["opencode", "codex", "codex"]


def test_devre_kapali_opencode_atlanir_mesaj_icerigi(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,ok")
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="ok")
    assert "opencode:qwen-token-plan/deepseek-v4.1-flash atlandı" in r.stderr
    assert "dk daha" in r.stderr


def test_tum_devre_kapali_rc6(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,kota")
    n_once = len(ortam.model_cagrilari())
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="ok")
    assert r.returncode == 6
    assert len(ortam.model_cagrilari()) == n_once, "kapalı devrede model çağrılmamalı"


# =====================================================================
# 9) Sol saatlik tavan (DAGIT_SOL_SAAT / kayit.tsv)
# =====================================================================
def test_sol_tavan_luna(ortam):
    ortam.sol_kaydi(4)
    r = ortam.dagit("sol", "-d", str(ortam.proje), "mimari")
    assert r.returncode == 0
    rec = ortam.model_cagrilari()[0]
    assert deger(rec, "-m") == "gpt-6-luna"
    assert "tavanı dolu" in r.stderr


def test_sol_tavan_yuksek_limit(ortam):
    ortam.sol_kaydi(4)
    r = ortam.dagit("sol", "-d", str(ortam.proje), "mimari", env={"DAGIT_SOL_SAAT": "10"})
    assert deger(ortam.model_cagrilari()[0], "-m") == "gpt-6.1-sol"


def test_sol_tavan_m_ile_asilir(ortam):
    ortam.sol_kaydi(4)
    r = ortam.dagit("sol", "-m", "ozel-model", "-d", str(ortam.proje), "mimari")
    assert deger(ortam.model_cagrilari()[0], "-m") == "ozel-model"


def test_sol_tavan_eski_kayit_sayilmaz(ortam):
    t = (datetime.datetime.now() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
    ortam.sol_kaydi(6, t=t)
    r = ortam.dagit("sol", "-d", str(ortam.proje), "mimari")
    assert deger(ortam.model_cagrilari()[0], "-m") == "gpt-6.1-sol"


# =====================================================================
# 10) saglik — model çağırmamalı, ağ kullanmamalı
# =====================================================================
def test_saglik_model_cagirmaz(ortam):
    r = ortam.dagit("saglik")
    assert r.returncode == 0
    assert "dagit sağlık" in r.stdout
    assert ortam.model_cagrilari() == [], "saglik model çağırmamalı"


def test_saglik_alt_komut_argv_logu(ortam):
    ortam.dagit("saglik")
    adlar = [k["ad"] for k in ortam.kayitlar()]
    assert "openclaw" in adlar  # gateway status (model değil)
    assert all(not k["model"] for k in ortam.kayitlar())


# =====================================================================
# 11) rapor
# =====================================================================
def test_rapor_bos(ortam):
    r = ortam.dagit("rapor")
    assert r.returncode == 0
    assert "TOPLAM" in r.stdout
    # 27 Eki: ileti "Claude kotası dışında" → tüm arka uçları kapsayan jeton notu + API bakiye özeti
    assert "Jeton toplamı tüm dagit arka uçlarını kapsar" in r.stdout
    assert "Claude API — yerel bakiye tahmini" in r.stdout


def test_rapor_kayit_ozeti(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    r = ortam.dagit("rapor")
    assert "qwen-token-plan/deepseek-v4.1-flash" in r.stdout
    assert "kod" in r.stdout
    tsv = (ortam.repo / "kayit.tsv").read_text(encoding="utf-8")
    assert "opencode" in tsv  # arka uç kayda yazılır


# =====================================================================
# 12) sir-tara alt komutu
# =====================================================================
def test_sir_tara_bulgu_var(ortam):
    f = ortam.tmp / "sir.txt"
    f.write_text(f"key = {SIR}\n")
    r = ortam.dagit("sir-tara", str(f))
    assert r.returncode == 1
    assert "anthropic" in r.stdout
    assert "bulgu" in r.stdout


def test_sir_tara_temiz(ortam):
    f = ortam.tmp / "temiz.txt"
    f.write_text("merhaba dünya, sır yok\n")
    r = ortam.dagit("sir-tara", str(f))
    assert r.returncode == 0
    assert "0 bulgu" in r.stdout


def test_sir_tara_json(ortam):
    f = ortam.tmp / "sir.txt"
    f.write_text(f"key = {SIR}\n")
    r = ortam.dagit("sir-tara", "--json", str(f))
    d = json.loads(r.stdout)
    assert d["scanned"] == 1
    assert d["findings"]


def test_sir_tara_yol_yok_rc64(ortam):
    r = ortam.dagit("sir-tara", str(ortam.tmp / "yok.txt"))
    assert r.returncode == 64


# =====================================================================
# 13) Çıktı doğrulama (dogrula)
# =====================================================================
def test_dogrula_blok_eklenir(ortam):
    (ortam.proje / "foo.py").write_text("x = 1\n")
    ortam.env["SAHTE_CIKTI"] = "bkz foo.py:1 satır"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "dagit doğrulama" in r.stdout
    assert "tutarlı" in r.stdout


def test_dogrula_sorun_bildirir(ortam):
    ortam.env["SAHTE_CIKTI"] = "bkz yok_dosya.py:99 satır"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "dosya bulunamadı" in r.stdout or "⚠" in r.stdout


def test_ara_dogrula_yok(ortam):
    ortam.env["SAHTE_CIKTI"] = "bkz foo.py:1"
    r = ortam.dagit("ara", "özetle")
    assert "dagit doğrulama" not in r.stdout


# =====================================================================
# 14) Boş çıktı davranışı
# =====================================================================
def test_bos_cikti_kod_rc3(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="bos")
    assert r.returncode == 3
    assert "son mesaj" in r.stderr


def test_bos_cikti_ara_rc3(ortam):
    r = ortam.dagit("ara", "özetle", plan="bos")
    assert r.returncode == 3
    assert "boş yanıt" in r.stderr


def test_bos_cikti_codex_rc3(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje), "kod", plan="bos")
    assert r.returncode == 3


def test_bos_cikti_sonnet_rc3(ortam):
    r = ortam.dagit("sonnet", "-d", str(ortam.proje), "kod", plan="bos")
    assert r.returncode == 3


# =====================================================================
# 15) Zaman aşımı -t
# =====================================================================
def test_zaman_asimi_kod_rc6(ortam):
    r = ortam.dagit("kod", "-t", "1", "-d", str(ortam.proje), "kod",
                    plan="timeout", env={"DAGIT_YEDEK": "0"}, timeout=60)
    assert r.returncode == 6


def test_zaman_asimi_ara_t_sure_aktarilir(ortam):
    # openclaw bekçi toplam süresi sure+60 olduğundan beklemeden argv ile doğrula
    ortam.dagit("ara", "-t", "5", "özetle")
    rec = ortam.model_cagrilari()[0]
    assert deger(rec, "--timeout") == "5"


def test_codex_ikilisi_yok_rc5(ortam):
    # codex ikilisi yok/çalıştırılamaz → kos RC=5, yedek zinciri kapalıyken 5
    r = ortam.dagit("codex", "-d", str(ortam.proje), "kod",
                    env={"DAGIT_CODEX_BIN": str(ortam.tmp / "yok-codex"), "DAGIT_YEDEK": "0"})
    assert r.returncode == 5
    assert "codex komutu yok" in r.stderr


# =====================================================================
# 16) Diğer bayraklar ve önbellek
# =====================================================================
def test_m_model_override_kod(ortam):
    ortam.dagit("kod", "-m", "ozel/ds-model", "-d", str(ortam.proje), "kod")
    assert deger(ortam.model_cagrilari()[0], "--model") == "ozel/ds-model"


def test_H_bayragi_kabul(ortam):
    r = ortam.dagit("kod", "-H", "-d", str(ortam.proje), "kod")
    assert r.returncode == 0


def test_harita_eklenir_ve_H_ile_eklenmez(ortam):
    yol = ortam.harita_yolu()
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text('<!-- dagit-harita {"tarih": "2026-10-18 00:00:00"} -->\nHARITA_ICERIK_XYZ\n',
                   encoding="utf-8")
    r1 = ortam.dagit("kod", "-d", str(ortam.proje), "kod", env={"DAGIT_HARITA": "1"})
    assert "HARITA_ICERIK_XYZ" in ortam.model_cagrilari()[-1]["argv"][-1]
    r2 = ortam.dagit("kod", "-H", "-d", str(ortam.proje), "kod", env={"DAGIT_HARITA": "1"})
    assert "HARITA_ICERIK_XYZ" not in ortam.model_cagrilari()[-1]["argv"][-1]


def test_onbellek_ara_ikinci_kosu(ortam):
    ortam.env["SAHTE_CIKTI"] = "ONBELLEK_TEST"
    r1 = ortam.dagit("ara", "özetle")
    assert r1.returncode == 0
    n = len(ortam.model_cagrilari())
    r2 = ortam.dagit("ara", "özetle")
    assert r2.returncode == 0
    assert len(ortam.model_cagrilari()) == n, "önbellek isabetinde model çağrılmamalı"
    assert "önbellekten döndü" in r2.stderr
    assert "ONBELLEK_TEST" in r2.stdout


def test_onbellek_dagit_onbellek_0(ortam):
    ortam.dagit("ara", "özetle")
    n = len(ortam.model_cagrilari())
    r = ortam.dagit("ara", "özetle", env={"DAGIT_ONBELLEK": "0"})
    assert len(ortam.model_cagrilari()) == n + 1


# =====================================================================
# 17) harita ve sablon alt komutları
# =====================================================================
def test_harita_zaten_var(ortam):
    yol = ortam.harita_yolu()
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text("harita\n", encoding="utf-8")
    r = ortam.dagit("harita", "-d", str(ortam.proje))
    assert r.returncode == 0
    assert "zaten var" in r.stderr
    assert ortam.model_cagrilari() == []


def test_sablon_veri_yok(ortam):
    r = ortam.dagit("sablon", "kod")
    assert r.returncode == 1
    assert "prompts.csv" in r.stderr


# =====================================================================
# 18) araim kontrolü davranışı (istem-kontrol)
# =====================================================================
def test_istem_kontrol_sessiz_engellemez(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kısa")
    assert r.returncode == 0
    assert ortam.model_cagrilari()


def test_istem_kontrol_kapali(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kısa", env={"DAGIT_ISTEM_KONTROL": "0"})
    assert "istem-kontrol" not in r.stderr


def test_secret_assignment_uyarisi(ortam):
    p = ortam.tmp / "p.md"
    p.write_text("cd /app; API_KEY=abcdef123456 ile başlat")
    r = ortam.dagit("istem-kontrol", str(p), "kod")
    assert "gizli" in r.stdout or "uyarı" in r.stdout


# =====================================================================
# 19) Dizin kapısı (yazma hedefleri geniş köke salınmaz)
# =====================================================================
def test_dizin_kapisi_kok_rc64(ortam):
    r = ortam.dagit("kod", "-d", "/", "meta")
    assert r.returncode == 64
    assert "çok geniş" in r.stderr
    assert not ortam.model_cagrilari()


def test_dizin_kapisi_ev_rc64(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.home), "meta")
    assert r.returncode == 64
    assert not ortam.model_cagrilari()


def test_dizin_kapisi_salt_okur_etkilenmez(ortam):
    # salt-okur hedefler dizin kapısından muaf
    r = ortam.dagit("codex-oku", "-d", "/", "incele")
    assert r.returncode == 0


# =====================================================================
# 20) Otomatik efor (DAGIT_OTO_EFOR)
# =====================================================================
def test_auto_efor_karmasik_codex(ortam):
    r = ortam.dagit("codex", "-d", str(ortam.proje),
                    "refaktör et, kök sebep bul a.py b.py c.py d.py e.py",
                    env={"DAGIT_OTO_EFOR": "1"})
    rec = ortam.model_cagrilari()[0]
    assert "model_reasoning_effort=high" in rec["argv"]
    assert "(oto)" in r.stderr


def test_auto_efor_basit_kod_varyantsiz(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "özetle",
                env={"DAGIT_OTO_EFOR": "1"})
    m = deger(ortam.model_cagrilari()[0], "--model")
    assert "#" not in m


def test_auto_efor_kapali_karmasik_varyantsiz(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje),
                "refaktör et a.py b.py c.py d.py e.py",
                env={"DAGIT_OTO_EFOR": "0"})
    m = deger(ortam.model_cagrilari()[0], "--model")
    assert "#" not in m


# =====================================================================
# 21) Devre kesici boş durum + rapor yedek sayacı
# =====================================================================
def test_durum_bos(ortam):
    r = ortam.dagit("durum")
    assert "tüm arka uçlar açık" in r.stdout


def test_rapor_yedek_sayisi(ortam):
    ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,ok")
    r = ortam.dagit("rapor")
    assert "yedeğe geçiş" in r.stdout


# =====================================================================
# 22) Ek hedef davranışları
# =====================================================================
def test_haiku_yuksek_efor_effort_yok(ortam):
    r = ortam.dagit("haiku", "-e", "yuksek", "ara: bul")
    assert r.returncode == 0
    assert deger(ortam.model_cagrilari()[0], "--effort") is None


def test_xhigh_sonnet_oku_rc64(ortam):
    r = ortam.dagit("sonnet-oku", "-e", "xhigh", "-d", str(ortam.proje), "incele")
    assert r.returncode == 64


def test_xhigh_sol_izinli(ortam):
    r = ortam.dagit("sol", "-e", "xhigh", "-d", str(ortam.proje), "mimari")
    assert r.returncode == 0
    assert "model_reasoning_effort=xhigh" in ortam.model_cagrilari()[0]["argv"]


def test_codex_oku_xhigh_izinli(ortam):
    r = ortam.dagit("codex-oku", "-e", "max", "-d", str(ortam.proje), "incele")
    assert "model_reasoning_effort=max" in ortam.model_cagrilari()[0]["argv"]


def test_sonnet_yedek_codex(ortam):
    r = ortam.dagit("sonnet", "-d", str(ortam.proje), "arayüz", plan="kota,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["claude", "codex"]
    assert deger(ortam.sonraki("codex")[0], "-m") == "gpt-6-luna"


def test_sonnet_oku_yedek_codex_oku_readonly(ortam):
    r = ortam.dagit("sonnet-oku", "-d", str(ortam.proje), "incele", plan="kota,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["claude", "codex"]
    assert deger(ortam.sonraki("codex")[0], "--sandbox") == "read-only"


def test_sol_oku_yedek_luna(ortam):
    # 8 Kas: tam takımda bir kez ['codex','opencode'] görüldü. Kök neden (10 Kas): macOS'un yeni dosya ilk exec
    # gecikmesi 1 sn'lik --ilk penceresini aşıyordu; harness artık ısıtıyor ve pencere 15 sn.
    r = ortam.dagit("sol-oku", "-d", str(ortam.proje), "incele", plan="kota,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["codex", "codex"]
    assert deger(ortam.sonraki("codex")[1], "-m") == "gpt-6-luna"


def test_sir_tara_tc_kimlik_alt_komut(ortam):
    f = ortam.tmp / "tc.txt"
    f.write_text("10000000078\n")
    r = ortam.dagit("sir-tara", str(f))
    assert r.returncode == 1
    assert "tr-tc-kimlik" in r.stdout


def test_kod_yedek_codex_sandbox_write(ortam):
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod", plan="kota,ok")
    assert deger(ortam.sonraki("codex")[0], "--sandbox") == "workspace-write"


# =====================================================================
# 23) harita üretimi ve doğrulama (dogrula) anlambilimi
# =====================================================================
def test_harita_uretir(ortam):
    r = ortam.dagit("harita", "-d", str(ortam.proje))
    assert r.returncode == 0
    yol = ortam.harita_yolu()
    assert yol.exists(), "harita dosyası yazılmalı"
    assert "dagit-harita" in yol.read_text(encoding="utf-8")
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["codex"]


def test_harita_yenile_kosturur(ortam):
    yol = ortam.harita_yolu()
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text("eski\n", encoding="utf-8")
    r = ortam.dagit("harita", "-d", str(ortam.proje), "--yenile")
    assert r.returncode == 0
    assert ortam.model_cagrilari(), "--yenile mevcut haritada da çalışmalı"


def test_dogrula_gecerli_referans(ortam):
    (ortam.proje / "kod.py").write_text("a = 1\nb = 2\nc = 3\n")
    ortam.env["SAHTE_CIKTI"] = "kod.py:2 satırına bak"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "1 iddia/referans denetlendi" in r.stdout
    assert "⚠" not in r.stdout


def test_dogrula_satir_asiyor_uyari(ortam):
    (ortam.proje / "kod.py").write_text("a = 1\n")
    ortam.env["SAHTE_CIKTI"] = "kod.py:99 satırına bak"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "satır yok" in r.stdout or "dosya 1 satır" in r.stdout


def test_dogrula_sabit_tutmuyor(ortam):
    (ortam.proje / "konf.py").write_text("ESIK_SAYI = 10\n")
    ortam.env["SAHTE_CIKTI"] = "ESIK_SAYI = 99 olmalı"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "TUTMUYOR" in r.stdout


def test_dogrula_sabit_tutuyor(ortam):
    (ortam.proje / "konf.py").write_text("ESIK_SAYI = 10\n")
    ortam.env["SAHTE_CIKTI"] = "ESIK_SAYI = 10 sabiti"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "tutarlı" in r.stdout


def test_dogrula_shell_varsayilan_degeri(ortam):
    # dagit.sh kendi sabitlerini hep ${VAR:-N} ile tanımlar; bu iddia kodla TUTARLI olmalı
    (ortam.proje / "konf.sh").write_text("ESIK_SAYI=${ESIK_SAYI:-10}\n")
    ortam.env["SAHTE_CIKTI"] = "ESIK_SAYI = 10 sabiti"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert "TUTMUYOR" not in r.stdout
    assert "tutarlı" in r.stdout


# =====================================================================
# 24) Sol tavan sınırı ve ara altyapı hatası
# =====================================================================
def test_sol_tavan_sinir_alti(ortam):
    ortam.sol_kaydi(3)
    r = ortam.dagit("sol", "-d", str(ortam.proje), "mimari")
    assert deger(ortam.model_cagrilari()[0], "-m") == "gpt-6.1-sol"


def test_ara_ag_gecidi_hatasi_rc6(ortam):
    # openclaw ağ geçidi hatası → rc 6 (altyapı) → yedek
    r = ortam.dagit("ara", "özetle", plan="gecit,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["openclaw", "openclaw"]


# =====================================================================
# 25) Yanlış sınıflama korumaları ve kesik çıktı
# =====================================================================
def test_incidental_429_kota_sanilmaz_kod(ortam):
    ortam.env["SAHTE_CIKTI"] = "logda 429 rate limit görüldü ama bu görev çıktısı"
    r = ortam.dagit("kod", "-d", str(ortam.proje), "kod")
    assert r.returncode == 0


def test_incidental_429_kota_sanilmaz_codex(ortam):
    ortam.env["SAHTE_CIKTI"] = "429 quota kelimesi çıktıda geçiyor"
    r = ortam.dagit("codex", "-d", str(ortam.proje), "kod")
    assert r.returncode == 0


def test_ara_incomplete_turn_rc6(ortam):
    r = ortam.dagit("ara", "özetle", plan="kesik,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["openclaw", "openclaw"]


def test_kesik_cikti_uyarisi_ve_onbellek_yok(ortam):
    ortam.env["SAHTE_CIKTI"] = "rapor... Reply truncated at the model's output token limit"
    r = ortam.dagit("ara", "özetle")
    assert r.returncode == 0
    assert "kesildi" in r.stderr
    n = len(ortam.model_cagrilari())
    r2 = ortam.dagit("ara", "özetle")  # kesik çıktı önbelleğe yazılmamalı
    assert len(ortam.model_cagrilari()) == n + 1

# =====================================================================
# 10 Kas 2026: Claude API bakiyesi / model kimliği tanınmadı / bekçi yaşam hattı
# =====================================================================
def _devre(ortam):
    import json as _j
    return _j.loads(ortam.durum_metni() or "{}")


def test_claude_bakiye_bitti_yedege_gecer_ve_nedeni_yazar(ortam):
    r = ortam.dagit("sonnet", "-d", str(ortam.proje), "kodu duzelt", plan="bakiye,ok")
    assert r.returncode == 0
    assert [k["ad"] for k in ortam.model_cagrilari()] == ["claude", "codex"]
    assert "bakiyesi bitti" in r.stderr
    kayit = [v for k, v in _devre(ortam).items() if k.startswith("sonnet:")]
    assert kayit and kayit[0]["rc"] == 122 and "bakiye" in kayit[0]["neden"]


def test_claude_bakiye_yedeksiz_opus_rc2(ortam):
    r = ortam.dagit("opus-oku", "-d", str(ortam.proje), "incele", plan="bakiye", env={"DAGIT_YEDEK": "0"})
    assert r.returncode == 2
    assert "bakiyesi bitti" in r.stderr


def test_claude_model_tanimsiz_devre_kesiciyi_6_saat_kapatmaz(ortam):
    import time as _t
    r = ortam.dagit("opus-oku", "-d", str(ortam.proje), "incele", plan="modeltanimsiz", env={"DAGIT_YEDEK": "0"})
    assert r.returncode == 5
    assert "tanınmadı" in r.stderr
    kayit = [v for k, v in _devre(ortam).items() if k.startswith("opus:")]
    assert kayit and kayit[0]["rc"] == 121
    assert kayit[0]["kadar"] - _t.time() <= 600 + 5, "kısa devre (10 dk) olmalı, 6 saat değil"


def test_bekci_cagiran_dagit_ortam_degiskenini_alir(ortam):
    """dagit.sh bekçiye DAGIT_ANA_PID verir; model CLI'ı sahte, argv'den çalıştığı doğrulanır."""
    r = ortam.dagit("codex-oku", "-d", str(ortam.proje), "incele")
    assert r.returncode == 0
    ana = ortam.model_cagrilari()[0]["ana"]
    assert ana.isdigit() and int(ana) > 1, "model süreci DAGIT_ANA_PID (dagit.sh PID'i) ile başlamalı"


# 6 Ara 2026: uzun bir iş sürerken dagit.sh düzenlendi; bash betiği parça parça okuduğu için çalışan süreç kaymış
# konumdan okudu, sonda "syntax error" verdi, model rc=0 iken iş "kota" diye kaydedildi. Gövde artık `ana()` içinde.
def test_is_surerken_betik_duzenlenince_kosu_bozulmaz(ortam):
    import time
    betik = ortam.repo / "dagit.sh"
    e = dict(ortam.env, SAHTE_BEKLE="4")
    p = subprocess.Popen(["bash", str(betik), "kod", "-d", str(ortam.proje), "test yaz"], cwd=str(ortam.tmp), env=e,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, encoding="utf-8", errors="replace")
    son = time.time() + 60
    while not ortam.model_cagrilari() and time.time() < son:   # model çağrısı başlayana dek bekle
        time.sleep(0.1)
    assert ortam.model_cagrilari(), "sahte model çağrılmadı"
    # Model çalışırken dosyanın başına satır ekle: sonraki her baytın konumu kayar (gerçek düzenlemenin etkisi).
    satirlar = betik.read_text(encoding="utf-8").split("\n")
    satirlar[1:1] = ["# iş sürerken eklenen satır " + "x" * 60] * 20
    betik.write_text("\n".join(satirlar), encoding="utf-8")
    out, err = p.communicate(timeout=120)
    assert "syntax error" not in err, err[-800:]
    assert p.returncode == 0, err[-800:]
    assert "SAHTE-YANIT-OK" in out


def test_betik_govdesi_fonksiyonda_ve_son_satir_cagri():
    satirlar = (KOK / "dagit.sh").read_text(encoding="utf-8").rstrip("\n").split("\n")
    assert satirlar[-1] == 'ana "$@"; exit $?'
    assert satirlar[-2] == "}"
    ilk_kod = next(l for l in satirlar[1:] if l.strip() and not l.startswith("#"))
    assert ilk_kod == "ana(){", "yorum başlığından sonraki ilk kod satırı fonksiyon açılışı olmalı (yardım metni başlıktan okunur)"
