"""ROM access, segment address mapping and checksum for Custom Robo V2 (NCZJ, rev 0)."""
import hashlib
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, 'Custom Robo V2 (Japan).z64')
SHA1 = 'f9515c2482af8df791339536f60260509c424f6a'
SEG_TABLE = 0x4A210          # 12 entries of 9 words
SEG_COUNT = 12


def load(path=SOURCE, check=True):
    data = open(path, 'rb').read()
    if check and hashlib.sha1(data).hexdigest() != SHA1:
        raise SystemExit('source ROM checksum mismatch: ' + path)
    return data


def segments(rom):
    """(rom_start, rom_end, ram_start, ram_bss_start, ram_bss_end) per segment."""
    out = []
    for k in range(SEG_COUNT):
        e = struct.unpack_from('>9I', rom, SEG_TABLE + 36 * k)
        s, v = (0x1000, 0x80025C00) if k == 0 else (e[0], e[2])
        out.append((s, e[1], v, e[7], e[8]))
    return out


def to_ram(rom, off):
    for s, e, v, _, _ in segments(rom):
        if s <= off < e:
            return v + off - s
    return None


def to_rom(rom, ram, seg):
    s, e, v, _, _ = segments(rom)[seg]
    if not v <= ram < v + e - s:
        raise ValueError('%#x is outside segment %d' % (ram, seg))
    return s + ram - v


def cstr(rom, off):
    return rom[off:rom.index(b'\0', off)]


def fix_checksum(buf):
    """Recompute the header CRC pair for CIC 6102 (seed 0xF8CA4DDC)."""
    M = 0xFFFFFFFF
    t1 = t2 = t3 = t4 = t5 = t6 = 0xF8CA4DDC
    for d in struct.unpack_from('>%dI' % (0x100000 // 4), buf, 0x1000):
        if (t6 + d) & M < t6:
            t4 = (t4 + 1) & M
        t6 = (t6 + d) & M
        t3 ^= d
        s = d & 31
        r = ((d << s) | (d >> (32 - s))) & M if s else d
        t5 = (t5 + r) & M
        t2 ^= r if t2 > d else t6 ^ d
        t1 = (t1 + (t5 ^ d)) & M
    crc = ((t6 ^ t4 ^ t3) & M, (t5 ^ t2 ^ t1) & M)
    struct.pack_into('>II', buf, 0x10, *crc)
    return crc
