"""Run a scripted, invisible and silent emulator session.

python tools/play.py <rom> <outdir> [--state FILE] [--fresh] [--pads N] [--timeout S] step [step ...]
Steps: wait:60  press:A[:hold[:gap]]  hold:UP:30  mash:A:10[:hold[:gap]]  shot:name  save:file  talk:name:pages[:idle]
       read:name:80123456:100   write:80123456:DEADBEEF
Only the process started here is ever stopped.
"""
import ctypes as C, hashlib, json, os, shutil, sys, time
from ctypes import wintypes as W

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_MD5 = '115118DD5E0F02D82BA1BF070A7B78F1'


class SI(C.Structure):
    _fields_ = [('cb', W.DWORD), ('r', W.LPWSTR), ('desk', W.LPWSTR), ('title', W.LPWSTR)] + \
        [(n, W.DWORD) for n in ('x', 'y', 'xs', 'ys', 'xc', 'yc', 'fa', 'fl')] + \
        [('sw', W.WORD), ('cr', W.WORD), ('lp', C.c_void_p), ('i', W.HANDLE), ('o', W.HANDLE), ('e', W.HANDLE)]


class PI(C.Structure):
    _fields_ = [('proc', W.HANDLE), ('thread', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]


def ensure_ini(rom):
    """The core picks the save type by MD5, so register a patched ROM as an alias of the original."""
    rel = os.path.join(ROOT, 'work', 'emulator', 'm64p', 'Release')
    cfg = os.path.join(ROOT, 'work', 'emulator', 'cfg')
    os.makedirs(cfg, exist_ok=True)
    ini = os.path.join(cfg, 'mupen64plus.ini')
    if not os.path.exists(ini):
        for f in ('mupen64plus.ini', 'Glide64mk2.ini', 'InputAutoCfg.ini', 'font.ttf', 'mupencheat.txt'):
            shutil.copy(os.path.join(rel, f), cfg)
    # one process at a time: an entry missed here means a wrong save chip, and the game then waits forever
    md5 = hashlib.md5(open(rom, 'rb').read()).hexdigest().upper()
    lock = ini + '.lock'
    for _ in range(200):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError:
            if time.time() - os.path.getmtime(lock) > 15:      # left behind by a stopped run
                os.remove(lock)
            time.sleep(0.05)
    try:
        text = open(ini, encoding='latin-1').read()
        if '[%s]' % md5 not in text:
            tmp = ini + '.new'
            open(tmp, 'w', encoding='latin-1').write(text + '\n[%s]\nGoodName=Custom Robo V2 (patched)\nRefMD5=%s\n' % (md5, SRC_MD5))
            for _ in range(100):
                try:
                    os.replace(tmp, ini)
                    break
                except PermissionError:                        # being read by another emulator
                    time.sleep(0.05)
            else:
                raise OSError('cannot register the ROM in ' + ini)
    finally:
        if os.path.exists(lock):
            os.remove(lock)


def run(rom, outdir, steps, state=None, fresh=False, timeout=110, small=True, pads=1, savedir=None, only=0):
    rom, outdir = os.path.abspath(rom), os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)
    ensure_ini(rom)
    job = os.path.join(outdir, 'job.json')
    json.dump({'root': ROOT, 'rom': rom, 'outdir': outdir, 'state_in': state and os.path.abspath(state),
               'steps': steps, 'fresh': fresh, 'small': small, 'pads': pads, 'savedir': savedir, 'only': only}, open(job, 'w'))
    u, k = C.WinDLL('user32', use_last_error=True), C.WinDLL('kernel32', use_last_error=True)
    u.CreateDesktopW.restype = W.HANDLE
    name = 'crv2_%d' % os.getpid()
    desk = u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
    si, pi = SI(), PI()
    si.cb, si.desk = C.sizeof(SI), name
    line = C.create_unicode_buffer('"%s" "%s" "%s"' % (sys.executable, os.path.join(ROOT, 'tools', 'm64p_host.py'), job))
    if not k.CreateProcessW(None, line, None, None, False, 0x08000000, None, ROOT, C.byref(si), C.byref(pi)):
        raise OSError(C.get_last_error())
    k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    if k.WaitForSingleObject(pi.proc, timeout * 1000):
        k.TerminateProcess.argtypes = [W.HANDLE, W.UINT]
        k.TerminateProcess(pi.proc, 1)
        print('TIMEOUT: stopped own emulator process', pi.pid)
    u.CloseDesktop.argtypes = [W.HANDLE]
    u.CloseDesktop(desk)
    out = open(os.path.join(outdir, 'host.log'), encoding='utf-8').read()
    if 'unknown rom' in out:
        out += '\nSTALL: run is not valid, the emulator did not know the ROM'
    return out


def parse(a):
    p = a.split(':')
    if p[0] == 'save':
        return ['save', os.path.abspath(a[5:])]
    if p[0] == 'read':
        return ['read', p[1], int(p[2], 16), int(p[3], 16)]
    if p[0] == 'write':
        return ['write', int(p[1], 16), p[2]]
    return [p[0]] + [int(x) if x.isdigit() and not (p[0] == 'shot') else x for x in p[1:]]


if __name__ == '__main__':
    a = sys.argv[1:]
    kw = {}
    while '--state' in a:
        i = a.index('--state'); kw['state'] = a[i + 1]; del a[i:i + 2]
    if '--timeout' in a:
        i = a.index('--timeout'); kw['timeout'] = int(a[i + 1]); del a[i:i + 2]
    if '--pads' in a:
        i = a.index('--pads'); kw['pads'] = int(a[i + 1]); del a[i:i + 2]
    if '--fresh' in a:
        a.remove('--fresh'); kw['fresh'] = True
    print(run(a[0], a[1], [parse(s) for s in a[2:]], **kw)[-1500:])
