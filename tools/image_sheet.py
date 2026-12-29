"""Contact sheet of every palette picture in the menu asset list: python tools/image_sheet.py <rom> <out.png>
Prints offset, unpacked pixels and the guessed width. Use it to look for text drawn as pictures."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from crv2 import images, lzss

LIST, WIDTHS = 0x4A0C4, (128, 192, 160, 96, 64, 48, 32, 256, 320, 80, 40, 24, 16, 112, 176, 144, 224, 208, 240, 200)


def rough(px, w):
    """mean step between neighbouring rows: smallest at the true width"""
    n = len(px) - w
    return sum(px[i] != px[i + w] for i in range(0, n, 3)) / max(1, n // 3 + 1)


def pictures(rom):
    seen, at = set(), LIST
    while True:
        off = struct.unpack_from('>I', rom, at)[0]
        at += 4
        if at > LIST + 0x1000 or off > 0x400000:
            break
        a = images.REL + off
        if a in seen:
            continue
        seen.add(a)
        try:
            d = lzss.decompress(rom, a)[0]
        except Exception:
            continue
        px = d[512:]
        if len(d) == 30720:              # true colour, 160 wide (match result)
            yield a, d, 0
            continue
        if len(px) < 256 or len(set(d[:512])) < 8:
            continue
        ws = [w for w in WIDTHS if len(px) % w == 0 and 8 <= len(px) // w <= 260]
        if ws:
            yield a, d, min(ws, key=lambda w: rough(px, w))


if __name__ == '__main__':
    rom = open(sys.argv[1], 'rb').read()
    sheet, x, y, rowh, n = Image.new('RGB', (1900, 1900), (40, 0, 60)), 0, 0, 0, 0
    for a, d, w in pictures(rom):
        if not w:
            w, h = 160, 48
            im = Image.frombytes('RGBA', (w, h), d).convert('RGB')
        else:
            h = (len(d) - 512) // w
            im = images.preview(d[:512 + w * h], w, h)
        if x + w > 1900:
            x, y, rowh = 0, y + rowh + 2, 0
        sheet.paste(im, (x, y))
        print(hex(a), w, h, 'at', x, y)
        x, rowh, n = x + w + 2, max(rowh, h), n + 1
    sheet.crop((0, 0, 1900, min(1900, y + rowh))).save(sys.argv[2])
    print(n, 'pictures')
