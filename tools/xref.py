"""Find code that forms an address: python tools/xref.py <startHex> [endHex]"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R
rom = R.load()
a = int(sys.argv[1], 16)
b = int(sys.argv[2], 16) if len(sys.argv) > 2 else a + 1
for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
    W = struct.unpack_from('>%dI' % ((e - s) // 4), rom, s)
    hi = {}
    for i, w in enumerate(W):
        if w >> 21 == 0x1E0:
            hi[w >> 16 & 31] = (w & 0xFFFF, i)
        elif (w >> 26 == 9 or w >> 26 >= 32) and (w >> 21 & 31) in hi and i - hi[w >> 21 & 31][1] < 60:
            x = ((hi[w >> 21 & 31][0] << 16) + ((w & 0xFFFF) ^ 0x8000) - 0x8000) & 0xFFFFFFFF
            if a <= x < b:
                op = {9: 'addr', 32: 'lb', 33: 'lh', 35: 'lw', 36: 'lbu', 37: 'lhu', 40: 'sb', 41: 'sh', 43: 'sw', 49: 'lwc1', 57: 'swc1'}.get(w >> 26, w >> 26)
                print('seg %d %x %s %x' % (k, v + i * 4, op, x))
        if a <= w < b:
            print('seg %d %x ptr %x' % (k, v + i * 4, w))
