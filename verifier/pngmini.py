# -*- coding: utf-8 -*-
"""Minimal pure-python PNG decoder (8-bit RGB/RGBA, non-interlaced) for verifier pixel checks."""
import struct, zlib


def decode_png(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not a PNG')
    pos = 8
    w = h = bitdepth = colortype = interlace = None
    idat = []
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if ctype == b'IHDR':
            w, h, bitdepth, colortype, comp, filt, interlace = struct.unpack('>IIBBBBB', chunk)
        elif ctype == b'IDAT':
            idat.append(chunk)
        elif ctype == b'IEND':
            break
    if bitdepth != 8 or colortype not in (2, 6) or interlace != 0:
        raise ValueError(f'unsupported PNG format bitdepth={bitdepth} colortype={colortype} interlace={interlace}')
    bpp = 3 if colortype == 2 else 4
    raw = zlib.decompress(b''.join(idat))
    stride = w * bpp
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa = abs(b - c); pb = abs(a - c); pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return {'w': w, 'h': h, 'bpp': bpp, 'pixels': bytes(out)}


def stats(img, step=8, bg=None, bright_thresh=60):
    """Return luminance stats & fraction of pixels differing from background / brighter than threshold."""
    w, h, bpp, px = img['w'], img['h'], img['bpp'], img['pixels']
    n = 0
    lit = 0
    diff_bg = 0
    colors = set()
    lum_sum = 0
    for y in range(0, h, step):
        row = y * w * bpp
        for x in range(0, w, step):
            i = row + x * bpp
            r, g, b = px[i], px[i + 1], px[i + 2]
            n += 1
            lum = r + g + b
            lum_sum += lum
            if lum > bright_thresh:
                lit += 1
            if bg is not None and (abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])) > 24:
                diff_bg += 1
            colors.add((r >> 4, g >> 4, b >> 4))
    return {'samples': n, 'lit_frac': lit / max(1, n), 'diff_bg_frac': diff_bg / max(1, n), 'avg_lum': lum_sum / max(1, n), 'distinct_colors': len(colors)}


if __name__ == '__main__':
    import sys
    data = open(sys.argv[1], 'rb').read()
    im = decode_png(data)
    print(im['w'], im['h'], im['bpp'], stats(im))


def diff(a, b, step=8, thresh=30):
    """Fraction of sampled pixels whose RGB sum-of-abs difference exceeds thresh."""
    ia = decode_png(a)
    ib = decode_png(b)
    if (ia['w'], ia['h']) != (ib['w'], ib['h']):
        return 1.0
    w, h, bpp, pa, pb = ia['w'], ia['h'], ia['bpp'], ia['pixels'], ib['pixels']
    n = ch = 0
    for y in range(0, h, step):
        row = y * w * bpp
        for x in range(0, w, step):
            i = row + x * bpp
            n += 1
            if abs(pa[i] - pb[i]) + abs(pa[i + 1] - pb[i + 1]) + abs(pa[i + 2] - pb[i + 2]) > thresh:
                ch += 1
    return ch / max(1, n)
