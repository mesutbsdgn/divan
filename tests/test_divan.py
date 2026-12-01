"""Divan başlatıcısı ve Python arka ucu testleri (ağ ve jeton kullanmaz; durum geçici klasörlere yazılır)."""
import json, os, pathlib, re, shutil, subprocess, sys, time
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIVAN = str(ROOT / "divan")
LIB = str(ROOT / "lib" / "divan.py")


@pytest.fixture
def ort(tmp_path):
    """Yalıtılmış ortam: durum/yapılandırma geçici, HOME geçici (gerçek ajan klasörlerine dokunulmaz)."""
    e = dict(os.environ)
    e.update({"HOME": str(tmp_path / "home"), "DIVAN_DURUM": str(tmp_path / "durum"),
              "DIVAN_YAPILANDIRMA": str(tmp_path / "yap"), "DIVAN_GUNCELLEME_KONTROL": "0"})
    for k in ("TUR_PROFILLER", "DAGIT_ICERIK", "DIVAN_ROOT"):
        e.pop(k, None)
    (tmp_path / "home").mkdir()
    return e


def run(*args, ort=None, exe=DIVAN, cwd=None, timeout=90, input=None):
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, env=ort, cwd=cwd, input=input)


def py(*args, ort=None, kok=None, timeout=60):
    e = dict(ort or os.environ)
    if kok:
        e["DIVAN_ROOT"] = str(kok)
    return subprocess.run([sys.executable, LIB, *args], capture_output=True, text=True, timeout=timeout, env=e)


# ---------------- başlatıcı ----------------
def test_version_and_english_alias(ort):
    a, b = run("surum", ort=ort), run("surum", ort=ort, exe=str(ROOT / "diwan"))
    assert a.returncode == 0 and a.stdout.startswith("divan ") and a.stdout == b.stdout
    assert a.stdout.strip().split()[1] == (ROOT / "VERSION").read_text().strip()


def test_usage_names_both_languages_and_security(ort):
    out = run("yardim", ort=ort).stdout
    for s in ("Diwan", "route", "loop", "guard", "doktor", "isler", "guncelle", "askeri", "Claude, GPT ya da Gemini"):
        assert s in out, s


@pytest.mark.parametrize("old", ["dagit.sh", "tur", "tur-baslat", "tur-doktor", "skill-koru", "yonlendir"])
def test_old_names_are_rejected(ort, old):
    r = run(old, ort=ort)
    assert r.returncode == 2 and "kaldırıldı" in r.stderr


def test_unknown_mode_fails_with_usage(ort):
    r = run("yok-boyle-mod", ort=ort)
    assert r.returncode == 2 and "bilinmeyen mod" in r.stderr


def test_help_goes_to_stdout_with_rc0(ort):
    for args in (("dagit", "--help"), ("route", "--help"), ("dagit",), ("koru", "--help"), ("guard",), ("dongu", "--help")):
        r = run(*args, ort=ort)
        assert r.returncode == 0 and r.stdout.strip(), args
    assert "Çıkış:" in run("dagit", "--help", ort=ort).stdout
    assert "tara" in run("koru", "--help", ort=ort).stdout


def test_english_aliases_reach_same_targets(ort):
    assert run("loop", "list", ort=ort).returncode == 0
    assert "Tanımlı profiller" in run("loop", "list", ort=ort).stdout
    assert "Diwan" in run(ort=ort, exe=str(ROOT / "diwan")).stdout


def test_works_with_cdpath_and_symlink(ort, tmp_path):
    e = dict(ort, CDPATH=f"{tmp_path}:/tmp:/private")
    assert run("surum", ort=e, cwd="/tmp").stdout.startswith("divan ")
    link = tmp_path / "bin" / "divan"
    link.parent.mkdir()
    os.symlink(DIVAN, link)
    r = run("yollar", ort=ort, exe=str(link))
    assert r.returncode == 0 and str(ROOT) in r.stdout


def test_state_is_not_written_into_code_dir(ort):
    before = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    run("dagit", "kod", "-d", "/tmp", "Birlik komutanı harekât emri talimname özeti; yalnız madde işaretiyle yaz, dosyaya dokunma.", ort=ort)
    after = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert before == after, "çalışma durumu kod klasörüne yazıldı"
    assert pathlib.Path(ort["DIVAN_DURUM"], "isler").is_dir()


