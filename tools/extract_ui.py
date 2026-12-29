"""Inventory plain EUC-JP strings of the program segments with every pointer that reaches them.
Writes work/source/ui_strings.json (local only: contains Japanese)."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R

JP = re.compile(rb'(?:[\xa1-\xa8\xb0-\xf4][\xa1-\xfe]|[\x20-\x7e\n])+\Z')


def refs(rom):
    """target RAM address -> list of (segment, kind, rom offset[, low offset])"""
    out = {}
    for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
        W = struct.unpack_from('>%dI' % ((e - s) // 4), rom, s)
        hi = {}
        for i, w in enumerate(W):
            if 0x80060000 <= w < 0x80300000:
                out.setdefault(w, []).append((k, 'ptr', s + 4 * i))
            if w >> 21 == 0x1E0:
                hi[w >> 16 & 31] = (w & 0xFFFF, i)
            elif w >> 26 == 9 and (w >> 21 & 31) in hi and i - hi[w >> 21 & 31][1] < 40:
                h, j = hi[w >> 21 & 31]
                a = ((h << 16) + ((w & 0xFFFF) ^ 0x8000) - 0x8000) & 0xFFFFFFFF
                out.setdefault(a, []).append((k, 'code', s + 4 * j, s + 4 * i))
    return out


def main():
    rom = R.load()
    rf = refs(rom)
    rows = []
    for k, (s, e, v, _, _) in enumerate(R.segments(rom)):
        o = s
        while o < e:
            if rom[o] == 0:
                o += 1
                continue
            z = rom.index(b'\0', o)
            b = rom[o:z]
            ram = v + o - s
            if JP.match(b) and re.search(rb'[\xa3-\xa5\xb0-\xf4][\xa1-\xfe]', b) and (o == s or rom[o - 1] == 0):
                own = [x for x in rf.get(ram, []) if x[0] == k or k == 0 or x[0] in (0, 4, 6)]
                rows.append({'seg': k, 'rom': o, 'ram': ram, 'jp': b.decode('euc_jp', 'replace'), 'refs': own})
            o = z + 1
    json.dump(rows, open(os.path.join(R.ROOT, 'work', 'source', 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return rows


if __name__ == '__main__':
    rows = main()
    import collections
    sys.stdout.reconfigure(encoding='utf-8')
    print(len(rows), 'strings', len({r['jp'] for r in rows}), 'unique', sum(len(t) for t in {r['jp'] for r in rows}), 'chars')
    print('by segment', collections.Counter(r['seg'] for r in rows))
    print('no reference', sum(not r['refs'] for r in rows))
