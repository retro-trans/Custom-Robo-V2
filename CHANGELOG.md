# Changelog

## 0.8.0
First public release. The ROM is identical to 0.3.1; only the version number is new.
- The credits and THE END were checked with the current font.
- `package.py` takes xdelta3 from the PATH or `XDELTA3`, and `build.py` makes `work/output` when it is missing.

## 0.3.1 (not released)
- Letters had a thin left stroke and thicker other strokes when an emulator enlarges the picture (seen with Glide64 at 2x). The glyphs now start one column further into their cell, which avoids the column drawn at half width. Letter shapes, spacing and line breaks are unchanged.
- `m64p_host.py`: `M64_W` sets the render width, `M64_VIDEO` the video plugin.

## 0.3.0 (not released)
- New English font: Fusion Pixel Font 12px proportional, release 2026.11.10, by TakWolf (SIL OFL 1.1). It replaces the hand-drawn letters in dialogue, menus and credits. The letters are up to 10 rows tall instead of 8. The space is 4 px instead of the font's 6 px so that more text fits a line.
- All text is wrapped again to the new widths. 49 part, stage, glossary and advice texts were shortened to fit their windows.
- The stat labels Endurance, Air Ability and Rapid Fire are now Endur., Air Abil. and Rapid, because the wider letters ran under the bars.
- Headings of the mode info page and the Customize colour key moved to match the new widths.
- Added `tools/import_font.py`; the licence is in `tools/font/OFL.txt`.
- Pictures with text (main menu buttons and so on) are unchanged.

## 0.2.2 (not released)
- The result of a finished VS or 2on2 match is in English: RED WINS, BLUE WINS (two pictures missed before, stored in a true-colour format the picture sheet skipped; the sheet now shows them).

## 0.2.1 (not released)
Fixes from the first full playtest (`work/playtests/custom-robo-v2-20261229-0809`):
- Coloured tips keep their colour when the text continues on a page added by the patch (11 rows).
- Page breaks no longer fall just before a sentence-ending colour code, which had split "the A button".
- Removed the stray space after a leading "..." (3 rows).
- Customize: "Close" is right-aligned, and the colour key reads "Yellow: not used yet".
- Saving, copying and erasing messages, and the headings of the mode info pages, are centred.
- `play.py`: `talk` step, separate save folder, and controllers 2-4 can stay idle.
- Saves from 0.2.0 still work.

## 0.2.0 (not released)
- All dialogue translated and reviewed (4811 rows).
- Menus, part info, stages, glossary, battle advice, chapter and building titles and credits in English.
- 15 pictures redrawn, including the menu buttons, How to Play and the controller diagram.
- Name entry opens on the ABC page.
- Long dialogue pages are cut at sentence ends. Glossary and part info text fits its windows.
- Added `verify.py`, `package.py`, `strip_jp.py`, `image_sheet.py`, `ui_record.py` and extra controllers for `play.py`.
- Known: not tested on a real console; the save type must be 16 Kbit EEPROM.

## 0.1.0 (work in progress, not released)
- Script and font formats decoded; extract, check and build tools added.
- Latin variable-width font and ASCII support in the message window.
- Script 01 translated and checked in the emulator. All other text is still Japanese.
