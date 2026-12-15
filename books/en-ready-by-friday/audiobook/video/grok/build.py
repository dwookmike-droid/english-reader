"""style.md + scenes.tsv → Grok 작업 폴더(00_refs, chNN)마다 PROMPTS.md, 그리고 grok_prompts.jsonl.
python3 build.py   (어디서 돌려도 됨). style.md나 scenes.tsv를 고치면 다시 돌린다. 이미 넣은 그림은 지우지 않는다.
그라시아 grok/build.py + make_folders.py를 한 파일로 줄여 영어책에 맞춘 것.
"""
import json, re
from pathlib import Path

H = Path(__file__).resolve().parent
style = (H.parent / 'style.md').read_text()
blocks = re.findall(r'```\n(.*?)\n```', style, re.S)
STYLE, SEOUL = blocks[0].strip(), blocks[1].strip()
NY_PALETTE = 'muted late-autumn New York palette (brick red, concrete grey, faded navy, warm yellow interior light), overcast soft light,'
assert NY_PALETTE in STYLE
sheet = dict(re.findall(r'\*\*([^*]+)\*\* — `([^`]+)`', style))
place = dict(re.findall(r'- \*\*([^*]+)\*\*: `([^`]+)`', style))
season = dict(re.findall(r'\| `([a-z_]+)` \| `([^`]+)` \|', style))
rows = [l.split('\t') for l in (H.parent / 'scenes.tsv').read_text().splitlines()[1:] if l.strip()]

TEXT = ('No readable text anywhere: shop signs, street signs, station boards, subway line symbols, train numbers, '
        'passports, tickets, labels and phone screens are blank or show only soft illegible marks, never letters or numbers.')
# 시트 이름, 찾는 패턴, 참고 그림 파일. 앞의 것을 지운 뒤 다음을 찾는다(Jisu's mother가 Jisu로 잡히지 않게)
PEOPLE = [("Jisu's mother", r"Jisu's mother", 'ref_mother.png'),
          ('Uncle (Andy)', r'Uncle Andy', 'ref_uncle.png'),
          ('Jisu', r'\bJisu\b', 'ref_jisu.png')]
PLACES = [("Han's Cleaners", r"Han's Cleaners", 'ref_shop.png'),
          ('The small room', r'upstairs room', 'ref_room.png'),
          ('Queens Boulevard el', r'Queens Boulevard', 'ref_el.png')]
EXTRA = [('Sunnyside arch', r'Sunnyside arch')]
JISU_TODAY = {'july_seoul': ' Today: a loose short-sleeved striped cotton shirt and wide linen trousers, hair tied up.',
              'oct_seoul': ' Today: a grey sweatshirt at home.'}

STYLE_REF = (STYLE.split(' 16:9 landscape.')[0].replace(' small figures,', '') + ' 16:9 landscape.')
REFS = [
    ('ref_jisu.png', 'Jisu', f'{STYLE_REF} Character reference sheet: one adult woman shown twice, front view and side view, full body, standing, plain light warm-paper background, nothing else in the frame. {sheet["Jisu"]}'),
    ('ref_uncle.png', 'Uncle Andy', f'{STYLE_REF} Character reference sheet: one man shown twice, front view and side view, full body, standing, plain light warm-paper background, nothing else in the frame. {sheet["Uncle (Andy)"]}'),
    ('ref_mother.png', "Jisu's mother", f'{STYLE_REF} Character reference sheet: one woman shown twice, front view and side view, full body, standing, plain light warm-paper background, nothing else in the frame. {sheet["Jisu\'s mother"]}'),
    ('ref_shop.png', "Han's Cleaners", f'{STYLE_REF} Place reference, no people, wide view from the front door: {place["Han\'s Cleaners"]}'),
    ('ref_room.png', '2층 작은 방', f'{STYLE_REF} Place reference, no people: {place["The small room"]}'),
    ('ref_el.png', 'Queens Boulevard 고가', f'{STYLE_REF} Place reference, no people in the foreground: {place["Queens Boulevard el"]} {place["Sunnyside arch"]}'),
]

