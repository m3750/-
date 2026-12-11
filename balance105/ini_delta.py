"""Replace only the reviewed value spans, preserving comments, BOM and all other bytes."""
import hashlib
import re

SECTION = re.compile(rb"^\s*\[([^\]]+)\]")
ASSIGN = re.compile(rb"^(\s*[^#;/=\s]+\s*=\s*)([^\s/#;]+)")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return digest(data.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n"))

def edit(data, changes, reverse=False):
    expected = {(section.encode(), key.encode()): (old.encode(), new.encode()) for section, key, old, new in changes}
    found = set()
    lines = data.splitlines(keepends=True)
    section = b""
    for index, line in enumerate(lines):
        header = SECTION.match(line.removeprefix(b"\xef\xbb\xbf"))
        if header:
            section = header[1]
            continue
        match = ASSIGN.match(line)
        if not match:
            continue
        field = (section, match[1].split(b"=")[0].strip())
        if field not in expected:
            continue
        old, new = expected[field]
        if reverse:
            old, new = new, old
        if field in found or match[2] != old:
            raise ValueError(f"검토본과 필드가 다릅니다. {field!r}")
        found.add(field)
        lines[index] = line[:match.start(2)] + new + line[match.end(2):]
    if found != set(expected):
        raise ValueError(f"필드를 찾을 수 없습니다. {set(expected) - found}")
    return b"".join(lines)
