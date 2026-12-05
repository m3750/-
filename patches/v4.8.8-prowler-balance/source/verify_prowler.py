"""Run the cumulative installer on a temporary fixture from the DCM104 release."""
import io
import sys
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from delta import sha
from prowler import VARIANTS, field, plan_prowler
from transaction import run


def verify(archive):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        mod = root / 'DCM_UnitUnlock_Kotlin'
        state = root / 'state'
        (mod / 'vessels').mkdir(parents=True)
        (mod / 'aircraft').mkdir()
        (mod / 'systems/sensors').mkdir(parents=True)
        aliases = ('d9_usn_ea-6b_29452b', 'd9_usn_ea-6b_29452b_e')
        units = list(aliases) + [variant[1] for variant in VARIANTS]
        (mod / 'dcm90_registry.tsv').write_text('DCM90-ROSTER-1\n' + ''.join(
            k + '\tUS\tair\t1972\t2050\t1\t1\tservice\ta\tb\n' for k in units))
        originals = {}
        controls = {}
        with ZipFile(archive) as src, ZipFile(io.BytesIO(src.read('Base.zip'))) as base:
            table = dict(r.split('\t')[:2] for r in src.read('tools/add.tsv').decode('utf-8-sig').splitlines())
            for key in aliases:
                rel = 'aircraft/' + key + '.ini'
                raw = base.read('components/base/DCM_UnitUnlock_Kotlin/' + rel)
                assert raw.strip() == b'#!alias aircraft/usn_ea-6b.ini'
                controls[rel] = raw
            for label, unit, filename, sensor, miles in VARIANTS:
                unit_rel = 'aircraft/' + unit + '.ini'
                controls[unit_rel] = base.read('payload/' + unit_rel)
                rel = 'systems/sensors/' + filename + '.ini'
                raw = src.read('tools/data/' + table[rel])
                assert sha(raw) == table[rel]
                originals[rel] = raw
                (mod / rel).write_bytes(raw)
        # Sentinel to detect a write outside the two variant-specific files.
        controls['systems/sensors.ini'] = b'[AN/ALQ-99]\nMaxRange=90\n[AN/ALQ-99G]\nMaxRange=1000\n'
        for rel, raw in controls.items():
            (mod / rel).write_bytes(raw)

        changes, _, _ = plan_prowler(mod)
        assert changes.keys() == originals.keys()
        for variant, old_km in zip(VARIANTS, (b'480.0', b'555.6')):
            _, _, filename, sensor, miles = variant
            rel = 'systems/sensors/' + filename + '.ini'
            raw = originals[rel]
            span = field(raw, sensor, b'MaxRange')
            assert raw[span] == old_km
            value = str((Decimal('1.852') * miles).normalize()).encode()
            assert changes[rel] == raw[:span.start] + value + raw[span.stop:]
        run('check', mod, state)
        assert all((mod / k).read_bytes() == v for k, v in originals.items())
        run('apply', mod, state)
        assert all((mod / k).read_bytes() == v for k, v in changes.items())
        assert all((mod / k).read_bytes() == v for k, v in controls.items())
        assert run('apply', mod, state)[0].endswith('0개')
        assert sum('해리 적용 상태' in m for m in run('check', mod, state)) == 2
        run('undo', mod, state)
        assert all((mod / k).read_bytes() == v for k, v in (originals | controls).items())

        # Simulate ambiguous data and an installation with a different slot reference.
        _, unit, filename, sensor, _ = VARIANTS[0]
        rel = 'systems/sensors/' + filename + '.ini'
        path = mod / rel
        path.write_bytes(originals[rel] + b'\r\nMaxRange=123\r\n')
        partial, _, notes = plan_prowler(mod)
        assert rel not in partial and len(partial) == 1 and any('필드 중복' in n for n in notes)
        path.write_bytes(originals[rel])
        unit_path = mod / 'aircraft' / (unit + '.ini')
        unit_path.write_bytes(unit_path.read_bytes().replace(sensor, b'ALT', 1))
        partial, _, notes = plan_prowler(mod)
        assert rel not in partial and any('연결이 다릅니다' in n for n in notes)
        path.unlink()
        _, _, notes = plan_prowler(mod)
        assert any('센서 파일 없음' in n for n in notes)
        unit_path.unlink()
        _, _, notes = plan_prowler(mod)
        assert any('설치되어 있지 않습니다' in n for n in notes)
        sample = (b'\xef\xbb\xbf[Test]\r\n MaxRange = 42.0 // note\r\n'
                  b'[Other]\r\nMaxRange=1000\r\n')
        assert sample[field(sample, b'TEST', b'MaxRange')] == b'42.0'
        print('PASS: release bytes, both ranges, four aircraft, isolation controls, check, apply, reapply, undo, invalid and missing inputs')


if __name__ == '__main__':
    verify(sys.argv[1])
