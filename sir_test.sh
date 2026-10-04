#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 - <<'PY'
import contextlib, io, json, os, pathlib, subprocess, sys, tempfile
import sir_tara
import dagit_yardim

# Sahte değerlerin hiçbiri dosya kaynağına bütün halde yazılmaz.
gh = "gh" + "p_" + "A" * 36
anthropic = "sk-" + "ant-" + "B" * 24
aws = "AKIA" + "A" * 16
google = "AIza" + "C" * 35
groq = "gsk_" + "D" * 24
hf = "hf_" + "E" * 24
rep = "r8_" + "F" * 24
perp = "pplx-" + "G" * 24
dbx = "dapi" + "a" * 32
gitlab = "glpat-" + "H" * 24
npm = "npm_" + "I" * 24
stripe = "sk_live_" + "J" * 20
slack = "xoxb-" + "K" * 16
twilio = "SK" + "b" * 32
mailgun = "key-" + "c" * 32
shopify = "shpat_" + "L" * 24
valid_tc = "10000000146"  # sir-tara:izin
invalid_tc = valid_tc[:-1] + str((int(valid_tc[-1]) + 1) % 10)
valid_card = "4012888888881881"  # sir-tara:izin
invalid_card = valid_card[:-1] + "2"
values = [gh, anthropic, aws, google, groq, hf, rep, perp, dbx, gitlab, npm, stripe, slack, twilio, mailgun, shopify]
text = "\n".join(values + [valid_tc, invalid_tc, valid_card, invalid_card,
    "password=changeme", "sk-" + "x" * 24, "ghp_" + "Z" * 36 + " sir-tara:izin"])
findings = sir_tara.tara(text)
labels = {x[0] for x in findings}
assert len(labels) >= 15, len(labels)
assert sum(1 for x in findings if x[0] == "tr-tc-kimlik") == 1
assert sum(1 for x in findings if x[0] == "credit-card") == 1
assert all("changeme" not in x[2] and "xxxxxxxx" not in x[2] for x in findings)
assert all(x[1] != 23 for x in findings)

with tempfile.TemporaryDirectory() as td:
    target = pathlib.Path(td) / "input.txt"
    target.write_text(gh + "\n", encoding="utf-8")
    proc = subprocess.run([sys.executable, "sir_tara.py", str(target)], capture_output=True, text=True)
    assert proc.returncode == 1
    emitted = proc.stdout + proc.stderr
    for secret in values:
        for i in range(max(0, len(secret) - 7)):
            assert secret[i:i+8] not in emitted, "raw secret fragment leaked"

    # Sessiz istem kontrolünde uyarı eşiği, gizli bulguyla atlanır.
    prompt = pathlib.Path(td) / "prompt.txt"
    prompt.write_text("Çıktı oluştur. Yalnızca bu işlemi yap. Dosya: output.txt\n" + gh, encoding="utf-8")
    cap = io.StringIO()
    with contextlib.redirect_stderr(cap), contextlib.redirect_stdout(io.StringIO()):
        dagit_yardim.istem_kontrol([str(prompt), "oto", "--sessiz"])
    msg = cap.getvalue()
    assert "github-token" in msg and gh not in msg

    # Hafıza denetimi: indeksin işaret ettiği eksik hedef, orphan ve frontmatter.
    mem = pathlib.Path(td) / "memory"
    mem.mkdir()
    iyi = "---\nname: iyi\ndescription: tamam\nmetadata:\n  type: user\n---\n\nGövde [[iyi]] ve [[henuz-yok]].\n"
    (mem / "MEMORY.md").write_text("- [İyi](iyi.md) — kanca\n- [Kayıp](gone.md) — yok\n", encoding="utf-8")
    (mem / "iyi.md").write_text(iyi, encoding="utf-8")
    (mem / "orphan.md").write_text("plain text\n", encoding="utf-8")
    audit, notlar = sir_tara._audit_memory(mem)
    tags = {x[2] for x in audit}
    assert {"indeks-hedefi-yok", "indekste-olmayan-md", "eksik-frontmatter"} <= tags
    assert not any("iyi.md" in x[0] for x in audit), "iyi dosya temiz olmalı"
    assert any("henuz-yok" in n for n in notlar) and not any("[[iyi]]" in n for n in notlar)
    proc = subprocess.run([sys.executable, "sir_tara.py", "--hafiza", str(mem), "--json"], capture_output=True, text=True)
    assert proc.returncode == 1 and "eksik-frontmatter" in proc.stdout

    # Gerçek varsayılan yollar erişilemiyor veya bulgulu olabilir; yalnız rc ve etiketleri doğrula.
    proc = subprocess.run([sys.executable, "sir_tara.py", "--json"], capture_output=True, text=True)
    assert proc.returncode in (0, 1)
    data = json.loads(proc.stdout)
    assert isinstance(data["scanned"], int) and isinstance(data["findings"], list)

print("sir_test: OK — en az 15 desen, TC/Luhn, placeholder/izin, maskeleme, sessiz entegrasyon, hafıza ve varsayılan yollar")
PY
