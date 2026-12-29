"""Menu text: one resident block in unused RAM plus three hooks.

The game keeps names in Japanese because it also uses them as lookup keys. The hooks look a
string up by hash when it is measured or queued for drawing and use the English one instead.
The chapter banner draws two-byte characters only: its strings are found with another hash seed.
Formatted descriptions are reached by redirecting their pointers to the block.
RAM 0x802E42B0..0x8033F800 is not used by any segment, heap or frame buffer (4 MB console)."""
import struct
from . import rom as R
from .asm import assemble
from .code import _swap

BASE = 0x80300000
LIMIT = 0x8033F000
STUB = 0x8007238C            # two duplicate EEPROM error messages (64 bytes)
SPARE = 0x80072588           # two duplicate font buffer messages (80 bytes)

# t0 = string -> t0 = English or unchanged. Uses at, t1..t9.
LOOK = '''
find:   lui t1, {hi}
        sltu at, t0, t1
        beq at, zero, out        ; already in the block
        li t3, 0
seed:   move t2, t0
hash:   lbu t4, 0(t2)
        beq t4, zero, probe
        sll t5, t3, 5
        addu t3, t3, t5
        addu t3, t3, t4
        srl t5, t3, 15
        xor t3, t3, t5
        b hash
        addiu t2, t2, 1
probe:  lui t6, {tabhi}
        ori t6, t6, {tablo}
        andi t7, t3, {mask}
next:   sll t8, t7, 3
        addu t8, t8, t6
        lw t9, 4(t8)
        beq t9, zero, out
        lw t4, 0(t8)
        bne t4, t3, next
        addiu t7, t7, 1
        move t0, t9
out:    jr ra
        nop
queue:  lw t0, 0x28(sp)          ; string argument of the draw queue
        move v1, ra
        jal find
        nop
        move ra, v1
        jr ra
        sw t0, 8(v0)
width:  move t0, a0
        move v1, ra
        jal find
        nop
        move a0, t0
        move s0, t0
        move ra, v1
        jr ra
        lbu a1, 0(a0)
banner: move t0, a0              ; chapter banner: second key, full-width text
        move v1, ra
        jal seed
        li t3, 1
        move a0, t0
        j 0x80149300
        move ra, v1
arg:    lui t1, 0x8006
        sltu at, t0, t1
        beq at, zero, find
        nop
        jr ra
        nop
fmt:    lw t0, 0x24(sp)          ; sprintf: format, and name arguments of a translated format
        move v1, ra
        jal find
        nop
        lw t1, 0x24(sp)
        beq t0, t1, fend
        sw t0, 0x24(sp)
        lw t0, 0x28(sp)
        jal arg
        nop
        sw t0, 0x28(sp)
        lw t0, 0x2C(sp)
        jal arg
        nop
        sw t0, 0x2C(sp)
fend:   move ra, v1
        lui a0, 0x8006
        jr ra
        addiu a0, a0, -0x7F08
'''
HASH_ENTRIES = 0x800         # power of two; the table is followed by spill entries


def hash32(b, h=0):
    for c in b:
        h = (h * 33 + c) & 0xFFFFFFFF
        h ^= h >> 15
    return h


class Block:
    def __init__(self):
        self.words = {}          # hash -> (japanese bytes, english bytes)
        self.pool = {}           # english bytes -> offset in the string area
        self.data = bytearray()

    def text(self, en):
        """store a terminated string; two zero bytes, so no layout letter can follow by accident"""
        if en not in self.pool:
            self.pool[en] = len(self.data)
            self.data += en + b'\0\0'
        return self.pool[en]

    def word(self, jp, en, seed=0):
        h = hash32(jp, seed)
        if self.words.get(h, (jp, en)) != (jp, en):
            raise ValueError('hash clash %r' % jp)
        self.words[h] = (jp, en)
        self.text(en)

    def build(self):
        n = HASH_ENTRIES
        if len(self.words) > n * 3 // 4:
            raise ValueError('hash table too small')
        # linear probing without wrap: spare entries follow the table
        size = n + 64
        tab = [(0, 0)] * size
        code_len = len(assemble(LOOK.format(hi=0, tabhi=0, tablo=0, mask=0), BASE))
        tab_at = BASE + (code_len + 15 & ~15)
        self.str_at = tab_at + size * 8
        for h, (_, en) in sorted(self.words.items()):
            i = h & (n - 1)
            while tab[i][1]:
                i += 1
            if i >= size - 1:
                raise ValueError('hash spill')
            tab[i] = (h, self.str_at + self.pool[en])
        code = assemble(LOOK.format(hi=BASE >> 16, tabhi=tab_at >> 16, tablo=tab_at & 0xFFFF, mask=n - 1), BASE)
        out = bytearray(code.ljust(tab_at - BASE, b'\0'))
        for h, p in tab:
            out += struct.pack('>II', h, p)
        out += self.data
        out += b'\0' * (-len(out) % 16)
        return out


