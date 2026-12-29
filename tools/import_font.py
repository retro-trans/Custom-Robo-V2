"""Make tools/font/latin.txt from a Fusion Pixel Font release zip (proportional, BDF).
python tools/import_font.py <zip> [space width] [out file]
https://github.com/TakWolf/fusion-pixel-font, SIL OFL 1.1 (tools/font/OFL.txt)"""
import os, sys, zipfile

CHARS = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
         '!?.,:;\'"-()/&+=%*[]')


def bdf(text):
    """char -> (advance, left, bottom, rows)"""
    out, lines, asc = {}, iter(text.splitlines()), 0
    for ln in lines:
        k, _, v = ln.partition(' ')
        if k == 'ENCODING':
            code = int(v.split()[0])
        elif k == 'DWIDTH':
            adv = int(v.split()[0])
        elif k == 'BBX':
            w, h, x, y = map(int, v.split())
        elif k == 'BITMAP':
            rows = []
            for ln in lines:
                if ln.startswith('ENDCHAR'):
                    break
                rows.append(bin(int(ln, 16))[2:].zfill(len(ln) * 4)[:w])
            if 32 <= code < 127:
                out[chr(code)] = adv, x, y, rows
    return out


def convert(path, space=None):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith('proportional-latin.bdf'))
        g = bdf(z.read(name).decode('utf-8'))
    # one shift for all: the lowest glyph ends in the last row of the 12-row cell when needed
    top = max(y + len(r) for c, (_, _, y, r) in g.items() if c in CHARS)
    low = min(y for c, (_, _, y, _) in g.items() if c in CHARS)
    if top - low > 12:
        raise ValueError('needs %d rows' % (top - low))
    base = min(12 + low, max(top, 10))           # row below the baseline; 10 in the old font
    out = ['# Fusion Pixel Font (%s), Copyright (c) 2022, TakWolf, SIL OFL 1.1.' % name,
           '# "<char> <top row> <rows separated by />"; \'#\' = ink; the advance is the row length + 1.',
           '# space %d' % (space or g[' '][0])]
    for c in CHARS:
        adv, x, y, rows = g[c]
        if x < 0 or x + len(rows[0]) > 12:
            raise ValueError('glyph %s does not fit' % c)
        art = [('.' * x + r.replace('0', '.').replace('1', '#')).ljust(adv - 1, '.') for r in rows]
        out.append('%s %d %s' % (c, base - y - len(rows), '/'.join(art)))
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'font', 'latin.txt')
    t = convert(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
    open(sys.argv[3] if len(sys.argv) > 3 else here, 'w', encoding='ascii', newline='\n').write(t)
