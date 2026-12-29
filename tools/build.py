"""Build the English ROM: python tools/build.py [version]
Untranslated rows stay Japanese and are counted. The source ROM is only read."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R, font, code, script, lzss, pack, text, menutext, images
import check_dialogue as cd
from extract_dialogue import key
from extract_menu import glossary, named


def main(ver):
    src = R.load()
    buf = bytearray(src)
    font.patch(buf)
    code.patch(buf)
    met = text.Metrics(buf)
    en, total = {}, 0
    for f in sorted(os.listdir(cd.SRC)):
        nn = f[:2]
        rows = json.load(open(os.path.join(cd.SRC, f), encoding='utf-8'))['rows']
        total += len(rows)
        t = cd.load(nn)
        for r in rows:
            if r['id'] in t and not text.problems(r['jp'], t[r['id']]):
                en[r['jp']] = text.layout(t[r['id']], met)
    changed, worst = {}, 0
    for i, (_, off) in enumerate(script.table(src)):
        d = lzss.decompress(src, off)[0]
        s = script.Script(d)
        rep = {}
        for k in s.texts():
            jp = s.string(k).decode('euc_jp')
            base = key(jp)
            if base in en:
                rep[k] = (en[base] + jp[len(base):]).encode('ascii')
        if rep:
            new = script.rebuild(d, rep)
            n = script.Script(new)
            got = {n.string(k) for k in n.texts()}
            assert set(rep.values()) <= got and len(list(n.commands())) == len(list(s.commands())), i
            changed[i] = new
            worst = max(worst, len(new))
    g = glossary()
    mt = menutext.install(buf, met, lambda jp: named(g, jp), sorted(g.items()))
    pics = images.install(buf, src)
    info = pack.write_scripts(buf, changed)
    crc = R.fix_checksum(buf)
    out = os.path.join(R.ROOT, 'work', 'output', 'Custom Robo V2 (English v%s).z64' % ver)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'wb').write(buf)
    print('dialogue %d/%d rows, %d scripts changed, largest unpacked %#x of %#x, ROM %s, CRC %08X %08X' % (len(en), total, len(changed), worst, script.BUFFER, info, *crc))
    print('menus', mt, '/ images', pics)
    print(out)
    return out


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '0.1.0')
