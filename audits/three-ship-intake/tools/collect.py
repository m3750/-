"""Collect three subscribed Sea Power units and compare the previous inventory."""
import argparse
import csv
import gzip
import hashlib
import io
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from steam_paths import locate, steam_locations

TARGETS = {'3844572609': '프로젝트 1293', '3689494996': 'BPK 아조프', '3606718549': '리더급'}
TEXT = {'.ini', '.json', '.tsv', '.csv', '.xml', '.txt', '.yaml', '.yml'}
SKIP_EXT = {'.dll', '.exe', '.cmd', '.bat', '.ps1', '.py', '.com', '.lnk', '.sh', '.msi'}
SKIP_DIR = {'missions', 'campaigns', 'scenarios', '.git', '__pycache__'}


def table(archive, name, headers, rows):
    with archive.open(name, 'w') as binary:
        with io.TextIOWrapper(binary, encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(rows)


def baseline():
    old = defaultdict(dict)
    with gzip.open(HERE / 'previous.csv.gz', 'rt', encoding='utf-8-sig', newline='') as stream:
        for library, wid, rel, size, digest in csv.reader(stream):
            old[(library, wid)][rel.casefold()] = (rel, int(size), digest)
    return old


def files_in(folder, errors):
    def error(exc):
        errors.append(str(exc))
    for parent, dirs, files in os.walk(folder, onerror=error):
        base = Path(parent)
        dirs[:] = sorted(d for d in dirs if not (base/d).is_symlink() and not d.startswith('.'))
        for name in sorted(files):
            p = base / name
            if not p.is_symlink() and p.is_file():
                yield p


def inspect(archive, dest, src, need_hash):
    before = src.stat()
    digest = hashlib.sha256() if need_hash else None
    if dest:
        with src.open('rb') as inp, archive.open(dest, 'w', force_zip64=True) as out:
            while block := inp.read(1024 * 1024):
                if digest:
                    digest.update(block)
                out.write(block)
    elif need_hash:
        with src.open('rb') as inp:
            digest = hashlib.file_digest(inp, 'sha256')
    after = src.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise OSError('파일이 읽는 동안 바뀌었습니다. Steam 다운로드 완료 후 다시 실행하세요.')
    return before.st_size, digest.hexdigest() if digest else ''


def collect(roots, outdir):
    old = baseline()
    old_by_id = defaultdict(list)
    for library, wid in old:
        old_by_id[wid].append(library)
    folders = [(f'Steam-{i}', f) for i, root in enumerate(roots, 1)
               for f in sorted(root.iterdir()) if f.name.isascii() and f.name.isdigit() and f.is_dir() and not f.is_symlink()]
    if not folders:
        raise ValueError('Steam 창작마당 폴더에 구독 항목이 없습니다.')
    changes, copied, errors = [], [], []
    present, valid_units = set(), set()
    for lib, folder in folders:
        present.add(folder.name)
    missing = TARGETS.keys() - present
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=outdir, suffix='.part', delete=False) as tmp:
        scratch = Path(tmp.name)
    try:
        with ZipFile(scratch, 'w', ZIP_DEFLATED, compresslevel=3) as z:
            for lib, folder in folders:
                wid = folder.name
                previous_sources = old_by_id.get(wid, [])
                ref = lib if lib in previous_sources else previous_sources[0] if len(previous_sources) == 1 else None
                prev = old.get((ref, wid), {})
                seen, problems = set(), []
                new_mod = not previous_sources
                if new_mod:
                    changes.append([lib, wid, '새 구독 폴더', '', '', ''])
                if previous_sources and ref is None:
                    problems.append('이전 자료에 복수 설치본이 있어 버전 비교를 보류했습니다.')
                for p in files_in(folder, problems):
                    rel = p.relative_to(folder)
                    name = rel.as_posix()
                    key = name.casefold()
                    seen.add(key)
                    before = prev.get(key)
                    include = (wid in TARGETS and p.suffix.lower() not in SKIP_EXT
                               and not any(s.lower() in SKIP_DIR for s in rel.parts))
                    dest = f'원본/{lib}/{wid}/{name}' if include else None
                    try:
                        size, digest = inspect(z, dest, p, include or bool(before and before[2]))
                    except OSError as exc:
                        if include:
                            raise OSError(f'{TARGETS[wid]} 원본 읽기 실패 · {name} · {exc}') from exc
                        problems.append(name + ' · ' + str(exc))
                        continue
                    if include:
                        copied.append([lib, wid, name, size, digest])
                        if len(rel.parts) == 2 and rel.parts[0].lower() == 'vessels' and p.suffix.lower() == '.ini' and not p.stem.lower().endswith(('_variants','_names','_mounts')):
                            valid_units.add(wid)
                    if not new_mod and ref is not None:
                        if before is None:
                            changes.append([lib, wid, '파일 추가', name, '', size])
                        elif before[2] and digest != before[2]:
                            changes.append([lib, wid, '내용 변경', name, before[2], digest])
                        elif not before[2] and size != before[1]:
                            changes.append([lib, wid, '크기 변경', name, before[1], size])
                if not problems:
                    for key in sorted(prev.keys() - seen):
                        changes.append([lib, wid, '파일 사라짐', prev[key][0], prev[key][1], ''])
                errors.extend([lib, wid, msg] for msg in problems)
            for wid in sorted(old_by_id.keys() - present):
                changes.append(['', wid, '검색한 라이브러리에 폴더 없음', '', '', ''])
            table(z, '대상_3종.csv', ['창작마당 ID','함급','결과'], [
                [wid, label, '원본 수집' if wid in valid_units else '폴더 없음' if wid in missing else '함정 INI 미확인']
                for wid, label in TARGETS.items()])
            table(z, '원본파일.csv', ['라이브러리','창작마당 ID','파일','크기','SHA256'], copied)
            table(z, '기존구독_변경.csv', ['라이브러리','창작마당 ID','상태','파일','이전','현재'], changes)
            table(z, '읽기오류.csv', ['라이브러리','창작마당 ID','내용'], errors)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        final = outdir / ('DCM90s_함선3종_결과_' + stamp + '.zip')
        scratch.rename(final)
        print(f'함정 INI 확인 {len(valid_units)}/3 · 구독 비교 {len(changes)}행 · 기타 읽기 오류 {len(errors)}건', flush=True)
        for wid in TARGETS.keys() - valid_units:
            print('원본 추가 확인 ·', TARGETS[wid], wid)
        print('보낼 파일', final.resolve())
        return final
    finally:
        scratch.unlink(missing_ok=True)


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('roots', nargs='*')
    args.add_argument('--out', type=Path, default=HERE.parent)
    opts = args.parse_args()
    try:
        roots = locate(opts.roots or steam_locations())
        if not roots:
            roots = locate([input('steamapps/workshop/content/1286220 폴더 위치를 입력하세요.\n> ')])
        if not roots:
            raise ValueError('Sea Power 창작마당 경로를 찾지 못했습니다.')
        collect(roots, opts.out)
    except (OSError, ValueError, EOFError) as exc:
        print('수집 중단 ·', exc)
        sys.exit(1)
