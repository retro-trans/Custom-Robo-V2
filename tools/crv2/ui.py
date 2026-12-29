"""Menu and system text of the program segments: objects, references, users.

An object is the text a pointer reaches. In rich text a zero byte followed by one of
MARK is a layout command (Z = new line, others select a style); it is written {Z} here."""
import re, struct
from . import rom as R

MARK = b'ZMNKLIH'
CH = re.compile(rb'(?:[\xa1-\xa8\xb0-\xf4][\xa1-\xfe]|[\x20-\x7e\n])')
JP = re.compile(rb'(?:[\xa1-\xa8\xb0-\xf4][\xa1-\xfe])')
# first ROM offset of the data part of each segment that holds real strings
DATA = {0: 0x4D700, 1: 0x58A00, 2: 0x61C00, 3: 0x6AF00, 4: 0xA9900, 5: 0xB1A90, 6: 0xCAA00,
        7: 0xFDD00, 8: 0x146800, 9: 0x1485F0, 10: 0x115800, 11: 0x128F00}


def refs(rom):
    """target RAM address -> [(segment, 'ptr', rom) or (segment, 'code', lui rom, addiu rom, register)]"""
    out = {}
    for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
        W = struct.unpack_from('>%dI' % ((e - s) // 4), rom, s)
        hi = {}
        for i, w in enumerate(W):
            if 0x80060000 <= w < 0x80300000:
                out.setdefault(w, []).append((k, 'ptr', s + 4 * i))
            if w >> 21 == 0x1E0:
                hi[w >> 16 & 31] = (w & 0xFFFF, i)
            elif w >> 26 == 9 and (w >> 21 & 31) in hi and i - hi[w >> 21 & 31][1] < 60:
                h, j = hi[w >> 21 & 31]
                a = ((h << 16) + ((w & 0xFFFF) ^ 0x8000) - 0x8000) & 0xFFFFFFFF
                out.setdefault(a, []).append((k, 'code', s + 4 * j, s + 4 * i, w >> 16 & 31))
    return out


def read(rom, o, stops=()):
    """(raw bytes with inner marks, offset after the terminator) or None when it is not text"""
    p = o
    while True:
        if rom[p] == 0:
            if rom[p + 1] in MARK and rom[p + 1] and (p + 1 not in stops or rom[p + 1] == 90 and rom[p + 2] > 127):
                p += 2
                continue
            break
        m = CH.match(rom, p)
        if not m:
            return None
        p = m.end()
    return rom[o:p], p + 1


def objects(rom, rf=None):
    """[{seg, rom, end, slot, ram, raw, refs}] sorted; slot counts zero padding after the text"""
    rf = rf or refs(rom)
    out = []
    for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
        t = {s + a - v for a in rf if v <= a < v + e - s
             and any(r[0] == k or (k == 0 or r[0] in (0, 4, 6)) for r in rf[a])}
        last = 0
        for o in sorted(t):
            if o < DATA[k] or o < last or (rom[o] == 0 and rom[o + 1] not in MARK):
                continue
            x = read(rom, o, t)
            if not x or not JP.search(x[0]):
                continue
            z = x[1]
            while z < e and rom[z] == 0 and z % 4:
                z += 1
            r = [y for y in rf[v + o - s] if y[0] == k or k == 0 or y[0] in (0, 4, 6)]
            out.append({'seg': k, 'rom': o, 'ram': v + o - s, 'end': z, 'raw': x[0], 'refs': r})
            last = x[1]
    return out


def show(raw):
    return re.sub(rb'\0([ZMNKLIH])', rb'{\1}', raw).decode('euc_jp').replace('\n', '{n}')


def user(rom, r):
    """what receives the string: called function and argument for code, table start for data"""
    if r[1] == 'ptr':
        return 'ptr'
    reg, o = r[4], r[3]
    for p in range(o - 4, o + 80, 4):
        w = struct.unpack_from('>I', rom, p)[0]
        if w >> 26 == 3 and p >= o - 4:
            q = p + 4
            # follow one sw reg, n(sp) for stack arguments
            for z in range(o, q + 4, 4):
                y = struct.unpack_from('>I', rom, z)[0]
                if y >> 16 == (0x2B << 10 | 29 << 5 | reg):
                    return '%06x:sp%x' % ((w & 0x3FFFFFF) << 2, y & 0xFFFF)
            return '%06x:r%d' % ((w & 0x3FFFFFF) << 2, reg)
    return '?'
