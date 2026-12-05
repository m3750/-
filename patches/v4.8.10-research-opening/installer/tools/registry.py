def registry_bytes(raw, additions):
    text = raw.decode('utf-8-sig')
    if text.splitlines()[:1] != ['DCM90-ROSTER-1']:
        raise ValueError('지원하는 DCM90s 함선 등록표를 찾을 수 없습니다.')
    lines = text.splitlines()
    by_id = {}
    for line in lines[1:]:
        by_id.setdefault(line.split('\t')[0].casefold(), []).append(line)
    extra = []
    for cells in additions:
        row = '\t'.join(cells)
        existing = by_id.get(cells[0].casefold(), [])
        if existing and existing != [row]:
            raise ValueError('기존 등록과 충돌 · '+cells[0])
        if not existing:
            extra.append(row)
    if not extra:
        return raw
    nl = '\r\n' if '\r\n' in text else '\n'
    return raw + (('' if text.endswith(('\r','\n')) else nl) + nl.join(extra) + nl).encode('utf-8')


