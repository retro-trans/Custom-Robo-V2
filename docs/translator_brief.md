# Translator brief: Custom Robo V2, Japanese to English

Read first: `BASE_RULES.md` and `work/glossary/glossary.json`. The glossary spelling always wins.

## Input and output
- Input: `work/source/slices/NN.txt`, one row per line: `id | actor | Japanese`. Rows are in scene order. `##` lines name the event. The actor name can be an internal label; the speaker is the name before `「`.
- Output: `work/translation/en/NN.txt`, UTF-8, one row per line: `id<TAB>English`. Same ids, same order, one row in, one row out. No other text in the file.
- Do not think about line width or length. The importer measures pixels, wraps lines and adds page breaks.

## Tokens
Keep every token, in the same order, attached to the matching part of the sentence:
- `$W` wait for a button, `$P` new page, `$R` new line (it only appears after `$W`), `$D` keep window open
- `$F00` face picture, `$C06`...`$C07` coloured word, `$S09`...`$S99` slow text (usually around an ellipsis), `$V60` pause
- `$A00` player's name, `$B00` player's nickname
- `#a #b #c #z #i #e #s #t` are button icons, `#G`-like marks after part names are also icons

`$W$P` splits a speech into pages. Each page should read well by itself.

## Style
- Speaker label: `フタバ「text」` becomes `Futaba: text`. Drop the Japanese quote brackets, also on later pages. A row without a speaker label (narration, or `「` only) gets no label.
- `〜の…「` labels such as `妹のフタバ「` become a natural label (`Futaba, your sister:` style is wrong; use `Little Sister Futaba:`).
- Plain ASCII only: straight quotes, `...` for an ellipsis (never the single character), `-` for a dash. No accents. Full-width digits become ASCII digits. Do not use `$`, `#`, `<`, `>`, `\`, `^`, `_`, `{`, `}`, `|`, `~` except in tokens.
- Song-like or shouted stretches (`〜`) become natural English emphasis ("Woooow!").
- Spoken, lively English for a kids' robot-battle story from 2000. Give each character a steady voice (see the glossary notes). Contractions are normal.
- Drop honorifics (`君`, `さん`, `ちゃん`) unless the line is about the honorific. `お兄ちゃん` from Futaba is `big brother`; `先生` is `Master` in the Takuma Dojo.
- Jokes and puns: carry the joke, not the words.

## Before you finish a file
Run `python tools/check_dialogue.py NN` and fix every reported row. Then reread the English alone once as a script.

## Report (short)
Rows examined / rows in the file, and only the decisions a reviewer should look at (id and reason): unclear referent, guessed gender, a joke replaced, a glossary conflict.
