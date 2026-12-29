"""Menu rows: translation files, wrapping of formatted text, checks."""
import json, os, re
from . import rom as R, text

SRC = os.path.join(R.ROOT, 'work', 'source', 'menu.json')
EN = os.path.join(R.ROOT, 'work', 'translation', 'en')
MARKS = re.compile(r'\{[ZMNKLIHn]\}')
PANEL = {'00720e70': 'Med.'}             # shorter form for the narrow fields of the part info panel
PANEL_AT = 0x801C5000, 0x801C5200
DIRECT = {'157a4fc0', '8c772f6e'}       # ending messages: drawn by a routine without a hook
RIGHT = {'678a3fd9': 128, '03dc31cd': 128}         # right edge in px: the original pads these from the left
# formatted text window per category: (line width in px, lines)
WINDOW = {'encyclopedia': (243, 9), 'stages': (252, 2), 'arenas': (282, 3)}


def rows():
    return json.load(open(SRC, encoding='utf-8'))


def load():
    """id -> English from every menu_*.txt"""
    out = {}
    for f in sorted(os.listdir(EN)):
        if f.startswith('menu_') and f.endswith('.txt'):
            for n, ln in enumerate(open(os.path.join(EN, f), encoding='utf-8'), 1):
                ln = ln.rstrip('\n')
                if ln:
                    i, sep, t = ln.partition('\t')
                    if not sep or i in out and out[i] != t:
                        raise ValueError('%s:%d bad or conflicting row %s' % (f, n, i))
                    out[i] = t
    return out


def window(r):
    if r['cat'] == 'parts' and r['lines'] > 1:
        return (118 if r['lines'] == 6 else 113), r['lines']      # measured in the part info panel
    return WINDOW.get(r['cat']) if r['lines'] > 1 or '{' in r['jp'] else None


def wrap(en, width, met):
    """break at spaces; {Z} forces a new line; '- ' items get an indented continuation"""
    out = []
    for para in en.split('{Z}'):
        ind = ' ' if re.match(r'(\{\w\})*- ', para) else ''
        cur, n = '', 0
        for word in para.split(' '):
            w = met.width(MARKS.sub('', word))
            sp = met.width(' ')
            if cur and n + sp + w > width:
                out.append(cur)
                cur, n = ind + word, met.width(ind) + w
            else:
                cur, n = (cur + ' ' + word, n + sp + w) if cur else (word, w)
        out.append(cur)
    return out


def layout(r, en, met):
    """final text with every line break placed"""
    if r['cat'] == 'encyclopedia' and r['lines'] == 1 and '{' not in r['jp']:
        return ' '.join(w[0].upper() + w[1:] if w[0].islower() and w not in ('of', 'the', 'to', 'and', 'in', 'a', 'on', 'for') else w for w in en.split(' '))
    w = window(r)
    if r['lines'] > 6 and r['cat'] == 'menus':
        return en                        # hand-placed help page
    ls = wrap(en, w[0], met) if w else [en]
    if r['id'] in RIGHT:
        return ' ' * round((RIGHT[r['id']] - 12 - met.width(en.strip()[2:])) / met.width(' ')) + en.strip()
    if r['cx']:                          # the original centres with leading spaces
        ls = en.split('{Z}') if r['cat'] == 'menus' else ls
        cx, sp = sum(r['cx']) / len(r['cx']), met.width(' ')
        if r['cat'] == 'stages' and w:
            cx = w[0] / 2
        if r['cat'] == 'menus' and len(ls) > 1:   # message boxes fit their widest line
            cx = max(met.width(MARKS.sub('', l.strip())) for l in ls) / 2
        if r['px'] == 288:                # "do not touch the power switch": this box keeps its size
            cx = 116
        ls = [' ' * max(0, round((cx - met.width(MARKS.sub('', l.strip())) / 2) / sp)) + l.strip() for l in ls]
    return '{Z}'.join(ls)


def encode(t):
    return re.sub(r'\{([ZMNKLIH])\}', '\0\\1', t).replace('{n}', '\n').encode('ascii')


