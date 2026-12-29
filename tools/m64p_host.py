"""mupen64plus host process: runs one scripted session, silent (no audio plugin).
Started by tools/play.py on a private Windows desktop, so no window is ever shown.

argv: job.json {rom, outdir, state_in, steps:[...], max_frames}
Steps: ["wait",n] ["press","A",hold,gap] ["hold","UP",n] ["mash","A",times,hold,gap]
       ["shot","name"] ["talk","name",max pages,idle frames] ["save","file"] ["read","name",ram,len] ["write",ram,"hex"]
"""
import ctypes as C, gzip, json, os, sys, time, traceback

job = json.load(open(sys.argv[1], encoding='utf-8'))
BIN = os.path.join(job['root'], 'work', 'emulator', 'm64p', 'Release')
CFG = os.path.join(job['root'], 'work', 'emulator', 'cfg')
OUT = job['outdir']
os.makedirs(OUT, exist_ok=True)
os.makedirs(CFG, exist_ok=True)
SAVES = job.get('savedir') or (os.path.join(OUT, 'save') if job.get('state_in') or job.get('fresh') else os.path.join(CFG, 'save'))
os.makedirs(SAVES, exist_ok=True)
if job.get('fresh'):                      # blank cartridge memory, private to this run
    for f in os.listdir(SAVES):
        if f.lower().endswith(('.eep', '.sra', '.fla', '.mpk')):
            os.remove(os.path.join(SAVES, f))
log = open(os.path.join(OUT, 'host.log'), 'w', encoding='utf-8')


def say(*a):
    print(*a, file=log, flush=True)


# SDL2 scancodes of the keys configured below; the key commands take these directly
KEYS = {'A': 225, 'B': 224, 'START': 40, 'Z': 29, 'L': 27, 'R': 6, 'UP': 82, 'DOWN': 81, 'LEFT': 80, 'RIGHT': 79,
        'DUP': 26, 'DDOWN': 22, 'DLEFT': 4, 'DRIGHT': 7, 'CUP': 12, 'CDOWN': 14, 'CLEFT': 13, 'CRIGHT': 15}

(ROM_OPEN, ROM_CLOSE, GET_HEADER, GET_SETTINGS, EXECUTE, STOP, PAUSE, RESUME, STATE_QUERY,
 STATE_LOAD, STATE_SAVE, STATE_SLOT, KEYDOWN, KEYUP, FRAME_CB, SHOT, STATE_SET, READ_SCREEN) = range(1, 19)


