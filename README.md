# Custom Robo V2 — translation project

An English translation of **Custom Robo V2** (Nintendo 64, 2000), and the tools it is built with.
It supports the original Japanese cartridge, game code **NCZJ**.

## Contribute

The whole game is translated, but no human has proofread it yet, and only part of it has been played in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status). A test on a real console would help most.

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Custom-Robo-V2/releases/tag/v0.8.0)**, the first public version.

> [!IMPORTANT]
> **Custom Robo V2 requires 16 Kbit EEPROM (2 KB).** With automatic save detection, M64Py 0.3.0 and Project64 3.0.1 can skip name entry and show a black screen after you select **A New Journey**. [Set up your emulator before starting a new file](#emulator-setup).

Version 0.8.0 covers:

- All story dialogue and choices: 4,811 lines.
- Menus, part info, stages, the glossary, battle advice, chapter titles and credits.
- 17 pictures with text, such as the menu buttons, the controller diagram and the match results.
- A proportional English font.

### Apply

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Nintendo 64 | Japanese (NCZJ) | Big-endian `.z64` ROM | `Custom-Robo-V2-English-v0.8.0.xdelta` |

Your ROM must match these values. A `.n64` or `.v64` dump has a different byte order and must be converted to `.z64` first.

| | |
| --- | --- |
| Size | 16,777,216 bytes |
| SHA-1 | `f9515c2482af8df791339536f60260509c424f6a` |
| MD5 | `115118dd5e0f02d82ba1bf070a7b78f1` |

Open [Retro Trans](https://github.com/retro-trans/retro-trans-tools), choose **Automatic**, select your ROM, and choose **Latest**.
By hand, use Delta Patcher, or xdelta3 on the command line:

    xdelta3 -d -s "Custom Robo V2 (Japan).z64" Custom-Robo-V2-English-v0.8.0.xdelta "Custom Robo V2 (English v0.8.0).z64"

The result must have the SHA-1 `41090d786a8a80176b79a74e967d2cbccd89d038`.

### Emulator setup

Set the save type for the patched game to **16 Kbit EEPROM**. This also applies to flash carts that need a manual save setting.

We tested the following settings on Windows with **English v0.8.0**. Close the emulator and back up your saves and the configuration file first. Add the matching block at the end of the file. If the bracketed section already exists, update its settings in place.

**M64Py 0.3.0 portable** — Open `mupen64plus.ini` beside `m64py.exe`. This entry uses the Japanese game's save settings.

```ini
[D86D87C3F073B7CCD8ED7FFB8F0597CD]
GoodName=Custom Robo V2 (English v0.8.0)
RefMD5=115118DD5E0F02D82BA1BF070A7B78F1
```

**Project64 3.0.1** — Open `Config/Project64.rdb` in the Project64 folder.

```ini
[B2713FEE-4C1C156D-C:4A]
Good Name=Custom Robo V2 (English v0.8.0)
Save Type=16kbit Eeprom
```

Save the file and **cold boot the patched ROM** without loading an emulator save state. Choose **Scenario**, select an empty file and choose **Start Game**. You should see the name entry screen before **A New Journey**.

In both emulators we reached the opening dialogue and confirmed that the new file was still there after restarting. In-game saves from earlier English test builds still load. Saves from the Japanese game have not been tested.

## Translate it

To fix a line, or to take the game into another language, start with **[docs/translator_brief.md](docs/translator_brief.md)** for dialogue
and **[docs/menu_brief.md](docs/menu_brief.md)** for menus.

Put `Custom Robo V2 (Japan).z64` in this folder, then:

```sh
python tools/strip_jp.py --restore     # make the editable .txt files from the committed English
python tools/extract_dialogue.py       # read the Japanese script from your ROM
python tools/extract_menu.py           # read the menu text from your ROM
#   edit work/translation/en/*.txt; the Japanese is in work/source/slices
python tools/check_dialogue.py         # check tokens and lengths
python tools/check_menu.py             # check that menu text fits its windows
python tools/build.py 0.8.0            # build the ROM in work/output
python tools/verify.py "work/output/Custom Robo V2 (English v0.8.0).z64"
python tools/package.py 0.8.0          # make the xdelta patch and prove it
```

Without any changes this rebuilds the exact 0.8.0 ROM above. Text wraps to the window by itself, so lines need no manual breaks.
Before committing, run `python tools/strip_jp.py` to update the `.en.json` files.

You need your own copy of the game. This repository has no ROM and no dump of the Japanese script.

## What is here

| Path | Contents |
| --- | --- |
| [docs/translator_brief.md](docs/translator_brief.md) | **start here**: how to edit dialogue, tokens and style |
| [docs/menu_brief.md](docs/menu_brief.md) | the same for menus and descriptions |
| [docs/technical.md](docs/technical.md) | how the script, font, menus and pictures work, and every change to the program |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, and shortcuts for testing scenes |
| [docs/coverage.md](docs/coverage.md) | what is translated and what has been tested |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names, terms and character notes |
| [work/ui/](work/ui) | labelled screenshots and coordinates of the interface |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3 (tested with 3.11) and Pillow:

```sh
pip install pillow
```

Building needs Windows 10 or later, because the text in pictures is drawn with its Bahnschrift font. `package.py` needs xdelta3 on the
PATH, or its location in the `XDELTA3` variable. `mipsdis.py` also needs `capstone`.

The tools read the original ROM and never change it. The playtest tools (`play.py`, `m64p_host.py`) also need mupen64plus 2.6.0 in
`work/emulator/m64p`. You do not need them to build.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched ROMs, no reproduction cartridges, no loaded
flash carts or consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation. The game belongs to its owners, including Nintendo and NOISE.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and then edited by machine passes.

The text font is [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by TakWolf, under the
[SIL Open Font License 1.1](tools/font/OFL.txt).

Part and robo names mostly follow the lists at [Almar's Guides](https://almarsguides.com/retro/walkthroughs/n64/games/custom-robo-v2/misc/lists/robos-1/).

## Status

| | |
| --- | --- |
| Translation | 4,811 of 4,811 dialogue lines, 1,204 of 1,273 menu texts (the other 69 stay on purpose), 17 pictures, credits |
| Human proofreading | not started. The script has had three machine passes: accuracy, editing, proofreading |
| Playtesting | Partial in Mupen64Plus. New game and save checks in M64Py and Project64. |

**Played in English:** the first four story battles and on into the second day, a full VS match won by each side, one 2on2 round and
the 2on2 tutorial. Most of this was on builds 0.2.0 to 0.2.2, before the font change. Later chapters were only opened with a test ROM: first scenes of 24 of the 78.

**Not played yet:** the story from start to end, the later battles and The Grand Battle, the Parts Generator, a whole 2on2 match, and
anything on a real console.

**Known problems:**

- The menu text uses a part of memory that looked unused wherever it was checked. If something breaks on a real console, look there first.
- The 2on2 tutorial froze once on version 0.2.0. It has not happened again, and the cause is unknown.
- A few staff names in the credits are best guesses.

[CHANGELOG.md](CHANGELOG.md) lists every version.
