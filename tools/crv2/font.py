"""Latin variable-width glyphs: 1-bpp 12x12 cells at ROM 0x14B420 plus the width table."""
import os
import struct
from . import rom as R

COUNT = 1672
GLYPHS = 0x14B420
CODES = 0x80063A40
WIDTHS = 0x80064750
ASCII_KEYS = 0x800724A0      # special characters the ASCII mapper looks up
ASCII_VALS = 0x800724C4
# Glyphs start in column 1 of the cell. Emulators that enlarge the picture 2x (Glide64) draw column 0 at half
# width, which made left stems look thin; on hardware every column is one pixel. The advance is unchanged.
LEFT = 1
ART = os.path.join(R.ROOT, 'tools', 'font', 'latin.txt')


def ascii_map(rom):
    keys = R.cstr(rom, R.to_rom(rom, ASCII_KEYS, 0))
    vals = struct.unpack_from('>%dH' % len(keys), rom, R.to_rom(rom, ASCII_VALS, 0))
    m = {chr(k): v for k, v in zip(keys, vals)}
    for a, b in (('0', '9'), ('A', 'Z'), ('a', 'z')):
        for c in range(ord(a), ord(b) + 1):
            m[chr(c)] = 0xA380 + c
    return m


def codes(rom):
    o = R.to_rom(rom, CODES, 0)
    return {c: i for i, c in enumerate(struct.unpack_from('>%dH' % COUNT, rom, o))}


def widths(rom):
    o = R.to_rom(rom, WIDTHS, 0)
    return rom[o:o + COUNT]


def patch(buf):
    amap, idx = ascii_map(buf), codes(buf)
    wo = R.to_rom(buf, WIDTHS, 0)
    done = []
    space = 4
    for line in open(ART, encoding='ascii'):
        if line.startswith('# space '):
            space = int(line.split()[2])
        if line.startswith('# ') or not line.strip():
            continue
        ch, top, art = line.split()
        rows = ['.' * 12] * int(top) + art.split('/')
        w = max(map(len, rows[int(top):]))
        rows = (rows + ['.' * 12] * 12)[:12]
        if w + LEFT > 12:
            raise ValueError('glyph %s is too wide' % ch)
        bits = ''.join(('.' * LEFT + r).ljust(12, '.')[:12] for r in rows).replace('#', '1').replace('.', '0')
        i = idx[amap[ch]]
        buf[GLYPHS + i * 18:GLYPHS + i * 18 + 18] = int(bits, 2).to_bytes(18, 'big')
        buf[wo + i] = w + 1
        done.append(ch)
    buf[wo + idx[0xA1A1]] = space
    return done
