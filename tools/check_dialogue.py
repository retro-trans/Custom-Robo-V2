"""Check translated dialogue: python tools/check_dialogue.py [NN ...]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R, font, text, code

SRC = os.path.join(R.ROOT, 'work', 'source', 'dialogue')
DST = os.path.join(R.ROOT, 'work', 'translation', 'en')


def load(nn):
    p = os.path.join(DST, nn + '.txt')
    out = {}
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            if ln.strip():
                k, _, v = ln.rstrip('\n').partition('\t')
                out[k] = v
    return out


def metrics():
    b = bytearray(R.load())
    font.patch(b)
    return text.Metrics(b)


def check(nn, met):
    rows = json.load(open(os.path.join(SRC, nn + '.json'), encoding='utf-8'))['rows']
    en, bad = load(nn), []
    ids = [r['id'] for r in rows]
    bad += ['%s: unknown id' % k for k in en if k not in ids]
    for r in rows:
        if r['id'] not in en:
            bad.append('%s: missing' % r['id'])
            continue
        p = text.problems(r['jp'], en[r['id']])
        if not p:
            try:
                n = text.encoded_size(text.layout(en[r['id']], met))
                if n > code.MSG_LIMIT:
                    p.append('message needs %d bytes, limit %d' % (n, code.MSG_LIMIT))
            except (ValueError, KeyError) as e:
                p.append(str(e))
        bad += ['%s: %s' % (r['id'], x) for x in p]
    return len(rows), bad


if __name__ == '__main__':
    met, tot, err = metrics(), 0, 0
    for nn in sys.argv[1:] or sorted(f[:2] for f in os.listdir(DST) if f[:2].isdigit() and f.endswith('.txt')):
        n, bad = check(nn, met)
        tot, err = tot + n, err + len(bad)
        print('%s: %d rows, %d problems' % (nn, n, len(bad)))
        for b in bad[:40]:
            print('  ' + b.encode('ascii', 'backslashreplace').decode())
    print('total %d rows, %d problems' % (tot, err))
    sys.exit(bool(err))
