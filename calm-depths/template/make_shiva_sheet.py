"""Make the thumbnail entry and YouTube upload sheet for a Shiva Nakshatramala part.
Usage: python3 template/make_shiva_sheet.py N "0:00,0:34,..." "M:SS"   (verse chapter times, video length)"""
import json, re, sys
n, chapters, length = int(sys.argv[1]), sys.argv[2].split(','), sys.argv[3]
lo = (n - 1) * 5 + 1; hi = 28 if n == 6 else lo + 4
d = json.load(open('template/stotram_shiva_nakshatramala.json'))
vs = [v for v in d['verses'] if lo <= v['n'] <= hi]
s = open('exports/CalmDepths_Shiva_Nakshatramala_Part3_YouTube_upload.md').read()
s = s.replace('Part 3 of 6', f'Part {n} of 6').replace('Stotram Part 3 |', f'Stotram Part {n} |')
s = s.replace('Verses 11–15', f'Verses {lo}–{hi}').replace('verses 11–15', f'verses {lo}–{hi}')
s = re.sub(r'00:00 Verse 11\n.*?Verse 15\n', ''.join(f'{"00:00" if i == 0 else c} Verse {v["n"]}\n' for i, (c, v) in enumerate(zip(chapters, vs))), s, flags=re.S)
s = re.sub(r'Meaning:\n.*?\n\n', 'Meaning:\n' + '\n'.join(f"Verse {v['n']}: {v['meaning']}" for v in vs) + '\n\n', s, flags=re.S)
s = s.replace('miss Part 4. Parts 1 and 2 (verses 1–10) are on the channel.',
              f'miss Part {n+1}. Parts 1–{n-1} (verses 1–{lo-1}) are on the channel.' if n < 6 else
              'miss the complete stotram as one video. Parts 1–5 (verses 1–25) are on the channel.')
s = s.replace('part 3,', f'part {n},').replace('Part3.mp4 (3:00,', f'Part{n}.mp4 ({length},').replace('Part3.jpg', f'Part{n}.jpg')
s = s.replace('after Part 2. Add an end screen pointing to Part 2.', f'after Part {n-1}. Add an end screen pointing to Part {n-1}.')
open(f'exports/CalmDepths_Shiva_Nakshatramala_Part{n}_YouTube_upload.md', 'w').write(s)
t = open('template/thumb_mantra.py').read()
if f'"shiva{n}"' not in t:
    entry = (f'        "shiva{n}": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART {n}", pill="VERSES {lo}–{hi}  ·  WITH MEANING",\n'
             '                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False)}')
    t = re.sub(r'(rays=False)\)\}', r'\1),\n' + entry.replace('\\', '\\\\'), t, count=1)
    open('template/thumb_mantra.py', 'w').write(t)
print('ok', n, lo, hi)
