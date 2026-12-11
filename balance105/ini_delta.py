"""Edit only reviewed numeric INI components. Keep the local file's remaining bytes."""
import hashlib
import re
from decimal import Decimal, InvalidOperation

SECTION = re.compile(rb"^[ \t]*\[([^\]]+)\]")
KEY = re.compile(rb"^[ \t]*([^#;/=\s]+)[ \t]*=[ \t]*")
# Split off a valid comment/EOL before accepting the entire numeric expression.
COMMENT = re.compile(rb"//|[#;]|[\r\n]")
NUMBER = re.compile(rb"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?")
UTF8 = b"\xef\xbb\xbf"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return digest(data.removeprefix(UTF8).replace(b"\r\n", b"\n"))

def _values(value, old_values, new_values):
    parts = value.split(b',')
    if len(parts) != len(old_values):
        raise ValueError('구성값 개수가 다릅니다')
    for i,(raw,old,new) in enumerate(zip(parts,old_values,new_values)):
        token = raw.strip(b' \t')
        if not NUMBER.fullmatch(token):
            raise ValueError('숫자 형식을 확인할 수 없습니다')
        if old == new:
            continue
        try:
            number = Decimal(token.decode('ascii'))
        except InvalidOperation as error:
            raise ValueError('숫자 범위를 확인할 수 없습니다') from error
        if number == Decimal(new):
            continue
        if number != Decimal(old):
            shown = token[:60].decode('ascii')
            raise ValueError(f'현재 {shown}, 수정 전 {old}, 목표 {new}')
        start = len(raw) - len(raw.lstrip(b' \t'))
        parts[i] = raw[:start] + new.encode('ascii') + raw[start+len(token):]
    return b','.join(parts)

def _edit(data, changes):
    expected={}
    for sec,key,old,new in changes:
        k=(sec.lower().encode(),key.lower().encode())
        before,after=old.split(','),new.split(',')
        if k in expected or len(before)!=len(after):
            raise ValueError('배포 규칙이 중복되거나 형식이 다릅니다')
        expected[k]=(before,after)
    sections={k[0] for k in expected}
    found=set()
    seen_sections=set()
    lines=data.splitlines(keepends=True)
    section=b''
    for i,line in enumerate(lines):
        header=SECTION.match(line)
        if header:
            section=header[1].strip().lower()
            if section in sections:
                if section in seen_sections:
                    raise ValueError('섹션 중복 '+section.decode('ascii'))
                seen_sections.add(section)
            continue
        if section not in sections:
            continue
        match=KEY.match(line)
        if not match:
            continue
        field=(section,match[1].lower())
        if field not in expected:
            continue
        name=match[1].decode('ascii')
        if field in found:
            raise ValueError('키 중복 '+name)
        found.add(field)
        start=match.end()
        comment=COMMENT.search(line,start)
        end=comment.start() if comment else len(line)
        try:
            updated=_values(line[start:end],*expected[field])
        except ValueError as error:
            raise ValueError(f'{name} ({error})') from error
        lines[i]=line[:start]+updated+line[end:]
    if found!=set(expected):
        missing=', '.join('/'.join(v.decode('ascii') for v in k) for k in sorted(set(expected)-found))
        raise ValueError('필드 없음 '+missing)
    return b''.join(lines)

def edit(data, changes, reverse=False):
    if reverse:
        changes=[(s,k,new,old) for s,k,old,new in changes]
    for bom,encoding in ((b'\xff\xfe','utf-16-le'),(b'\xfe\xff','utf-16-be')):
        if data.startswith(bom):
            converted=data[len(bom):].decode(encoding).encode('utf8')
            return bom+_edit(converted,changes).decode('utf8').encode(encoding)
    if data.startswith(UTF8):
        return UTF8+_edit(data[len(UTF8):],changes)
    return _edit(data,changes)
