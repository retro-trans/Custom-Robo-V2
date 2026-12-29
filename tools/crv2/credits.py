"""Staff roll. The table at RAM 0x80178880 (segment 4) points to entries: title, names..., empty string.
The drawing routine reads two-byte characters only, so the text is stored full-width in the menu block.
An empty name is a full-width space and keeps the original position on the page (three names a page).
Personal names use the most common reading; see docs/technical.md."""
import struct
from . import font, rom as R

TABLE = 0x80178880
ENTRIES = [
    ' /Custom Robo V2 Staff',
    'Direction & Scenario/ /Koji Kenjo',
    'Main Program/ /Masaaki Fukunaga',
    'Program & Script Editing/ /Kiyomi Moriya',
    'CPU Robo Program/ /Komei Kato',
    'Design & Battle System Direction/ /Shigeo Sasaki/ / /Yoshitaka Mizushima',
    'Design/ /Yuichiro Komoriya/ / /Yoshiharu Sakakibara/ / /Junko Kanbe',
    'Sound/ /Shinji Hosoe/ / /Ayako Saso/ / /Yasuhisa Watanabe/ / /Yousuke Yasui',
    'Management/Marigul Management/ /Tetsu Kayama/Masashi Uchiyama/Yoko Ito/Atsushi Sugimoto',
    'Technical Support/Tsutomu Koganezawa/Kenji Nishizawa',
    'Promotion/Chika Ikegame/ /Hitoshi Hiramine',
    'Game Tuning Support/Noboru Matsumoto/Jun Asano/Yusuke Tsuruoka/Hiroatsu Susuda/Koichi Tada/Masakazu Hagiwara/Atsuhito Watanabe/Hidenobu Watanabe/Hiroshi Sato',
    'Debug & Support/Sarugakucho/ /Toru Hashimoto',
    'Special Thanks/Nintendo Staff/HAL Laboratory, Inc./Super Mario Club/Masamichi Sekigawa/Takashi Kawaguchi/Kunimi Kawamura/Hideki Kazama/Junichi Kawashima/Akira Nakayama',
    'Supervision/ /Tsunekazu Ishihara',
]                                        # the last entry (copyright line) stays as it is


def wide(rom, s):
    m = font.ascii_map(rom)
    return b''.join(struct.pack('>H', m[c] if c != ' ' else 0xA1A1) for c in s)


def add(rom, blk):
    """store the entries; returns [(table slot in ROM, offset in the string area)]"""
    out = []
    for n, e in enumerate(ENTRIES):
        slot = R.to_rom(rom, TABLE + 4 * n, 4)
        o = R.to_rom(rom, struct.unpack_from('>I', rom, slot)[0], 4)
        count = 0
        while rom[o]:
            o, count = rom.index(0, o) + 1, count + 1
        if count != len(e.split('/')):
            raise ValueError('credit entry %d has %d lines, original %d' % (n, len(e.split('/')), count))
        out.append((slot, blk.text(b'\0'.join(wide(rom, x) for x in e.split('/')))))
    return out