def _label(name):
    n = 0
    for ln in LOOK.splitlines():
        ln = ln.split(';')[0].strip()
        if ln.startswith(name + ':'):
            return BASE + 4 * n
        n += bool(ln)
    raise KeyError(name)


def install(buf, block, rom_at, room):
    """write the block at rom_at and connect loader and hooks; returns its size"""
    b = block.build()
    magic = hash32(bytes(b)) | 1
    # the marker is stored last so an interrupted load is never taken for a complete one
    b += b'\0' * 12 + struct.pack('>I', magic)
    if BASE + len(b) > LIMIT or len(b) > room:
        raise ValueError('menu block too large: %#x' % len(b))
    buf[rom_at:rom_at + len(b)] = b
    end = BASE + len(b) - 4
    bhi = (end + 0x8000) >> 16
    # loader stub: a1 must be the block start, so the marker offset is relative to it
    src = '''
        addiu sp, sp, -0x18
        sw ra, 0x14(sp)
        jal 0x8003A87C
        nop
        lui t2, %#x
        lw t0, %#x(t2)
        lui t1, %#x
        ori t1, t1, %#x
        beq t0, t1, done
        lui a0, %#x
        j %#x
        ori a0, a0, %#x
done:   lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x18
''' % (bhi, end & 0xFFFF, magic >> 16, magic & 0xFFFF, rom_at >> 16, SPARE, rom_at & 0xFFFF)
    one = assemble(src, STUB)
    two = assemble('''
        lui a1, %#x
        lui a2, %#x
        jal 0x8003A7B0
        ori a2, a2, %#x
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x18
''' % (BASE >> 16, len(b) >> 16, len(b) & 0xFFFF), SPARE)
    assert len(one) <= 64 and len(two) <= 80 and BASE & 0xFFFF == 0
    # the second and third copy of both messages now use the first one
    w = lambda *x: struct.pack('>%dI' % len(x), *x)
    for lo, reg_old, new in ((0x1FFC, 0x238C, 0x236C), (0x2020, 0x23AC, 0x236C), (0xB1DC, 0x2588, 0x2560), (0xB260, 0x25B0, 0x2560)):
        if struct.unpack_from('>H', buf, lo + 2)[0] != reg_old:
            raise AssertionError('message reference at %#x' % lo)
        struct.pack_into('>H', buf, lo + 2, new)
    for at, code, room2 in ((STUB, one, 64), (SPARE, two, 80)):
        o = R.to_rom(buf, at, 0)
        buf[o:o + room2] = code.ljust(room2, b'\0')
    jal = lambda a: 3 << 26 | (a & 0xFFFFFFF) >> 2
    _swap(buf, 0x8003A92C, 0, w(jal(0x8003A87C)), w(jal(STUB)))
    for at in (0x8002FDBC, 0x8002FE40):
        _swap(buf, at, 0, w(0x8FA80028, 0xAC480008), w(jal(_label('queue')), 0))
    _swap(buf, 0x8002F6D0, 0, w(0x90850000, 0x00808025), w(jal(_label('width')), 0))
    _swap(buf, 0x800580B8, 0, w(0x3C048006, 0x248480F8), w(jal(_label('fmt')), 0))
    _swap(buf, 0x8013D758, 4, w(jal(0x80149300)), w(jal(_label('banner'))))
    return len(b)
