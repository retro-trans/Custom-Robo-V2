"""Disassemble by RAM address: python tools/mipsdis.py <segment> <startHex> <endHex> [rom]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_BIG_ENDIAN

seg, a, b = int(sys.argv[1]), int(sys.argv[2], 16), int(sys.argv[3], 16)
rom = R.load(sys.argv[4], False) if len(sys.argv) > 4 else R.load()
md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_BIG_ENDIAN)
md.skipdata = True
o = R.to_rom(rom, a, seg)
for i in md.disasm(rom[o:o + b - a], a):
    print('%06x %s %s' % (i.address & 0xFFFFFF, i.mnemonic, i.op_str))
