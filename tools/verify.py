"""Check a finished ROM against the original and the translation: python tools/verify.py <rom>
Re-extracts every displayed message and picture, checks that only known areas changed, and the checksum."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R, script, lzss, text, images
from extract_dialogue import DEBUG, E, key
import check_dialogue as cd

JP = re.compile('[\u3041-\u30fa\u4e00-\u9fff]')
AREAS = [(0x10, 0x18, 'checksum'), (0x1000, 0x14B420, 'program and menu tables'), (0x14B420, 0x152BB0, 'font'),
         (0x44B8B0, 0x55FFBC, 'scripts'), (0xFAD600, 0x1000000, 'blank tail')]


def main(path):
    old, new = R.load(), open(path, 'rb').read()
    assert len(old) == len(new)
    met, bad = text.Metrics(new), []
    want, ids = {}, {}
    for f in sorted(os.listdir(cd.SRC)):
        t = cd.load(f[:2])
        for r in json.load(open(os.path.join(cd.SRC, f), encoding='utf-8'))['rows']:
            want[r['jp']], ids[r['jp']] = text.layout(t[r['id']], met), r['id']
    shown, seen = 0, set()
    for i, ((n0, o0), (n1, o1)) in enumerate(zip(script.table(old), script.table(new))):
        a, b = (script.Script(lzss.decompress(x, o)[0]) for x, o in ((old, o0), (new, o1)))
        ca, cb = list(a.commands()), list(b.commands())
        if len(ca) != len(cb) or n0 != n1:
            bad.append('script %d: structure' % i)
        for x, y in zip(ca, cb):
            if x[6] != y[6]:
                bad.append('script %d: command changed' % i)
            if x[6] in script.TEXT_OPS and x[8] and E(a.string(x[1])) != DEBUG:
                jp, en = E(a.string(x[8])), E(b.string(y[8]))
                shown += 1
                k = key(jp)
                seen.add(ids.get(k))
                if en != want.get(k, '?') + jp[len(k):]:
                    bad.append('%s: not the translation' % ids.get(k))
                if JP.search(en):
                    bad.append('%s: Japanese left' % ids.get(k))
    pics = [*images.ITEMS, images.BANNER, images.PAD, *images.RESULT]
    for at in pics:
        if old[at:at + 4] != new[at:at + 4]:
            bad.append('picture %#x: stored size' % at)
        lzss.decompress(new, at)
    areas = AREAS + [(at, at + int.from_bytes(old[at:at + 4], 'big'), 'pictures') for at in pics]
    count, step = {}, 4096
    for p in range(0, len(old), step):
        if old[p:p + step] == new[p:p + step]:
            continue
        for q in range(p, p + step):
            if old[q] != new[q]:
                n = next((n for lo, hi, n in areas if lo <= q < hi), None)
                if n is None:
                    bad.append('changed outside known areas: %#x' % q)
                    break
                count[n] = count.get(n, 0) + 1
    crc = bytearray(new)
    R.fix_checksum(crc)
    if bytes(crc) != new:
        bad.append('checksum')
    print('messages shown %d, rows %d/%d, pictures %d, problems %d' % (shown, len(seen), len(want), len(pics), len(bad)))
    print('bytes changed', count)
    print('\n'.join(bad[:20]))
    return not bad


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1]) else 1)
