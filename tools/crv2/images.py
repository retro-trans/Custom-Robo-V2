"""Menu images with text (LZSS block = 256-colour palette + 8-bit pixels), redrawn in English.

The panel background is rebuilt from the original, letters get the original's colour ramp,
light edge and shadow. Block offsets are listed at ROM 0x4A0C4.. relative to 0x8D7300."""
import os, struct
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from . import lzss, rom as R

REL = 0x8D7300
FONT = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', 'bahnschrift.ttf')
A, B, C = (0xD8, 0x00, 0x60), (0x00, 0x90, 0xC8), (0x60, 0x00, 0xC8)
# block: (width, [(text, colour)], left edge of the text area, size limit)
ITEMS = {
    0x8FA89C: (128, [('Scenario', (0xD8, 0xB0, 0x00))], 4),
    0x8FAD3C: (128, [('VS Battle', A)], 4),
    0x8FB2AC: (128, [('2', A), ('on', C), ('2', B), (' Battle', C)], 4),
    0x8FB850: (128, [('Free Battle', B)], 4),
    0x8FBD38: (128, [('Options', (0x00, 0xB0, 0x78))], 4),
    0x9000A8: (128, [('Pt. Match', (0x48, 0xD0, 0x38))], 38),
    0x900684: (128, [('Endless', (0xC0, 0x00, 0xB8))], 4),
    0x8FFA20: (192, [('How to Play', (0x40, 0xC0, 0x00))], 4),
    0x8FC258: (128, [('A New Journey', (0x48, 0x78, 0xD0))], 4),
    0x8FCC24: (128, [('Grand Battle', (0xD0, 0x38, 0x10))], 4),
    0x8FD528: (128, [('Grand Battle', (0x48, 0x48, 0x48))], 4),
    0x911488: (160, [('Customized!', (0x18, 0x90, 0x48))], 2),
    0x91190C: (48, [('Done!', (0x18, 0x90, 0x48))], 1),
}


def load(rom, at):
    d = lzss.decompress(rom, at)[0]
    w = ITEMS[at][0]
    return list(struct.unpack('>256H', d[:512])), d[512:], w, (len(d) - 512) // w


