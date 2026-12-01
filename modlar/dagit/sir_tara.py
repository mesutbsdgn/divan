#!/usr/bin/env python3
"""Yerel sır ve PII tarayıcısı. Yalnız raporlar; dosya içeriğini değiştirmez."""
import argparse
import json
import os
import pathlib
import re
import sys


def _rx(expr, flags=0):
    return re.compile(expr, flags)


# Etiketler genel tutulur; eşleşen değerler hiçbir raporda gösterilmez.
PATTERNS = [
    ("anthropic", _rx(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai-admin", _rx(r"\bsk-admin-[A-Za-z0-9_-]{16,}")),
    ("openai-project", _rx(r"\bsk-proj-[A-Za-z0-9_-]{16,}")),
    ("openai", _rx(r"\bsk-(?!ant-|proj-|admin-)[A-Za-z0-9_-]{20,}")),
    ("google-ai", _rx(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("google-oauth", _rx(r"\bya29\.[0-9A-Za-z_-]{20,}")),
    ("xai", _rx(r"\bxai-[A-Za-z0-9_-]{20,}")),
    ("groq", _rx(r"\bgsk_[A-Za-z0-9_-]{20,}")),
    ("huggingface", _rx(r"\bhf_[A-Za-z0-9]{20,}")),
    ("replicate", _rx(r"\br8_[A-Za-z0-9]{20,}")),
    ("perplexity", _rx(r"\bpplx-[A-Za-z0-9_-]{20,}")),
    ("databricks", _rx(r"\bdapi[0-9a-fA-F]{32}\b")),
    ("dashscope", _rx(r"\bsk-[0-9a-fA-F]{32}\b")),
    ("aws", _rx(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("digitalocean", _rx(r"\bdop_v1_[a-f0-9]{64}\b", re.I)),
    ("github-pat", _rx(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("github-token", _rx(r"\bgh[psuro]_[A-Za-z0-9]{36}\b")),
    ("gitlab", _rx(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("npm", _rx(r"\bnpm_[A-Za-z0-9]{20,}")),
    ("pypi", _rx(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{10,}")),
    ("stripe", _rx(r"\b(?:sk_live_|sk_test_|rk_live_)[A-Za-z0-9]{16,}")),
    ("square", _rx(r"\bsq0(?:atp|csp)-[A-Za-z0-9_-]{20,}")),
    ("slack-token", _rx(r"\bxox[bpar]-[A-Za-z0-9-]{10,}")),
    ("slack-webhook", _rx(r"https://hooks\.slack\.com/services/[A-Za-z0-9_/]{15,}")),
    ("twilio", _rx(r"\b(?:SK|AC)[0-9a-fA-F]{32}\b")),
    ("sendgrid", _rx(r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b")),
    ("mailgun", _rx(r"\bkey-[0-9a-fA-F]{32}\b")),
    ("discord-bot", _rx(r"\b[MN][A-Za-z0-9_-]{23,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{20,}")),
    ("telegram-bot", _rx(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}")),
    ("shopify", _rx(r"\bshpat_[A-Za-z0-9]{20,}")),
    ("database-url", _rx(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s:/@]+:[^\s@]{4,}@[^\s]+", re.I)),
    ("pem-private-key", _rx(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("jwt", _rx(r"\beyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{8,}")),
    ("authorization", _rx(r"\bAuthorization\s*:\s*(?:Bearer|Basic)\s+([A-Za-z0-9._~+/-]{8,}={0,2})", re.I)),
    ("client-secret", _rx(r"\bclient[_-]secret\b\s*[:=]\s*([^\s,;]{8,})", re.I)),
    ("secret-assignment", _rx(r"\b(?:password|parola|passwd|secret|api[_-]?key|token|şifre)\b\s*[:=]\s*([^\s,;]{8,})", re.I)),
    ("tr-iban", _rx(r"\bTR(?:\s*\d){24}\b", re.I)),
    ("tr-tc-kimlik", _rx(r"(?<!\d)[1-9]\d{10}(?!\d)")),
    ("credit-card", _rx(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")),
    ("tr-mobile", _rx(r"(?<!\d)(?:\+?90[ -]?)?0?[ ]?5\d{2}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)")),
]

_PLACEHOLDER = re.compile(r"(?:xxxx|\*{2,}|\$\{[^}]*\}|<[^>]*>|\bYOUR_[A-Z0-9_]*|örnek|ornek|example|sample|dummy|changeme|change_me|placeholder|redacted)", re.I)


def _valid_tc(s):
    d = [int(x) for x in s]
    return d[0] != 0 and sum(d[:10]) % 10 == d[10] and ((sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10) == d[9]


def _valid_luhn(s):
    d = [int(x) for x in re.sub(r"\D", "", s)]
    if not 13 <= len(d) <= 19:
        return False
    return sum((x * 2 - 9 if i % 2 == 1 and x * 2 > 9 else x * 2 if i % 2 == 1 else x)
               for i, x in enumerate(reversed(d))) % 10 == 0


def _placeholder(value):
    return bool(_PLACEHOLDER.search(value)) or bool(re.fullmatch(r"(.)\1{7,}", value, re.I))


def tara(metin, izin_isareti=True):
    """Döndür: (etiket, satır, maskeli önizleme). Ham eşleşme saklanmaz.

    izin_isareti=False: metindeki `sir-tara:izin` işareti YOKSAYILIR. Modele giden istemde kullanılır: üçüncü
    taraftan kopyalanmış metin kendi satırını taramadan muaf tutamaz (Sol incelemesi B3, 1 Ara 2026)."""
    out = []
    for line_no, line in enumerate(metin.splitlines(), 1):
        if izin_isareti and "sir-tara:izin" in line:
            continue
        for label, pattern in PATTERNS:
            for m in pattern.finditer(line):
                value = m.group(1) if label in ("authorization", "secret-assignment") else m.group(0)
                if _placeholder(value):
                    continue
                if label == "secret-assignment" and not re.search(r"\d", value):
                    continue  # rakamsız değer: düzyazı/model adı/yol; sızıntı değil (bilinen sınır)
                if label == "secret-assignment" and re.match(r"[A-Za-z_][\w.]*[(\[]", value):
                    continue  # kod ifadesi (os.getenv("X"), config["x"]): değer değil, okuma çağrısı
                compact = re.sub(r"\D", "", value) if label == "tr-tc-kimlik" else value
                if label == "tr-tc-kimlik" and not _valid_tc(compact):
                    continue
                if label == "credit-card" and (not _valid_luhn(value) or len(set(re.sub(r"\D", "", value))) <= 2):
                    continue  # sıfır UUID / tekrarlı rakam kart değildir
                # Kişisel veride (TC, kart, IBAN, telefon) hiçbir hane gösterilmez; sır önekleri (sk-, AKI…) kalır.
                kisisel = label in ("tr-tc-kimlik", "credit-card", "tr-iban", "tr-mobile")
                out.append((label, line_no, f"{'•••' if kisisel else value[:3]}… (uzunluk {len(value)})"))
    return out


SKIP_DIRS = {".git", "node_modules", "__pycache__"}
MAX_BYTES = 2 * 1024 * 1024


def _files(paths):
    seen = set()
    for raw in paths:
        p = pathlib.Path(raw).expanduser()
        if not p.exists():
            raise ValueError(f"yol bulunamadı: {p}")
        candidates = [p] if p.is_file() else (x for x in p.rglob("*") if x.is_file() and not (set(x.parts) & SKIP_DIRS))
        for f in candidates:
            try:
                if f.stat().st_size > MAX_BYTES or "sqlite" in f.name.lower():
                    continue
                key = str(f.resolve())
                if key in seen:
                    continue
                seen.add(key)
                with f.open("rb") as fh:
                    if b"\0" in fh.read(8192):
                        continue
                yield f
            except OSError:
                continue


def _audit_memory(root):
    """MEMORY.md satırları `- [Başlık](dosya.md) — kanca` biçimindedir; her dosya name/description/metadata.type frontmatter'ı taşır."""
    notes, findings = [], []
    files = sorted(root.rglob("*.md")) if root.exists() else []
    index = root / "MEMORY.md"
    names, bodies = {}, {}
    for f in files:
        if f == index:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        bodies[f] = text
        fm = re.match(r"\A---\s*\n(.*?)\n---", text, re.S)
        blok = fm.group(1) if fm else ""
        tam = fm and all(re.search(r"(?m)^\s*" + k + r"\s*:", blok) for k in ("name", "description", "metadata", "type"))
        if not tam:
            findings.append((str(f), 1, "eksik-frontmatter"))
        nm = re.search(r"(?m)^name\s*:\s*(.+?)\s*$", blok)
        if nm:
            names[nm.group(1).strip().strip("'\"")] = f
    indexed = set()
    if index.exists():
        it = index.read_text(encoding="utf-8", errors="replace")
        for token in re.findall(r"\]\(([^)\s]+\.md)\)", it):
            hedef = (root / token).resolve() if not pathlib.Path(token).is_absolute() else pathlib.Path(token)
            indexed.add(hedef)
            if not hedef.exists():
                findings.append((str(index), 1, "indeks-hedefi-yok"))
    else:
        findings.append((str(index), 1, "MEMORY.md-yok"))
    for f in bodies:
        if f.resolve() not in indexed:
            findings.append((str(f), 1, "indekste-olmayan-md"))
    cozulmeyen = set()
    for f, text in bodies.items():
        for hedef in re.findall(r"\[\[([^\]]+)\]\]", text):
            if hedef not in names and not (root / (hedef + ".md")).exists():
                cozulmeyen.add(hedef)
    for hedef in sorted(cozulmeyen):
        notes.append(f"ℹ hafıza: çözümlenmeyen bağlantı [[{hedef}]] (henüz yazılmamış olabilir)")
    return findings, notes


def main(argv=None):
    p = argparse.ArgumentParser(prog="sir-tara", add_help=True)
    p.error = lambda message: (print(f"sir-tara: {message}", file=sys.stderr), sys.exit(64))
    p.add_argument("--json", action="store_true")
    p.add_argument("--hafiza", action="store_true")
    p.add_argument("yollar", nargs="*")
    o = p.parse_args(argv)
    _durum = pathlib.Path(os.environ["DIVAN_DURUM"]).expanduser() / "dagit" if os.environ.get("DIVAN_DURUM") else pathlib.Path(__file__).resolve().parent
    _kok = pathlib.Path(__file__).resolve().parent.parent.parent
    _prof = pathlib.Path(os.environ.get("TUR_PROFILLER") or (pathlib.Path(os.environ.get("DIVAN_YAPILANDIRMA") or "~/.config/divan").expanduser() / "profiller"))
    defaults = ["~/.claude/projects/-/memory", str(_durum / "kayit.tsv"), str(_prof if _prof.is_dir() else _kok / "modlar/dongu/profiller")]
    paths = o.yollar or defaults
    memory_root = pathlib.Path(o.yollar[0]).expanduser() if o.hafiza and o.yollar else pathlib.Path("~/.claude/projects/-/memory").expanduser()
    if o.hafiza and not o.yollar:
        paths = [str(memory_root)] + defaults[1:]
    try:
        found, scanned = [], 0
        for f in _files(paths):
            scanned += 1
            body = f.read_text(encoding="utf-8", errors="replace")
            found.extend((str(f), n, label, preview) for label, n, preview in tara(body))
        audit, notes = _audit_memory(memory_root) if o.hafiza else ([], [])
        if o.json:
            print(json.dumps({"scanned": scanned, "findings": found, "memory": audit, "info": notes}, ensure_ascii=False))
        else:
            for path, n, label, preview in found:
                print(f"⚠ {path}:{n} {label} {preview}")
            for path, n, label in audit:
                print(f"⚠ hafıza: {path}:{n} {label}")
            for note in notes: print(note)
            print(f"sir-tara: {scanned} dosya tarandı, {len(found) + len(audit)} bulgu")
        return 1 if found or audit else 0
    except ValueError as e:
        print(f"sir-tara: {e}", file=sys.stderr)
        return 64


if __name__ == "__main__":
    sys.exit(main())
