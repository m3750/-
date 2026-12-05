"""Exercise the distributed installer using a DCM host, an unmodified roster and original locale files."""
import argparse
import hashlib
import os
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree(root):
    return {p.relative_to(root).as_posix():digest(p.read_bytes()) for p in root.rglob('*') if p.is_file()}


def validate(kit, host, registry_archive, locale_root, probe=None):
    sys.path.insert(0,str((kit/'tools').resolve()))
    from repair import assemble
    from transaction import run
    from locale_ini import decode,layout
    spec = json.loads((kit/'tools/manifest.json').read_bytes())
    with TemporaryDirectory() as folder:
        root = Path(folder)/'DCM_UnitUnlock_Kotlin'
        (root/'vessels').mkdir(parents=True)
        shutil.copyfile(host,root/'SeaPower.UnitUnlock.dll')
        with ZipFile(registry_archive) as z:
            registry = z.read(next(k for k in z.namelist() if k.endswith('dcm90_registry.tsv')))
        (root/'dcm90_registry.tsv').write_bytes(registry)
        for lang in ('ko','en'):
            for rel in [k for k in spec['tables'] if k.startswith('language_'+lang+'/')]:
                if (locale_root/rel).is_file():
                    (root/rel).parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(locale_root/rel,root/rel)
        before = tree(root)
        state = Path(folder)/'journal'
        checked = run('check',root,state)
        assert before == tree(root)
        installed = run('apply',root,state)
        after = tree(root)
        assert not assemble(root)[0] and before != after
        run('apply',root,state)
        assert after == tree(root)
        assert (root/'dcm90_registry.tsv').read_bytes().startswith(registry)
        for row in spec['registry']:
            uid = row[0]
            assert (root/'dcm90_registry.tsv').read_text('utf-8-sig').splitlines().count('\t'.join(row)) == 1
            assert [after['vessels/'+uid+tail] for tail in ('.ini','_variants.ini')] == row[-2:]
            assert after['ui/profiles/'+uid+'.png'] == spec['assets']['ui/profiles/'+uid+'.png']
            assert (root/'ui/profiles'/(uid+'.png')).read_bytes().startswith(b'\x89PNG')
        for table, edits in spec['tables'].items():
            _,slots,_ = layout(decode((root/table).read_bytes())[0])
            for sec,key,_,new in edits:
                assert all(row[-1] == new for row in slots[sec.casefold(),key.casefold()])
        for f in (root/'systems').glob('*.ini'):
            t = f.read_text(); assert t.startswith('#!extend systems/') and '[General]' not in t
        systems = {h.casefold() for f in (root/'systems').glob('*.ini') for h in re.findall(r'^\[([^\]]+)\]',f.read_text(),re.M)}
        for f in (root/'vessels').glob('*.ini'):
            text = f.read_text('utf-8-sig')
            for key,val in re.findall(r'^(SystemName|Ammunition\d*)=(d489[\w.-]+)',text,re.M):
                if key == 'SystemName': assert val.casefold() in systems
                else: assert (root/'ammunition'/(val+'.ini')).is_file()
            if '_variants' in f.stem:
                assert len(re.findall(r'^\[Variant\d+\]',text,re.M)) == int(re.search(r'NumberOfVariants=(\d+)',text)[1])
        if probe:
            import subprocess
            command = [str(probe.resolve()), str(root), str(kit/'tools/wide.tsv')]
            if os.name != 'nt':
                command.insert(0,'mono')
            subprocess.run(command,check=True)
        # Preserve later user edits even when undo is requested.
        rel='vessels/wp_bpk_azov.ini'
        original=(root/rel).read_bytes()
        (root/rel).write_bytes(original+b'\n# user edit')
        edited=tree(root)
        try: run('undo',root,state)
        except ValueError: pass
        else: raise AssertionError('Unexpected undo over edited file')
        assert tree(root) == edited
        (root/rel).write_bytes(original)
        run('undo',root,state)
        assert before == tree(root)
        print(checked[0], installed[0], 'idempotence, conflict prevention and byte-exact rollback passed.')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('kit','host','registry_archive','locale_root','probe'):
        p.add_argument(name,type=Path,nargs='?' if name=='probe' else None)
    a = p.parse_args()
    validate(a.kit,a.host,a.registry_archive,a.locale_root,a.probe)
