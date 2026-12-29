"""Debug ROM whose new game opens another chapter: python tools/testrom.py <rom> <out.z64> <script number>
Only for testing scenes; never distribute it."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R, script


def make(src, out, n):
    buf = bytearray(open(src, 'rb').read())
    base = R.to_rom(buf, script.OFFS_AT, script.SEG)
    off = struct.unpack_from('>I', buf, base + 4 * n)[0]
    for k in (1, 2):
        struct.pack_into('>I', buf, base + 4 * k, off)
    R.fix_checksum(buf)
    open(out, 'wb').write(buf)


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2], int(sys.argv[3]))
