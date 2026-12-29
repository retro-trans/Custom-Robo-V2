"""LZSS codec used by Custom Robo V2 (decompressor at 0x80027250).

Block layout: u32 word0, u32 comp_size (payload bytes + 4), u32 decomp_size, payload.
Payload: Okumura LZSS, 4096-byte zeroed ring starting at 0xFEE, LSB-first flags
(1 = literal), match = 12-bit ring position + 4-bit (length - 3).
"""
import struct

HEADER = 12


def decompress(rom, off, limit=1 << 22):
    word0, csize, dsize = struct.unpack_from('>III', rom, off)
    end = off + HEADER + csize - 4
    p = off + HEADER
    ring = bytearray(4096)
    r = 0xFEE
    out = bytearray()
    flags = 0
    while True:
        flags >>= 1
        if not flags & 0x100:
            if p >= end:
                break
            flags = rom[p] | 0xFF00
            p += 1
        if p >= end:
            break
        if flags & 1:
            c = rom[p]
            p += 1
            out.append(c)
            ring[r] = c
            r = (r + 1) & 0xFFF
        else:
            if p + 1 >= end:
                break
            b0, b1 = rom[p], rom[p + 1]
            p += 2
            src = b0 | (b1 & 0xF0) << 4
            for k in range((b1 & 15) + 3):
                c = ring[(src + k) & 0xFFF]
                out.append(c)
                ring[r] = c
                r = (r + 1) & 0xFFF
        if len(out) > limit:
            raise ValueError('runaway block')
    return bytes(out), dsize, word0


def compress(data, word0=0):
    """Greedy/lazy encoder with hash chains. Output decodes with the game's routine."""
    n = len(data)
    chains = {}
    items = []
    out = bytearray()
    flagpos = 0
    bit = 8

    def find(i):
        best = 0
        bpos = 0
        if i + 3 > n:
            return 0, 0
        lim = min(18, n - i)
        for j in reversed(chains.get(data[i:i + 3], ())):
            if i - j > 4078:
                break
            k = 3
            while k < lim and data[j + k] == data[i + k]:
                k += 1
            if k > best:
                best, bpos = k, j
                if k == lim:
                    break
        return best, bpos

    def insert(i):
        if i + 3 <= n:
            chains.setdefault(data[i:i + 3], []).append(i)

    i = 0
    while i < n:
        if bit == 8:
            flagpos = len(out)
            out.append(0)
            bit = 0
        ln, pos = find(i)
        insert(i)
        step = 1
        if ln >= 3:
            ln2, _ = find(i + 1)
            if ln2 > ln:
                ln = 0
        if ln >= 3:
            ring = (pos + 0xFEE) & 0xFFF
            out.append(ring & 0xFF)
            out.append((ring >> 4) & 0xF0 | (ln - 3))
            step = ln
            for k in range(1, ln):
                insert(i + k)
        else:
            out[flagpos] |= 1 << bit
            out.append(data[i])
        bit += 1
        i += step
    return struct.pack('>III', word0, len(out) + 4, n) + bytes(out)
