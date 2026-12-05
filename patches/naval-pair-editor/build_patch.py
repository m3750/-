"""Build the integrated DCM90s editor patch from the two author archives and the project's Windows runtime."""
import argparse
import hashlib
import importlib.util
import io
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
POL, HAI = 'sov_polnocny_c', 'roc_ptg_haiou'
KO = {POL: '폴노츠니-C급', HAI: '하이오우급'}
EN = {POL: 'Polnocny-C', HAI: 'Hai Ou'}
CLASS = {POL: '폴노츠니-C급 중형 상륙함 (프로젝트 773)', HAI: '하이오우급 미사일정'}
LONG_EN = {POL: 'Project 773 Polnocny-C medium landing ship', HAI: 'Hai Ou-class missile boat'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(args):
    spec = importlib.util.spec_from_file_location('naval_source', args.preparer)
    prep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prep)
    files, hashes, tables = {}, {}, {}
    for key, src in [(POL, args.polnocny), (HAI, args.haiou)]:
        original = prep.load_source(src, key)
        prepared = prep.prepare(src, key)
        for rel, data in sorted(prepared.items()):
            if rel == '_info.ini':
                continue
            if rel.startswith(('language_en/', 'language_ko/')):
                text = data.decode('utf-8-sig')
                target = text.splitlines()[0].removeprefix('#!extend ')
                if not re.fullmatch(r'language_(?:en|ko)/(?:vessel_names|unit_class_names|systemgroups|ammunition_names)\.ini', target):
                    raise ValueError('Unexpected locale table ' + target)
                ko = rel.startswith('language_ko/')
                for section in re.findall(r'^\[([^\]]+)\]', text, re.M):
                    pairs = prep.section(data, section)
                    if target.endswith('/vessel_names.ini'):
                        pairs.setdefault('NatoDefault', pairs['Default'])
                    for field, old in pairs.items():
                        value = old
                        if target.endswith('/vessel_names.ini'):
                            if field in ('Default', 'NatoDefault'):
                                value = (f'{CLASS[key]},{KO[key]}' if ko
                                         else f'{LONG_EN[key]} ({KO[key]}),{EN[key]} ({KO[key]})')
                            elif re.fullmatch(r'Variant\d+', field):
                                code = old.split(',')[0].strip()
                                if not re.fullmatch(r'(?:SDK|FABG)-\d+', code):
                                    raise ValueError('Unexpected hull label ' + code)
                                label = f'{KO[key]} {code}' if ko else f'{code} ({EN[key]} / {KO[key]})'
                                value = label + ',' + label
                        tables.setdefault(target, []).append([section, field, [old], value])
                continue
            if rel == 'CREDITS.txt':
                rel = f'dcm90_credits/{key}.txt'
            if rel.endswith('_variants.ini'):
                # Plain section headers are valid even with INI readers that retain inline comments.
                data = re.sub(rb'(?m)^(\[(?:Default|Variant\d+)\])[ \t]+//[^\r\n]*', rb'\1', data)
            if rel in files:
                raise ValueError('Asset name collision ' + rel)
            files[rel] = data
            hashes[rel] = {'new': digest(data), 'compatible': sorted({
                digest(item) for item in (original.get(rel), prepared.get(rel)) if item is not None
            })}
        for lang in ('ko', 'en'):
            rel = f'language_{lang}/unit_class_names.ini'
            value = CLASS[key] if lang == 'ko' else f'{LONG_EN[key]} ({KO[key]})'
            tables.setdefault(rel, []).append(['DisplayClassNames', key, [], value])
    payload = io.BytesIO()
    with ZipFile(payload, 'w', ZIP_DEFLATED) as inner:
        for name, data in sorted(files.items()):
            inner.writestr(name, data)
    manifest = json.dumps({'assets': hashes, 'tables': tables}, ensure_ascii=False, indent=1)
    prefix = 'DCM90s_NavalPair/'
    with ZipFile(args.output, 'w', ZIP_DEFLATED) as out:
        for name in ('01_Install.cmd', '02_Check.cmd', '03_Undo.cmd', '사용법.txt',
                     'tools/launch.cmd', 'tools/start.py', 'tools/locations.py', 'tools/transaction.py',
                     'tools/locale_ini.py', 'tools/repair.py'):
            out.write(HERE / name, prefix + name)
        out.writestr(prefix + 'tools/manifest.json', manifest.encode('utf-8'))
        out.writestr(prefix + 'tools/payload.zip', payload.getvalue())
        with ZipFile(args.runtime) as runtime:
            entries = {name.split('/runtime/', 1)[1]: name for name in runtime.namelist()
                       if '/runtime/' in name and '/' not in name.split('/runtime/', 1)[1] and not name.endswith('/')}
            for required in ('LICENSE.txt', 'python.exe', 'python311.dll', 'python311.zip', 'python311._pth'):
                if required not in entries:
                    raise ValueError('Missing Windows runtime component ' + required)
            for filename, name in sorted(entries.items()):
                out.writestr(prefix + 'runtime/' + filename, runtime.read(name))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('preparer', 'polnocny', 'haiou', 'runtime', 'output'):
        parser.add_argument(arg, type=Path)
    build(parser.parse_args())
