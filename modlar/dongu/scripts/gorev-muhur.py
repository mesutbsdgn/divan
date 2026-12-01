#!/usr/bin/env python3
"""Görev kabulü ve mutasyonları modelden önce ölç; kararı aynı HEAD'e bağla."""
import fnmatch
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import subprocess
import sys
import time
import uuid

MIN_MUTASYON = 2
MAX_MUTASYON = 12
MANIFEST = '.tur-gorev/mutasyon.json'
KOPRU = {'CURRENT_STATE.md', 'ACIK_SORUNLAR.md', 'ARCHIVE_LOG.md',
         '.tur-gorev/YOL_HARITASI.md'}


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def yaz(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def urun_kirli(root):
    # İnceleyici köprüyü değiştirir; ürün, kabul ve manifest bu istisnaya girmez.
    names = set(git(root, 'diff', 'HEAD', '--name-only', '-z').split('\0'))
    # Index değişikliği çalışma kopyasında geri çevrilmiş olsa da kirli sayılır.
    names.update(git(root, 'diff', '--cached', '--name-only', '-z').split('\0'))
    names.update(git(root, 'ls-files', '--others', '--exclude-standard', '-z').split('\0'))
    # Sürücünün kendi çalışma dosyaları (.tur-inceleyici.md, .tur-kullanim*, .tur-ozet.md,
    # .tur-faz-sonuc*, .tur-DUR…) kök dizinde İZLENMEYEN dosya olarak durur; ürün değildir.
    # (Gerçek koşuda ürün kirli sayılıp mühür hiç ölçülmüyordu; fikstürlerin .gitignore'u
    # bunları gizlediği için hermetik testler yakalayamadı.) İZLENEN .tur-* değişiklikleri
    # (ör. kapı kiti) yukarıdaki diff kümelerinden gelir ve kirli sayılmaya devam eder.
    untracked = set(git(root, 'ls-files', '--others', '--exclude-standard', '-z').split('\0'))
    surucu = {p for p in untracked if p.startswith('.tur-') and '/' not in p}
    return sorted(p for p in names if p and p not in KOPRU and p not in surucu
                  and not p.startswith(('reports/', 'prompts/')))


def agac(root, path, sha):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['git', '-C', str(root), 'worktree', 'add', '--detach', '--quiet',
                    str(path), sha], check=True, capture_output=True)
    if git(path, 'rev-parse', 'HEAD') != sha or git(path, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('ölçüm ağacı temiz HEAD değil')


def kabul(tree, evidence, command_file, contract, root, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ValueError('toplam mühür kabul süresi doldu')
    env = dict(os.environ)
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
                'GIT_PREFIX', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(key, None)
    env.update(TUR_KOK=str(tree), PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = str(root / '.venv/bin') + os.pathsep + env.get('PATH', '')
    with (evidence / 'stdout.txt').open('w') as out, (evidence / 'stderr.txt').open('w') as err:
        process = subprocess.Popen(['bash', str(command_file)], cwd=tree, env=env,
                                   stdout=out, stderr=err, start_new_session=True)
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            except ProcessLookupError:
                pass
            raise ValueError('kabul süre aşımı; kırmızı mutasyon sayılmaz')
    if git(tree, 'rev-parse', 'HEAD') != git(root, 'rev-parse', 'HEAD'):
        raise ValueError('ölçüm sırasında HEAD değişti')
    return process.returncode


def manifest_oku(tree, contract, sha):
    path = tree / MANIFEST
    if (path.is_symlink() or not path.resolve().is_relative_to(tree) or not path.is_file()
            or git(tree, 'ls-tree', sha, '--', MANIFEST).split(' ', 1)[0] != '100644'
            or path.stat().st_size > 262144):
        raise ValueError('mutasyon manifesti yok/geçersiz veya 262144 bayttan büyük')
    raw = path.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, dict) or type(data.get('surum')) is not int or data['surum'] != 1:
        raise ValueError('manifest surum = 1 olmalı')
    if data.get('HEAD', sha) != sha:
        raise ValueError('manifest HEAD uyuşmuyor')
    mutations = data.get('mutasyonlar')
    if not isinstance(mutations, list) or not MIN_MUTASYON <= len(mutations) <= MAX_MUTASYON:
        raise ValueError(f'manifest {MIN_MUTASYON}..{MAX_MUTASYON} mutasyon içermeli')
    seen, changes, locations = set(), set(), {}
    for m in mutations:
        if not isinstance(m, dict) or any(not isinstance(m.get(k), str) for k in
                ('davranis', 'dosya', 'bul', 'degistir', 'beklenen')):
            raise ValueError('mutasyon alanları dize olmalı')
        behavior = m['davranis'].strip().casefold()
        if not behavior or behavior in seen or len(behavior) > 200:
            raise ValueError('davranis boş/tekrar veya çok uzun')
        seen.add(behavior)
        name = m['dosya']
        parts = PurePosixPath(name).parts
        if (not parts or PurePosixPath(name).is_absolute() or str(PurePosixPath(name)) != name
                or any(p in ('.', '..', '.git', 'tests', 'test') or p.startswith(('.tur', '.env', 'test_')) for p in parts)
                or name.endswith(('.env', '.pem', '.key', '_test.py'))
                or name in KOPRU or parts[0] in ('reports', 'prompts')
                or name in ('AGENTS.md', 'CLAUDE.md')):
            raise ValueError('mutasyon hedefi ürün dosyası değil/güvenli değil')
        allowed = contract.get('urun_yollari', [])
        if not any(name == p or name.startswith(p.rstrip('/') + '/') or fnmatch.fnmatchcase(name, p) for p in allowed):
            raise ValueError('mutasyon hedefi izinli ürün kapsamı dışında')
        target = tree / name
        mode = git(tree, 'ls-tree', sha, '--', name).split(' ', 1)[0]
        if mode not in ('100644', '100755') or not target.resolve().is_relative_to(tree) or target.is_symlink():
            raise ValueError('mutasyon hedefi tracked normal dosya değil')
        if (m['beklenen'] != 'kirmizi' or not m['bul'] or m['bul'] == m['degistir']
                or max(len(m['bul']), len(m['degistir'])) > 65536):
            raise ValueError('mutasyon beklenen=kirmizi, dolu bul ve gerçek değişim içermeli')
        change = (name, m['bul'], m['degistir'])
        if change in changes:
            raise ValueError('aynı mutasyon farklı etiketle tekrarlanamaz')
        changes.add(change)
        content, literal = target.read_bytes(), m['bul'].encode()
        if content.count(literal) != 1:
            raise ValueError('bul tam dizesi HEAD ürün dosyasında yalnız bir kez bulunmalı')
        span = (content.index(literal), content.index(literal) + len(literal))
        if any(span[0] < end and start < span[1] for start, end in locations.get(name, [])):
            raise ValueError('mutasyonlar aynı/örtüşen ürün bölgesini tekrar hedefleyemez')
        locations.setdefault(name, []).append(span)
    return raw, mutations


def olc(root, contract_path, contract):
    sha = git(root, 'rev-parse', 'HEAD')
    ident = sha[:12] + '-' + uuid.uuid4().hex[:8]
    evidence = root / 'reports' / ('gorev-muhur-' + ident)
    evidence.mkdir(parents=True)
    tree = contract_path.parent / 'olcumler' / ident / 'agac'
    result = {'faz': contract['faz'], 'HEAD': sha, 'worktree': str(tree),
              'komut': contract['kabul'], 'esik': 'çıkış kodu = 0',
              'sozlesme_sha256': sha256(contract_path.read_bytes()),
              'minimum_mutasyon': MIN_MUTASYON, 'rc': None, 'hata': ''}
    mutant_result = {'HEAD': sha, 'minimum': MIN_MUTASYON, 'mutasyonlar': [], 'hata': ''}
    start = time.monotonic()
    deadline = start + contract['kabul_sure_saniye']
    try:
        if urun_kirli(root):
            raise ValueError('ana ürün ağacı/manifest/kabul HEAD ile uyuşmuyor (kirli)')
        agac(root, tree, sha)
        result['olculen_HEAD'] = git(tree, 'rev-parse', 'HEAD')
        result['baslangic_status'] = git(tree, 'status', '--porcelain', '--untracked-files=all')
        command_file = evidence / 'kabul.sh'
        command_file.write_text(contract['kabul'] + '\n')
        result['rc'] = kabul(tree, evidence, command_file, contract, root, deadline)
        result['son_status'] = git(tree, 'status', '--porcelain', '--untracked-files=all')
        if result['rc'] != 0:
            raise ValueError('mutasyonsuz HEAD kabulü yeşil değil')
        if git(tree, 'diff', 'HEAD', '--name-only'):
            raise ValueError('yeşil kabul tracked dosyaları değiştirdi')
        raw, mutations = manifest_oku(tree, contract, sha)
        result['manifest_sha256'] = sha256(raw)
        (evidence / 'manifest.json').write_bytes(raw)
        for i, m in enumerate(mutations, 1):
            sub = evidence / f'M{i:02d}'
            sub.mkdir()
            copy = tree.parent / f'mutant-{i:02d}'
            agac(root, copy, sha)
            target = copy / m['dosya']
            original = target.read_bytes()
            entry = {**m, 'HEAD': sha, 'worktree': str(copy), 'rc': None,
                     'once_sha256': sha256(original), 'hata': '', 'geri_alindi': False}
            mutant_result['mutasyonlar'].append(entry)
            try:
                target.write_bytes(original.replace(m['bul'].encode(), m['degistir'].encode(), 1))
                entry['mutant_sha256'] = sha256(target.read_bytes())
                diff = git(copy, 'diff', '--no-ext-diff', '--no-textconv', 'HEAD', '--', m['dosya'])
                (sub / 'mutasyon.diff').write_text(diff + '\n')
                entry['komut'] = contract['kabul']
                entry['stdout'] = str((sub / 'stdout.txt').relative_to(root))
                entry['stderr'] = str((sub / 'stderr.txt').relative_to(root))
                entry['rc'] = kabul(copy, sub, command_file, contract, root, deadline)
                if entry['rc'] <= 0:
                    raise ValueError('canlı kalan mutant veya sinyalle kesilen komut; normal rc > 0 gerekli')
                if git(copy, 'diff', 'HEAD', '--name-only') != m['dosya']:
                    raise ValueError('mutasyon kabulü başka tracked dosyayı değiştirdi')
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                entry['hata'] = str(error)
            finally:
                # Kabul hedefi symlink'e çevirdiyse geri yazım dışarı taşamaz.
                if target.is_symlink() or not target.resolve().is_relative_to(copy):
                    entry['hata'] = 'mutasyon hedefi kabul sırasında güvenli sınırdan çıktı'
                else:
                    target.write_bytes(original)
                    entry['son_sha256'] = sha256(target.read_bytes())
                restored = git(copy, 'diff', '--no-ext-diff', '--no-textconv', 'HEAD')
                (sub / 'geri-alma.diff').write_text(restored)
                entry['geri_alindi'] = not restored and entry.get('son_sha256') == entry['once_sha256']
            if entry['hata'] or not entry['geri_alindi']:
                raise ValueError(entry['hata'] or 'mutant geri alınamadı')
        if git(root, 'rev-parse', 'HEAD') != sha or urun_kirli(root):
            raise ValueError('ölçüm sırasında ana HEAD/ürün değişti')
        if sha256(contract_path.read_bytes()) != result['sozlesme_sha256']:
            raise ValueError('ölçüm sırasında sözleşme değişti')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result['hata'] = str(error)
        mutant_result['hata'] = str(error)
    result['sure_saniye'] = round(time.monotonic() - start, 3)
    result['karar'] = 'bitti' if result['rc'] == 0 and not result['hata'] else 'devam'
    result['kanit'] = str(evidence.relative_to(root))
    yaz(evidence / 'mutasyon.json', mutant_result)
    yaz(evidence / 'olcum.json', result)
    # Asıl kayıt profil kökündedir; inceleyicinin reports yazımı kararı değiştiremez.
    hashes = {p.name if p.parent == evidence else str(p.relative_to(evidence)): sha256(p.read_bytes())
              for p in evidence.rglob('*') if p.is_file()}
    yaz(contract_path.parent / 'son-olcum.json', {'olcum': result, 'hashler': hashes})
    yaz(root / 'reports/gorev-muhur-son.json', result)
    return result


def kaydi_dogrula(root, contract_path):
    cache = json.loads((contract_path.parent / 'son-olcum.json').read_text())
    result = cache['olcum']
    if result['HEAD'] != git(root, 'rev-parse', 'HEAD') or urun_kirli(root):
        raise ValueError('ölçüm sonrası HEAD/ürün/manifest uyuşmuyor')
    if result['sozlesme_sha256'] != sha256(contract_path.read_bytes()):
        raise ValueError('ölçüm sonrası sözleşme uyuşmuyor')
    evidence = root / result['kanit']
    for name, digest in cache['hashler'].items():
        path = evidence / name
        if path.is_symlink() or sha256(path.read_bytes()) != digest:
            raise ValueError('ölçüm kanıtı inceleme sırasında değişti')
    return result


def main():
    root = Path.cwd().resolve()
    contract_path = Path(os.environ['TUR_GOREV_SOZLESME']).resolve()
    contract = json.loads(contract_path.read_text())
    if sys.argv[1:] == ['--olc']:
        result = olc(root, contract_path, contract)
        print(f"Görev ön ölçüm: {result['karar']} HEAD {result['HEAD']}; {result['kanit']}/olcum.json", file=sys.stderr)
        return 0
    summary = Path(sys.argv[1])
    text = summary.read_text() if summary.exists() else ''
    decision = root / '.tur-faz-sonuc'
    lines = decision.read_text().splitlines() if decision.exists() else []
    fid = contract['faz']
    matching = [re.fullmatch(re.escape(fid) + r'\s+(bitti|devam|engelli)\b.*', s) for s in lines]
    valid = len(matching) == 1 and matching[0] is not None
    verdict = matching[0].group(1) if valid else 'belirsiz'
    finished = 'DONGU_BITTI' in text
    if verdict != 'bitti' and not finished:
        return 0
    if not lines and finished:
        verdict = 'bitti'
    result = {'HEAD': git(root, 'rev-parse', 'HEAD'), 'karar': 'devam', 'rc': None, 'hata': ''}
    try:
        if verdict != 'bitti':
            raise ValueError('inceleyici kararı bitti değil veya tek görevle uyuşmuyor')
        result = kaydi_dogrula(root, contract_path)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        result = {**result, 'karar': 'devam', 'hata': str(error)}
    passed = result['karar'] == 'bitti' and not result['hata']
    sha = result['HEAD']
    reason = (f"görev mührü {'✓' if passed else '✗'} HEAD {sha} temiz worktree yeniden ölçüm rc={result['rc']}; "
              f"kanıt {result.get('kanit', 'ön ölçüm yok')}/olcum.json; mutasyon minimum={MIN_MUTASYON}; {result['hata']}")
    decision.write_text(f"{fid} {'bitti' if passed else 'devam'} · {reason}\n")
    with (root / 'reports/muhur-kapisi.log').open('a') as log:
        log.write(f"{fid} · {'bitti' if passed else 'devam'} · {reason}\n")
    if not passed:
        summary.write_text(text.replace('DONGU_BITTI', 'GOREV_DEVAM') + '\n' + reason + '\n')
        with (root / 'ACIK_SORUNLAR.md').open('a') as issues:
            issues.write(f"\n## Görev mührü — {fid}\n\n{reason}. Kabulü/manifesti düzelt; commit sürücü tarafından atılır.\n")
    print(reason, file=sys.stderr)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        print(f'Görev mührü kurulamadı: {error}. Sözleşmeyi incele; divan dongu gorev --help.', file=sys.stderr)
        raise SystemExit(3)
