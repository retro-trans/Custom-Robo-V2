"""Code patches. Every site checks the original bytes first. See docs/technical.md."""
import hashlib
import struct
from . import rom as R
from .asm import assemble

MSG_BUFFER = 0x801A7460      # last 0x1800 bytes of the script buffer (0x80180C60..0x801A8C60)
MSG_LIMIT = 0x1800
SCRIPT_LIMIT = MSG_BUFFER - 0x80180C60

# Message copier: s1 = source, s0 = destination. ASCII becomes the 2-byte full-width code the
# rest of the message system expects; '#x' icons, '$' commands and EUC text are copied as they are.
COPIER = '''
        move s1, s2
        lui s0, 0x801A
        addiu s0, s0, 0x7460
loop:   lbu v1, 0(s1)
        beq v1, zero, done
        lbu t0, 1(s1)
        slti at, v1, 0x80
        beq at, zero, two
        li t1, 0x24
        beq v1, t1, dollar
        li t1, 0x23
        beq v1, t1, two
        nop
        jal 0x8002ADA0
        move a0, v1
        srl t1, v0, 8
        sb t1, 0(s0)
        sb v0, 1(s0)
        addiu s1, s1, 1
        b loop
        addiu s0, s0, 2
dollar: li t1, 0x41
        beq t0, t1, name
        li t1, 0x42
        beq t0, t1, nick
        addiu t1, t0, -0x43      ; C, F, S and V carry two digits
        lui t2, 9
        ori t2, t2, 9
        srlv t2, t2, t1
        andi t2, t2, 1
        beq t2, zero, two
        nop
        sb v1, 0(s0)
        sb t0, 1(s0)
        lbu v1, 2(s1)
        lbu t0, 3(s1)
        addiu s1, s1, 2
        addiu s0, s0, 2
two:    sb v1, 0(s0)
        sb t0, 1(s0)
        addiu s1, s1, 2
        b loop
        addiu s0, s0, 2
name:   jal 0x8003B324
        addiu s1, s1, 4
        b copy
        nop
nick:   jal 0x8003B35C
        addiu s1, s1, 4
copy:   lbu t1, 0(v0)
        beq t1, zero, loop
        addiu v0, v0, 1
        sb t1, 0(s0)
        b copy
        addiu s0, s0, 1
done:   nop
'''


def _swap(buf, ram, seg, old, new):
    o = R.to_rom(buf, ram, seg)
    if buf[o:o + len(old)] != old:
        raise AssertionError('unexpected code at %#x: %s' % (ram, buf[o:o + len(old)].hex()))
    buf[o:o + len(new)] = new


def message_ascii(buf):
    a, b = 0x801421A8, 0x80142290
    code = assemble(COPIER, a)
    if len(code) > b - a:
        raise AssertionError('copier too long: %#x > %#x' % (len(code), b - a))
    o = R.to_rom(buf, a, 4)
    if hashlib.md5(buf[o:o + b - a]).hexdigest() != '0cb310be664d5989e385615b5050c938':
        raise AssertionError('message copier differs from the known build')
    buf[o:o + b - a] = code.ljust(b - a, b'\0')
    w = lambda *x: struct.pack('>%dI' % len(x), *x)
    # users of the old buffer 0x801A8D88
    _swap(buf, 0x801422D8, 4, w(0x3C0C801B), w(0x3C0C801A))
    _swap(buf, 0x801422E4, 4, w(0x258C8D88), w(0x258C7460))
    _swap(buf, 0x80142368, 4, w(0x3C19801B, 0x93398D88, 0x3C08801B), w(0x3C19801A, 0x93397460, 0x3C08801A))
    _swap(buf, 0x8014237C, 4, w(0x91088D89), w(0x91087461))
    _swap(buf, 0x80142384, 4, w(0x3C02801B), w(0x3C02801A))
    _swap(buf, 0x80142390, 4, w(0x90428D8B), w(0x90427463))


def name_page(buf):
    """name entry opens on the letter page (index 2); a repeated 'lui at' makes room"""
    w = lambda x: struct.pack('>I', x)
    _swap(buf, 0x801AFF7C, 10, w(0x3C018022), w(0x24190002))   # addiu t9, zero, 2
    _swap(buf, 0x801AFF88, 10, w(0xAE200000), w(0xAE390000))   # sw t9, 0(s1)


def patch(buf):
    message_ascii(buf)
    name_page(buf)
