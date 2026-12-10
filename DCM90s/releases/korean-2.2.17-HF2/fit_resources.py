"""Import only XML from the Muse build into the five original HF1 resource slots."""
import re
import struct
import xml.etree.ElementTree as ET

def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]

def cli_layout(image):
    pe = u32(image, 0x3c)
    assert image[pe:pe+4] == b'PE\0\0'
    n = struct.unpack_from('<H',image,pe+6)[0]
    opt = pe+24
    assert struct.unpack_from('<H',image,opt)[0] == 0x10b
    headers = opt+struct.unpack_from('<H',image,pe+20)[0]
    def raw(rva):
        for i in range(n):
            section = headers+i*40
            start,size,offset = struct.unpack_from('<III',image,section+12)
            if start <= rva < start+size:
                return offset+rva-start
        raise ValueError('RVA outside file sections')
    clr = raw(u32(image,opt+96+14*8))
    first = raw(u32(image,clr+24))
    limit = first+u32(image,clr+28)
    entry = raw(u32(image,opt+16))
    iat = u32(image,opt+28)+u32(image,opt+96+12*8)
    import_stub = b'\xff\x25'+struct.pack('<I',iat)
    return first,limit,image[entry:entry+6]==import_stub

def slots(image):
    pos,limit,_ = cli_layout(image)
    result = []
    for _ in range(5):
        if pos+4>limit:
            raise ValueError("Truncated manifest resource")
        size = u32(image,pos)
        start,end = pos+4,pos+4+size
        if not size or end>limit:
            raise ValueError('Malformed XML manifest resource')
        result.append((start,end))
        pos=end
    if not 0 <= limit-pos < 8 or any(image[pos:limit]):
        raise ValueError('Expected five original resource slots')
    return result

def fit_xml(xml, size):
    excess = len(xml)-size
    def trim(match):
        nonlocal excess
        remove = min(max(excess,0),len(match[0]))
        excess -= remove
        return match[0][remove:]
    fitted = re.sub(rb'(?<=\n) +(?=<)',trim,xml)
    if len(fitted)>size:
        raise ValueError('Translation does not fit its original slot')
    fitted += b' '*(size-len(fitted))
    def shape(element):
        def structural_text(s):
            return s if s and s.strip() else ''
        return (element.tag,element.attrib,structural_text(element.text),structural_text(element.tail),len(element))
    for a,b in zip(ET.fromstring(xml).iter(),ET.fromstring(fitted).iter(),strict=True):
        if shape(a)!=shape(b):
            raise ValueError('XML content changed while trimming indentation')
    return fitted

def import_translation(original, donor):
    if not cli_layout(original)[2]:
        raise ValueError('HF1 Windows entry point is invalid')
    result = bytearray(original)
    for (a,b),(c,d) in zip(slots(original),slots(donor),strict=True):
        if ET.fromstring(original[a:b]).tag!=ET.fromstring(donor[c:d]).tag:
            raise ValueError('Resource order differs')
        result[a:b] = fit_xml(donor[c:d], b-a)
    if len(result)!=len(original) or not cli_layout(result)[2]:
        raise ValueError('Windows loader or image size changed')
    return bytes(result)