# ---------------- koru ----------------
def test_koru_tek_requires_a_path(ort):
    r = run("koru", "tek", ort=ort)
    assert r.returncode == 64 and "kullanım" in r.stderr


def test_koru_unknown_subcommand(ort):
    assert run("koru", "bilinmeyen", ort=ort).returncode == 64


def test_koru_relative_paths_resolve_against_callers_cwd(ort, tmp_path):
    """Sol/Opus/Neon bulgusu: scan.sh önce cd yapıp göreli yolları kaybediyordu."""
    kopya = tmp_path / "koru"
    shutil.copytree(ROOT / "modlar/koru", kopya, ignore=shutil.ignore_patterns(".venv", "reports", "tests"))
    (kopya / ".venv/bin").mkdir(parents=True)
    sahte = kopya / ".venv/bin/skillspector"
    sahte.write_text("#!/bin/sh\nout=''; while [ $# -gt 0 ]; do [ \"$1\" = --output ] && out=\"$2\"; shift; done; echo '{\"issues\":[]}' > \"$out\"\n")
    sahte.chmod(0o755)
    os.symlink(sys.executable, kopya / ".venv/bin/python")
    cwd = tmp_path / "calisma"
    (cwd / "benim-skill").mkdir(parents=True)
    r = subprocess.run(["bash", str(kopya / "scan.sh"), "benim-skill"], capture_output=True, text=True, cwd=cwd, env=ort, timeout=60)
    assert "ATLANDI" not in r.stderr, r.stderr
    assert "Taranacak benzersiz dizin: 1" in r.stdout
    assert "Tamamlanan: 1/1" in r.stdout, r.stdout + r.stderr   # tarama gerçekten bitti (yalnız başlamadı)
    assert (pathlib.Path(ort["DIVAN_DURUM"]) / "koru" / "reports").is_dir(), "raporlar durum klasörüne yazılmalı"
    assert not (kopya / "reports").exists()


# ---------------- iş takibi ----------------
def _son_is(ort):
    d = pathlib.Path(ort["DIVAN_DURUM"]) / "isler"
    return json.loads(sorted(d.glob("*.json"))[-1].read_text())


def test_job_is_recorded_with_reason_and_prompt_is_not_stored(ort):
    istem = "Birlik komutanı harekât emri talimname özeti; yalnız madde işaretiyle yaz, dosyaya dokunma. GIZLI-ISTEM-METNI"
    r = run("dagit", "kod", "-d", "/tmp", istem, ort=ort)
    assert r.returncode == 67
    j = _son_is(ort)
    assert j["durum"] == "hata" and j["rc"] == 67 and "askeri" in j["neden"]
    assert "GIZLI-ISTEM-METNI" not in json.dumps(j, ensure_ascii=False), "istem metni iş kaydına yazılmamalı"
    out = run("isler", ort=ort).stdout
    assert j["id"] in out and "hata" in out


def test_bekle_returns_the_jobs_rc_and_izle_prints_transition(ort):
    run("dagit", "kod", "-d", "/tmp", "Birlik komutanı harekât emri talimname özeti; yalnız madde işaretiyle yaz, dosyaya dokunma.", ort=ort)
    j = _son_is(ort)
    assert run("bekle", j["id"], ort=ort).returncode == 67
    r = run("izle", j["id"], ort=ort)
    assert r.returncode == 67 and "hata" in r.stdout
    assert run("bekle", "yok-boyle-bir-is", ort=ort).returncode == 125


def test_dropped_job_is_detected(ort):
    d = pathlib.Path(ort["DIVAN_DURUM"]) / "isler"
    d.mkdir(parents=True)
    # süreç numaraları var olmayan, bitiş kaydı olmayan iş = düşmüş
    (d / "20260101-000000-dead.json").write_text(json.dumps(
        {"id": "20260101-000000-dead", "mod": "dagit", "ozet": "codex", "baslangic": time.time() - 100,
         "durum": "calisiyor", "sarmal_pid": 999999, "pid": 999998}))
    out = run("isler", ort=ort).stdout
    assert "dustu" in out and "⚠" in out
    r = run("bekle", "20260101-000000-dead", "--sure", "5", ort=ort)
    assert r.returncode == 125 and "DÜŞTÜ" in r.stderr
    doktor = py("doktor", "--json", ort=ort)
    assert "düşmüş" in doktor.stdout


