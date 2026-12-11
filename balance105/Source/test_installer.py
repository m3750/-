"""Exercise the release on a temporary Steam library and optional older extracted INIs."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

J16 = 'aircraft/d9_plaaf_j-16_390a0a_e.ini'

def run(release, baseline, host, native, *older):
    sys.path.insert(0, str(release.resolve()))
    import install
    from ini_delta import canonical, edit
    rules = json.loads((release/'delta.json').read_text(encoding='utf8'))
    fields = rules[J16]['fields']
    with tempfile.TemporaryDirectory() as tmp:
        steamapps = Path(tmp)/'한글 라이브러리'/ 'steamapps'
        game = steamapps/'common'/'Sea Power'
        assets = game/'Sea Power_Data'/'StreamingAssets'
        src = assets/'DCM_UnitUnlock_Kotlin'
        target = assets/install.NAME
        src.mkdir(parents=True)
        (game/'Sea Power.exe').touch()
        shutil.copy2(host, src/'SeaPower.UnitUnlock.dll')
        shutil.copy2(baseline/'dcm90_registry.tsv', src)
        native_copy = steamapps/'workshop/content/1286220/3813157776/DynamicCampaignMod.dll'
        native_copy.parent.mkdir(parents=True)
        shutil.copy2(native, native_copy)
        for name in rules:
            (src/name).parent.mkdir(exist_ok=True)
            shutil.copy2(baseline/name, src/name)
        original = install.installed_files(src)
        def apply(applied, current, skipped):
            source_before = install.installed_files(src)
            with contextlib.redirect_stdout(io.StringIO()):
                install.install(game)
            report = (target/install.REPORT).read_text(encoding='utf-8-sig')
            assert report.splitlines()[0] == f'INI {len(rules)}개 중 적용 {applied}, 기존 값이 목표와 일치 {current}, 보류 {skipped}', report
            assert install.installed_files(src) == source_before
            assert len(list(target.glob('*.dll'))) == 6
            return report
        apply(39, 0, 0)
        for name, rule in rules.items():
            assert edit((target/name).read_bytes(),rule['fields'],reverse=True) == (src/name).read_bytes()
        first = install.installed_files(target)
        apply(39, 0, 0)
        assert install.installed_files(target) == first
        print('PASS baseline 39/39 INIs, exact reversible bytes, original files intact, repeat install')
        # Old installers recorded only files they deployed, without the new report.
        (target/install.REPORT).unlink()
        (target/install.MARKER).write_text(json.dumps(install.installed_files(target)),encoding='utf8')
        apply(39, 0, 0)
        assert install.installed_files(target) == first
        print('PASS upgrade from earlier overlay manifest without removal')
        for root in older:
            names = [name for name in rules if (root/name).is_file()]
            assert J16 in names
            for name in names:
                shutil.copy2(root/name, src/name)
            assert canonical((src/J16).read_bytes()) != rules[J16]['source']
            apply(39, 0, 0)
            for name in names:
                rule = rules[name]
                raw = (src/name).read_bytes()
                changes = rule.get('known_sources',{}).get(canonical(raw),rule['fields'])
                assert edit((target/name).read_bytes(), changes, reverse=True) == raw
                shutil.copy2(baseline/name, src/name)
            print(f'PASS archived copy with {len(names)} relevant INIs including distinct J-16 and Type 052C; other bytes preserved')
        # Synthetic cases test edge conditions that are not in the submitted archives.
        sample = src/J16
        raw = sample.read_bytes()
        text = '[Performance]\r\nMachLimit = 2.00 ; keep\r\nSpeedAndRange_Afterburner = 2.40, 0.65 // keep\r\n[Mesh]\r\nPath=legacy_mesh\r\n'
        for bom, encoding in [(b'\xef\xbb\xbf','utf8'),(b'\xff\xfe','utf-16-le'),(b'\xfe\xff','utf-16-be')]:
            sample.write_bytes(bom + text.encode(encoding))
            apply(39, 0, 0)
            assert (target/J16).read_bytes() == bom + text.replace('2.40,','2.0,').encode(encoding)
        print('PASS mixed target/old fields; UTF-8 and UTF-16 BOMs, CRLF, comments and range component preserved')
        sample.write_bytes(edit(raw,fields))
        apply(38, 1, 0)
        assert not (target/J16).exists()
        for body,reason in [(text.replace('2.00 ;','1.8 ;'),'현재 1.8'),
                            (text.replace('[Mesh]','MachLimit=2.4\n[Mesh]'),'키 중복'),
                            (text+'[Performance]\n','섹션 중복'),
                            (text.replace('MachLimit','Unrelated'),'필드 없음'),
                            (text.replace('2.40,','2.4oops,'),'숫자 형식')]:
            sample.write_bytes(body.encode())
            report = apply(38, 0, 1)
            assert J16 in report and reason in report and not (target/J16).exists()
        sample.unlink()
        assert '원본 파일 없음' in apply(38, 0, 1) and not (target/J16).exists()
        sample.write_bytes(raw)
        apply(39, 0, 0)
        assert install.installed_files(src) == original
        print('PASS target value, unknown value, duplicates, missing/malformed content; obsolete INI removed, other 38 applied')
        def refuses():
            prior = install.installed_files(target)
            try:
                install.install(game)
            except ValueError:
                assert prior == install.installed_files(target)
            else:
                raise AssertionError('invalid installation unexpectedly accepted')
        native_copy.write_bytes(b'other-stock-build')
        refuses()
        shutil.copy2(native, native_copy)
        (target/'unexpected.txt').touch()
        refuses()
        (target/'unexpected.txt').unlink()
        install.install(game, True)
        install.install(game, True)
        assert not target.exists() and original == install.installed_files(src)
        print('PASS unexpected native build, locally edited overlay, rollback, repeat removal')

if __name__ == '__main__':
    run(*(Path(arg) for arg in sys.argv[1:]))
