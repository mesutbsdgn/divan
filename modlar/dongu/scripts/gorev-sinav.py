#!/usr/bin/env python3
"""S1–S6, B1–B3: yalıtılmış git fikstürleri ve sahte CLI; ağ/model yok."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

KOK, ALAN = (Path(x).resolve() for x in sys.argv[1:3])
ALAN.mkdir(parents=True, exist_ok=True)
BIN = ALAN / "bin"
BIN.mkdir()
ENV = {k: v for k, v in os.environ.items() if not k.startswith("TUR_")}
ENV.update(PATH=str(BIN) + os.pathsep + os.environ["PATH"],
           GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(ALAN / "gitconfig"),
           TUR_BECERI_KOK=str(KOK), TUR_PROFILLER=str(ALAN / "profiller"))
(ALAN / "gitconfig").write_text('[user]\nname = Görev Sınavı\nemail = test@example.invalid\n[commit]\ngpgsign = false\n')
for name in ("ssh", "scp", "rsync", "curl", "gh", "ollama", "openclaw", "opencode", "osascript"):
    p = BIN / name
    p.write_text("#!/bin/bash\nexit " + ("0" if name == "osascript" else "97") + "\n")
    p.chmod(0o755)
TUR = KOK / "bin/tur"


def run(args, cwd=None, env=None, expected=0):
    r = subprocess.run([str(x) for x in args], cwd=cwd, env=env or ENV, text=True,
                       capture_output=True, timeout=90)
    if expected is not None:
        assert r.returncode == expected, (args, r.returncode, r.stdout[-2500:], r.stderr[-2500:])
    return r


def git(root, *args):
    return run(["git", "-C", root, *args]).stdout.strip()


def fixture(name, files):
    root = ALAN / name
    root.mkdir()
    git(root, "init", "-q")
    git(root, "checkout", "-q", "-b", "sinav")
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(root, "add", "--", *files)
    git(root, "commit", "-q", "-m", "fikstür")
    return root


def snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}


def check(name, action):
    action()
    print("✓ " + name, flush=True)


def terminal():
    frozen = b"=== BLOK A: ANAYASA ===\nsabit\n"
    initial = frozen + b"\n    === BLOK B: GOREV ===\nTur01\n"  # S5: ilk prefix yanlış
    # Ayraç satır başında kalsın; fazladan 5 bayt A'nın sonundadır.
    initial = frozen + b"\n    \n=== BLOK B: GOREV ===\nTur01\n"
    root = fixture("s1-s2-s5", {".gitignore": ".tur-*\n", "app.py": "0\n",
        "prompts/ACTIVE_TURN.md": initial.decode(), "prompts/TEST_G1_Tur01_gorev.md": initial.decode(),
        "CURRENT_STATE.md": "ilk\n", "ARCHIVE_LOG.md": "ilk\n", "ACIK_SORUNLAR.md": "ilk\n"})
    f = ALAN / "donmus.md"
    f.write_bytes(frozen)
    uyg = ALAN / "uyg.sh"
    uyg.write_text('#!/bin/bash\npython3 - "$1" "$2" <<\'PY\'\n'
        'from pathlib import Path\nimport os,sys\n'
        'p=Path(sys.argv[1]); a=p.read_bytes().split(b"=== BLOK B",1)[0]\n'
        'assert a==Path(os.environ["TUR_BLOKA_DOSYASI"]).read_bytes()\n'
        'Path("app.py").write_text("1\\n")\n'
        'p.write_bytes(b"=== BLOK A: bozuk ===\\n=== BLOK B: GOREV ===\\nTur01\\n")\n'
        'Path(sys.argv[2]).write_text("kanıt\\n"*250)\nPY\n')
    inc = ALAN / "inc.sh"
    inc.write_text('#!/bin/bash\nfor f in CURRENT_STATE.md ARCHIVE_LOG.md ACIK_SORUNLAR.md; do echo son >> "$f"; done\n'
        'echo inceleme > reports/INCELEME_Tur01.md\necho DONGU_BITTI > "$2"\n')
    uyg.chmod(0o755)
    inc.chmod(0o755)
    env = dict(ENV, TUR_KOK=str(root), TUR_PROJE="TEST", TUR_FAZ="G1", TUR_MAX="1", TUR_COMMIT="1",
               TUR_BLOKA_DOSYASI=str(f), TUR_IZINLI_YOLLAR="app.py", TUR_UYGULAYICI_RUNNER=str(uyg),
               TUR_INCELEYICI_RUNNER=str(inc))
    r = run(["bash", KOK / "scripts/tur-dongu.sh"], env=env)
    (ALAN / "s1-s2-s5.log").write_text(r.stdout + r.stderr)
    assert re.split(rb"(?m)^=== BLOK B", (root / "prompts/ACTIVE_TURN.md").read_bytes(), maxsplit=1)[0] == frozen
    assert not git(root, "status", "--porcelain"), git(root, "status", "--porcelain")
    for path in ("CURRENT_STATE.md", "ARCHIVE_LOG.md", "ACIK_SORUNLAR.md", "reports/INCELEME_Tur01.md", "reports/DONGU_GUNLUGU.md"):
        assert git(root, "show", "HEAD:" + path) == (root / path).read_text().strip()
    assert "defter mührü ve köprü kaydı" in git(root, "log", "-1", "--format=%s")
    assert "önbellek-kırıldı" not in r.stderr


def dry():
    root = fixture("kuru", {"package.json": '{"scripts":{"test":"node test.js"}}\n',
                            "YOL_HARITASI.md": "ANA DEFTER KORUNACAK\n", "src/app.js": "0\n"})
    before = snapshot(root)
    injection = '\"; touch ' + str(ALAN / "ENJEKSIYON") + ' # $(touch ' + str(ALAN / "ENJEKSIYON2") + ')'
    r = run([TUR, "gorev", "--dizin", root, injection, "--kuru"])
    assert "Kabul: npm test" in r.stdout and "KURU:" in r.stdout and "gorev-" in r.stdout
    assert str(root / ".tur-gorev/YOL_HARITASI.md") in r.stdout
    assert snapshot(root) == before and not (ALAN / "profiller").exists()
    assert not (ALAN / "ENJEKSIYON").exists() and not (ALAN / "ENJEKSIYON2").exists()
    (ALAN / "kuru.log").write_text(r.stdout + r.stderr)
    for name, files, expected in (("pytest", {"pytest.ini": "[pytest]\n"}, "python3 -m pytest"),
                                  ("make", {"Makefile": "test:\n\ttrue\n"}, "make test")):
        repo = fixture(name, files)
        result = run([TUR, "gorev", "--dizin", repo, "görev", "--kuru"])
        assert expected in result.stdout
    unknown = fixture("bilinmeyen", {"code.txt": "0\n"})
    r = run([TUR, "gorev", "--dizin", unknown, "görev", "--kuru"], expected=2)
    assert "--kabul" in r.stderr and "tespit edilemedi" in r.stderr
    assert not (unknown / ".tur-gorev").exists()
    profiles = ALAN / "profiller"
    profiles.mkdir()
    profile = profiles / "ORNEK.env"
    profile.write_text('TUR_KOK="' + str(root) + '"\nTUR_PROJE=ORNEK\nTUR_ETKIN=1\nTUR_IZINLI_YOLLAR="src"\n')
    profile_before = profile.read_bytes()
    r = run([TUR, "gorev", "ORNEK", "görev", "--kuru"])
    assert "İzinli ürün yolları: src" in r.stdout and profile.read_bytes() == profile_before
    bad = profiles / "KOTU.env"
    bad.write_text('TUR_KOK="' + str(root) + '"\nKOTU=$(touch ' + str(ALAN / "PROFIL-YAN-ETKI") + ')\n')
    run([TUR, "gorev", "KOTU", "görev", "--kuru"], expected=2)
    assert not (ALAN / "PROFIL-YAN-ETKI").exists()


SAHTE = r'''
import json, os, pathlib, sys
p = pathlib.Path.cwd()
with open(os.environ["GOREV_CLI_KAYIT"], "a") as f:
    f.write(json.dumps([pathlib.Path(sys.argv[0]).name, sys.argv[1:]]) + "\n")
a = sys.argv[1:]
if "--help" in a:
    print("--effort");sys.exit(0)
text = sys.stdin.read()
if pathlib.Path(sys.argv[0]).name == "claude":
    assert '.tur-gorev/GOREV.md' in text
    assert p.joinpath('.tur-gorev/GOREV.md').read_text().startswith('"; touch')
    frozen = pathlib.Path(os.environ['TUR_BLOKA_DOSYASI']).read_bytes()
    assert text.encode().split(b'=== BLOK B:', 1)[0].endswith(frozen)
    assert b'[PROJE_ADI]' not in frozen
    assert '[Proje sabitleri dosyası, katsayılar veya mimari kurallar]' not in frozen.decode()
    assert ('Sen ' + p.name + ' projesinde') in frozen.decode()
    assert 'kabul komutu (`bash .tur-gorev/kabul.sh`)' in frozen.decode()
    block_b = text.split('=== BLOK B:', 1)[1]
    assert '## Atomik İşler' in block_b and 'Kasten bozma (Mutation Proof)' in block_b
    assert all(s in block_b for s in ['doğrulama/koruma mantığını', 'kırmızıya', 'ham logla', 'geri al', 'yeşil'])
    assert '.tur-gorev/mutasyon.json' in block_b and 'commit sürücü tarafından atılır' in block_b
    assert a[a.index('--permission-mode')+1] == 'dontAsk'
    p.joinpath('app.py').write_text('DONE = True\nLIMIT = 3\n')
    p.joinpath('.tur-gorev/mutasyon.json').write_text(json.dumps({'surum':1,'mutasyonlar':[
        {'davranis':'tamamlandi','dosya':'app.py','bul':'DONE = True','degistir':'DONE = False','beklenen':'kirmizi'},
        {'davranis':'sinir','dosya':'app.py','bul':'LIMIT = 3','degistir':'LIMIT = 2','beklenen':'kirmizi'}]}))
    result = "gerçek sahte-CLI kanıtı\n"*70
    print(json.dumps({"result":result,"usage":{"input_tokens":10,"output_tokens":2}}))
else:
    assert a[0] == 'exec' and a[a.index('-m')+1] == 'gpt-6-luna'
    assert 'reports/INCELEME_TurNN.md' in text
    assert 'reports/*_raporu.md' in text
    # İlk inceleme başlamadan ham kanıt hazır; modelin özetine güvenilmiyor.
    proof = json.loads(p.joinpath('reports/gorev-muhur-son.json').read_text())
    assert proof['HEAD'] and proof['rc'] is not None
    if proof['rc'] == 0:
        mutations = json.loads(p.joinpath(proof['kanit'],'mutasyon.json').read_text())
        assert len(mutations['mutasyonlar']) == 2
        assert all(m['rc'] > 0 and m['geri_alindi'] for m in mutations['mutasyonlar'])
    if os.environ.get('GOREV_KIRLILIK') and not p.joinpath('reports/kirlilik-turu.txt').exists():
        project = os.environ['TUR_PROJE']
        wrong = p / ('reports/' + project + '_G1_Tur02_raporu.md')
        wrong.write_text('# Tur02 inceleme raporu\n' if os.environ['GOREV_KIRLILIK'] == 'baslik' else 'başlıksız inceleyici özeti\n')
        p.joinpath('reports/kirlilik-turu.txt').write_text(wrong.name)
        p.joinpath('reports/ACTIVE_REPORT.md').write_text('inceleyici pointerı da kirletti\n')
        frozen = pathlib.Path(os.environ['TUR_BLOKA_DOSYASI']).read_bytes()
        active = p.joinpath('prompts/ACTIVE_TURN.md').read_bytes()
        body = active.split(b'=== BLOK B:', 1)[1].replace(b'Tur01', b'Tur02')
        prompt = p / ('prompts/' + project + '_G1_Tur02_mutasyon.md')
        prompt.write_bytes(b'=== BLOK A: inceleyici bozdu ===\n=== BLOK B:' + body)
        p.joinpath('prompts/ACTIVE_TURN.md').write_bytes(prompt.read_bytes())
        p.joinpath('.tur-faz-sonuc').write_text('G1 devam · ikinci tur gerekli\n')
        pathlib.Path(a[a.index('-o')+1]).write_text('Tur02 promptu hazır\n')
        print(json.dumps({'type':'turn.completed','usage':{'input_tokens':12,'output_tokens':2}}))
        sys.exit(0)
    for n in ['ACIK_SORUNLAR.md','ARCHIVE_LOG.md','CURRENT_STATE.md']:
        p.joinpath(n).write_text('inceleme tamam\n')
    p.joinpath('reports/INCELEME_Tur01.md').write_text('sahte bağımsız inceleyici\n')
    p.joinpath('.tur-faz-sonuc').write_text('G1 bitti · inceleyici iddiası\n')
    pathlib.Path(a[a.index('-o')+1]).write_text('DONGU_BITTI\n')
    print(json.dumps({"type":"turn.completed","usage":{"input_tokens":12,"output_tokens":2}}))
'''


def task_loop(failing=False, pollution=None, ignore=True):
    name = "kirli-" + pollution if pollution else ("ret" if failing else "gecti")
    name += "" if ignore else "-gitignoresiz"   # gerçek depolar .tur-* dosyalarını gizlemez
    # Kabul stdout'u kendisi de gerçek CWD, HEAD ve temizliği gösterir.
    root = fixture(name, {".gitignore": (".tur-*\n!.tur-kapilar.json\n" if ignore else "__pycache__/\n"), "app.py": "DONE = False\nLIMIT = 3\n",
        "check.py": 'import json,subprocess\nfrom pathlib import Path\n'
        'print(json.dumps({"cwd":str(Path.cwd().resolve()),"HEAD":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),'
        '"status":subprocess.check_output(["git","status","--porcelain"],text=True)}))\n'
        'assert "DONE = True" in Path("app.py").read_text()\n',
        "YOL_HARITASI.md": "ANA DEFTER\n"})
    # İkinci mutant ayrı davranışı bozar; kabul yalnız DONE kontrolüyle yetinmez.
    with (root / 'check.py').open('a') as f:
        f.write('assert "LIMIT = 3" in Path("app.py").read_text()\n')
    git(root, 'add', '--', 'check.py')
    git(root, 'commit', '-q', '-m', 'ikinci davranış')
    if not failing:
        git(root, "branch", "-m", "main")
    before_profiles = sorted((KOK / "profiller").glob("*.env"))
    for n in ("claude", "codex"):
        p = BIN / n
        p.write_text(f"#!{sys.executable}\n" + SAHTE)
        p.chmod(0o755)
    env = dict(ENV, TUR_CLAUDE_BIN=str(BIN / "claude"), TUR_CODEX_BIN=str(BIN / "codex"),
               GOREV_CLI_KAYIT=str(ALAN / (name + "-cli.jsonl")))
    # Çağıranın kapı/mühür bozucu ortam ezmeleri göreve geçmemeli.
    env.update(TUR_KAPI_ZORUNLU="0", TUR_COMMIT="0")
    if pollution:
        env['GOREV_KIRLILIK'] = pollution
    command = 'python3 check.py' if not failing else 'python3 check.py; exit 7'
    injection = '\"; touch ' + str(ALAN / (name + "-ENJEKSIYON")) + ' #'
    r = run([TUR, "gorev", "--dizin", root, injection, "--kabul", command, "--tur", "2" if pollution else "1"], env=env,
            expected=1 if failing else 0)
    (ALAN / (name + ".log")).write_text(r.stdout + r.stderr)
    records = list((root / "reports").glob("gorev-muhur-*/olcum.json"))
    assert len(records) == (2 if pollution else 1), r.stdout + r.stderr
    latest = json.loads((root / 'reports/gorev-muhur-son.json').read_text())
    record_path = root / latest['kanit'] / 'olcum.json'
    record = json.loads(record_path.read_text())
    assert record["baslangic_status"] == "" and record["olculen_HEAD"] == record["HEAD"]
    assert Path(record["worktree"]).resolve() != root
    stdout = json.loads(record_path.with_name("stdout.txt").read_text().splitlines()[0])
    assert stdout["status"] == "" and stdout["HEAD"] == record["HEAD"]
    assert stdout["cwd"] == record["worktree"]
    assert record["rc"] == (7 if failing else 0)
    assert record["karar"] == ("devam" if failing else "bitti")
    assert '│ Claude izin: dontAsk' in r.stdout and '│ araçlar    : ["Read"' in r.stdout
    ledger = (root / ".tur-gorev/YOL_HARITASI.md").read_text()
    assert ("## [x] G1" in ledger) == (not failing)
    assert (root / "YOL_HARITASI.md").read_text() == "ANA DEFTER\n"
    assert not (ALAN / (name + "-ENJEKSIYON")).exists()
    assert sorted((KOK / "profiller").glob("*.env")) == before_profiles
    # Başarılı bitişten sonra çalışma ağacı ve son günlük dahil bütün kayıtlar commit'li.
    if not failing:
        kalan = [l for l in git(root, "status", "--porcelain").splitlines() if ignore or not l[3:].startswith(".tur-")]
        assert not kalan, kalan
        assert git(root, "branch", "--show-current").startswith("tur/gorev-")
    else:
        assert "inceleyici: iş bitti" not in (root / "reports/DONGU_GUNLUGU.md").read_text()
    prof = Path(r.stdout.split("Profil: ", 1)[1].splitlines()[0])
    run([sys.executable, "-I", KOK / "scripts/profil-dogrula.py", "--denetle", prof],
        env=dict(ENV, TUR_PROFIL_KATI="zorla"))
    frozen = prof.with_name("blok-a.md").read_bytes()
    assert re.split(rb"(?m)^=== BLOK B", (root / "prompts/ACTIVE_TURN.md").read_bytes(), maxsplit=1)[0] == frozen
    for prompt in (root / 'prompts').glob('GOREV*_Tur*.md'):
        assert re.split(rb'(?m)^=== BLOK B', prompt.read_bytes(), maxsplit=1)[0] == frozen
    calls = [json.loads(s) for s in Path(env["GOREV_CLI_KAYIT"]).read_text().splitlines()]
    turns = 2 if pollution else 1
    assert sum(n == 'claude' and '-p' in args for n, args in calls) == turns
    assert sum(n == 'codex' and 'exec' in args for n, args in calls) == turns
    if pollution:
        log = (root / 'reports/DONGU_GUNLUGU.md').read_text()
        assert 'tur 2/2 → Tur02' in log and 'BAYAT POINTER' not in log
        assert 'İNCELEYİCİ RAPORU SAYILMADI:' in log
        wrong = root / 'reports' / (root / 'reports/kirlilik-turu.txt').read_text()
        assert wrong.is_file()  # sürücü taşımaz/silmez; ikinci uygulayıcı kendi raporunu yazar
        roles = json.loads((root / 'reports/.tur-rapor-rolleri.json').read_text())
        assert wrong.name in roles
        # Aynı dosyaya gerçek uygulayıcı yazınca eski SHA kaydı sayımı bozmaz.
        project = wrong.name.split('_')[0]
        assert run([sys.executable, '-I', KOK / 'scripts/rapor_rolu.py', 'son',
                    '--kok', root, '--proje', project]).stdout.strip() == '2'


def dirty_head():
    root = fixture("kirli-head", {"app.py": "DONE = False\n",
        "check.py": 'from pathlib import Path\nassert "DONE = True" in Path("app.py").read_text()\n',
        "YOL_HARITASI.md": "# Görev\n", "reports/ilk.md": "ilk\n"})
    # Çalışma ağacında yeşil, commit'te kırmızı. Mühür kesinlikle HEAD'i ölçmeli.
    (root / "app.py").write_text("DONE = True\n")
    contract = ALAN / "kirli-sozlesme.json"
    contract.write_text(json.dumps({"faz":"G1", "kabul":"python3 check.py", "kabul_sure_saniye":10}))
    inc = ALAN / "kirli-inc.sh"
    inc.write_text('#!/bin/bash\necho "G1 bitti · iddia" > .tur-faz-sonuc\necho DONGU_BITTI > "$2"\n')
    inc.chmod(0o755)
    env = dict(ENV, TUR_KOK=str(root), TUR_PROJE="KIRLI", TUR_INCELEYICI_ASIL_RUNNER=str(inc),
               TUR_YOL_HARITASI=str(root / "YOL_HARITASI.md"), TUR_GOREV_SOZLESME=str(contract))
    r = run(["bash", KOK / "runners/muhur-kapili-inceleyici.sh", "girdi.md", "ozet.md"], cwd=root, env=env)
    (ALAN / "kirli-head.log").write_text(r.stdout+r.stderr)
    record = json.loads(next((root / "reports").glob("gorev-muhur-*/olcum.json")).read_text())
    assert record["rc"] is None and record["karar"] == "devam" and 'kirli' in record['hata']
    assert not Path(record['worktree']).exists(), 'kirli ana ağaçta ölçüm başlatılmamalı'
    assert "G1 devam" in (root / ".tur-faz-sonuc").read_text()
    assert "DONGU_BITTI" not in (root / "ozet.md").read_text()
    assert (root / "app.py").read_text() == "DONE = True\n"


check("S1/S2/S5: DONGU_BITTI Blok A eşit; ilk girdi sabit; son günlük dahil commit; ağaç temiz", terminal)
check("S4: kuru koşu yazmaz; npm/pytest/make tespiti; kabul yoksa durur; enjeksiyon etkisiz", dry)
check("S3/S4: divan dongu gorev gerçek başlatıcı + kapı kiti + temiz HEAD kabulü + ana defter korunması", task_loop)
check("S8: .gitignore .tur-* dosyalarını gizlemeyen GERÇEK depoda sürücü mührü ölçülür ve bitti verir (regresyon)", lambda: task_loop(ignore=False))
check("S3: sahte bitti + rc=7 → devam; DONGU_BITTI kabul edilmez", lambda: task_loop(True))
check("S3: kirli ana ağaç yeşil olsa da kırmızı HEAD mührü reddedilir", dirty_head)
check("B1/B2/B3: başlıklı inceleyici kirliliği → gerçek Tur02; mutasyon atomik iş; doldurulmuş prefix geri yüklenir", lambda: task_loop(pollution='baslik'))
check("B1/B3: başlıksız inceleyici kirliliği taraf kaydıyla dışlanır; ikinci tur ve prefix korunur", lambda: task_loop(pollution='taraf'))


def legacy_role():
    prompt = '=== BLOK A: ANAYASA ===\nsabit\n=== BLOK B: GÖREV ===\nTur02\n'
    root = fixture('eski-rol', {'app.py': '0\n', 'prompts/ACTIVE_TURN.md': prompt,
        'prompts/TEST_F01_Tur02_is.md': prompt,
        'reports/TEST_F01_Tur01_raporu.md': '# Uygulayıcı raporu\n',
        'reports/TEST_F01_Tur01_konu-özel_raporu.md': '# Uygulayıcı raporu\n' + 'kanıt\n' * 150,
        'reports/TEST_F01_Tur99_raporu.md': '# TUR99 İNCELEME RAPORU\n' + 'inceleme\n' * 200,
        'reports/TEST_F01_Tur98_raporu.md': '# Özet\n<!-- tur-rapor-rolu: inceleyici -->\n'})
    tool = [sys.executable, '-I', KOK / 'scripts/rapor_rolu.py']
    args = ['--kok', root, '--proje', 'TEST']
    assert run([*tool, 'son', *args]).stdout.strip() == '1'
    assert run([*tool, 'rapor', *args]).stdout.strip() == 'TEST_F01_Tur01_konu-özel_raporu.md'
    before = snapshot(root)
    twin = run([sys.executable, '-I', KOK / 'scripts/ikiz-rapor-onar.py', '--kok', root])
    assert 'rapor dosyası: 2 · ikiz taşıyan tur: 1' in twin.stdout
    assert 'onarılacak: 1 tur' in twin.stdout
    assert snapshot(root) == before
    # Doktor da aynı sınıflandırıcıyı kullanır; gerçek hizasızlık metni korunur.
    profiles = ALAN / 'rol-profili'
    profiles.mkdir()
    (profiles / 'TEST.env').write_text('TUR_PROJE=TEST\nTUR_KOK="' + str(root) + '"\nTUR_ETKIN=1\n'
        'TUR_IZINLI_YOLLAR=app.py\nTUR_KAPI_ZORUNLU=0\nTUR_BAGLANTI_ZORUNLU=0\n')
    env = dict(ENV, TUR_PROFILLER=str(profiles))
    doctor = run([TUR, 'doktor', '--json'], env=env, expected=None)
    assert 'işaretçi hizasız' not in doctor.stdout, doctor.stdout
    (root / 'prompts/ACTIVE_TURN.md').write_text(prompt.replace('Tur02', 'Tur01'))
    doctor = run([TUR, 'doktor', '--json'], env=env, expected=None)
    assert 'işaretçi hizasız' in doctor.stdout, doctor.stdout
    (root / 'prompts/ACTIVE_TURN.md').write_text(prompt)
    uyg = ALAN / 'rol-uyg.sh'
    uyg.write_text('#!/bin/bash\n[[ "$2" = *Tur02_raporu.md ]] || exit 3\necho uygulama > "$2"\n')
    inc = ALAN / 'rol-inc.sh'
    inc.write_text('#!/bin/bash\necho DONGU_BITTI > "$2"\n')
    uyg.chmod(0o755)
    inc.chmod(0o755)
    env = dict(ENV, TUR_KOK=str(root), TUR_PROJE='TEST', TUR_FAZ='F01', TUR_MAX='1',
        TUR_COMMIT='0', TUR_IZINLI_YOLLAR='app.py', TUR_UYGULAYICI_RUNNER=str(uyg),
        TUR_INCELEYICI_RUNNER=str(inc))
    result = run(['bash', KOK / 'scripts/tur-dongu.sh'], env=env)
    (ALAN / 'eski-rol.log').write_text(result.stdout + result.stderr)
    assert '→ Tur02' in result.stderr and 'BAYAT POINTER' not in result.stderr
    assert (root / 'reports/TEST_F01_Tur99_raporu.md').read_text() == '# TUR99 İNCELEME RAPORU\n' + 'inceleme\n' * 200
    assert (root / 'reports/TEST_F01_Tur02_raporu.md').is_file()


check('B1: eski kirlilikte Tur02; konulu/kanonik ikizler korunur; doktor gerçek işaretçi hizasız metnini korur', legacy_role)


def temizlik():
    import time
    depo = ALAN / "temizlik-depo"
    depo.mkdir()
    env = dict(ENV, TUR_GOREV_PROFILLER=str(depo))
    kok_bitti = fixture("tmz-bitti", {".tur-gorev/YOL_HARITASI.md": "## [x] G1 · g\n"})
    kok_acik = fixture("tmz-acik", {".tur-gorev/YOL_HARITASI.md": "## [ ] G1 · g\n"})
    def yap(ad, kok, gun):
        d = depo / ad
        d.mkdir()
        (d / "sozlesme.json").write_text(json.dumps({"gorev": "deneme " + ad}))
        (d / (ad + ".env")).write_text('TUR_KOK="%s"\n' % kok)
        t = time.time() - gun * 86400
        os.utime(d, (t, t))
        return d
    eski_bitti = yap("gorev-aaaaaaaaaa", kok_bitti, 10)    # silinebilir
    eski_kok_yok = yap("gorev-bbbbbbbbbb", ALAN / "yok", 10)  # silinebilir
    eski_acik = yap("gorev-cccccccccc", kok_acik, 10)       # açık: tutulur
    yeni_bitti = yap("gorev-dddddddddd", kok_bitti, 1)      # yeni: tutulur
    yabanci = depo / "baska-dizin"; yabanci.mkdir()          # ad kalıbına uymaz: dokunulmaz
    (yabanci / "sozlesme.json").write_text("{}")
    r = run([TUR, "gorev", "--temizle"], env=env)           # önizleme: hiçbir şey silinmez
    assert all(p.exists() for p in (eski_bitti, eski_kok_yok, eski_acik, yeni_bitti, yabanci)), r.stdout
    assert "gorev-aaaaaaaaaa" in r.stdout and "gorev-cccccccccc" in r.stdout
    run([TUR, "gorev", "--temizle", "--uygula"], env=env)
    assert not eski_bitti.exists() and not eski_kok_yok.exists()
    assert eski_acik.exists() and yeni_bitti.exists() and yabanci.exists()
    assert (kok_bitti / ".tur-gorev/YOL_HARITASI.md").exists(), "proje kaydı silindi"
    run([TUR, "gorev", "--temizle", "--hepsi", "--uygula"], env=env)
    assert not eski_acik.exists() and not yeni_bitti.exists() and yabanci.exists()
    assert (kok_bitti / ".tur-gorev/YOL_HARITASI.md").exists()
    run([TUR, "gorev", "--temizle", "görev cümlesi"], env=env, expected=2)   # çelişkili kullanım reddedilir


def izin_kipi():
    root = fixture("izin", {"pytest.ini": "[pytest]\n", "t.py": "x=1\n"})
    r = run([TUR, "gorev", "--dizin", root, "t.py'ye bir şey ekle", "--kabul", "true", "--kuru"])
    assert "İzin kipi (Claude uygulayıcı): sinirli → dontAsk" in r.stdout, r.stdout[-900:]
    assert 'Bash(bash .tur-gorev/kabul.sh)' in r.stdout and 'OS sandbox' in r.stdout
    r = run([TUR, "gorev", "--dizin", root, "t.py'ye bir şey ekle", "--kabul", "true", "--kuru", "--izin", "acceptEdits"])
    assert "acceptEdits" in r.stdout and "UYARI" in r.stdout, r.stdout[-600:]
    run([TUR, "gorev", "--dizin", root, "x", "--kabul", "true", "--kuru", "--izin", "rastgele"], expected=2)
    # Gerçek profil üretimi: TUR_IZIN profil dosyasına yazılır ve katı doğrulayıcıdan geçer.
    env = dict(ENV, TUR_PROFILLER=str(ALAN / "izin-profiller"))
    run([TUR, "gorev", "--dizin", root, "izin denemesi", "--kabul", "true", "--tur", "1"], env=dict(env, PATH=str(BIN) + os.pathsep + os.environ["PATH"]), expected=None)
    profiller = list((ALAN / "izin-profiller").glob("gorev-*/*.env"))
    assert profiller and re.search(r'^TUR_IZIN="?dontAsk"?$', profiller[0].read_text(), re.M), "profilde TUR_IZIN yok"
    run([sys.executable, '-I', KOK / 'scripts/profil-dogrula.py', '--denetle', profiller[0]],
        env=dict(ENV, TUR_PROFIL_KATI='zorla'))
    import shlex
    values = dict(shlex.split(s)[0].split('=', 1) for s in profiller[0].read_text().splitlines())
    tools = json.loads(values['TUR_CLAUDE_IZINLI_ARACLAR'])
    assert 'Bash(bash .tur-gorev/kabul.sh)' in tools
    assert not any(t in tools for t in ('Bash', 'Bash(python3 *)', 'Bash(pytest *)', 'Bash(cp *)'))
    # Görev/kabul zinciri kurala dönüşmez; kuru çıktıdaki JSON sabit kalır.
    attack = 'true; touch ' + str(ALAN / 'IZIN-ENJEKSIYON')
    r = run([TUR, 'gorev', '--dizin', root, attack, '--kabul', attack, '--kuru'])
    got = r.stdout.split('Claude açık araç listesi: ', 1)[1].splitlines()[0]
    assert json.loads(got) == tools and not (ALAN / 'IZIN-ENJEKSIYON').exists()
    for mode, actual in [('bypassPermissions', 'bypassPermissions'), ('default', 'manual'), ('dontAsk', 'dontAsk')]:
        r = run([TUR, 'gorev', '--dizin', root, 'görev', '--kabul', 'true', '--kuru', '--izin', mode])
        assert f'{mode} → {actual}' in r.stdout
    # Runner gerçek CLI yerine yalnız argv kaydeden dosyayı çalıştırır.
    runner_area = ALAN / 'izin-runner'
    runner_area.mkdir()
    fake = runner_area / 'claude'
    fake.write_text(f'#!{sys.executable}\nimport json,sys\nfrom pathlib import Path\n'
                    'Path("argv.json").write_text(json.dumps(sys.argv[1:]))\n'
                    'print(json.dumps({"result":"kanıt"}))\n')
    fake.chmod(0o755)
    prompt = runner_area / 'girdi.md'
    prompt.write_text('sahte')
    env = dict(ENV, TUR_CLAUDE_BIN=str(fake), TUR_IZIN='dontAsk',
               TUR_CLAUDE_IZINLI_ARACLAR=json.dumps(tools))
    run(['bash', KOK / 'runners/claude.sh', prompt, runner_area / 'rapor.md'], cwd=runner_area, env=env)
    argv = json.loads((runner_area / 'argv.json').read_text())
    assert argv[argv.index('--permission-mode')+1] == 'dontAsk'
    assert argv[argv.index('--allowedTools')+1:] == tools
    before = (runner_area / 'argv.json').read_bytes()
    for invalid in ['[]', '"Bash"', '["Bash(git status);touch X"]', '["--permission-mode"]',
                    '["Bash($(touch X))"]', '["Read\\nBash"]', '[null]']:
        run(['bash', KOK / 'runners/claude.sh', prompt, runner_area / 'rapor.md'], cwd=runner_area,
            env=dict(env, TUR_CLAUDE_IZINLI_ARACLAR=invalid), expected=3)
    assert (runner_area / 'argv.json').read_bytes() == before


def manifest_fixture(name, kind='gecerli'):
    mutations = [
        {'davranis':'alt-sinir','dosya':'app.py','bul':'LOW = 1','degistir':'LOW = 0','beklenen':'kirmizi'},
        {'davranis':'ust-sinir','dosya':'app.py','bul':'HIGH = 9','degistir':'HIGH = 8','beklenen':'kirmizi'}]
    if kind == 'canli': mutations[1]['bul'], mutations[1]['degistir'] = '# not', '# farkli'
    if kind == 'yol': mutations[1]['dosya'] = '../dis.py'
    if kind == 'test': mutations[1]['dosya'] = 'test_app.py'
    if kind == 'ayni': mutations[1]['davranis'] = 'alt-sinir'
    if kind == 'tekrar': mutations[1] = dict(mutations[0], davranis='baska-ad')
    if kind == 'ayni-bolge': mutations[1] = dict(mutations[0], davranis='baska-ad', degistir='LOW = -1')
    if kind == 'symlink': mutations[1]['dosya'] = 'app-link.py'
    if kind == 'bul': mutations[1]['bul'] = 'YOK'
    if kind == 'noop': mutations[1]['degistir'] = mutations[1]['bul']
    if kind == 'az': mutations = mutations[:1]
    manifest = {'surum':1, 'mutasyonlar':mutations}
    if kind == 'head': manifest['HEAD'] = 'uyusmuyor'
    files = {'app.py':'LOW = 1\nHIGH = 9\n# not\n',
             'test_app.py':'import app\nassert app.LOW == 1\nassert app.HIGH == 9\n',
             '.gitignore':'.tur-faz-sonuc\n'}
    if kind != 'yok': files['.tur-gorev/mutasyon.json'] = json.dumps(manifest)
    if kind == 'bozuk': files['.tur-gorev/mutasyon.json'] = '{'
    root = fixture('manifest-' + name, files)
    if kind == 'symlink':
        (root / 'app-link.py').symlink_to('app.py')
        git(root, 'add', '--', 'app-link.py')
        git(root, 'commit', '-q', '-m', 'symlink fikstürü')
    outside = ALAN / ('sozlesme-' + name)
    outside.mkdir()
    contract = outside / 'sozlesme.json'
    command, seconds = 'python3 -B test_app.py', 10
    if kind == 'sure':
        # Yeşil hızlıdır; ilk mutant uyur, süre aşımı başarı sayılmaz.
        with (root / 'test_app.py').open('w') as f:
            f.write('import app,time\nif app.LOW != 1: time.sleep(5)\nassert app.LOW == 1\nassert app.HIGH == 9\n')
        git(root, 'add', '--', 'test_app.py')
        git(root, 'commit', '-q', '-m', 'süre aşımı fikstürü')
        seconds = 0.6
    contract.write_text(json.dumps({'faz':'G1','kabul':command,
        'kabul_sure_saniye':seconds, 'urun_yollari':['app.py','test_app.py','app-link.py']}))
    return root, contract, dict(ENV, TUR_GOREV_SOZLESME=str(contract), TUR_PROJE='TEST')


def muhur_case(name, kind, expected, dirty=None, after=None):
    root, contract, env = manifest_fixture(name, kind)
    if dirty == 'urun': (root / 'app.py').write_text('LOW = 0\nHIGH = 9\n')
    if dirty == 'manifest': (root / '.tur-gorev/mutasyon.json').write_text('{}')
    if dirty == 'untracked': (root / 'ek.py').write_text('yeni')
    if dirty in ('staged', 'index'):
        original = (root / 'app.py').read_text()
        (root / 'app.py').write_text('LOW = 0\nHIGH = 9\n')
        git(root, 'add', '--', 'app.py')
        if dirty == 'index': (root / 'app.py').write_text(original)
    before, index_before = snapshot(root), git(root, 'diff', '--cached', '--binary')
    run([sys.executable, '-I', KOK / 'scripts/gorev-muhur.py', '--olc'], cwd=root, env=env)
    result = json.loads((root / 'reports/gorev-muhur-son.json').read_text())
    if after == 'head':
        git(root, 'commit', '--allow-empty', '-q', '-m', 'HEAD kaydı değişti')
    if after == 'urun': (root / 'app.py').write_text('LOW = 0\nHIGH = 9\n')
    if after == 'kanit': (root / result['kanit'] / 'stdout.txt').write_text('değiştirildi')
    if after == 'sozlesme': contract.write_text(contract.read_text() + ' ')
    summary = root / 'reports/ozet.md'
    summary.write_text('DONGU_BITTI\n')
    (root / '.tur-faz-sonuc').write_text('G1 bitti\n')
    run([sys.executable, '-I', KOK / 'scripts/gorev-muhur.py', summary], cwd=root, env=env)
    assert (root / '.tur-faz-sonuc').read_text().startswith('G1 ' + expected), result
    if expected == 'bitti':
        ms = json.loads((root / result['kanit'] / 'mutasyon.json').read_text())['mutasyonlar']
        assert len(ms) == 2 and all(m['rc'] > 0 and m['geri_alindi'] for m in ms)
        assert all(m['once_sha256'] == m['son_sha256'] for m in ms)
        assert all((Path(m['worktree']) / 'app.py').read_text() == (root / 'app.py').read_text() for m in ms)
        assert all(not p.read_bytes() for p in (root / result['kanit']).glob('M*/geri-alma.diff'))
    # Sürücünün ürettiği reports/karar/açık-sorunlar dışında ana ağaç baytları aynı.
    now = snapshot(root)
    for name, digest in before.items():
        if after == 'urun' and name == 'app.py': continue
        assert now[name] == digest, (name, result)
    assert git(root, 'diff', '--cached', '--binary') == index_before
    assert not git(root, 'status', '--porcelain', '--', 'app.py', '.tur-gorev') if not dirty and after != 'urun' else True


for name, kind, expected in [('gecerli','gecerli','bitti'), ('canli','canli','devam'), ('eksik','yok','devam')]:
    check('M: ' + name + ' manifest; ana ürün/index korunur', lambda n=name,k=kind,e=expected: muhur_case(n,k,e))
for kind in ['yol','test','ayni','tekrar','ayni-bolge','symlink','sure','bul','noop','az','head','bozuk']:
    check('M: geçersiz manifest reddedilir — ' + kind, lambda k=kind: muhur_case(k,k,'devam'))
for dirty in ['urun','manifest','untracked','staged','index']:
    check('M: kirli HEAD reddedilir — ' + dirty, lambda d=dirty: muhur_case('kirli-'+d,'gecerli','devam',dirty=d))
for after in ['head','urun','kanit','sozlesme']:
    check('M: ölçüm sonrası uyuşmazlık reddedilir — ' + after, lambda a=after: muhur_case('sonra-'+a,'gecerli','devam',after=a))


check("S7: divan dongu gorev profili Claude uygulayıcıya komut izni verir (TUR_IZIN), --izin ile değişir, banner uyarır", izin_kipi)
check("S6: divan dongu gorev --temizle: önizleme silmez; yalnız bitmiş/kökü yok+eski silinir; ad kalıbı ve proje kaydı korunur", temizlik)
print("GÖREV SONUÇ: 35 geçti · 0 kaldı (sahte CLI; ağ/model yok)")
