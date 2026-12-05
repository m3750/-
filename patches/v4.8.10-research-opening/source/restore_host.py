"""Rebuild a tested 4.8.10 DLL from a fully updated 4.8.9 DLL and verify the result."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib

def restore(old, delta):
    instructions = memoryview(zlib.decompress(base64.b64decode(delta, validate=True)))
    if instructions[:4] != b'D482':
        raise ValueError('Unknown patch format')
    offset = 4
    result = bytearray()
    while offset < len(instructions):
        code = instructions[offset]
        offset += 1
        if code == ord('C'):
            start, length = struct.unpack_from('<II', instructions, offset)
            if start + length > len(old):
                raise ValueError('Invalid source range')
            result.extend(old[start:start+length])
            offset += 8
        elif code == ord('L'):
            length, = struct.unpack_from('<I', instructions, offset)
            offset += 4
            if offset + length > len(instructions):
                raise ValueError('Incomplete literal')
            result.extend(instructions[offset:offset+length])
            offset += length
        else:
            raise ValueError('Invalid instruction')
    return bytes(result)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    folder = Path(__file__).parent/'verified'
    src = args.source.read_bytes()
    key = hashlib.sha256(src).hexdigest()
    manifest = json.loads((folder/'index.json').read_bytes())
    if key not in manifest:
        parser.error('Unrecognized source variant')
    image = restore(src,(folder/(key+'.b64')).read_bytes().strip())
    if hashlib.sha256(image).hexdigest() != manifest[key]:
        raise ValueError('Output hash mismatch')
    with args.output.open('xb') as f:
        f.write(image)