def main():
    os.add_dll_directory(BIN)
    core = C.CDLL(os.path.join(BIN, 'mupen64plus.dll'))
    DBG = C.CFUNCTYPE(None, C.c_void_p, C.c_int, C.c_char_p)
    STC = C.CFUNCTYPE(None, C.c_void_p, C.c_int, C.c_int)
    dbg = DBG(lambda ctx, lvl, msg: say('[%d]' % lvl, msg.decode('utf-8', 'replace')) if lvl <= 3 and b'loadblock' not in msg else None)
    stc = STC(lambda ctx, p, v: None)
    core.CoreDoCommand.argtypes = [C.c_int, C.c_int, C.c_void_p]

    def cmd(c, i=0, p=None):
        return core.CoreDoCommand(c, i, p)

    rc = core.CoreStartup(0x020001, CFG.encode(), CFG.encode(), None, dbg, None, stc)
    say('startup', rc)
    h = C.c_void_p()

    def setp(section, **kw):
        core.ConfigOpenSection(section.encode(), C.byref(h))
        for k, v in kw.items():
            if isinstance(v, bool):
                t, b = 3, C.byref(C.c_int(int(v)))
            elif isinstance(v, int):
                t, b = 1, C.byref(C.c_int(v))
            else:
                t, b = 4, C.c_char_p(v.encode())
            core.ConfigSetParameter(h, k.encode(), t, b)

    setp('Core', R4300Emulator=2, ScreenshotPath=OUT, SaveSRAMPath=SAVES + os.sep,
         SaveStatePath=OUT, OnScreenDisplay=False, DisableExtraMem=True, AutoStateSlotIncrement=False)
    setp('Video-General', Fullscreen=False, ScreenWidth=int(os.environ.get('M64_W', 640)), ScreenHeight=int(os.environ.get('M64_W', 640)) * 3 // 4, VerticalSync=False)
    rom = open(job['rom'], 'rb').read()
    buf = C.create_string_buffer(rom, len(rom))
    say('rom_open', cmd(ROM_OPEN, len(rom), buf))
    plugins = []
    for kind, name in ((2, 'mupen64plus-video-' + os.environ.get('M64_VIDEO', 'glide64mk2')), (4, 'mupen64plus-input-sdl'), (1, 'mupen64plus-rsp-hle')):
        d = C.CDLL(os.path.join(BIN, name + '.dll'))
        say(name, d.PluginStartup(C.c_void_p(core._handle), None, dbg))
        if kind == 4:
            keymap = {'DPad R': 100, 'DPad L': 97, 'DPad D': 115, 'DPad U': 119, 'Start': 13, 'Z Trig': 122,
                      'B Button': 306, 'A Button': 304, 'C Button R': 108, 'C Button L': 106,
                      'C Button D': 107, 'C Button U': 105, 'R Trig': 99, 'L Trig': 120}
            for pad in (1, 2, 3, 4):            # extra pads mirror the first one
                sec = 'Input-SDL-Control%d' % pad
                setp(sec, version=2, mode=0, device=-1, plugged=pad <= job.get('pads', 1), plugin=1, mouse=False)
                live = not job.get('only') or pad == job['only']
                for k, v in keymap.items():
                    setp(sec, **{k: 'key(%d)' % v if live else ''})
                setp(sec, **{'X Axis': 'key(276,275)' if live else '', 'Y Axis': 'key(273,274)' if live else ''})
        plugins.append((kind, d))
    for kind, d in plugins:
        say('attach', kind, core.CoreAttachPlugin(kind, C.c_void_p(d._handle)))
    core.DebugMemGetPointer.restype = C.c_void_p
    video = plugins[0][1]

    ops = []        # flattened timeline
    for s in job['steps']:
        if s[0] == 'press':
            ops += [('down', s[1]), ('wait', s[2] if len(s) > 2 else 4), ('up', s[1]), ('wait', s[3] if len(s) > 3 else 8)]
        elif s[0] == 'hold':
            ops += [('down', s[1]), ('wait', s[2]), ('up', s[1])]
        elif s[0] == 'mash':
            for _ in range(s[2]):
                ops += [('down', s[1]), ('wait', s[3] if len(s) > 3 else 4), ('up', s[1]), ('wait', s[4] if len(s) > 4 else 8)]
        else:
            ops.append(tuple(s))
    st = {'i': 0, 'wait': 0, 'n': 0, 'quit': False, 'boot': 0}

    def shot(name):
        w, hh = C.c_int(), C.c_int()
        video.ReadScreen2(None, C.byref(w), C.byref(hh), 0)
        b = C.create_string_buffer(w.value * hh.value * 3)
        video.ReadScreen2(b, C.byref(w), C.byref(hh), 0)
        from PIL import Image
        Image.frombytes('RGB', (w.value, hh.value), b.raw).transpose(Image.FLIP_TOP_BOTTOM).resize((320, 240) if job.get('small') else (w.value, hh.value)).save(os.path.join(OUT, name + '.png'))

    def ram():
        return core.DebugMemGetPointer(1)

    def peek(a, n):
        a &= 0x7FFFFF
        lo, hi = a & ~3, (a + n + 3) & ~3
        raw = C.string_at(ram() + lo, hi - lo)
        be = b''.join(raw[k:k + 4][::-1] for k in range(0, len(raw), 4))
        return be[a - lo:a - lo + n]

    def poke(a, data):
        a &= 0x7FFFFF
        for k, v in enumerate(data):
            C.c_ubyte.from_address(ram() + ((a + k) ^ 3)).value = v

    def grab():
        w, hh = C.c_int(), C.c_int()
        video.ReadScreen2(None, C.byref(w), C.byref(hh), 0)
        b = C.create_string_buffer(w.value * hh.value * 3)
        video.ReadScreen2(b, C.byref(w), C.byref(hh), 0)
        from PIL import Image
        return Image.frombytes('RGB', (w.value, hh.value), b.raw).transpose(Image.FLIP_TOP_BOTTOM)

    def talk():
        """Press A page by page, one shot per finished page; ends when no message window has shown for a while."""
        t = st['talk']
        t['f'] += 1
        if t.get('rel') == t['f']:
            cmd(KEYUP, KEYS['A'])
        if t['f'] < t.get('next', 0):
            return
        t['next'] = t['f'] + 8
        im = grab()
        r, g, b = im.getpixel((200, 318))
        r2, g2, b2 = im.getpixel((500, 418))
        if not (b > 45 and r < 30 and g < 30 and b2 > 75 and r2 < 40 and g2 < 45):
            t['gone'] += 8
            t['last'] = None
            if t['gone'] >= t['idle']:
                st['talk'] = None
            return
        t['gone'] = 0
        text = im.crop((166, 312, 575, 420)).convert('L').point(lambda v: 255 if v > 150 else 0)
        text.paste(0, (370, 74, 409, 108))            # blinking marker
        key = text.tobytes()
        if key != t['last']:
            t['last'], t['same'] = key, 0
            return
        t['same'] += 8
        if t['same'] >= 40:
            t['k'] += 1
            if text.getbbox():
                shot('%s%02d' % (t['name'], t['k']))
            t['last'] = None
            if t['k'] >= t['max']:
                st['talk'] = None
                return
            cmd(KEYDOWN, KEYS['A'])
            t['rel'], t['next'] = t['f'] + 4, t['f'] + 14

    def step(o):
        if o[0] == 'talk':
            st['talk'] = {'f': 0, 'gone': 0, 'last': None, 'same': 0, 'k': 0, 'name': o[1], 'max': o[2], 'idle': o[3] if len(o) > 3 else 240}
            return
        if o[0] == 'wait':
            st['wait'] = o[1]
        elif o[0] == 'down':
            cmd(KEYDOWN, KEYS[o[1]])
        elif o[0] == 'up':
            cmd(KEYUP, KEYS[o[1]])
        elif o[0] == 'shot':
            shot(o[1])
        elif o[0] == 'save':
            os.makedirs(os.path.dirname(o[1]), exist_ok=True)
            say('save', o[1], cmd(STATE_SAVE, 1, C.c_char_p(o[1].encode())))
            st['wait'] = 5
            st['saving'] = o[1]              # written by a core thread
        elif o[0] == 'read':
            open(os.path.join(OUT, o[1] + '.bin'), 'wb').write(peek(o[2], o[3]))
        elif o[0] == 'write':
            poke(o[1], bytes.fromhex(o[2]))

    def frame(n):
        try:
            st['n'] += 1
            if st['quit']:
                return
            if job.get('state_in') and st['n'] == 2:
                say('load', cmd(STATE_LOAD, 0, C.c_char_p(job['state_in'].encode())))
                st['wait'] = 5
                return
            if st['n'] < 8:
                return
            if st.get('talk'):
                talk()
                return
            if st['wait'] > 0:
                st['wait'] -= 1
                return
            done = st.pop('saving', None)
            for _ in range(100 if done else 0):         # a core thread writes the file: wait until it is whole
                time.sleep(0.2)
                try:
                    with gzip.open(done) as f:
                        f.read()
                    break
                except (OSError, EOFError):
                    pass
            else:
                if done:
                    say('Error: save state not written', done)
            while st['i'] < len(ops) and st['wait'] == 0 and not st.get('talk'):
                o = ops[st['i']]
                st['i'] += 1
                step(o)
            if st['i'] >= len(ops) and st['wait'] == 0 and not st.get('saving') and not st.get('talk') or st['n'] > job.get('max_frames', 60000):
                st['quit'] = True
                say('done at frame', st['n'])
                cmd(STOP)
        except Exception:
            say(traceback.format_exc())
            st['quit'] = True
            cmd(STOP)

    FCB = C.CFUNCTYPE(None, C.c_uint)
    fcb = FCB(frame)
    say('framecb', cmd(FRAME_CB, 0, C.cast(fcb, C.c_void_p)))
    say('limiter', core.CoreDoCommand(STATE_SET, 5, C.byref(C.c_int(0))))    # M64CORE_SPEED_LIMITER
    def watchdog():
        last = -1
        while True:
            time.sleep(12)
            if st['n'] == last:
                say('STALL: game hung at frame', last, 'after step', st['i'], ops[max(0, st['i'] - 1)])
                open(os.path.join(OUT, 'stall_ram.bin'), 'wb').write(peek(0x80000000, 0x400000))
                a = peek(0x80000000, 0x400000)
                time.sleep(2)
                say('memory still changing' if peek(0x80000000, 0x400000) != a else 'emulated machine is not running at all')
                log.close()
                os._exit(2)
            last = st['n']

    import threading
    threading.Thread(target=watchdog, daemon=True).start()
    t = time.time()
    say('execute', cmd(EXECUTE))
    say('frames', st['n'], 'seconds %.1f' % (time.time() - t))


try:
    main()
except Exception:
    say(traceback.format_exc())
log.close()
os._exit(0)
