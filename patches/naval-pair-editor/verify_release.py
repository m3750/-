"""Test the shipped ZIP against an existing DCM90s registry and Korean localization tables."""
import argparse
import configparser
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

UNITS = [('sov_polnocny_c', '폴노츠니', 8, 'Soviet'), ('roc_ptg_haiou', '하이오우', 50, 'RoC')]


def read_ini(path):
    ini = configparser.ConfigParser(interpolation=None, strict=False, comment_prefixes=('#', ';', '//'),
                                    inline_comment_prefixes=('//',))
    ini.read(path, encoding='utf-8-sig')
    return ini


def snapshot(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}


def verify(archive, tables, registry, cases=None):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(root)
        app = root / 'DCM90s_NavalPair'
        host = root / 'Sea Power/Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin'
        (host / 'vessels').mkdir(parents=True)
        shutil.copyfile(registry, host / 'dcm90_registry.tsv')
        for lang in ('language_en', 'language_ko'):
            shutil.copytree(tables / lang, host / lang)
        untouched = host / '_info.ini'
        untouched.write_text('[Language_ko]\nName=통합판\n', encoding='utf-8')
        for lang in ('language_en', 'language_ko'):
            with (host / lang / 'vessel_names.ini').open('ab') as f:
                f.write('\n[keep_custom_ship]\nDefault=사용자 정의,보존\n'.encode())
        before = snapshot(host)
        env = dict(os.environ, LOCALAPPDATA=str(root / 'journal'))

        def run(action, good=True):
            p = subprocess.run([sys.executable, '-B', str(app / 'tools/start.py'), action, str(host)],
                               capture_output=True, encoding='utf-8', env=env)
            if (p.returncode == 0) != good:
                raise ValueError(p.stdout + p.stderr)
            return p.stdout

        assert '적용 가능' in run('check')
        assert snapshot(host) == before
        run('apply')
        after = snapshot(host)
        assert untouched.read_text() == '[Language_ko]\nName=통합판\n'
        assert before[Path('dcm90_registry.tsv')] == after[Path('dcm90_registry.tsv')]
        assert '추가로 적용할 파일 0개' in run('check')
        assert '변경할 파일 0개' in run('apply')
        lines = []
        for key, term, count, nation in UNITS:
            vessel = host / 'vessels' / (key + '.ini')
            assert read_ini(vessel)['General']['UnitType'] == 'Vessel'
            variants = read_ini(host / 'vessels' / (key + '_variants.ini'))
            assert int(variants['General']['NumberOfVariants']) == count
            assert (host / 'ui/profiles' / (key + '.png')).read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
            for lang in ('language_ko', 'language_en'):
                names = read_ini(host / lang / 'vessel_names.ini')
                assert names['keep_custom_ship']['Default'] == '사용자 정의,보존'
                assert term in read_ini(host / lang / 'unit_class_names.ini')['DisplayClassNames'][key]
                unit = names[key]
                for field in ('Default', 'NatoDefault'):
                    assert all(term in x for x in unit[field].split(','))
                assert len([k for k in unit if re.fullmatch(r'variant\d+', k)]) == count
                for i in range(1, count + 1):
                    field = 'Variant' + str(i)
                    assert field in variants
                    assert variants[field].get('Nation', variants['Default']['Nation']) == nation
                    span = variants[field].get('ServiceDate', variants['Default']['ServiceDate']).split('|')
                    assert int(span[0]) <= 1985 <= int(span[1])
                    assert not variants[field].get('HiddenIn', '').strip()
                    display, short = unit[field].split(',')
                    code = re.search(r'(?:SDK|FABG)-\d+', display)[0]
                    assert term in display and term in short and code in short
                    lines.append('\t'.join((display, unit['Default'].split(',')[1], term, code)))
        if cases:
            cases.write_text('\n'.join(lines) + '\n', encoding='utf8')
        assert snapshot(host) == after
        run('undo')
        assert snapshot(host) == before
        bad = host / 'vessels/roc_ptg_haiou.ini'
        bad.write_text('[General]\ncustom=keep\n')
        conflicting = snapshot(host)
        assert '수정본' in run('apply', False)
        assert snapshot(host) == conflicting
        print('PASS · 2 classes, 58 hulls, KO + EN, 1985 filters, PNGs, check, reinstall, undo and conflict protection.')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for arg in ('archive', 'tables', 'registry'):
        p.add_argument(arg, type=Path)
    p.add_argument('--cases', type=Path)
    a = p.parse_args()
    verify(a.archive, a.tables, a.registry, a.cases)
