#!/usr/bin/env python3
"""Runner sözleşmeleri: sahte CLI, yerel dosyalar; ağ/model/oturum erişimi yok.

Çalışma alanı çağıranın sınav dizinidir; kanıtlar orada kalır. codex-ortak.sh
iki Codex runner'ı üzerinden sınanır. CLI'siz bekle adaptörleri DUR yoluyla sınanır.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

KOK, ALAN = (Path(x).resolve() for x in sys.argv[1:3])   # macOS: /var -> /private/var; adaptörler pwd -P kullanır
ALAN.mkdir(parents=True, exist_ok=True)
BIN = ALAN / "bin"
BIN.mkdir(exist_ok=True)
# Wrapper gerçek Python'u çağırır; OpenCode'un kullanıcı ayarına erişmesini önler.
(BIN / "python3").write_text(
    '#!/bin/bash\nexport KOK_CFG="$SOZ_ALAN/olmayan-opencode.json"\n'
    f'exec "{sys.executable}" "$@"\n')
(BIN / "python3").chmod(0o755)
SAHTE = r'''import json, os, pathlib, sys
ad = pathlib.Path(sys.argv[0]).name
a = sys.argv[1:]
p = pathlib.Path(os.environ["SOZ_PROJE"])
mod = os.environ.get("SOZ_MOD", "ok")
hata = "engine failure" if mod == "hata" else "quota"
metin = "SOZLESME_CIKTI"
def yaz(s): print(json.dumps(s, separators=(",", ":")))
def arg(k): return a[a.index(k)+1]
# Yalnız argüman/içerik kaydı; hiçbir gerçek CLI'ya geçiş yoktur.
if ad in ("claude", "opencode", "openclaw", "codex", "asil", "agentapi"):
    with open(os.environ["SOZ_KAYIT"], "a") as f:
        f.write(json.dumps([ad, a]) + "\n")
if ad in ("ssh", "scp", "rsync", "curl", "gh", "open"):
    sys.exit(97)
if ad == "pgrep": print("12345")
elif ad == "ps": print("test-process --csrf_token test-fixture")
elif ad == "lsof": print("h\na b c d e f g h 127.0.0.1:12345")
elif ad == "sqlite3": print("CASCADE_RUN_STATUS_IDLE|0|2")
elif ad == "sleep": pass
elif ad == "osascript": pass
elif ad == "git":
    if "rev-parse" in a: print("fixture-head")
elif ad == "asil":
    pathlib.Path(a[1]).write_text(metin)
    sys.exit(2 if mod == "kota" else 0)
elif ad == "agentapi":
    if a[0] == "new-conversation":
        (p/"prompts/ACTIVE_TURN.md").write_text(metin)
        yaz({"response":{"newConversation":{"conversationId":"soz-fixture"}}})
    else: yaz({})
elif ad == "claude":
    if "--help" in a: print("--effort"); sys.exit(0)
    assert "SOZLESME_GIRDI" in sys.stdin.read()
    assert arg("--output-format") == "json" and arg("--model") == "soz-model"
    yaz({"is_error":mod != "ok", "result":hata if mod != "ok" else metin,
         "usage":{"input_tokens":10,"output_tokens":3}})
elif ad == "opencode":
    assert a[0] == "run" and arg("--dir") == str(p)
    assert arg("--format") == "json" and arg("--model") == "soz-model"
    assert "SOZLESME_GIRDI" in a[-1]
    if mod != "ok": yaz({"type":"error","error":{"data":{"message":hata}}})
    else:
        (p/"prompts/ACTIVE_TURN.md").write_text(metin)
        yaz({"type":"text","text":metin,"part":{"text":metin}})
        yaz({"type":"step_finish","part":{"tokens":{"input":10,"output":3}}})
elif ad == "openclaw":
    assert a[0] == "agent" and "--json" in a and arg("--model") == "soz-model"
    assert "SOZLESME_GIRDI" in pathlib.Path(arg("--message-file")).read_text()
    if "--agent" in a: assert arg("--agent") == "soz-agent"
    if "--session-id" in a: assert arg("--session-id")
    if os.environ["SOZ_RUNNER"] == "openclaw-inceleyici.sh":
        metin += "\n=== DOSYA: prompts/SOZ_F1_Tur02_konu.md ===\nSOZLESME_PROMPT\n=== SON ===\n"
    yaz({"status":"ok" if mod == "ok" else "error", "error":{"message":hata},
         "result":{"payloads":[{"text":metin}],"meta":{"agentMeta":{"usage":{"input":10,"output":3}}}}})
elif ad == "codex":
    assert a[0] == "exec" and arg("-m") == "soz-model" and arg("-C") == str(p)
    assert "SOZLESME_GIRDI" in sys.stdin.read() and "--json" in a and a[-1] == "-"
    if mod != "ok": yaz({"type":"error","message":hata}); sys.exit(1)
    pathlib.Path(arg("-o")).write_text(metin)
    yaz({"type":"turn.completed","usage":{"input_tokens":10,"cached_input_tokens":2,"output_tokens":3}})
'''
for ad in ("claude", "opencode", "openclaw", "codex", "asil", "agentapi", "pgrep", "ps",
           "lsof", "sqlite3", "sleep", "osascript", "git", "ssh", "scp", "rsync", "curl", "gh", "open"):
    p = BIN / ad
    p.write_text(f"#!{sys.executable}\n" + SAHTE)
    p.chmod(0o755)

gec = kal = 0
for runner in sorted((KOK / "runners").glob("*.sh")):
    if runner.name == "codex-ortak.sh":
        continue  # Bağımsız CLI değil; iki Codex deneyi fonksiyonlarını çağırır.
    for mod in (("ok", "hata", "kota") if runner.name in ("openclaw.sh", "openclaw-inceleyici.sh") else ("ok", "kota")):
        if runner.name.startswith("bekle") and mod == "kota": continue
        if runner.name.startswith("antigravity") and mod == "kota": continue
        p = ALAN / (runner.stem + "-" + mod)
        (p / "prompts").mkdir(parents=True, exist_ok=True)
        (p / "reports").mkdir(exist_ok=True)
        (p / "tmp").mkdir(exist_ok=True)
        (p / "prompts/ACTIVE_TURN.md").write_text("eski")
        girdi, cikti = p / "girdi.md", p / "cikti.md"
        girdi.write_text("SOZLESME_GIRDI")
        (p / "YOL_HARITASI.md").write_text("# sözleşme")
        env = {k:v for k,v in os.environ.items() if not k.startswith("TUR_")}
        env.update(PATH=str(BIN) + os.pathsep + os.environ["PATH"], TMPDIR=str(p / "tmp"),
                   SOZ_ALAN=str(ALAN), SOZ_PROJE=str(p), SOZ_MOD=mod,
                   SOZ_RUNNER=runner.name, SOZ_KAYIT=str(p / "cli.jsonl"),
                   TUR_KOK=str(p), TUR_BECERI_KOK=str(KOK), TUR_SKILL=str(KOK),
                   TUR_SSH_HEDEF="soz-hedef", TUR_OPENCLAW_AJAN="soz-agent",
                   TUR_UYGULAYICI_MODEL="soz-model", TUR_INCELEYICI_MODEL="soz-model",
                   TUR_INCELEYICI_MODEL_CLAUDE="soz-model", TUR_INCELEYICI_MODEL_CODEX="soz-model",
                   TUR_ARASTIRMA_MODEL="soz-model", TUR_INCELEYICI_YEDEK="soz-model", TUR_CLAUDE_BIN=str(BIN / "claude"),
                   TUR_CODEX_BIN=str(BIN / "codex"), TUR_AGENTAPI=str(BIN / "agentapi"),
                   TUR_ANTIGRAVITY_PROJE="soz-proje", TUR_INCELEYICI_ASIL_RUNNER=str(BIN / "asil"),
                   TUR_YOL_HARITASI=str(p / "YOL_HARITASI.md"))
        bekle = runner.name.startswith("bekle")
        if bekle: (p / ".tur-DUR").touch()
        beklenen = 4 if bekle else (2 if mod == "kota" else (3 if mod == "hata" else 0))
        try:
            r = subprocess.run(["bash", str(runner), str(girdi), str(cikti)], cwd=p,
                               env=env, text=True, capture_output=True, timeout=15)
            dogru = r.returncode == beklenen
            if beklenen == 0:
                dogru &= cikti.is_file() and bool(cikti.read_text().strip())
                if runner.name.startswith("antigravity"):
                    dogru &= "ACTIVE_TURN değişti mi: evet" in cikti.read_text()
                else: dogru &= "SOZLESME_CIKTI" in cikti.read_text()
            if not bekle:
                kayit = [json.loads(s) for s in (p / "cli.jsonl").read_text().splitlines()]
                dogru &= bool(kayit)
                if runner.name == "muhur-kapili-inceleyici.sh":
                    dogru &= kayit[0] == ["asil", [str(girdi), str(cikti)]]
            if not dogru: raise AssertionError(f"rc={r.returncode}, beklenen={beklenen}\n{r.stderr[-700:]}")
            gec += 1
            print(f"  ✓ {runner.name} {mod} (rc={beklenen})")
        except (AssertionError, OSError, subprocess.TimeoutExpired) as e:
            kal += 1
            print(f"  ✗ {runner.name} {mod}: {e}")
print(f"RUNNER SONUÇ: {gec} geçti · {kal} kaldı (codex-ortak: iki Codex üzerinden)")
sys.exit(bool(kal))
