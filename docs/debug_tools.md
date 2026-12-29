# Debug tools

| Tool | Use |
| --- | --- |
| `python tools/play.py <rom> <outdir> [--state F] [--fresh] [--pads N] step...` | invisible, silent emulator run; steps `wait: press: hold: mash: shot: save: read: write: talk:` |
| `python tools/sheet.py <outdir>` | contact sheet of the screenshots |
| `python tools/mipsdis.py <segment> <start> <end> [rom]` | disassembly by RAM address |
| `python tools/extract_dialogue.py`, `extract_ui.py` | rebuild `work/source` |
| `python tools/check_dialogue.py [NN]` | tokens, characters, widths, buffer size |
| `python tools/extract_menu.py`, `check_menu.py [category]` | menu text: rebuild the source list, check marks and window limits |
| `python tools/image_sheet.py <rom> <out.png>` | sheet of all menu pictures, to look for text drawn as pictures |
| `python tools/textures.py <ram dump> <outdir>` | textures found in a memory dump |
| `M64_W=320` before a `play.py` run | render at the console's own size, to tell emulator scaling faults from real ones |
| `python tools/import_font.py <zip> 4` | make `tools/font/latin.txt` from a Fusion Pixel Font release (12px proportional BDF zip) |
| `python tools/testrom.py <rom> <out> <script>` | debug ROM whose new game opens another chapter; never distribute |
| `python tools/ui_record.py` | labelled screenshots and `ui.json` in `work/ui` |
| `python tools/strip_jp.py [--restore]` | English-only copies for git; run before committing |
| `python tools/build.py <version>` | build into `work/output` |
| `python tools/verify.py <rom>` | re-extract the finished ROM and compare with the translation |
| `python tools/package.py <version>` | make the xdelta patch and prove it on the original |

`talk:NAME:PAGES[:IDLE]` pages through dialogue, saves one picture per finished page and stops at a choice or after IDLE frames without a window. Camera pans in the 2on2 tutorial last over 900 frames, so use 1300 or more there.
Playtest runner: `go.py` in the run folder under `work/playtests` (local, not in the repository) (named checkpoints, `CHIP=` to cold boot with a save, `SOLO=1` for idle opponents).

A save state only loads in the exact ROM build that made it.
Forcing `0x8003B7D4` to return 1 unlocks VS, 2on2 and Free Battle for testing. Free Battle with an empty save then hangs; the Japanese game does the same.

Emulator: mupen64plus 2.6.0 in `work/emulator/m64p` (official Windows bundle from the mupen64plus-core releases, unpacked there; not in the repository). If the game hangs, the run stops after 12 s and writes `stall_ram.bin`.

First dialogue from a fresh boot:
`wait:950 press:START:6:120 press:A:6:80 press:A:6:80 press:A:6:80 press:A:6:20 press:A:6:20 press:START:6:60 press:A:6:100 mash:A:15:6:110`
