#!/usr/bin/env python3
"""Adversarial tests for the scope rule; uses isolated real Git repositories."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "tur_kapilari.py"
spec = importlib.util.spec_from_file_location("tur_kapilari", KIT)
tk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tk)

results = []


def report(group, name, ok, note=""):
    results.append((group, name, bool(ok), note))
    print(("✓" if ok else "✗") + " " + group + ": " + name + (" — " + str(note) if note else ""))


def run(*args, cwd, env=None, check=True, input=None):
    e = dict(os.environ)
    e.update({"GIT_AUTHOR_NAME": "luna", "GIT_AUTHOR_EMAIL": "luna@example.invalid",
              "GIT_COMMITTER_NAME": "luna", "GIT_COMMITTER_EMAIL": "luna@example.invalid",
              "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    e.update(env or {})
    p = subprocess.run(args, cwd=cwd, env=e, input=input, text=True, capture_output=True)
    if check and p.returncode:
        raise RuntimeError(f"{args}: {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p


class Repo:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        run("git", "init", "-q", "-b", "main", cwd=self.path)
        run("git", "config", "core.filemode", "true", cwd=self.path)
        self.write("YOL_HARITASI.md", "## [ ] F05 · test\n- dosyalar: a.py\n")
        self.write("a.py", "a=1\n")
        self.write("outside.py", "old=1\n")
        run("git", "add", "-A", cwd=self.path)
        run("git", "commit", "-qm", "base", cwd=self.path)
        self.base = run("git", "rev-parse", "HEAD", cwd=self.path).stdout.strip()

    def write(self, rel, content, binary=False):
        p = self.path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def reset(self):
        run("git", "reset", "--hard", "-q", self.base, cwd=self.path)
        run("git", "clean", "-ffdq", cwd=self.path)

    def commit(self, files=None, message="Tur1: test", allow_empty=False):
        run("git", "add", "-A" if files is None else "--", *(files or []), cwd=self.path)
        args = ["git", "commit", "-qm", message]
        if allow_empty:
            args.insert(2, "--allow-empty")
        run(*args, cwd=self.path)
        return run("git", "rev-parse", "HEAD", cwd=self.path).stdout.strip()

    def gate(self, phase="F05", strict=False, map_env=None, extra_env=None, edit=None, empty=False, config=None):
        self.reset()
        if map_env and "content" in map_env:
            self.write(map_env.get("path", "YOL_HARITASI.md"), map_env["content"],
                       binary=map_env.get("binary", False))
        if edit:
            edit(self)
        self.commit(allow_empty=empty)
        env = {"TUR_FAZ_ID": phase}
        if strict or config is not None:
            cfg = config if config is not None else {"kapsam": {"kati": True}}
            self.write(".tur-kapilar.json", json.dumps(cfg))
            # Config is read from the worktree by tur-sonu, so this file need not be committed.
        if map_env and map_env.get("env"):
            env.update(map_env["env"])
        env.update(extra_env or {})
        return run(sys.executable, str(KIT), "tur-sonu", "--aralik", self.base + "..HEAD",
                   cwd=self.path, env={"TUR_KAPI_KOK": str(self.path), **env}, check=False)


with tempfile.TemporaryDirectory(prefix="luna-kapsam-") as td:
    repo = Repo(Path(td) / "repo")

    # Path spelling and annotations.
    path_content = ("## [ ] F05 · test\n- dosyalar: Paketler/Çiçek Dükkanı/ana.py, "
                    "dizin/[dosya]/ş[ğışöüİ].py, deep/very/deep/tree/a.py\n")
    r = repo.gate(map_env={"content": path_content}, edit=lambda x: [
        x.write("Paketler/Çiçek Dükkanı/ana.py", "x=1\n"),
        x.write("dizin/[dosya]/ş[ğışöüİ].py", "x=1\n"),
        x.write("deep/very/deep/tree/a.py", "x=1\n")])
    report("dosya adları", "boşluk, Türkçe, köşeli parantez ve derin yol eşleşir",
           r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout, r.stdout.strip())
    parens = "## [ ] F05 · test\n- dosyalar: Paketler/ürün (eski)/ana.py (değiştirilir)\n"
    r = repo.gate(map_env={"content": parens}, edit=lambda x: x.write("Paketler/ürün (eski)/ana.py", "x=1\n"))
    report("dosya adları", "yol içi parantez korunur, bilinen sonek açıklaması kalkar",
           r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout, "yalnız tanınan son açıklama ekleri soyulur")

    # Phase identity, ambiguity, repeated and continued file records.
    for phase, doc, expected, desc in [
        ("F5", "## [ ] F05 · test\n- dosyalar: a.py\n", True, "F5 ile F05 sayısal eşleşir"),
        ("f05", "## [ ] F05 · test\n- dosyalar: a.py\n", True, "küçük harf eşleşir"),
        ("F801", "## [ ] F801 · test\n- dosyalar: a.py\n", True, "F801 tam kimliği eşleşir"),
        ("F05 ", "## [ ] F05 · test\n- dosyalar: a.py\n", True, "son boşluk kırpılır"),
        ("—", "## [ ] F05 · test\n- dosyalar: a.py\n", False, "em dash fazı ölçülemez"),
        ("F05", "## [ ] F05 · bir\n- dosyalar: a.py\n## [x] F5 · iki\n- dosyalar: a.py\n", False, "aynı faz iki kezse belirsiz sayılır"),
        ("F05", "## [ ] F05 · test\n- dosyalar: a.py,\n  b.py\n- dosyalar: c.py\n", True, "çok satırlı ve yinelenen dosyalar satırı birleştirilir"),
    ]:
        target = "z.py" if not expected else "a.py"
        extra = {} if phase != "—" else {"TUR_FAZ_ID": "—"}
        r = repo.gate(phase=phase, map_env={"content": doc}, extra_env=extra,
                      edit=lambda x, target=target: x.write(target, "z=1\n"))
        measurable = "kapsam ölçülemedi" in r.stdout if not expected else "kapsam: 0 uyarı" in r.stdout
        report("faz kimliği", desc, measurable and r.returncode == 0)

    # Diff shapes, all evaluated in real git ranges.
    r = repo.gate(strict=True, edit=lambda x: x.path.joinpath("outside.py").unlink())
    report("diff türleri", "silinen dosya kapsam dışı sayılır", r.returncode == 1 and "kapsam dışı: outside.py" in r.stdout)
    def rename(x):
        x.write("outside.py", "a=1\n")
        x.path.joinpath("a.py").unlink()
    r = repo.gate(strict=True, edit=rename)
    report("diff türleri", "yeniden adlandırmada eski ve yeni yol değerlendirilir",
           "kapsam dışı: outside.py" in r.stdout and r.stdout.count("kapsam dışı:") == 1)
    def rename_both_outside(x):
        x.write("renamed.py", "old=1\n")
        x.path.joinpath("outside.py").unlink()
    r = repo.gate(strict=True, map_env={"content": "## [ ] F05 · test\n- dosyalar: a.py\n"},
                  edit=rename_both_outside)
    report("diff türleri", "yeniden adlandırmada iki kapsam dışı yol da görünür",
           "kapsam dışı: outside.py" in r.stdout and "kapsam dışı: renamed.py" in r.stdout
           and r.stdout.count("kapsam dışı:") == 2)
    def chmod(x):
        (x.path / "a.py").chmod(0o755)
    r = repo.gate(strict=True, edit=chmod)
    report("diff türleri", "yalnız mod değişimi kapsamda kalır", r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout)
    r = repo.gate(empty=True, strict=True)
    report("diff türleri", "boş commit temiz kalır", r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout)

    # Merge commit: base..merge range includes files from both branches.
    repo.reset()
    left = repo.commit  # branch base commit setup remains common
    run("git", "checkout", "-qb", "left", cwd=repo.path)
    repo.write("left.py", "left=1\n"); run("git", "add", "-A", cwd=repo.path); run("git", "commit", "-qm", "left", cwd=repo.path)
    left_sha = run("git", "rev-parse", "HEAD", cwd=repo.path).stdout.strip()
    run("git", "checkout", "-q", "main", cwd=repo.path)
    repo.write("right.py", "right=1\n"); run("git", "add", "-A", cwd=repo.path); run("git", "commit", "-qm", "right", cwd=repo.path)
    run("git", "merge", "-qm", "merge", "left", cwd=repo.path)
    merge_out = run(sys.executable, str(KIT), "tur-sonu", "--aralik", repo.base + "..HEAD", cwd=repo.path,
                    env={"TUR_KAPI_KOK": str(repo.path), "TUR_FAZ_ID": "F05"}, check=False)
    report("diff türleri", "merge aralığı iki dalın dosyalarını ölçer",
           "kapsam dışı: left.py" in merge_out.stdout and "kapsam dışı: right.py" in merge_out.stdout)
    # Binary and gitlink entries.
    r = repo.gate(strict=True, edit=lambda x: x.write("blob.bin", b"\x00\xff\x01", binary=True))
    report("diff türleri", "binary dosya adı ölçülür", r.returncode == 1 and "kapsam dışı: blob.bin" in r.stdout)
    # A gitlink entry is enough to exercise diff path handling.
    def add_submodule(x):
        sub = x.path / "vendor" / "mod"
        sub.mkdir(parents=True)
        run("git", "init", "-q", sub, cwd=x.path)
        (sub / "sub.txt").write_text("module\n")
        run("git", "-C", str(sub), "add", "sub.txt", cwd=x.path)
        run("git", "-C", str(sub), "commit", "-qm", "submodule", cwd=x.path)
        run("git", "add", "vendor/mod", cwd=x.path, check=False)
        if not (x.path / ".gitmodules").exists():
            # Turn a nested repository into a gitlink entry, as produced by a submodule checkout.
            sha = run("git", "-C", str(sub), "rev-parse", "HEAD", cwd=x.path).stdout.strip()
            run("git", "update-index", "--add", "--cacheinfo", "160000," + sha + ",vendor/mod", cwd=x.path)
    r = repo.gate(strict=True, edit=add_submodule)
    report("diff türleri", "submodule yolu ölçülür", r.returncode == 1 and "kapsam dışı: vendor/mod" in r.stdout)

    # Glob semantics and user permissions.
    for pattern, path, allowed in [("src/", "src/x.py", True), ("src", "src/x.py", True),
                                   ("*.py", "pkg/x.py", True), ("**/*.md", "README.md", True),
                                   ("tests/**", "tests/unit/x.py", True),
                                   ("/abs/a.py", "abs/a.py", False), ("./a.py", "a.py", True)]:
        doc = "## [ ] F05 · test\n- dosyalar: " + pattern + "\n"
        r = repo.gate(strict=True, map_env={"content": doc},
                      edit=lambda x, path=path: x.write(path, "x=1\n"))
        report("desenler", pattern + " → " + path,
               (r.returncode == (0 if allowed else 1)) and
               (("kapsam dışı:" not in r.stdout) if allowed else ("kapsam dışı:" in r.stdout)), r.stdout.strip())
    # comma and semicolon are explicit separators; spaces in paths stay intact.
    doc = "## [ ] F05 · test\n- dosyalar: a.py,b.py; Paketler/Çiçek Dükkanı/x.py\n"
    r = repo.gate(map_env={"content": doc}, edit=lambda x: [x.write("b.py", "x=1\n"),
                  x.write("Paketler/Çiçek Dükkanı/x.py", "x=1\n")])
    report("desenler", "virgül/noktalı virgül ayırır, boşluk yolun parçası kalır",
           r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout)
    doc = "## [ ] F05 · test\n- dosyalar: a.py b.py\n"
    r = repo.gate(map_env={"content": doc}, edit=lambda x: x.write("b.py", "b=1\n"))
    report("desenler", "virgülsüz boşlukla ayrılmış dosyalar iki girdi olur",
           r.returncode == 0 and "kapsam: 0 uyarı" in r.stdout)
    r = repo.gate(strict=True, edit=lambda x: x.write("b.py", "x=1\n"),
                  extra_env={"DUMMY": ""})
    # Verify configuring izinli replaces, rather than appends to, the defaults.
    cfg = {"kapsam": {"kati": True, "izinli": ["only/" ]}}
    repo.write(".tur-kapilar.json", json.dumps(cfg))
    r = repo.gate(strict=True, config=cfg, edit=lambda x: x.write("reports/x.md", "x\n"))
    report("ayar", "kullanıcı izinli listesi varsayılanı tamamen değiştirir",
           r.returncode == 1 and "kapsam dışı: reports/x.md" in r.stdout)

    r = repo.gate(edit=lambda x: x.write("b.py", "x=1\n"), extra_env={})
    repo.write(".tur-kapilar.json", json.dumps({"kapsam": {"etkin": False}}))
    r = run(sys.executable, str(KIT), "tur-sonu", "--aralik", repo.base + "..HEAD", cwd=repo.path,
            env={"TUR_KAPI_KOK": str(repo.path), "TUR_FAZ_ID": "F05"}, check=False)
    report("ayar", "etkin=false hükmü kapatır", r.returncode == 0 and "kapsam:" not in r.stdout)
    repo.reset(); repo.write("b.py", "x=1\n"); repo.commit()
    repo.write(".tur-kapilar.json", json.dumps({"kapsam": {"kati": True}}))
    r = run(sys.executable, str(KIT), "tur-sonu", "--aralik", repo.base + "..HEAD", cwd=repo.path,
            env={"TUR_KAPI_KOK": str(repo.path), "TUR_FAZ_ID": "F05"}, check=False)
    report("ayar", "kati=true dosya başına bulgu üretir", r.returncode == 1 and r.stdout.count("kapsam dışı:") == 1)
    repo.write(".tur-kapilar.json", "{")
    r = run(sys.executable, str(KIT), "tur-sonu", "--aralik", repo.base + "..HEAD", cwd=repo.path,
            env={"TUR_KAPI_KOK": str(repo.path), "TUR_FAZ_ID": "F05"}, check=False)
    report("ayar", "bozuk JSON ölçüm hatasıyla çıkar, traceback vermez",
           r.returncode == 2 and "Traceback" not in r.stdout + r.stderr)
    repo.write(".tur-kapilar.json", '{"kapsam": true}')
    r = run(sys.executable, str(KIT), "tur-sonu", "--aralik", repo.base + "..HEAD", cwd=repo.path,
            env={"TUR_KAPI_KOK": str(repo.path), "TUR_FAZ_ID": "F05"}, check=False)
    report("ayar", "kapsam=true çökmez ve ölçülememeyi bildirir",
           r.returncode == 0 and "kapsam ayarı nesne değil" in r.stdout)

    # Environment paths, BOM, CRLF, huge file and inaccessible reads.
    rel_map = "local/map.md"
    map_doc = "## [ ] F05 · test\n- dosyalar: a.py\n"
    r = repo.gate(edit=lambda x: x.write("b.py", "x=1\n"), map_env={"content": map_doc,
                   "path": rel_map, "env": {"TUR_YOL_HARITASI": rel_map}})
    report("ortam", "göreli TUR_YOL_HARITASI repo köküne göre çözülür",
           "kapsam dışı: b.py" in r.stdout)
    r = repo.gate(edit=lambda x: x.write("b.py", "x=1\n"), map_env={"content": map_doc,
                   "env": {"TUR_YOL_HARITASI": "missing.md"}})
    report("ortam", "var olmayan defter ölçülemedi der", "kapsam ölçülemedi: defter yok" in r.stdout and r.returncode == 0)
    # Force read failure in-process; chmod is ineffective when running as root.
    # 5 MB defter bounded enough, first matched phase remains at top.
    huge = map_doc + "\n" + ("# filler\n" * (5 * 1024 * 1024 // 9))
    t0 = time.monotonic()
    r = repo.gate(edit=lambda x: x.write("b.py", "x=1\n"), map_env={"content": huge, "path": "big.md",
                   "env": {"TUR_YOL_HARITASI": "big.md"}})
    elapsed = time.monotonic() - t0
    report("ortam", "5 MB defter <2 sn içinde okunur", elapsed < 2 and "kapsam dışı: b.py" in r.stdout,
           f"{elapsed:.3f}s")
    for label, raw in [("UTF-8 BOM", b"\xef\xbb\xbf" + "## [ ] F05 · test\n- dosyalar: a.py\n".encode()),
                       ("CRLF", "## [ ] F05 · test\r\n- dosyalar: a.py\r\n".encode())]:
        r = repo.gate(edit=lambda x: x.write("b.py", "x=1\n"), map_env={"content": raw,
                       "binary": label == "UTF-8 BOM", "path": "enc.md",
                       "env": {"TUR_YOL_HARITASI": "enc.md"}})
        report("ortam", label + " defteri okunur", "kapsam dışı: b.py" in r.stdout)

    # Directly exercise true read exception through the imported function.
    repo.reset(); repo.write(".tur-kapilar.json", "{}"); repo.write("unreadable.md", "x")
    tk.KOK = repo.path
    old_read = Path.read_text
    def throwing(self, *a, **kw):
        if self.name == "unreadable.md":
            raise PermissionError("simulated")
        return old_read(self, *a, **kw)
    Path.read_text = throwing
    from unittest.mock import patch
    try:
        with patch.dict(os.environ, {"TUR_FAZ_ID": "F05", "TUR_YOL_HARITASI": "unreadable.md"}):
            import contextlib, io
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                val = tk.kapsam_olc({"kapsam": {"etkin": True}}, ["b.py"])
        report("ortam", "okunamayan defter güvenli biçimde ölçülemez", val == 0 and "PermissionError" in out.getvalue())
    finally:
        Path.read_text = old_read

    # All 4 real maps, all phase headings: parser must not throw.
    counts = []
    # real/ klasörü yoksa gerçek projelerin defterleri (varsa) kullanılır; hiç yoksa bu denetim atlanır.
    gercek = sorted((ROOT / "real").glob("*.md")) or sorted(Path(os.environ["DIVAN_GERCEK_YOL_HARITALARI"]).glob("*/YOL_HARITASI.md")) if os.environ.get("DIVAN_GERCEK_YOL_HARITALARI") else []
    for p in gercek:
        doc = p.read_text(encoding="utf-8-sig")
        phase_ids = []
        for line in doc.splitlines():
            m = tk._FAZ_BASLIK.match(line)
            if m:
                phase_ids.append(m.group(1))
        readable = sum(tk.faz_dosyalari(doc, phase)[0] is not None for phase in phase_ids)
        counts.append((p.name, len(phase_ids), readable))
    report("gerçek defterler", "bulunan tüm defterlerde fazlar çökmeksizin taranır",
           (not counts) or all(n >= 0 for _, n, _ in counts), repr(counts))

    # Soft mode must never make scope findings fatal; strict counts exactly distinct outside paths.
    r = repo.gate(strict=False, map_env={"content": map_doc},
                  edit=lambda x: [x.write("b.py", "x=1\n"), x.write("c.py", "x=2\n")])
    report("çıkış kodu", "kati=false uyarıları çıkışı 1 yapmaz", r.returncode == 0 and "kapsam: 2 uyarı" in r.stdout)
    r = repo.gate(strict=True, map_env={"content": map_doc},
                  edit=lambda x: [x.write("b.py", "x=1\n"), x.write("c.py", "x=2\n")])
    report("çıkış kodu", "kati=true bulgu sayısı kapsam dışı yol sayısıdır",
           r.returncode == 1 and r.stdout.count("kapsam dışı:") == 2)

failures = [r for r in results if not r[2]]
print(f"\nLUNA TEST: {len(results) - len(failures)}/{len(results)}")
if failures:
    print("BAŞARISIZ:", failures)
sys.exit(1 if failures else 0)