def problems(r, en, met):
    out, soft = [], []
    if not re.fullmatch(r'[ -~]+', en) or re.search(r'[~`^\\|<>_]', MARKS.sub('', en)):
        out.append('characters not allowed')
    f = lambda s: re.findall(r'%\d*\.?\d*[a-z%]|#[A-Za-z]', s)
    if r['cat'] in ('encyclopedia', 'parts', 'stages', 'arenas') and '%' not in r['jp']:
        if sorted(f(r['jp'])) != sorted(f(en)):
            out.append('icons differ: %s / %s' % (f(r['jp']), f(en)))
    elif f(r['jp']) != [x for x in f(en) if x != '%%']:
        out.append('tokens differ: %s / %s' % (f(r['jp']), f(en)))
    if set(re.findall(r'\{\w\}', en)) - {'{Z}', '{M}', '{N}', '{K}', '{L}', '{I}', '{H}', '{n}'}:
        out.append('unknown mark')
    w = window(r)
    if w:
        ls = wrap(en, w[0], met)
        if len(ls) > w[1]:
            out.append('%d lines, window holds %d' % (len(ls), w[1]))
        if en.count('{M}') + en.count('{K}') + en.count('{L}') + en.count('{H}') > en.count('{N}') and r['jp'].endswith('{N}'):
            out.append('colour is not closed with {N}')
    elif '{n}' not in en and '%' not in en and r['lines'] <= 6 and max(met.width(x) for x in en.split('{Z}')) > r['px'] + 6:
        soft.append('width %d px, original %d' % (max(met.width(x) for x in en.split('{Z}')), r['px']))
    return out, soft


def install(buf, met, named, names=()):
    """put every translated row into the menu block; returns a summary"""
    import struct
    from . import credits, menu, pack
    if set(buf[pack.MENU[0]:pack.MENU[1]]) != {255}:
        raise AssertionError('menu area of the ROM is not blank')
    en, blk, rich, done = load(), menu.Block(), [], 0
    rs = rows()
    for r in rs:
        t = en.get(r['id']) or named(r['jp'])
        if not t or problems(r, t, met)[0]:
            continue
        done += 1
        e, raw = encode(layout(r, t, met)), bytes.fromhex(r['raw'])
        if r['cat'] == 'chapters' or r['jp'].endswith('・タワー'):
            blk.word(raw, credits.wide(buf, e.decode()), 1)
        if r['id'] in PANEL:
            near = [x for x in r['refs'] if PANEL_AT[0] <= x[0] < PANEL_AT[1]]
            rich.append((dict(r, refs=near), blk.text(PANEL[r['id']].encode())))
        if b'\0' in raw or r['id'] in DIRECT:
            rich.append((r, blk.text(e)))
        else:
            blk.word(raw, e)
    for jp, t in names:                  # opponent names come from the battle data, not from a segment
        for j in jp.split(' / '):
            raw = j.encode('euc_jp')
            if not {menu.hash32(raw), menu.hash32(raw, 1)} & set(blk.words):
                blk.word(raw, t.encode('ascii'))
    staff = credits.add(buf, blk)
    size = menu.install(buf, blk, pack.MENU[0], pack.MENU[1] - pack.MENU[0])
    for slot, off in staff:
        struct.pack_into('>I', buf, slot, blk.str_at + off)
    moved = 0
    for r, off in rich:
        a = blk.str_at + off
        for ram, seg, kind, o, *lo in r['refs']:
            if kind == 'ptr':
                if struct.unpack_from('>I', buf, o)[0] != ram:
                    raise AssertionError('pointer at %#x' % o)
                struct.pack_into('>I', buf, o, a)
            else:
                hi, low = struct.unpack_from('>I', buf, o)[0], struct.unpack_from('>I', buf, lo[0])[0]
                reg = hi >> 16 & 31
                if low >> 21 & 31 != reg or low >> 16 & 31 != reg:
                    raise AssertionError('shared address register at %#x' % o)
                struct.pack_into('>H', buf, o + 2, (a + 0x8000) >> 16)
                struct.pack_into('>H', buf, lo[0] + 2, a & 0xFFFF)
            moved += 1
    return '%d/%d rows, block %#x bytes, %d formatted texts, %d references moved' % (done, len(rs), size, len(rich), moved)