def rgb(v):
    return tuple((v >> k & 31) * 255 // 31 for k in (11, 6, 1))


def background(pal, px, w, h, x0, ref=None):
    """panel without letters: every row continues its plain edge pixels"""
    out = bytearray(px)
    if not pal[px[w * (h // 2) + w // 2 - 1]] & 1 or w not in (128, 192):   # free-standing letters
        clear = next(i for i in range(256) if not pal[i] & 1 and i in px)
        return bytes([clear]) * len(px), clear
    lo, hi = 3, w - 7
    for y in range(3, h - 4):
        row = px[y * w:(y + 1) * w]
        plain = row[hi + 1] if x0 > 10 else row[lo]
        if ref:                          # nearest colour to the same row of a clean panel
            plain = min(set(row), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb(pal[i]), ref[y])))
        for x in range(max(lo, x0 - 1), hi + 1):
            out[y * w + x] = plain
    return bytes(out), None


def face(size, width):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([700, width])
    return f


def draw(rom, at):
    pal, px, w, h = load(rom, at)
    _, parts, x0 = ITEMS[at]
    ref = None
    if (w, h) == (128, 32) and at != 0x8FA89C:
        q, z, _, _ = load(rom, 0x8FA89C)
        ref = [rgb(q[z[y * 128 + 4]]) for y in range(32)]
    bg, clear = background(pal, px, w, h, x0, ref)
    base = Image.new('RGB', (w, h))
    base.putdata([rgb(pal[i]) for i in bg])
    room, tall = w - x0 - (8 if w in (128, 192) else 4), h - (10 if w in (128, 192) else 8)
    text = ''.join(t for t, _ in parts)
    best = None
    for size in range(12, 34):
        for width in (100, 95, 90, 85, 80, 75):
            f = face(size * 4, width)
            l, t, r, b = f.getbbox(text)
            if (r - l) / 4 <= room and (b - t) / 4 <= min(tall, 24):
                best = (size, width)
                break
    f = face(best[0] * 4, best[1])
    l, t, r, b = f.getbbox(text)
    ox = x0 + (room - (r - l) / 4) / 2 + (2 if w in (128, 192) else 1)
    oy = (h - 1 - (b - t) / 4) / 2 - 1
    masks, x = [], ox * 4 - l
    for s, col in parts:
        m = Image.new('L', (w * 4, h * 4))
        ImageDraw.Draw(m).text((x, oy * 4 - t), s, font=f, fill=255)
        x += f.getlength(s)
        masks.append((m.resize((w, h), Image.LANCZOS).point(lambda v: 255 if v > 105 else 0), col))
    full = masks[0][0]
    for m, _ in masks[1:]:
        full = ImageChops.lighter(full, m)
    img = base.copy()
    shade = Image.new('L', (w, h))
    for dx, dy in ((1, 1), (2, 2), (1, 2), (2, 1), (0, 1), (1, 0), (-1, 0), (0, -1)):
        shade = ImageChops.lighter(shade, ImageChops.offset(full, dx, dy))
    img.paste((8, 8, 8), mask=shade)
    for m, col in masks:
        img.paste(col, mask=m)
        inner = ImageChops.subtract(m, ImageChops.offset(m, 1, 1))      # upper left edge
        low = ImageChops.subtract(m, ImageChops.offset(m, -1, -1))      # lower right edge
        img.paste(tuple(min(255, c // 2 + 128) for c in col), mask=inner)
        img.paste(tuple(c * 5 // 8 for c in col), mask=ImageChops.subtract(low, inner))
    keep = ImageChops.lighter(full, shade)
    # new colours take palette entries the picture no longer uses
    out, free = bytearray(bg), [i for i in range(256) if i not in bg]
    seen = {}
    for i, (c, k) in enumerate(zip(img.getdata(), keep.getdata())):
        if k:
            v = (c[0] >> 3) << 11 | (c[1] >> 3) << 6 | (c[2] >> 3) << 1 | 1
            if v not in seen:
                seen[v] = free.pop(0)
                pal[seen[v]] = v
            out[i] = seen[v]
    return struct.pack('>256H', *pal) + bytes(out), w, h


def preview(data, w, h):
    pal = struct.unpack('>256H', data[:512])
    im = Image.new('RGB', (w, h))
    im.putdata([rgb(pal[i]) for i in data[512:]])
    return im


BANNER = 0x65B81C            # Marine Park map: 8 header bytes, then 128x16 RGBA16 stored upside down


def banner(rom):
    d = lzss.decompress(rom, BANNER)[0]
    im = Image.new('RGB', (128, 16))
    im.putdata([rgb(v) for v in struct.unpack_from('>2048H', d, 8)])
    im = im.transpose(Image.FLIP_TOP_BOTTOM)
    px = im.load()
    blue = lambda c: c[0] < 24                       # the water has no red, the letters do
    plain = im.copy()
    q = plain.load()
    for y in range(16):
        good = [x for x in range(128) if blue(px[x, y])]
        for x in range(128):
            if not blue(px[x, y]):
                q[x, y] = px[min(good, key=lambda g: abs(g - x)), y]
    f = face(48, 85)
    l, t, r, b = f.getbbox('MARINE PARK FESTIVAL')
    m = Image.new('L', (512, 64))
    ImageDraw.Draw(m).text((256 - (l + r) / 2, 32 - (t + b) / 2), 'MARINE PARK FESTIVAL', font=f, fill=255)
    m = m.resize((128, 16), Image.LANCZOS).point(lambda v: 255 if v > 110 else 0)   # few shades pack better
    plain.paste((255, 255, 255), mask=m)
    out = plain.transpose(Image.FLIP_TOP_BOTTOM)
    return d[:8] + b''.join(struct.pack('>H', (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1) for r, g, b in out.getdata()) + d[8 + 4096:], plain


PAD = 0x913F1C               # controller diagram, 224x160
LABELS = [('Change (2-on-2 only)', 4, 10, 122, 24), ('Jump', 151, 10, 203, 24), ('Melee', 168, 40, 218, 54),
          ('Gun', 178, 83, 211, 97), ('Bomb', 179, 108, 212, 122), ('Pause', 10, 101, 53, 115),
          ('Move', 49, 129, 83, 143), ('Pod', 134, 135, 176, 149)]


def pad(rom):
    d = lzss.decompress(rom, PAD)[0]
    pal, px = struct.unpack('>256H', d[:512]), bytearray(d[512:])
    near = lambda c: min(range(256), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb(pal[i]), c)))
    white, dark = near((255, 255, 255)), near((0, 0, 24))
    f = face(48, 90)
    for text, x0, y0, x1, y1 in LABELS:
        area = [px[y * 224 + x] for y in range(y0 + 1, y1) for x in range(x0 + 1, x1)]
        blue = max(set(area), key=area.count)
        for y in range(y0 + 1, y1):
            px[y * 224 + x0 + 1:y * 224 + x1 - 1] = bytes([blue]) * (x1 - x0 - 2)
        l, _, r, _ = f.getbbox(text)
        _, t, _, b = f.getbbox('Mp')
        m = Image.new('L', (224 * 4, 160 * 4))
        ImageDraw.Draw(m).text((2 * (x0 + x1) - (l + r) / 2, 2 * (y0 + y1) - (t + b) / 2 + 2), text, font=f, fill=255)
        m = m.resize((224, 160), Image.LANCZOS).load()
        on = [(x, y) for y in range(y0 + 1, y1) for x in range(x0 + 1, x1 - 1) if m[x, y] > 110]
        for x, y in on:
            if x + 1 < x1 - 1 and y + 1 < y1:
                px[(y + 1) * 224 + x + 1] = dark
        for x, y in on:
            px[y * 224 + x] = white
    return d[:512] + bytes(px)


# match result, 160x48 RGBA32: text, face, light edge, dark edge (colours of the original)
RESULT = {0x900CDC: ('RED WINS', (230, 1, 0), (230, 167, 167), (102, 1, 0)),
          0x901C00: ('BLUE WINS', (0, 53, 230), (167, 181, 230), (0, 23, 102))}


def result(at):
    text, face_, light, dark = RESULT[at]
    size, width = next((s, w) for s in range(40, 20, -1) for w in (100, 90, 80, 75)
                       if face(s * 4, w).getlength(text) / 4 <= 154)
    f = face(size * 4, width)
    l, t, r, b = f.getbbox(text)
    m = Image.new('L', (640, 192))
    ImageDraw.Draw(m).text((2 * 157 - (l + r) / 2, 2 * 40 - (t + b) / 2), text, font=f, fill=255)
    m = m.resize((160, 48), Image.LANCZOS).point(lambda v: 255 if v > 115 else 0)
    im = Image.new('RGBA', (160, 48))
    for n in range(2, 7):
        im.paste((0, 0, 0, 168), mask=ImageChops.offset(m, n // 3, n))
    im.paste(face_ + (255,), mask=m)
    im.paste(dark + (255,), mask=ImageChops.subtract(m, ImageChops.offset(m, -1, -1)))
    im.paste(light + (255,), mask=ImageChops.subtract(m, ImageChops.offset(m, 1, 1)))
    return im


def install(buf, rom):
    """replace every picture in place; the packed size must not grow"""
    n = 0
    for at in [*ITEMS, BANNER, PAD, *RESULT]:
        data = result(at).tobytes() if at in RESULT else banner(rom)[0] if at == BANNER else pad(rom) if at == PAD else draw(rom, at)[0]
        b = lzss.compress(data)
        old = struct.unpack_from('>I', rom, at)[0]
        if len(b) > old:
            raise ValueError('image %#x packs to %d, slot %d' % (at, len(b), old))
        # the loader steps from block to block by the stored size, so it must not change
        b = struct.pack('>I', old) + bytes(b[4:]) + b'\0' * (old - len(b))
        buf[at:at + old] = b
        if lzss.decompress(buf, at)[0] != data:
            raise AssertionError('image %#x' % at)
        n += 1
    return n
