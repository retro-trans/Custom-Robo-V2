# Technical notes: Custom Robo V2 (Japan), NCZJ rev 0

Source SHA-1 `f9515c2482af8df791339536f60260509c424f6a`, 16 MB, CIC 6102. The source ROM is never written.

## ROM map
| ROM | Contents |
| --- | --- |
| 0x4A210 | 12 segment entries of 9 words (rom start/end, ram, text, data, bss) |
| 0x1000-0x14B420 | program segments (`tools/crv2/rom.py`) |
| 0x14B420 | font, 1672 glyphs, 1 bpp 12x12, 18 bytes each |
| 0x44B8B0-0x55FFBC | 80 scenario scripts, LZSS |
| 0xFAD600-0x1000000 | blank (0xFF); used for scripts that no longer fit |

## Compression
Decompressor at 0x80027250. Header: total size, payload size + 4, unpacked size. Codec: `tools/crv2/lzss.py`.
`tools/find_blocks.js` finds all 1333 blocks; every one decodes to its exact size.

## Text
- EUC-JP. Font codes 0x80063A40 (sorted), widths 0x80064750. ASCII maps to full-width codes at 0x8002ADA0.
- Script container and commands: docstring of `tools/crv2/script.py`. Op 10 = message, 11 = choice, 0B = hand over to another actor.
- Script table: count 0x80156DC0, offsets 0x80156DC4, names 0x80156F04. Unpacked at 0x80180C60 (0x28000 bytes).
- Message window: 3 lines of 16 px, 200 px beside a portrait, 204 px without one. No automatic wrapping.
- Actor `全台詞` is a developer "play all lines" actor. Its 1807 extra strings are never shown in normal play. 1314 stay Japanese; 493 are copies of real lines and get the same English.

## Menu text and pictures
- Menu strings are looked up by hash when they are drawn. The table and the English text sit in a resident block at RAM 0x80300000 (ROM 0xFC0000, about 0x15290 bytes), loaded once at boot.
- Building and chapter titles use a second hash seed and full-width letters, because their drawing routine (0x80149300) only takes two-byte text. Credits: table 0x80178880 points at new full-width entries.
- Pictures: LZSS block = 512-byte palette + 8-bit pixels, offsets listed at ROM 0x4A0C4 relative to 0x8D7300. The loader steps by the stored size, so a replaced picture keeps the original size field and is padded with zeros. The match results (0x900CDC, 0x901C00) are 160x48 RGBA32 without a palette. The Marine Park banner (0x65B81C) is 128x16 RGBA16, stored upside down.
- Window limits: `WINDOW` in `tools/crv2/menutext.py` and `work/ui/ui.json`.
- Dialogue pages that are too long are cut after a sentence where possible (`tools/crv2/text.py`).

## Changes to the program
| Address | Change |
| --- | --- |
| font, widths | 81 Latin glyphs from Fusion Pixel Font 12px proportional 2026.11.10 (`tools/font/latin.txt`, made by `tools/import_font.py <zip> 4`), space 4 px. https://github.com/TakWolf/fusion-pixel-font, SIL OFL 1.1, licence in `tools/font/OFL.txt`; ship that file with any release. Glyphs start in column 1 of the cell (`LEFT` in `font.py`): the game draws one texel per pixel, but Glide64 at 640x480 draws column 0 one pixel wide and column 3 three pixels wide instead of two (the original Japanese text has this too) |
| 0x801421A8 | message copier rewritten: ASCII is widened to 2-byte codes |
| 0x801422D8, E4, 368-390 | message buffer moved from 0x801A8D88 (2056 bytes) to 0x801A7460 (0x1800 bytes, end of the script buffer) |
| 0x8002FDBC, 0x8002FE40, 0x8002F6D0, 0x800580B8 | menu text hooks: draw queue, width, sprintf |
| 0x8007238C, 0x80072588 (via 0x8003A92C) | stub that loads the resident block |
| 0x8013D758 | title banner hook |
| 0x801AFF7C, 0x801AFF88 | name entry opens on the ABC page |

## Hardware
- All tests ran in an emulator with 4 MB RAM (no Expansion Pak). **Nothing has been tried on a real console.**
- The resident block needs RAM 0x80300000-0x80315290. The area 0x802E42B0-0x8033F800 stayed untouched in the original game wherever it was checked, a battle included. This is the change most likely to matter on hardware: if some untested scene uses that area, menu text would be damaged.
- A script may unpack to at most 0x26800 bytes (checked by the build).
- Save type is **16 Kbit EEPROM**. Emulators and flash carts that choose it by checksum do not know this ROM and need it set by hand. With the wrong type the game waits forever at the first save.
- ROM size and CIC (6102) are unchanged; the header checksum is recomputed.
