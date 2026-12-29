"""List the functions that call an address: python tools/callers.py <addrHex> ..."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R

rom = R.load()
for t in (int(x, 16) for x in sys.argv[1:]):
    out = {}
    for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
        W = struct.unpack_from('>%dI' % ((e - s) // 4), rom, s)
        for i, w in enumerate(W):
            if w == 0x0C000000 | (t & 0xFFFFFFF) >> 2:
                a = i
                while a and W[a - 1] != 0x03E00008:
                    a -= 1
                while W[a + 1] == 0 or W[a] == 0 or W[a] >> 16 not in (0x27BD,) and a < i and W[a - 1] == 0x03E00008:
                    a += 1
                    if a >= i:
                        break
                out.setdefault((k, v + a * 4), []).append(v + i * 4)
    print('%x: %d callers' % (t, sum(map(len, out.values()))))
    for (k, f), l in out.items():
        print('  seg %d fn ~%x x%d %s' % (k, f, len(l), ' '.join('%x' % x for x in l[:8])))
