"""Update the verified Korean overlay under its own local mod directory."""
import hashlib
import json
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DLL = "SONSSAM_DCM_Korean.dll"

def sha(data):
    if isinstance(data,Path):
        with data.open('rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    return hashlib.sha256(data).hexdigest()

def expand(source, path):
    patch = memoryview(zlib.decompress(path.read_bytes()))
    if patch[:4] != b'D482':
        raise ValueError('패치 형식을 읽을 수 없습니다.')
    data = bytearray()
    i = 4
    while i < len(patch):
        opcode = patch[i]
        i += 1
        if opcode == ord('C'):
            start, size = struct.unpack_from('<II', patch, i)
            i += 8
            if start + size > len(source):
                raise ValueError('원본 파일 범위를 벗어났습니다.')
            data.extend(source[start:start + size])
        elif opcode == ord('L'):
            size, = struct.unpack_from('<I', patch, i)
            i += 4
            if i + size > len(patch):
                raise ValueError('패치 파일이 손상됐습니다.')
            data.extend(patch[i:i + size])
            i += size
        else:
            raise ValueError('패치 명령을 읽을 수 없습니다.')
    return bytes(data)


