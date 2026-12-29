"""List the textures a screen uses, from a 4 MB RAM dump (play.py step read:name:80000000:400000 hex).
python tools/textures.py <dump.bin> <outdir>   -> sheet.png and list.json with the ROM source of each"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from crv2 import lzss, rom as R

BPP = {0: 4, 1: 8, 2: 16, 3: 32}
FMT = {0: 'RGBA', 2: 'CI', 3: 'IA', 4: 'I'}


def rgba16(v):
    return tuple(((v >> s & 31) * 255 // 31) for s in (11, 6, 1)) + (255 * (v & 1),)


def decode(d, w, h, fmt, siz, stride, pal):
    im = Image.new('RGBA', (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            o = y * stride
            if siz == 0:
                b = d[o + x // 2]
                v = b >> 4 if x % 2 == 0 else b & 15
                c = rgba16(pal[v]) if fmt == 2 and pal else ((v >> 1) * 36, (v >> 1) * 36, (v >> 1) * 36, 255 * (v & 1)) if fmt == 3 else (v * 17, v * 17, v * 17, 255)
            elif siz == 1:
                v = d[o + x]
                c = rgba16(pal[v % len(pal)]) if fmt == 2 and pal else ((v >> 4) * 17,) * 3 + ((v & 15) * 17,) if fmt == 3 else (v, v, v, 255)
            elif siz == 2:
                v = d[o + 2 * x] << 8 | d[o + 2 * x + 1]
                c = rgba16(v) if fmt == 0 else (v >> 8, v >> 8, v >> 8, v & 255)
            else:
                c = tuple(d[o + 4 * x:o + 4 * x + 4])
            px[x, y] = c
    return im


def scan(ram):
    out, pal, img = {}, None, None
    W = struct.unpack('>%dI' % (len(ram) // 4), ram)
    i, last = 0, -99
    while i < len(W) - 1:
        a, b = W[i], W[i + 1]
        op = a >> 24
        if op == 0xFD and 0x80000000 <= b < 0x80400000 and a & 0xF000 == 0:
            img, last, tile = b & 0x3FFFFF, i, None
        elif i - last < 24 and img is not None:
            if op == 0xF0:
                n = (b >> 14 & 0x3FF) + 1
                if img + 2 * n <= len(ram) and n in (16, 256):
                    pal = struct.unpack_from('>%dH' % n, ram, img)
                    pal_at = img
            elif op == 0xF5:
                tile = a, b
            elif op == 0xF2 and tile and b >> 24 & 7 == tile[1] >> 24 & 7:
                w, h = ((b >> 12 & 0xFFF) - (a >> 12 & 0xFFF) >> 2) + 1, ((b & 0xFFF) - (a & 0xFFF) >> 2) + 1
                fmt, siz, line = tile[0] >> 21 & 7, tile[0] >> 19 & 3, (tile[0] >> 9 & 0x1FF) * 8
                stride = line * (2 if siz == 3 else 1)
                if fmt in FMT and 4 <= w <= 320 and 4 <= h <= 256 and stride >= w * BPP[siz] // 8 and img + stride * h <= len(ram):
                    out.setdefault(img, dict(at=img, w=w, h=h, fmt=fmt, siz=siz, stride=stride, pal=pal if fmt == 2 else None))
        i += 2 if op in (0xFD, 0xF0, 0xF5, 0xF2, 0xE6, 0xE7, 0xF3, 0xF4) and i % 2 == 0 else 1
    return out


def sources(rom, ram, tex):
    """ROM place of each texture: raw offset, or (block, offset in block)"""
    for t in tex.values():
        key = ram[t['at']:t['at'] + t['stride'] * t['h']]
        t['rom'] = rom.find(key) if len(set(key)) > 2 else -1
        t['block'] = None
    left = [t for t in tex.values() if t['rom'] < 0]
    if left:
        for b in json.load(open(os.path.join(R.ROOT, 'work', 'source', 'blocks.json'))):
            d = None
            # cheap test on RAM: only unpack blocks when something is still missing
            d = lzss.decompress(rom, b[0])[0]
            for t in left:
                if t['block'] is None:
                    p = d.find(ram[t['at']:t['at'] + t['stride'] * t['h']])
                    if p >= 0:
                        t['block'] = [b[0], p]


if __name__ == '__main__':
    ram, out = open(sys.argv[1], 'rb').read()[:0x400000], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    tex = scan(ram)
    cells = []
    for n, t in enumerate(tex.values()):
        t['n'] = n
        cells.append((n, decode(ram[t['at']:], t['w'], t['h'], t['fmt'], t['siz'], t['stride'], t['pal'])))
    x = y = rowh = 0
    sheet = Image.new('RGB', (1280, 4000), (40, 60, 90))
    dr = ImageDraw.Draw(sheet)
    for n, im in cells:
        if x + im.width + 30 > 1280:
            x, y, rowh = 0, y + rowh + 14, 0
        dr.text((x, y), str(n), fill=(255, 255, 0))
        sheet.paste(im, (x, y + 11), im)
        x += max(im.width, 24) + 6
        rowh = max(rowh, im.height)
    sheet.crop((0, 0, 1280, y + rowh + 16)).save(os.path.join(out, 'textures.png'))
    json.dump(list(tex.values()), open(os.path.join(out, 'list.json'), 'w'))
    print(len(tex), 'textures')
