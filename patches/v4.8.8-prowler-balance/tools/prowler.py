"""Set the in-game MaxRange on the two DCM90s Prowler upgrade definitions."""
import re
from decimal import Decimal

from delta import sha

# The game's MaxRange field is in km. 1 nautical mile = 1.852 km.
VARIANTS = (
    ('1996년형', 'd9_review_2058_usn_ea_6b_96', 'dcm90s_full_12296971dd85b7b6',
     b'AN_ALQ_99_ICAP_II_BLK_89', 55),
    ('후기형', 'd9_review_2055_usn_ea-6b_late', 'dcm90s_full_286acd0a24656944',
     b'AN_ALQ_99_ICAP_III', 60),
)
HEADER = re.compile(rb'^[ \t]*\[([^\]\r\n]+)\]')
DECIMAL = re.compile(rb'[0-9]+(?:\.[0-9]+)?')
KM_PER_NM = Decimal('1.852')


def field(raw, section, key):
    """Locate one INI value, preserving encoding, comments and line endings."""
    active = False
    matched_section = False
    match_span = None
    offset = 0
    for line in raw.splitlines(keepends=True):
        if offset == 0 and line.startswith(b'\xef\xbb\xbf'):
            line = line[3:]
            offset += 3
        header = HEADER.match(line)
        if header:
            active = header[1].strip().lower() == section.lower()
            if active and matched_section:
                raise ValueError('섹션 중복 · ' + section.decode())
            matched_section |= active
        elif active:
            name, sep, rest = line.partition(b'=')
            if sep and name.strip().lower() == key.lower():
                if match_span is not None:
                    raise ValueError('필드 중복 · ' + key.decode())
                match = re.fullmatch(rb'[ \t]*([^ \t\r\n/#;]+)[ \t]*(?:(?://|[;#])[^\r\n]*)?[\r\n]*', rest)
                if not match:
                    raise ValueError('필드 값 확인 필요 · ' + key.decode())
                start, end = match.span(1)
                value_offset = offset + len(name) + 1
                match_span = (value_offset + start, value_offset + end)
        offset += len(line)
    if match_span is None:
        raise ValueError('필드 누락 · ' + section.decode() + '/' + key.decode())
    return slice(*match_span)


def plan_prowler(mod):
    changes, expected, notes = {}, {}, []
    for label, aircraft, filename, sensor, miles in VARIANTS:
        unit = mod / 'aircraft' / (aircraft + '.ini')
        rel = 'systems/sensors/' + filename + '.ini'
        source = mod / rel
        if not unit.is_file():
            notes.append(f'프라울러 {label} · 해당 기체가 설치되어 있지 않습니다.')
            continue
        if not source.is_file():
            notes.append(f'프라울러 {label} · 적용 보류 · 통합본 센서 파일 없음 · {rel}')
            continue
        air = unit.read_bytes()
        raw = source.read_bytes()
        try:
            for slot in (5, 6, 7):
                section = f'SensorSystem{slot}'.encode()
                if air[field(air, section, b'SystemName')].lower() != sensor.lower():
                    raise ValueError(f'기체의 {slot}번 센서 연결이 다릅니다.')
            if raw[field(raw, sensor, b'Kind')].lower() != b'ecm':
                raise ValueError('센서 종류가 다릅니다.')
            span = field(raw, sensor, b'MaxRange')
            old_value = raw[span]
            if not DECIMAL.fullmatch(old_value):
                raise ValueError('거리 숫자 형식을 확인하세요.')
        except ValueError as exc:
            notes.append(f'프라울러 {label} · 적용 보류 · {exc}')
            continue
        km = KM_PER_NM * miles
        old_km = Decimal(old_value.decode('ascii'))
        if old_km == km:
            notes.append(f'프라울러 {label} · {miles}해리 적용 상태')
            continue
        value = format(km.normalize(), 'f').encode('ascii')
        changes[rel] = raw[:span.start] + value + raw[span.stop:]
        expected[rel] = sha(raw)
        notes.append(f'프라울러 {label} · {old_km / KM_PER_NM:.1f} → {miles}해리')
    return changes, expected, notes
