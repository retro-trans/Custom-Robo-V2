"""Tiny MIPS assembler for the code patches (only the instructions they need)."""
import re
import struct

REG = {n: i for i, n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
I_ = {'addiu': 9, 'slti': 10, 'sltiu': 11, 'andi': 12, 'ori': 13}
MEM = {'lbu': 36, 'lhu': 37, 'lw': 35, 'sb': 40, 'sh': 41, 'sw': 43}


def assemble(src, base):
    lines, labels = [], {}
    for ln in src.splitlines():
        ln = ln.split(';')[0].strip()
        m = re.match(r'(\w+):\s*(.*)', ln)
        if m:
            labels[m[1]] = base + 4 * len(lines)
            ln = m[2]
        if ln:
            lines.append(ln)
    num = lambda s: int(s, 0)
    out = []
    for i, ln in enumerate(lines):
        pc = base + 4 * i
        op, *rest = re.split(r'[\s,()]+', ln.rstrip(')'))
        tgt = lambda s: labels[s] if s in labels else num(s)
        rel = lambda s: ((tgt(s) - pc - 4) >> 2) & 0xFFFF
        r = lambda k: REG[rest[k]]
        if op == 'nop':
            w = 0
        elif op == 'lui':
            w = 15 << 26 | r(0) << 16 | num(rest[1]) & 0xFFFF
        elif op in I_:
            w = I_[op] << 26 | r(1) << 21 | r(0) << 16 | num(rest[2]) & 0xFFFF
        elif op in MEM:
            w = MEM[op] << 26 | r(2) << 21 | r(0) << 16 | num(rest[1]) & 0xFFFF
        elif op == 'li':
            w = 9 << 26 | r(0) << 16 | num(rest[1]) & 0xFFFF
        elif op == 'move':
            w = r(1) << 21 | r(0) << 11 | 0x25
        elif op == 'srl':
            w = r(1) << 16 | r(0) << 11 | num(rest[2]) << 6 | 2
        elif op == 'sll':
            w = r(1) << 16 | r(0) << 11 | num(rest[2]) << 6
        elif op in ('addu', 'xor', 'sltu'):
            w = r(1) << 21 | r(2) << 16 | r(0) << 11 | {'addu': 0x21, 'xor': 0x26, 'sltu': 0x2B}[op]
        elif op == 'jr':
            w = r(0) << 21 | 8
        elif op == 'srlv':
            w = r(2) << 21 | r(1) << 16 | r(0) << 11 | 6
        elif op in ('beq', 'bne'):
            w = (4 if op == 'beq' else 5) << 26 | r(0) << 21 | r(1) << 16 | rel(rest[2])
        elif op == 'b':
            w = 4 << 26 | rel(rest[0])
        elif op == 'jal':
            w = 3 << 26 | (tgt(rest[0]) & 0xFFFFFFF) >> 2
        elif op == 'j':
            w = 2 << 26 | (tgt(rest[0]) & 0xFFFFFFF) >> 2
        else:
            raise ValueError(ln)
        out.append(w)
    return struct.pack('>%dI' % len(out), *out)
