"""Contact sheet of a run's screenshots: python tools/sheet.py <rundir> [cols]"""
import os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 4
f = sorted(x for x in os.listdir(d) if x.endswith('.png') and x != 'sheet.png')
im = [Image.open(os.path.join(d, x)) for x in f]
w, h = im[0].size
s = Image.new('RGB', (w * cols, (h + 10) * -(-len(im) // cols)))
g = ImageDraw.Draw(s)
for i, x in enumerate(im):
    s.paste(x, (i % cols * w, i // cols * (h + 10) + 10)); g.text((i % cols * w, i // cols * (h + 10)), f[i][:-4])
s.save(os.path.join(d, 'sheet.png'))