out = [dict(file=f, kind='reference', ko=ko, prompt=p) for f, ko, p in REFS]
for ch, sc, prefix, sea, prompt, ko in rows:
    ch, sc = int(ch), int(sc)
    base = STYLE
    if prompt.startswith('SEOUL. '):
        prompt = prompt[len('SEOUL. '):]
        base = STYLE.replace(NY_PALETTE, SEOUL)
    parts, rest, people, refs = [base, prompt], prompt, [], []
    for name, pat, ref in PEOPLE:
        if re.search(pat, rest):
            line = sheet[name]
            if name == 'Jisu' and sea in JISU_TODAY:      # 계절 옷이 있으면 기본 옷(; 뒤)을 빼고 바꿔 넣는다
                line = line.split('; ')[0] + '.' + JISU_TODAY[sea]
            parts.append(line); people.append(ref)
            rest = re.sub(pat, ' ', rest)
    pl = next(((place[n], r) for n, pat, r in PLACES if re.search(pat, prompt)), None)
    if pl:
        parts.append(pl[0])
    for n, pat in EXTRA:
        if re.search(pat, prompt):
            parts.append(place[n])
    parts += [season[sea], TEXT]
    refs = people[:2] + ([pl[1]] if pl else [])
    out.append(dict(file=f'ch{ch:02d}_s{sc:02d}.png', kind='scene', ch=ch, scene=sc, prefix=prefix,
                    ko=ko, reference_images=refs, prompt=' '.join(parts)))

(H / 'grok_prompts.jsonl').write_text(''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in out))

RULES = """## Instructions for Grok
- Make one image for each prompt below, in order. Use the prompt text exactly as written.
- Make 2 or 3 versions of each image. Aspect ratio 16:9, landscape, the highest resolution available (1920×1080 or larger).
- Same painting style in every image: soft watercolor and gouache book illustration.
- Jisu is always a 34-year-old adult woman, never a girl or a teenager.
- No readable text anywhere: no letters, numbers, signs, station boards, subway line symbols, train numbers, passport lettering, logos or watermarks. Shop signs and street signs stay blank even when the prompt names a place.
- Subtitles are added later over the bottom third. Do not draw any bar, band, border or empty strip: paint the scene to every edge, with the floor, street, counter or table continuing naturally into the lower third. Keep every face, hand and important object in the upper two-thirds.
- Always a finished scene in its real place. Never a character sheet, never the same person twice, never people on a blank background.
- If "Reference images" are listed (up to 3: people first, then a place), attach those files from the `00_refs` folder and keep the faces, hair, clothes and rooms the same as in them. If only 2 can be attached, leave out the last one.
- File names: save each image as the name in its heading (for example `{ex}`). For more than one version add `_1`, `_2`, `_3` before `.png` (for example `{exv}`).
- Save the images in this folder only."""

REF_RULES = """## Instructions for Grok
- Make one image for each prompt below, in order. Use the prompt text exactly as written. Make 2 or 3 versions of each.
- Aspect ratio 16:9, landscape, the highest resolution available (1920×1080 or larger).
- Same painting style in every image: soft watercolor and gouache book illustration.
- Jisu is a 34-year-old adult woman, never a girl or a teenager. Uncle Andy wears no glasses.
- No readable text anywhere: no letters, numbers, signs, logos or watermarks.
- File names: save each image as the name in its heading (for example `ref_jisu.png`). For more than one version add `_1`, `_2`, `_3` before `.png`.
- Save the images in this folder only. Keep only the best version under the plain name; scenes use these as references."""


def block(o):
    b = [f'### {o["file"]}', f'장면: {o["ko"]}']
    if o.get('prefix'):
        b.append(f'시작 조각: 「{o["prefix"]}…」')
    if o.get('reference_images'):
        b.append('Reference images: ' + ', '.join(f'`00_refs/{r}`' for r in o['reference_images']))
    return b + ['', '```', o['prompt'], '```', '']


def write(folder, title, note, group, rules):
    folder.mkdir(exist_ok=True)
    md = [f'# {title}', '', note, '', rules, '', f'## 만들 그림 {len(group)}장', '']
    md += [f'- [ ] `{o["file"]}` — {o["ko"]}' for o in group] + ['', '## Prompts', '']
    for o in group:
        md += block(o)
    (folder / 'PROMPTS.md').write_text('\n'.join(md))


refs = [o for o in out if o['kind'] == 'reference']
write(H / '00_refs', '참고 그림 (가장 먼저)',
      f'인물·장소 참고 그림 {len(refs)}장. 장면 그림보다 먼저 만들고, 마음에 드는 한 장만 정해진 이름으로 남긴다.', refs, REF_RULES)
for ch in sorted({o['ch'] for o in out if o['kind'] == 'scene'}):
    g = [o for o in out if o.get('ch') == ch]
    write(H / f'ch{ch:02d}', f'{ch}장 장면 그림', f'{ch}장 장면 {len(g)}장. `00_refs` 그림이 다 있어야 시작한다. 장면마다 2–3장 만들어 하나를 고른다.',
          g, RULES.format(ex=g[0]['file'], exv=g[0]['file'].replace('.png', '_1.png')))
print(len(refs), '참고 그림,', sum(o['kind'] == 'scene' for o in out), '장면')
