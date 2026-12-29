"""Labelled UI screenshots: python tools/ui_record.py
Reads <screen>.png from the newest capture folder (SHOTS), writes work/ui/<name>.png and work/ui/ui.json.
All coordinates are in the game's 320x240 screen: x, y, width, height."""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS, OUT = os.path.join(ROOT, 'work', 'playtests', 'font-v030', 'screenshots'), os.path.join(ROOT, 'work', 'ui')
# name: [(id, x, y, w, h, limit or note)]
SCREENS = {
    'main_menu': [('btn_scenario', 96, 32, 128, 32, 'image 0x8FA89C'), ('btn_vs', 96, 64, 128, 32, 'image 0x8FAD3C'),
                  ('btn_2on2', 96, 96, 128, 32, 'image 0x8FB2AC'), ('btn_free', 96, 128, 128, 32, 'image 0x8FB850'), ('btn_options', 96, 160, 128, 32, 'image 0x8FBD38')],
    'mode_2on2': [('btn_how_to_play', 64, 184, 192, 32, 'image 0x8FFA20')],
    'match_length': [('btn_pt_match', 96, 64, 128, 32, 'image 0x9000A8, number drawn on top'), ('btn_endless', 96, 160, 128, 32, 'image 0x900684')],
    'scenario_select': [('btn_new_journey', 96, 79, 128, 48, 'image 0x8FC258'), ('btn_grand_battle', 96, 127, 128, 48, 'image 0x8FCC24, locked 0x8FD528')],
    'options': [('option_names', 60, 50, 98, 112, 'one line each'), ('option_values', 160, 50, 90, 80, '36 px per button')],
    'name_entry': [('name_field', 92, 41, 95, 22, '6 characters'), ('char_page', 28, 72, 272, 82, 'opens on the ABC page'), ('page_tabs', 44, 157, 220, 18, '')],
    'dialogue': [('message', 56, 157, 204, 48, '3 lines of 16 px, 204 px; 200 px beside a portrait')],
    'pause': [('pause_items', 113, 96, 90, 74, '12 px per line')],
    'customize': [('part_names', 52, 57, 112, 62, '112 px'), ('legend', 30, 146, 134, 60, '')],
    'part_info': [('stats', 37, 132, 122, 74, 'labels about 50 px'), ('description', 159, 132, 121, 74, '6 lines, 118 px; left column of bombs and pods 4 lines, 113 px')],
    'glossary': [('entry_list', 38, 32, 158, 50, '4 of the entries'), ('entry_text', 40, 97, 243, 110, '9 lines of 12 px, 243 px')],
    'battle_advice': [('advice_list', 38, 32, 158, 50, ''), ('advice_text', 40, 97, 243, 110, '9 lines of 12 px, 243 px')],
    'stage_select': [('stage_name', 44, 28, 140, 14, ''), ('stage_text', 38, 186, 252, 26, '2 centred lines, 252 px')],
    'controls': [('pad_diagram', 47, 39, 224, 160, 'image 0x913F1C')],
    'map_banner': [('building_name', 118, 32, 140, 14, 'title over a building')],
}


def main():
    os.makedirs(OUT, exist_ok=True)
    f, rec = ImageFont.truetype('arial.ttf', 15), {}
    for name, items in SCREENS.items():
        rec[name] = [dict(id=i, x=x, y=y, width=w, height=h, note=n) for i, x, y, w, h, n in items]
        shot = os.path.join(SHOTS, name + '.png')
        if not os.path.exists(shot):     # keep the older picture
            print('no new capture:', name)
            continue
        im = Image.open(shot).convert('RGB').resize((960, 720), Image.NEAREST)
        d = ImageDraw.Draw(im)
        for i, x, y, w, h, note in items:
            d.rectangle((x * 3, y * 3, (x + w) * 3, (y + h) * 3), outline=(255, 255, 0), width=2)
            t = '%s  %d,%d %dx%d' % (i, x, y, w, h)
            box = d.textbbox((x * 3, y * 3 - 18), t, font=f)
            d.rectangle(box, fill=(0, 0, 0))
            d.text((x * 3, y * 3 - 18), t, font=f, fill=(255, 255, 0))
        im.save(os.path.join(OUT, name + '.png'), optimize=True)
    json.dump(rec, open(os.path.join(OUT, 'ui.json'), 'w', encoding='utf-8'), indent=1)
    print(len(rec), 'screens')


if __name__ == '__main__':
    main()
