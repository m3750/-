"""Validate a visible existing unit preview before choosing it."""
import struct
import zlib
import png

def has_detail(data):
    # profile_mesh.draw uses a 640 x <=220 RGBA image and a specific blue-grey
    # palette. Real models can be grey too, so match the generator's palette.
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[-12:] != b"\0\0\0\0IEND\xaeB\x60\x82":
        return False
    try:
        reader = png.Reader(bytes=data)
        reader.preamble()
        if reader.width * reader.height > 16_777_216:
            raise ValueError("대형 전용 이미지는 그대로 보존합니다. 크기를 확인하세요.")
        width, height, rows, _ = reader.asRGBA8()
        mesh_size = width == 640 and height <= 220
        visible = opaque = mesh = count = 0
        first = None
        varied = False
        for row in rows:
            count += 1
            if len(row) != 4 * width:
                return False
            pixels = iter(row)
            for r, g, b, a in zip(pixels, pixels, pixels, pixels):
                if a < 16:
                    continue
                visible += 1
                if first is None:
                    first = (r, g, b)
                elif first != (r, g, b):
                    varied = True
                if mesh_size and a >= 245:
                    opaque += 1
                    if abs(g - r - 8) <= 2 and abs(b - g - 9) <= 2:
                        mesh += 1
    except (png.Error, zlib.error, struct.error, IndexError, EOFError):
        return False
    return count == height and visible >= 16 and varied and not (opaque > 30 and mesh > opaque * 0.92)
