"""Export displayed menu text: python tools/extract_menu.py
work/source/menu.json (all rows) and work/source/slices/menu_<category>.txt (rows to translate).
Row id = hash of the Japanese bytes, so ids survive tool changes. Local only: contains Japanese."""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import menu, rom as R, text, ui

# functions whose strings are never drawn: sound, compare, assert, animation, editor labels
SKIP = {'030a10', '03041c', '05f130', '058f30', '14fc7c', '042100', '042298', '0428d8', '0427fc', '041548',
        '04617c', '040d38', '042ae0', '031484', '1413ac', '1414cc', '1294ac', '1413c8', '14a140', '1bf424'}
# pointer tables that are drawn: (first, last ROM offset, category)
TABLES = [(0x49E00, 0x4A084, 'names'), (0x4AE90, 0x4AE94, 'menus'), (0x58A00, 0x58A20, 'menus'), (0x58A58, 0x58D74, 'encyclopedia'),
          (0x87DE4, 0x87F20, 'chapters'), (0xA96F0, 0xA979C, 'credits'), (0xA9850, 0xA9954, 'menus'),
          (0xC274C, 0xC2D88, 'names'), (0xC4718, 0xC47C8, 'names'), (0xCA6B0, 0xCAAB8, 'stages'), (0xFCFB0, 0xFD85C, 'names'),
          (0xFDCDC, 0xFDD0C, 'menus'), (0x115948, 0x11627C, 'menus'), (0x117170, 0x119220, 'parts'),
          (0x127B10, 0x128F48, 'arenas'), (0x1457E0, 0x145A18, 'names')]
CODE_CAT = {0: 'menus', 1: 'menus', 4: 'menus', 6: 'stages', 7: 'menus', 8: 'demo', 10: 'menus', 11: 'arenas', 2: 'demo'}


def category(rom, o):
    out = []
    for r in o['refs']:
        if r[1] == 'ptr':
            out += [c for a, b, c in TABLES if a <= r[2] <= b]
        elif o['seg'] in CODE_CAT and ui.user(rom, r).split(':')[0] not in SKIP and b'\0N' not in o['raw'][:3]:
            out.append(CODE_CAT[o['seg']])
    return out[0] if out else None


def glossary():
    g = json.load(open(os.path.join(R.ROOT, 'work', 'glossary', 'glossary.json'), encoding='utf-8'))
    out = {}
    for k in ('terms', 'characters'):
        out.update((x['jp'], x['en']) for x in g[k])
    for k in ('opponents', 'stages', 'robo_types', 'legs', 'pods', 'bombs', 'guns', 'robos'):
        out.update((j, e if isinstance(e, str) else e['en']) for j, e in g[k].items())
    kinds = {'ガン': 'Gun', 'ボム': 'Bomb', 'ポッド': 'Pod', 'レッグ': 'Leg'}
    boss = {p + k: (e if isinstance(e, str) else e['en']) + ' ' + v for p, e in g['boss_part_prefix'].items() for k, v in kinds.items()}
    for k, v in boss.items():
        out.setdefault(k, v)
    return out


def named(g, jp):
    """English of a pure name row, keeping a leading or trailing icon"""
    m = re.fullmatch('(#[A-Z])?(.*?)(#[A-Z])?', jp)
    a, b, c = m[1] or '', m[2], m[3] or ''
    e = g.get(jp) or g.get(b)
    return a + e + c if e else None


def main():
    rom = R.load()
    met = text.Metrics(rom)
    rows = collections.OrderedDict()
    for o in ui.objects(rom):
        c = category(rom, o)
        if re.fullmatch(rb'[\xa3][\xb0-\xfe]{1}[\xa3][\xb0-\xfe]\xa3.*\xa1\xb2.*', o['raw']) or o['raw'][:1] == b'Z':
            continue                    # battle ids such as NL1_1, and tails of longer texts
        if c:
            r = rows.setdefault(o['raw'], {'cat': c, 'refs': []})
            r['refs'] += [[o['ram']] + list(x) for x in o['refs']]
    out = []
    for raw, r in rows.items():
        jp = ui.show(raw)
        lines = re.split(r'\{Z\}|\{n\}', jp)
        wid = max(met.jp(re.sub(r'\{\w\}', '', l)) for l in lines)
        out.append({'id': '%08x' % menu.hash32(raw), 'cat': r['cat'], 'jp': jp, 'px': wid, 'lines': len(lines),
                    'cx': [round(met.jp(l) - met.jp(l.strip()) / 2) for l in (re.sub(r'\{\w\}', '', x).rstrip() for x in lines) if l.strip() and l.startswith('  ')], 'raw': raw.hex(), 'refs': r['refs']})
    json.dump(out, open(os.path.join(R.ROOT, 'work', 'source', 'menu.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    g = glossary()
    todo = collections.defaultdict(list)
    for r in out:
        if not named(g, r['jp']):
            todo[r['cat']].append(r)
    for c, l in todo.items():
        with open(os.path.join(R.ROOT, 'work', 'source', 'slices', 'menu_%s.txt' % c), 'w', encoding='utf-8') as f:
            f.write(''.join('%s\t%dpx x%d\t%s\n' % (r['id'], r['px'], r['lines'], r['jp']) for r in l))
    return out, todo


if __name__ == '__main__':
    out, todo = main()
    n = collections.Counter(r['cat'] for r in out)
    for c in n:
        print(c, 'rows', n[c], 'named by glossary', n[c] - len(todo[c]), 'to translate', len(todo[c]), 'chars', sum(len(r['jp']) for r in todo[c]))