# ---------------- karar defteri ----------------
def test_decision_ledger_add_search_and_render(tmp_path, ort):
    kok = tmp_path / "kok"
    kok.mkdir()
    r = py("karar", "ekle", "--konu", "Deneme konusu", "--karar", "A seçildi", "--gerekce", "kanıt var", "--taraflar", "X: A · Y: B", ort=ort, kok=kok)
    assert r.returncode == 0 and "K1" in r.stdout
    assert "A seçildi" in py("karar", "ara", "deneme", ort=ort, kok=kok).stdout
    assert py("karar", "ara", "olmayan-konu", ort=ort, kok=kok).returncode == 1
    md = (kok / "kararlar/KARARLAR.md").read_text()
    assert "Deneme konusu" in md and "X: A · Y: B" in md
    assert py("karar", "ekle", "--konu", "eksik", ort=ort, kok=kok).returncode == 64


def test_seed_decisions_cover_todays_conflicts(ort):
    out = py("karar", "liste", ort=ort).stdout
    for konu in ("profil", "Argon", "Askeri", "Sır taraması", "Eski adlar", "Doktor"):
        assert konu in out, konu


# ---------------- güncelleme bildirimi ----------------
def _git(*a, cwd):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


def _uzak_ve_klon(tmp_path):
    uzak = tmp_path / "uzak.git"
    _git("init", "-q", "--bare", "-b", "main", str(uzak), cwd=tmp_path)
    is_ = tmp_path / "is"
    _git("clone", "-q", str(uzak), str(is_), cwd=tmp_path)
    (is_ / "VERSION").write_text("0.1.0\n")
    _git("add", "-A", cwd=is_)
    _git("commit", "-q", "-m", "ilk", cwd=is_)
    _git("push", "-q", "origin", "HEAD:main", cwd=is_)
    klon = tmp_path / "klon"
    _git("clone", "-q", str(uzak), str(klon), cwd=tmp_path)
    return uzak, is_, klon


def test_update_notice_and_apply(tmp_path, ort):
    uzak, is_, klon = _uzak_ve_klon(tmp_path)
    e = dict(ort); e.pop("DIVAN_GUNCELLEME_KONTROL")
    # güncel: bildirim yok
    assert "güncel" in py("guncelle", "--kontrol", ort=e, kok=klon).stdout
    # uzakta yeni sürüm
    (is_ / "VERSION").write_text("0.2.0\n")
    _git("commit", "-qam", "yeni sürüm: örnek özellik", cwd=is_)
    _git("push", "-q", "origin", "HEAD:main", cwd=is_)
    k = py("guncelle", "--kontrol", ort=e, kok=klon)
    assert "Yeni sürüm: 0.2.0" in k.stdout and "örnek özellik" in k.stdout
    # önbellek dolu → bildirim satırı (ajanların göreceği işaret)
    b = py("bildirim", ort=e, kok=klon)
    assert "[DIVAN-GUNCELLEME]" in b.stderr and "0.2.0" in b.stderr
    assert "[DIVAN-GUNCELLEME]" not in py("bildirim", ort=e, kok=klon).stderr, "aynı bildirim hemen tekrarlanmamalı"
    # uygula
    u = py("guncelle", "--doktorsuz", ort=e, kok=klon)
    assert u.returncode == 0 and "0.1.0 → 0.2.0" in u.stdout
    assert (klon / "VERSION").read_text().strip() == "0.2.0"


def test_update_refuses_dirty_tree_and_survives_offline(tmp_path, ort):
    uzak, is_, klon = _uzak_ve_klon(tmp_path)
    (is_ / "VERSION").write_text("0.3.0\n")
    _git("commit", "-qam", "x", cwd=is_)
    _git("push", "-q", "origin", "HEAD:main", cwd=is_)
    (klon / "VERSION").write_text("0.1.0 yerel değişiklik\n")
    e = dict(ort); e.pop("DIVAN_GUNCELLEME_KONTROL")
    r = py("guncelle", "--doktorsuz", ort=e, kok=klon)
    assert r.returncode == 3 and "yerel değişiklik" in r.stderr
    # çevrimdışı: uzak depo yok → çökme yok, anlaşılır mesaj
    _git("remote", "set-url", "origin", str(tmp_path / "yok.git"), cwd=klon)
    r2 = py("guncelle", "--kontrol", ort=e, kok=klon)
    assert r2.returncode == 2 and "ulaşılamadı" in r2.stderr, r2.stderr


