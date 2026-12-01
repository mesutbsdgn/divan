"""Divan başlatıcısı ve birleşik yapı testleri (ağ ve jeton kullanmaz)."""
import os, re, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIVAN = str(ROOT / "divan")

def run(*args, exe=DIVAN):
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=60)

def test_version_and_english_alias():
    a, b = run("surum"), run("surum", exe=str(ROOT / "diwan"))
    assert a.returncode == 0 and a.stdout.startswith("divan ")
    assert a.stdout == b.stdout

def test_usage_names_both_languages():
    out = run("yardim").stdout
    assert "Diwan" in out and "route" in out and "loop" in out and "guard" in out

def test_old_names_are_rejected():
    for old in ("dagit.sh", "tur", "tur-baslat", "skill-koru", "yonlendir"):
        r = run(old)
        assert r.returncode == 2 and "kaldırıldı" in r.stderr, old

def test_unknown_mode_fails_with_usage():
    r = run("yok-boyle-mod")
    assert r.returncode == 2 and "bilinmeyen mod" in r.stderr

def test_english_mode_aliases_reach_same_target():
    assert "Kullanım" in (run("route", "--help").stdout + run("route", "--help").stderr)
    assert run("guard").returncode == 0 and "tara" in run("guard").stdout
    assert run("loop", "liste").returncode == 0

def test_koru_rejects_unknown_subcommand():
    r = run("koru", "bilinmeyen")
    assert r.returncode == 2

def test_skill_frontmatter_has_both_names():
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    fm = text.split("---")[1]
    assert re.search(r"(?m)^name: divan$", fm)
    assert "Diwan" in fm and "EN:" in fm

def test_no_leftover_old_paths_in_active_files():
    pat = re.compile(r"skills/(tur|dongu|yonlendir|dagit)(?![\w-])")
    skip = {".git", "arsiv", "yedek", "veri", "__pycache__", ".pytest_cache", ".venv", "reports", "reports-onceki"}
    bad = []
    for d, ds, fs in os.walk(ROOT / "modlar"):
        ds[:] = [x for x in ds if x not in skip]
        for f in fs:
            p = pathlib.Path(d, f)
            try: t = p.read_text(encoding="utf-8")
            except Exception: continue
            if pat.search(t): bad.append(str(p.relative_to(ROOT)))
    assert not bad, bad

def test_routing_rules_json_valid_and_identical_to_cockpitllm_copy():
    """CockpitLLM kuralı: iki kopya BİREBİR aynı kalır (json.dump ile yeniden yazma yok)."""
    import json
    mine = ROOT / "modlar/dagit/references/yonlendirme-kurallari.json"
    json.loads(mine.read_text(encoding="utf-8"))
    app = pathlib.Path.home() / "Documents/projects/TokenSohbet/Resources/Operations/yonlendirme-kurallari.json"
    if not app.exists():
        import pytest; pytest.skip("CockpitLLM deposu bu makinede yok")
    assert app.read_bytes() == mine.read_bytes()
