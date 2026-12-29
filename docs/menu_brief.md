# Menu text brief

Input: `work/source/slices/menu_<category>.txt`, one row per line: `id<TAB>limit<TAB>Japanese`.
Output: `work/translation/en/menu_<category>.txt`, one row per line: `id<TAB>English` (UTF-8, plain ASCII text).

- `{M}` starts highlighted text and `{N}` returns to normal; `{K}` and `{L}` are other highlight colours, `{I}` a name. Keep highlights on the matching English words and close every one with `{N}`.
- `{Z}` is a line break. English wraps by itself, so do **not** copy the Japanese line breaks. Write `{Z}` only before a new list item, a new paragraph, or a heading.
- Japanese list marks (`・`) become `- `. Wrapped lines of an item are indented by the tool.
- `#x` codes (`#a`, `#D`, `#I`...) are icons, `%d`/`%s` are values. Keep all of them. `#D #F #S...` after a part name is a type letter and stays attached: `Seeker Pod#F`.
- Furigana in `〔〕` and full-width spaces are dropped.
- Limits (the checker wraps with the real font): part descriptions 132 px per line, 4 or 6 lines as in the row (about 26 characters per line); encyclopedia 300 px, 9 lines; stage descriptions 252 px, 2 lines. Single-line rows show the Japanese width; try to stay within it.
- Part descriptions are terse: fragments are fine, no filler. Encyclopedia and rules are full, clear sentences.
- Same Japanese gives the same English everywhere. Names come from `work/glossary/glossary.json`.
- Check with `python tools/check_menu.py <category> --show`. Problems must be 0; "wide" is only a warning.
