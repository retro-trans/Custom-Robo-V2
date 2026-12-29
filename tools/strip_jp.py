"""Write the committable English copies: python tools/strip_jp.py [--restore]
work/translation/en/*.txt (ignored by git) -> *.en.json with id and English only.
--restore writes the .txt files back from the .en.json files after a fresh checkout."""
import glob, json, os, re, sys

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'translation', 'en')
JP = re.compile('[\u3040-\u30ff\u3400-\u9fff\uff01-\uff9f]')


def main(restore):
    rows = 0
    for p in sorted(glob.glob(os.path.join(D, '*.en.json' if restore else '*.txt'))):
        if restore:
            d = json.load(open(p, encoding='utf-8'))
            open(p[:-8] + '.txt', 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%s\n' % x for x in d.items()))
        else:
            d = {}
            for line in open(p, encoding='utf-8'):
                if '\t' not in line:
                    continue
                k, v = line.rstrip('\r\n').split('\t', 1)
                if JP.search(v):
                    sys.exit('Japanese text in %s %s' % (os.path.basename(p), k))
                if k in d:
                    sys.exit('row twice: %s' % k)
                d[k] = v
            json.dump(d, open(p[:-4] + '.en.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
        rows += len(d)
    print(rows, 'rows')


if __name__ == '__main__':
    main('--restore' in sys.argv)
