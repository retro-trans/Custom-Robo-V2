"""Scenario scripts: archive table, container parser and text reinsertion.

File:   u32 size, u16 nscenes, u16 nkeys, u32 pool, u32 keylist, u32 scene[nscenes]
Scene:  u32 size, u32 name, u32 str, u32 str, u32 nactors, u32 actor[nactors]     (relative to scene)
Actor:  u16 size, u16 ncues, u32 cmds, u32 paths, u32 name, cue[ncues], commands  (relative to actor)
Cue:    u16 ncmds, u16 flag, u16 first_cmd, u16 index
Cmd:    u8 op, u8 a, u8 b, u8 c, u32 arg       string args are offsets into the pool
"""
import struct
from . import lzss, rom as R

ARCHIVE = 0x44B8B0
SEG = 4
COUNT_AT, OFFS_AT, NAMES_AT = 0x80156DC0, 0x80156DC4, 0x80156F04
BUFFER = 0x26800             # room for one unpacked script; the last 0x1800 bytes hold the message buffer
TEXT_OPS = (0x10, 0x11)      # message window, choice


def table(rom):
    n = struct.unpack_from('>I', rom, R.to_rom(rom, COUNT_AT, SEG))[0]
    off = struct.unpack_from('>%dI' % n, rom, R.to_rom(rom, OFFS_AT, SEG))
    ptr = struct.unpack_from('>%dI' % n, rom, R.to_rom(rom, NAMES_AT, SEG))
    names = [R.cstr(rom, R.to_rom(rom, p, SEG)).decode('euc_jp') for p in ptr]
    return [(names[i], ARCHIVE + off[i]) for i in range(n)]


class Script:
    def __init__(self, data):
        self.d = data
        self.size, self.nscenes, self.nkeys, self.pool, self.keys = struct.unpack_from('>IHHII', data)
        if self.size != len(data):
            raise ValueError('size field')
        self.scenes = struct.unpack_from('>%dI' % self.nscenes, data, 0x10)

    def string(self, off):
        a = self.pool + off
        return self.d[a:self.d.index(b'\0', a)]

    def commands(self):
        """yield (scene, scene_name, actor, actor_name, cue, file_offset, op, abc, arg)"""
        d = self.d
        for si, s in enumerate(self.scenes):
            size, name, _, _, na = struct.unpack_from('>5I', d, s)
            for ai, a in enumerate(struct.unpack_from('>%dI' % na, d, s + 20)):
                a += s
                _, nc, cmds, _, an = struct.unpack_from('>HHIII', d, a)
                for c in range(nc):
                    cnt, _, first, idx = struct.unpack_from('>4H', d, a + 16 + 8 * c)
                    for k in range(first, first + cnt):
                        o = a + cmds + 8 * k
                        yield si, name, ai, an, idx, o, d[o], bytes(d[o + 1:o + 4]), struct.unpack_from('>I', d, o + 4)[0]

    def texts(self):
        """pool offset -> list of command offsets, for displayed strings only"""
        out = {}
        for *_, o, op, abc, arg in self.commands():
            if op in TEXT_OPS and arg:
                out.setdefault(arg, []).append(o)
        return out


def rebuild(data, repl):
    """repl: {pool offset: new bytes}. Internal strings keep their offsets; text moves as needed."""
    s = Script(data)
    refs = s.texts()
    other = {arg for *_, op, _, arg in s.commands() if op not in TEXT_OPS}
    d = bytearray(data)
    free, todo = [], []
    for off, new in repl.items():
        old = s.string(off)
        if new == old:
            continue
        if off in other:                       # maybe an identifier too: leave the original in place
            todo.append((new, off))
            continue
        free.append([s.pool + off, len(old) + 1])
        todo.append((new, off))
    free.sort()
    merged = []
    for a, n in free:
        if merged and merged[-1][0] + merged[-1][1] == a:
            merged[-1][1] += n
        else:
            merged.append([a, n])
    for a, n in merged:
        d[a:a + n] = b'\0' * n
    placed = {}
    for new, off in sorted(todo, key=lambda t: -len(t[0])):
        if new not in placed:
            n = len(new) + 1
            slot = min((m for m in merged if m[1] >= n), key=lambda m: m[1], default=None)
            if slot:
                a = slot[0]
                slot[0] += n
                slot[1] -= n
                d[a:a + n] = new + b'\0'
            else:
                a = len(d)
                d += new + b'\0'
            placed[new] = a - s.pool
        for o in refs[off]:
            struct.pack_into('>I', d, o + 4, placed[new])
    struct.pack_into('>I', d, 0, len(d))
    if len(d) > BUFFER:
        raise ValueError('script needs %#x bytes, buffer holds %#x' % (len(d), BUFFER))
    return bytes(d)