def test_update_check_can_be_disabled(tmp_path, ort):
    _, _, klon = _uzak_ve_klon(tmp_path)
    r = py("bildirim", ort=ort, kok=klon)   # DIVAN_GUNCELLEME_KONTROL=0
    assert r.returncode == 0 and r.stderr == ""
    assert not (pathlib.Path(ort["DIVAN_DURUM"]) / "guncelleme.json").exists()


# ---------------- doktor ----------------
def test_doctor_json_structure_and_rc_semantics(ort, tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    f = bin_ / "claude"
    f.write_text("#!/bin/sh\nexit 0\n"); f.chmod(0o755)
    e = dict(ort, PATH=f"{bin_}{os.pathsep}{os.environ['PATH']}")
    r = py("doktor", "--json", ort=e)
    d = json.loads(r.stdout)
    assert set(d) == {"hata", "uyari", "satirlar"}
    assert d["hata"] == 0 and r.returncode == 0, [x for x in d["satirlar"] if x["tur"] == "hata"]
    mesajlar = " ".join(x["mesaj"] for x in d["satirlar"])
    assert "askeri içerik kapısı" in mesajlar and "sır tarayıcısı" in mesajlar
    for x in d["satirlar"]:
        if x["tur"] in ("hata", "uyari"):
            assert x["neden"] or x["cozum"], "her hata/uyarı neden ya da çözümle gelmeli"


def test_doctor_missing_optional_cli_is_info_not_error(ort, tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    f = bin_ / "claude"
    f.write_text("#!/bin/sh\nexit 0\n"); f.chmod(0o755)
    e = dict(ort, PATH=f"{bin_}{os.pathsep}/usr/bin:/bin")
    d = json.loads(py("doktor", "--json", ort=e).stdout)
    eksik = [x for x in d["satirlar"] if "bu makinede yok" in x["mesaj"]]
    assert eksik and all(x["tur"] == "bilgi" for x in eksik)


def test_doctor_reports_stale_agent_link_as_warning(ort, tmp_path):
    home = pathlib.Path(ort["HOME"])
    skills = home / ".claude" / "skills"
    skills.mkdir(parents=True)
    os.symlink(tmp_path, skills / "dagit")           # eski ad
    d = json.loads(py("doktor", "--json", ort=ort).stdout)
    msgs = [(x["tur"], x["mesaj"]) for x in d["satirlar"]]
    assert any(t == "uyari" and "eski ad 'dagit'" in m for t, m in msgs)
    assert any(t == "uyari" and "divan bağlı değil" in m for t, m in msgs)


def test_kur_links_into_agent_dirs_and_removes_old_names(ort, tmp_path):
    home = pathlib.Path(ort["HOME"])
    skills = home / ".codex" / "skills"
    skills.mkdir(parents=True)
    os.symlink(tmp_path, skills / "tur")
    r = py("kur", "--eski-sil", ort=ort)
    assert r.returncode == 0
    assert (skills / "divan").resolve() == ROOT.resolve()
    assert not (skills / "tur").exists() and not (skills / "tur").is_symlink()
    assert (home / ".local/bin/divan").resolve() == (ROOT / "divan").resolve()
    # kuru koşu hiçbir şey yazmaz
    skills2 = home / ".gemini/config/skills"
    skills2.mkdir(parents=True)
    py("kur", "--kuru", ort=ort)
    assert not (skills2 / "divan").exists()


# ---------------- yapı ----------------
def test_skill_frontmatter_has_both_names_and_is_agent_neutral():
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    fm = text.split("---")[1]
    assert re.search(r"(?m)^name: divan$", fm) and "Diwan" in fm and "EN:" in fm
    assert "Claude, Codex" in fm or "Codex/GPT" in fm, "tanım yalnız Claude'a şartlanmamalı"
    assert (ROOT / "AGENTS.md").is_file()


def test_only_one_skill_manifest_in_tree():
    bulunan = [str(p.relative_to(ROOT)) for p in ROOT.rglob("SKILL.md")
               if ".venv" not in p.parts and ".git" not in p.parts]
    assert bulunan == ["SKILL.md"], bulunan


def test_no_machine_specific_paths_in_active_code():
    kotu = []
    for p in (ROOT / "modlar").rglob("*"):
        if (not p.is_file() or p.suffix not in (".sh", ".py", ".sablon") and p.name not in ("tur", "tur-baslat")
                or any(x in p.parts for x in ("tests", "fixtures", ".venv", "__pycache__", "veri"))):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"/Users/[a-z]+/|USER", t):
            kotu.append(str(p.relative_to(ROOT)))
    assert not kotu, kotu


def test_no_leftover_old_skill_paths_and_no_backup_or_personal_files():
    pat = re.compile(r"skills/(tur|dongu|yonlendir|dagit)(?![\w-])")
    skip = {".git", "veri", "__pycache__", ".pytest_cache", ".venv", "reports", "incelemeler-20261201"}
    bad = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(x in p.parts for x in skip) or p.name == "test_divan.py":
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if pat.search(t):
            bad.append(str(p.relative_to(ROOT)))
    assert not bad, bad
    izlenen = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split("\n")
    assert not [f for f in izlenen if re.search(r"(^|/)(yedek|arsiv)(/|$)|\.yedek|\.pyc$", f)], "yedek/arşiv/pyc izlenmemeli"
    kisisel = [f for f in izlenen if f.startswith("modlar/dongu/profiller/") and not f.endswith(".sablon")]
    assert not kisisel, f"kişisel profil depoda: {kisisel}"


def test_routing_rules_json_valid_and_identical_to_cockpitllm_copy():
    """CockpitLLM kuralı: iki kopya BİREBİR aynı kalır (json.dump ile yeniden yazma yok)."""
    mine = ROOT / "modlar/dagit/references/yonlendirme-kurallari.json"
    json.loads(mine.read_text(encoding="utf-8"))
    app = pathlib.Path.home() / "Documents/projects/TokenSohbet/Resources/Operations/yonlendirme-kurallari.json"
    if not app.exists():
        pytest.skip("CockpitLLM deposu bu makinede yok")
    if app.read_bytes() == mine.read_bytes():
        return
    # Uygulama kopyası henüz eşitlenmediyse (CockpitLLM PR'ı bekliyor) yalnız EKLEME farkına izin verilir: ortak kayıtlar eşit olmalı.
    a, m = json.loads(app.read_text(encoding="utf-8")), json.loads(mine.read_text(encoding="utf-8"))
    for ad, k in a["hedefler"].items():
        assert m["hedefler"].get(ad) == k, f"hedef '{ad}' iki kopyada ÇELİŞİYOR (yalnız ekleme farkı serbest)"
    mi = {x["kimlik"]: x for x in m["is_turleri"]}
    for x in a["is_turleri"]:
        assert x["kimlik"] in mi, f"iş türü '{x['kimlik']}' Divan kopyasında yok"
    pytest.skip("CockpitLLM kopyası geride (yalnız ekleme farkı): Resources/Operations/yonlendirme-kurallari.json'u eşitle")


# ---------------- Sol 6.2 incelemesi (ikinci tur) ----------------
def test_job_summary_never_records_free_text(ort):
    r = run("dagit", "-GIZLI-ISTEM-METNI sk-demo", "-d", "/tmp/benim-klasorum", ort=ort)
    j = _son_is(ort)
    kayit = json.dumps(j, ensure_ascii=False)
    assert "GIZLI-ISTEM" not in kayit and j["ozet"].startswith("?"), j["ozet"]
    assert "benim-klasorum" in j["ozet"] and "/tmp/" not in j["ozet"], "tam yol değil klasör adı"


def test_job_records_only_divan_own_stderr_lines(ort):
    run("dagit", "kod", "-d", "/tmp", "Birlik komutanı harekât emri talimname özeti; yalnız madde işaretiyle yaz, dosyaya dokunma.", ort=ort)
    j = _son_is(ort)
    assert j["son_satirlar"] and all(re.match(r"^(dagit|divan)[:/]", x) for x in j["son_satirlar"])


def test_stale_heartbeat_marks_job_dropped_even_if_pid_is_alive(ort):
    d = pathlib.Path(ort["DIVAN_DURUM"]) / "isler"
    d.mkdir(parents=True)
    (d / "x-stale.json").write_text(json.dumps(
        {"id": "x-stale", "mod": "dagit", "ozet": "codex", "baslangic": time.time() - 500, "kalp": time.time() - 400,
         "durum": "calisiyor", "sarmal_pid": os.getpid(), "pid": os.getpid()}))   # PID canlı ama damga bayat (PID yeniden kullanımı)
    assert "dustu" in run("isler", ort=ort).stdout
    assert run("bekle", "x-stale", "--sure", "3", ort=ort).returncode == 125


def test_kur_kuru_with_eski_sil_deletes_nothing(ort, tmp_path):
    home = pathlib.Path(ort["HOME"])
    skills = home / ".codex" / "skills"
    skills.mkdir(parents=True)
    os.symlink(tmp_path, skills / "tur")
    py("kur", "--kuru", "--eski-sil", ort=ort)
    assert (skills / "tur").is_symlink(), "kuru koşu eski bağlantıyı silmemeli"


def test_remote_version_unreadable_is_not_treated_as_current(tmp_path, ort):
    uzak, is_, klon = _uzak_ve_klon(tmp_path)
    _git("rm", "-q", "VERSION", cwd=is_)
    _git("commit", "-qm", "VERSION silindi", cwd=is_)
    _git("push", "-q", "origin", "HEAD:main", cwd=is_)
    e = dict(ort); e.pop("DIVAN_GUNCELLEME_KONTROL")
    r = py("guncelle", "--kontrol", ort=e, kok=klon)
    assert r.returncode == 2 and "VERSION okunamadı" in r.stderr, r.stdout + r.stderr


def test_concurrent_decision_ids_are_unique(tmp_path, ort):
    kok = tmp_path / "kok"; kok.mkdir()
    e = dict(ort, DIVAN_ROOT=str(kok))
    procs = [subprocess.Popen([sys.executable, LIB, "karar", "ekle", "--konu", f"k{i}", "--karar", "x", "--gerekce", "y"],
                              env=e, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(8)]
    for p in procs:
        p.communicate(timeout=60)
    satirlar = [json.loads(l) for l in (kok / "kararlar/kararlar.jsonl").read_text().splitlines() if l.strip()]
    ids = [k["id"] for k in satirlar]
    assert len(ids) == 8 and len(set(ids)) == 8, ids


def test_koru_tek_dash_prefixed_name_is_not_an_option(ort, tmp_path):
    if not (ROOT / "modlar/koru/.venv/bin/skillspector").exists():
        pytest.skip("SkillSpector kurulu değil (divan koru kur)")
    r = run("koru", "tek", "--llm", ort=ort, cwd=tmp_path)
    assert "ATLANDI (dizin yok)" in r.stderr and "--llm" in r.stderr, r.stdout + r.stderr   # seçenek değil, dizin adı sayıldı
    assert "mod: --no-llm" in r.stdout, "tireli ad tarama kipini (--llm) açmamalı"


def test_koru_handles_directory_names_with_apostrophe(ort, tmp_path):
    kopya = tmp_path / "koru"
    shutil.copytree(ROOT / "modlar/koru", kopya, ignore=shutil.ignore_patterns(".venv", "reports", "tests"))
    (kopya / ".venv/bin").mkdir(parents=True)
    sahte = kopya / ".venv/bin/skillspector"
    sahte.write_text("#!/bin/sh\nout=''; while [ $# -gt 0 ]; do [ \"$1\" = --output ] && out=\"$2\"; shift; done; echo '{\"issues\":[]}' > \"$out\"\n")
    sahte.chmod(0o755)
    os.symlink(sys.executable, kopya / ".venv/bin/python")
    cwd = tmp_path / "calisma"
    (cwd / "kullanıcının skill").mkdir(parents=True)
    r = subprocess.run(["bash", str(kopya / "scan.sh"), "kullanıcının skill"], capture_output=True, text=True, cwd=cwd, env=ort, timeout=60)
    assert "Tamamlanan: 1/1" in r.stdout, r.stdout + r.stderr
