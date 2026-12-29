"""Turn translator rows into game messages: token checks, pixel wrapping, page breaks."""
import re
from . import font

WIDTH = 198                  # portrait window text area is 200 px, 3 lines
LINES = 3
TOKEN = re.compile(r'\$[CFSV]\d\d|\$[AB]\d\d|\$[WPRD]|#[A-Za-z]')
NAME_PX = 60                 # room kept for $A00 / $B00 (up to 8 letters)
ICON_PX = 24                 # widest button icon


class Metrics:
    def __init__(self, rom):
        m, ix, w = font.ascii_map(rom), font.codes(rom), font.widths(rom)
        self.w = {c: w[ix[v]] for c, v in m.items() if v in ix}

    def width(self, s):
        n = 0
        for part in re.split('(%s)' % TOKEN.pattern, s):
            if TOKEN.fullmatch(part or ''):
                n += NAME_PX if part[1] in 'AB' and part[0] == '$' else ICON_PX if part[0] == '#' else 0
            else:
                n += sum(self.w[c] for c in part)
        return n


    def jp(self, s):
        """width of original menu text; double-byte glyphs count 12 px"""
        s = re.sub('#[A-Za-z]', lambda m: '\1', s)
        return sum(12 if c > '~' else ICON_PX if c == '\1' else self.w.get(ord(c), 0) for c in s)


def tokens(t, source=False):
    t = re.sub(r'(\$D)+$', '', t)
    if source:
        t = t.replace('$W$R', '\1').replace('$R', '').replace('\1', '$W$R')
    return TOKEN.findall(t)


def problems(jp, en):
    out = []
    a, b = tokens(jp, True), tokens(en)
    if a != b:
        out.append('tokens differ: source %s / english %s' % (' '.join(a), ' '.join(b)))
    rest = TOKEN.sub('', en)
    bad = sorted({c for c in rest if not ' ' <= c <= '~' or c in '$#<>\\^_{}|~`'})
    if bad:
        out.append('characters not allowed: %r' % ''.join(bad))
    if not rest.strip():
        out.append('empty')
    if '....' in TOKEN.sub(' ', en):
        out.append('use exactly three dots')
    return out


def _rows(page, met):
    """[(row, starts after an explicit $R)]"""
    out = []
    for seg in page.split('$R'):
        line, first = '', True
        for w in seg.strip().split(' '):
            t = line + ' ' + w if line else w
            if met.width(t) <= WIDTH:
                line = t
            else:
                if not line:
                    raise ValueError('word too wide: ' + w)
                out.append((line, first))
                line, first = w, False
        out.append((line, first))
    return out


def _words(t):
    return len(re.sub(r'\$[A-Z]\w\w|\$[WPR]', '', t).split())


def _pages(page, met):
    """cut a page that is too long: after a sentence when both parts stay readable, else after a full row"""
    rows = _rows(page, met)
    if len(rows) <= LINES:
        return ['$R'.join(r for r, _ in rows)]
    best = None
    for m in re.finditer(r'(?<=[.!?"])((?:\$C\d\d)*)(?: |\$R)|\$R', page):
        a, b = page[:m.start()] + (m[1] or ''), page[m.end():]
        na, nb = len(_rows(a, met)), len(_rows(b, met))
        if na <= LINES and _words(a) >= 4 and _words(b) >= 3 and (na >= 2 or nb <= LINES):
            best = a, b
    if best:
        a, b = best
        return ['$R'.join(r for r, _ in _rows(a, met))] + _pages(b, met)
    n = LINES
    if len(rows) == LINES + 1 and _words(rows[-1][0]) <= 3:
        n = LINES - 1                       # no single word on the last page
    rest = rows[n][0]
    for r, new in rows[n + 1:]:
        rest += ('$R' if new else ' ') + r
    return ['$R'.join(r for r, _ in rows[:n])] + _pages(rest, met)


def layout(en, met):
    """Wrap to WIDTH; a page that needs more than LINES lines continues on a new page."""
    out = []
    for page in en.split('$P'):
        ps = _pages(page, met)
        colour = ''                      # the game goes back to white on every new page
        for k, p in enumerate(ps):
            ps[k] = colour + p
            colour = (re.findall(r'\$C\d\d', ps[k]) or [''])[-1].replace('$C07', '')
        out += [p if p.endswith('$W') else p + '$W' for p in ps[:-1]] + ps[-1:]
    return '$P'.join(out)


def encoded_size(t):
    """bytes the widened message takes in the RAM buffer"""
    n = 1
    for part in re.split('(%s)' % TOKEN.pattern, t):
        n += (17 if part[1] in 'AB' and part[0] == '$' else len(part)) if TOKEN.fullmatch(part or '') else 2 * len(part)
    return n
