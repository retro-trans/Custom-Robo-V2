"""Check menu translations: python tools/check_menu.py [category] [--show]"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import font, menutext as M, rom as R, text
from extract_menu import glossary, named

buf = bytearray(R.load())
font.patch(buf)
met = text.Metrics(buf)
arg = [a for a in sys.argv[1:] if a[0] != '-']
g, en, n = glossary(), M.load(), collections.Counter()
for r in M.rows():
    if arg and r['cat'] != arg[0]:
        continue
    t = en.get(r['id']) or named(g, r['jp'])
    n['rows'] += 1
    if not t:
        n['missing'] += 1
        continue
    bad, soft = M.problems(r, t, met)
    n['problems'] += bool(bad)
    n['wide'] += bool(soft)
    if bad or soft:
        print(r['id'], '; '.join(bad + soft), '|', t[:60])
    if '--show' in sys.argv and M.window(r):
        print(r['id'], M.layout(r, t, met).replace('{Z}', '\n    '))
print(dict(n))
