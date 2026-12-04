import re

def decode(b):
    for prefix, codec in [(b'\xff\xfe','utf-16-le'),(b'\xfe\xff','utf-16-be'),(b'\xef\xbb\xbf','utf-8'),(b'','utf-8'),(b'','cp949'),(b'','cp1252')]:
        if b.startswith(prefix):
            try:
                return b[len(prefix):].decode(codec), prefix, codec
            except UnicodeError:
                pass
    raise ValueError('알 수 없는 문서 인코딩')

HEADING = re.compile(r'^\s*\[([^\]]+)\]')
PAIR = re.compile(r'^(\s*([^=;#\[\s][^=]*?)\s*=)(.*)$')
COMMENT = re.compile(r'(\s+//.*|\s+[;#].*)$')

def layout(text, literal_values=None):
    lines = text.splitlines(keepends=True)
    slots, ends = {}, {}
    section = None
    for i, line in enumerate(lines):
        visible = line.rstrip('\r\n')
        head = HEADING.match(visible)
        if head:
            if section is not None:
                ends[section] = i
            section = head[1].casefold()
            continue
        match = PAIR.match(visible)
        if not section or not match or visible.lstrip().startswith('//'):
            continue
        val = match[3]
        opt = match[2].strip().casefold()
        literal = literal_values and val.strip() in literal_values.get((section, opt), ())
        comment = None if literal else COMMENT.search(val)
        body = val[:comment.start()] if comment else val
        # Keep surrounding spaces and comments even if the edited value is empty.
        start = len(match[1]) + (len(body) - len(body.lstrip()))
        end = max(start, len(match[1]) + len(body.rstrip()))
        opt = match[2].strip().casefold()
        slots.setdefault((section, opt), []).append((i, start, end, body.strip()))
    if section is not None:
        ends[section] = len(lines)
    return lines, slots, ends

def canonical(s):
    exact={'defaultdescription':'DefaultDescription','natodefault':'NatoDefault',
           'default':'Default','type':'Type','displayclassnames':'DisplayClassNames'}
    variant=re.fullmatch(r'(variant|squadron)(\d+)',s)
    return exact.get(s,variant[1].title()+variant[2] if variant else s)

def patch(raw, edits, literal_values=None):
    text,bom,codec=decode(raw)
    lines,slots,ends=layout(text, literal_values)
    newline='\r\n' if '\r\n' in text or not text else '\n'
    added, new_sections, conflicts = {}, {}, []
    changed=0
    for sec,key,old,new in edits:
        s=sec.casefold()
        existing=slots.get((s,key.casefold()),[])
        if existing:
            if any(v not in old and v!=new and v!='' for _,_,_,v in existing):
                conflicts.append('['+sec+'] '+key)
                continue
            for i,start,end,v in existing:
                if v!=new:
                    lines[i]=lines[i][:start]+new+lines[i][end:]
                    changed+=1
        else:
            row=canonical(key)+'='+new+newline
            if s in ends:
                added.setdefault(ends[s],[]).append(row)
            else:
                new_sections.setdefault(canonical(sec),[]).append(row)
            changed+=1
    if not changed:
        return raw, conflicts, 0
    out=[]
    for i in range(len(lines)+1):
        if i in added:
            if out and not out[-1].endswith(('\r','\n')):
                out.append(newline)
            out.extend(added[i])
        if i<len(lines):
            out.append(lines[i])
    for s,rows in new_sections.items():
        out.extend([newline+'['+s+']'+newline,*rows])
    value=''.join(out)
    try:
        encoded=bom+value.encode(codec)
    except UnicodeEncodeError:
        encoded=value.encode('utf-8-sig')
    return encoded,conflicts,changed
