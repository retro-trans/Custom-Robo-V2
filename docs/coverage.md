# Coverage report, v0.8.0

Paths under `work/playtests` are local playtest records and are not in the repository.

ROM SHA-1 `41090d786a8a80176b79a74e967d2cbccd89d038`. Source SHA-1 `f9515c2482af8df791339536f60260509c424f6a`.

## Translation
| Text | Done | Notes |
| --- | --- | --- |
| Dialogue and choices | 4811 / 4811 rows | 6636 places in 80 scripts; accuracy, editorial and proofreading passes done |
| Menus, parts, stages, glossary, advice, chapter titles | 1204 / 1273 rows | the other 69 stay on purpose, see below |
| Credits | all entries | staff names romanised |
| Pictures with text | 17 / 17 | 12 buttons and labels, How to Play, controller diagram, Marine Park banner, RED WINS and BLUE WINS |

Left as they are on purpose:
- 69 menu rows: digits, developer messages, kana tables, name entry characters, and credits names that are handled by the credits table.
- 1314 lines used only by the developers' "play all lines" actor; never shown in play.
- The title logo, which already contains "CUSTOM ROBO V2".

Uncertain:
- Readings of some staff names: Komei Kato, Tetsu Kayama, Hiroatsu Susuda.
- Characters whose gender the script never states have neutral wording.

## Playtest (emulator, 4 MB, one controller unless noted)
Checked on screen: title and mode menus, options, file select, name entry, save and reload after power-off, tutorial, battle menus, customize, part info for all five part kinds, part lists, opponent and stage info, glossary, battle advice, pause, View Controls, Test Fire, world map with building titles, choices, first battle to the end, credits, THE END, Grand Battle ending, attract demo, 2-on-2 explanation, stage select for VS and 2on2 (more controllers).
Playtest of 29 December 2026, from a new game with normal saves: battles 1 to 4 won, story into the second day at the Robo Station, field pause menu, VS, 2on2 and Free Battle, the whole 2on2 tutorial, rename, copy and erase. Battles 1 to 3 were played on v0.2.0 and battle 4 on v0.2.1; all fixes were checked again on v0.2.2. Report: `work/playtests/custom-robo-v2-20261229-0809/report.md`.

Font change in v0.3.0, checked from cold boots: opening dialogue, main menu, name entry, options, save, copy and erase messages, mode info, stage select, customize, info for all five part kinds, part lists, opponent and stage info, battle advice, glossary, pause, text speed, VS setup, attract demo, and scenes from chapters 20, 39, 42, 44 and 78. The longest glossary title was checked with a test ROM. Not seen again with the new font: map and chapter titles, and a battle to its end. Screenshots: `work/playtests/font-v030/screenshots`.

v0.3.1 moves the glyphs by one column. Checked again: opening dialogue, name entry (at 320, 640 and 960 px), pause, battle advice, glossary, mode info, VS customize and robo info.

v0.8.0 is the same ROM as v0.3.1. The first part of the credits and THE END were checked with this font, using a debug ROM.

Chapters opened for at least their first scenes: 1, 4, 7, 11, 17, 19, 20, 28, 30, 39, 42, 43, 44, 47, 48, 53, 57, 62, 68, 69, 73, 74, 77, 78.

Not tested:
- Real console.
- A complete playthrough from start to end. Late chapters were opened with a debug ROM.
- The "Thank you for playing!" message.
- 2on2 was played for one round, not a whole match. VS was played to the match result for both sides.
- One run of the 2on2 tutorial stopped responding on v0.2.0. It did not happen again in 24 more runs of that build or on v0.2.1; the cause is unknown.
- The remaining chapters were checked by tools only (text, widths, structure).

`tools/verify.py` re-extracted the final ROM: 0 problems.
