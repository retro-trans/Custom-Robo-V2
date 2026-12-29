"""Make and prove a patch: python tools/package.py <version> [--xdelta EXE]
xdelta3 is taken from --xdelta, the XDELTA3 variable, or the PATH.
Writes work/output/Custom Robo V2 (English v<version>).xdelta, applies it to a clean copy and compares."""
import hashlib, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crv2 import rom as R


def main(ver, exe=None):
    exe = exe or os.environ.get('XDELTA3', 'xdelta3')
    base = os.path.join(R.ROOT, 'work', 'output', 'Custom Robo V2 (English v%s)' % ver)
    subprocess.run([exe, '-e', '-9', '-f', '-A', '-s', R.SOURCE, base + '.z64', base + '.xdelta'], check=True)
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, 'out.z64')
        subprocess.run([exe, '-d', '-f', '-s', R.SOURCE, base + '.xdelta', out], check=True)
        a, b = open(out, 'rb').read(), open(base + '.z64', 'rb').read()
    if a != b:
        sys.exit('patch does not reproduce the ROM')
    print('ok', os.path.getsize(base + '.xdelta'), 'bytes; ROM sha1', hashlib.sha1(b).hexdigest(), 'md5', hashlib.md5(b).hexdigest())


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[a.index('--xdelta') + 1] if '--xdelta' in a else None)
