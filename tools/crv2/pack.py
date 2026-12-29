"""Write rebuilt scenario scripts back into the ROM image."""
import struct
from concurrent.futures import ProcessPoolExecutor
from . import lzss, rom as R, script

REGION_END = 0x55FFBC        # end of the last script (index 79)
TAIL = (0xFAD600, 0xFC0000)   # 0xFF-filled cartridge space for scripts
MENU = (0xFC0000, 0x1000000)  # the rest of it holds the menu text block
COMP_LIMIT = 0x20000         # packed script is read to 0x80000400, below the program at 0x80025C00


def _pack(args):
    i, data = args
    b = bytearray(lzss.compress(data))
    while len(b) % 8 != 0:
        b.append(0)
    struct.pack_into('>I', b, 0, len(b))
    if lzss.decompress(bytes(b), 0)[0] != data:
        raise AssertionError('codec mismatch in script %d' % i)
    return i, bytes(b)


def write_scripts(buf, changed):
    """changed: {script index: new unpacked data}; untouched scripts keep their original bytes."""
    tab = script.table(buf)
    blobs = {}
    for i, (_, o) in enumerate(tab):
        n = struct.unpack_from('>I', buf, o)[0]
        blobs[i] = bytes(buf[o:o + n])
    with ProcessPoolExecutor(4) as ex:
        for i, b in ex.map(_pack, sorted(changed.items(), key=lambda t: -len(t[1]))):
            blobs[i] = b
    lo = tab[0][1]
    if any(x != 255 for x in set(buf[TAIL[0]:TAIL[1]])):
        raise AssertionError('ROM tail is not blank')
    buf[lo:REGION_END] = b'\0' * (REGION_END - lo)
    p, tail = lo, TAIL[0]
    base = R.to_rom(buf, script.OFFS_AT, script.SEG)
    for i in range(len(tab)):
        b = blobs[i]
        if len(b) > COMP_LIMIT:
            raise ValueError('script %d packs to %#x' % (i, len(b)))
        if p + len(b) <= REGION_END:
            at, p = p, p + len(b)
        else:
            at, tail = tail, tail + len(b)
            if tail > TAIL[1]:
                raise ValueError('ROM full')
        buf[at:at + len(b)] = b
        struct.pack_into('>I', buf, base + 4 * i, at - script.ARCHIVE)
    return {'region_free': REGION_END - p, 'tail_used': tail - TAIL[0]}
