"""Export displayed dialogue in scene order.

work/source/dialogue/NN.json   full records (local only, Japanese)
work/source/slices/NN.txt      reading copy for translators: id | speaker/event | text
Plain line breaks and furigana notes are removed from the reading copy; the importer wraps English itself.
Lines used only by the developers' "all lines" debug actor are counted but not exported.
"""
import collections, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R, script, lzss

DEBUG = '全台詞'
E = lambda b: b.decode('euc_jp')


def key(t):
    return re.sub(r'(\$D)+$', '', t)


def reading(t):
    t = re.sub(r'〔[ぁ-ん]+〕', '', t)
    t = t.replace('$W$R', '\1').replace('$R', '').replace('\1', '$W$R')
    return t.replace('、　', '、').replace('　', ' ').replace('$P「', '$P')


def scene_order(s):
    """Order message commands by following the 0x0B 'hand over to <actor>' commands."""
    ev = collections.OrderedDict()
    for si, sn, ai, an, cue, o, op, abc, arg in s.commands():
        ev.setdefault(an, collections.OrderedDict()).setdefault(sn, collections.OrderedDict()).setdefault(cue, []).append((o, op, arg))
    for an, actors in ev.items():
        steps = {a: [list(c) for c in cues.values()] for a, cues in actors.items()}
        runs = {}
        for a, cues in steps.items():          # split into runs that end with a hand-over to someone else
            cur, out = [], []
            for c in cues:
                cur += c
                if any(op == 0x0B and s.string(arg) != s.string(a) for _, op, arg in c):
                    out.append(cur)
                    cur = []
            runs[a] = out + ([cur] if cur else [])
        got = collections.Counter(s.string(arg) for q in runs.values() for run in q for _, op, arg in run if op == 0x0B)
        order = sorted(runs, key=lambda a: got[s.string(a)] - len(runs[a]))
        while any(runs.values()):
            a = next(x for x in order if runs[x])
            seen = 0
            while a is not None and runs[a]:
                run = runs[a].pop(0)
                yield from ((an, a, o, op, arg) for o, op, arg in run if op in script.TEXT_OPS and arg)
                nxt = [s.string(arg) for _, op, arg in run if op == 0x0B]
                a = next((x for n in reversed(nxt) for x in runs if s.string(x) == n and runs[x]), None)
                seen += 1


def main():
    rom = R.load()
    base = os.path.join(R.ROOT, 'work', 'source')
    for d in ('dialogue', 'slices'):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    known, stats = {}, []
    for i, (name, off) in enumerate(script.table(rom)):
        s = script.Script(lzss.decompress(rom, off)[0])
        rows = []
        for an, a, o, op, arg in scene_order(s):
            who = E(s.string(a))
            if who == DEBUG:
                continue
            t = E(s.string(arg))
            if key(t) in known:
                continue
            rid = known[key(t)] = '%02d-%03d' % (i, len(rows) + 1)
            rows.append({'id': rid, 'actor': who, 'event': E(s.string(an)), 'op': op, 'jp': key(t),
                         'sha': hashlib.sha1(key(t).encode()).hexdigest()[:10]})
        total = {E(s.string(k)) for k in s.texts()}
        stats.append((i, name, len(total), len(rows)))
        json.dump({'script': i, 'name': name, 'rows': rows}, open(os.path.join(base, 'dialogue', '%02d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(os.path.join(base, 'slices', '%02d.txt' % i), 'w', encoding='utf-8') as f:
            f.write('# script %02d: %s\n' % (i, name))
            last = None
            for r in rows:
                if r['event'] != last:
                    last = r['event']
                    f.write('## event: %s\n' % last)
                f.write('%s | %s | %s\n' % (r['id'], r['actor'], reading(r['jp'])))
    return stats


if __name__ == '__main__':
    st = main()
    print(sum(x[3] for x in st), 'rows;', ' '.join('%d:%d' % (x[0], x[3]) for x in st))
