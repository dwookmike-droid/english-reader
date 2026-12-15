"""style.md + scenes.tsv → Grok 작업 폴더(00_refs, chNN)마다 PROMPTS.md, 그리고 grok_prompts.jsonl.
python3 build.py           만들기 (style.md나 scenes.tsv를 고치면 다시 돌린다. 이미 넣은 그림은 지우지 않는다)
python3 build.py --check   검사만 (id·계절·시작 조각·장면 번호)

scenes.tsv 칸: ch scene prefix season people place objects prompt ko
  people  쉼표로: jisu:shop,uncle,rosa  (옷을 안 쓰면 .default)
  place   style.md 3절 id 하나 또는 빈칸
  objects 쉼표로, style.md 4절 id
그라시아 grok/build.py + make_folders.py를 한 파일로 줄여 영어책에 맞춘 것.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
BOOK = H.parents[2]
style = (H.parent / 'style.md').read_text()
blocks = re.findall(r'```\n(.*?)\n```', style, re.S)
STYLE, SEOUL, MEMORY = (b.strip() for b in blocks[:3])
NY = 'muted late-autumn New York palette (brick red, concrete grey, faded navy, warm yellow interior light), overcast soft light,'
assert NY in STYLE
ENT = dict(re.findall(r'- \*\*([a-z0-9_.]+)\*\* — `([^`]+)`', style))
SEASON = dict(re.findall(r'\| `([a-z0-9_]+)` \| `([^`]+)` \|', style))
sec = lambda n: style.split(f'## {n}.')[1].split('\n## ')[0]
PEOPLE = {k for k in re.findall(r'- \*\*([a-z0-9_]+)\*\* — ', sec(2))}
PLACES = set(re.findall(r'- \*\*([a-z0-9_]+)\*\* — ', sec(3)))
OBJECTS = set(re.findall(r'- \*\*([a-z0-9_]+)\*\* — ', sec(4)))
OBJ_REFS = {'coat', 'key'}
TEXT = ('No readable text anywhere: shop signs, street signs, station boards, subway line symbols, train numbers, '
        'tickets, letters, documents, labels and phone screens are blank or show only soft illegible marks, never letters or numbers.')

rows, errs = [], []
lines = (H.parent / 'scenes.tsv').read_text().splitlines()
head = lines[0].split('\t')
if '--part' in sys.argv:            # python3 build.py --check --part 조각.tsv  (머리줄 없는 조각 파일만 검사)
    lines = [lines[0]] + Path(sys.argv[sys.argv.index('--part') + 1]).read_text().splitlines()
for i, l in enumerate(lines[1:], 2):
    if not l.strip():
        continue
    c = l.split('\t')
    if len(c) != len(head):
        errs.append(f'scenes.tsv {i}행: 칸 {len(c)}개 (필요 {len(head)})'); continue
    rows.append(dict(zip(head, c), line=i))

texts = {}
def chapter_text(ch):
    if ch not in texts:
        texts[ch] = re.sub(r'\s+', ' ', (BOOK / 'src' / f'ch{ch:02d}.txt').read_text())
    return texts[ch]

def split_ids(s):
    return [x.strip() for x in s.split(',') if x.strip()]

last = {}
for r in rows:
    ch, sc = int(r['ch']), int(r['scene'])
    r['ch'], r['scene'] = ch, sc
    if sc != last.get(ch, 0) + 1:
        errs.append(f'{r["line"]}행 ch{ch:02d} 장면 번호 {sc} (앞 {last.get(ch, 0)})')
    last[ch] = sc
    if r['season'] not in SEASON:
        errs.append(f'{r["line"]}행 계절 {r["season"]!r} 없음')
    pre = re.sub(r'\s+', ' ', r['prefix'].strip())
    if not pre or pre not in chapter_text(ch):
        errs.append(f'{r["line"]}행 ch{ch:02d}s{sc:02d} 시작 조각이 원고에 없음: {pre!r}')
    r['people_ids'] = []
    for p in split_ids(r['people']):
        pid, _, outfit = p.partition(':')
        outfit = outfit or 'default'
        if pid not in PEOPLE:
            errs.append(f'{r["line"]}행 인물 {pid!r} 없음')
        elif f'{pid}.{outfit}' not in ENT:
            errs.append(f'{r["line"]}행 옷 {pid}.{outfit} 없음')
        r['people_ids'].append((pid, outfit))
    if r['place'] and r['place'] not in PLACES:
        errs.append(f'{r["line"]}행 장소 {r["place"]!r} 없음')
    r['object_ids'] = split_ids(r['objects'])
    for o in r['object_ids']:
        if o not in OBJECTS:
            errs.append(f'{r["line"]}행 물건 {o!r} 없음')
    if re.search(r'[가-힣]', r['prompt']):
        errs.append(f'{r["line"]}행 프롬프트에 한글')

if errs:
    print('\n'.join(errs)); print(f'문제 {len(errs)}건'); sys.exit(1)
if '--check' in sys.argv:
    print(f'문제 없음: 장면 {len(rows)}개, 장 {len(last)}개'); sys.exit(0)

use = Counter(pid for r in rows for pid, _ in r['people_ids'])
place_use = Counter(r['place'] for r in rows if r['place'])

STYLE_REF = STYLE.split(' 16:9 landscape.')[0].replace(' small figures,', '') + ' 16:9 landscape.'
out = []
for pid in sorted(use, key=lambda p: -use[p]):
    look = ENT[pid] + ' ' + ENT[f'{pid}.default']
    out.append(dict(file=f'ref_{pid}.png', kind='reference', ko=f'인물 {pid} (장면 {use[pid]}개)',
                    prompt=f'{STYLE_REF} Character reference sheet: one person shown twice, front view and side view, full body, standing, plain light warm-paper background, nothing else in the frame. {look}'))
for pl in sorted(place_use, key=lambda p: -place_use[p]):
    if place_use[pl] >= 2:
        out.append(dict(file=f'ref_{pl}.png', kind='reference', ko=f'장소 {pl} (장면 {place_use[pl]}개)',
                        prompt=f'{STYLE_REF} Place reference, no people: {ENT[pl]}'))
for ob in sorted(OBJ_REFS):
    out.append(dict(file=f'ref_{ob}.png', kind='reference', ko=f'물건 {ob}',
                    prompt=f'{STYLE_REF} Object reference, shown alone on a plain light surface: {ENT[ob]}'))
have_ref = {o['file'] for o in out}

for r in rows:
    base = STYLE
    if r['season'].endswith('_seoul'):
        base = STYLE.replace(NY, SEOUL)
    parts = [base] + ([MEMORY] if r['season'].startswith('memory_') else []) + [r['prompt'].strip()]
    for pid, outfit in r['people_ids']:
        parts.append(ENT[pid] + ' ' + ENT[f'{pid}.{outfit}'])
    if r['place']:
        parts.append(ENT[r['place']])
    for o in r['object_ids']:
        parts.append(ENT[o])
    parts += [SEASON[r['season']], TEXT]
    ppl = sorted({pid for pid, _ in r['people_ids']}, key=lambda p: use[p])[:2]
    refs = [f'ref_{p}.png' for p in ppl]
    if r['place'] and f'ref_{r["place"]}.png' in have_ref:
        refs.append(f'ref_{r["place"]}.png')
    for o in r['object_ids']:
        if len(refs) < 3 and f'ref_{o}.png' in have_ref:
            refs.append(f'ref_{o}.png')
    out.append(dict(file=f'ch{r["ch"]:02d}_s{r["scene"]:02d}.png', kind='scene', ch=r['ch'], scene=r['scene'],
                    prefix=r['prefix'], ko=r['ko'], reference_images=refs[:3], prompt=' '.join(parts)))

(H / 'grok_prompts.jsonl').write_text(''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in out))

RULES = """## Instructions for Grok
- Make one image for each prompt below, in order. Use the prompt text exactly as written.
- Make 2 or 3 versions of each image. Aspect ratio 16:9, landscape, the highest resolution available (1920×1080 or larger).
- Same painting style in every image: soft watercolor and gouache book illustration.
- Jisu is always a 34-year-old adult woman, never a girl or a teenager. Uncle Andy never wears glasses; his cast or brace is always on his RIGHT wrist.
- No readable text anywhere: no letters, numbers, signs, station boards, subway line symbols, train numbers, ticket or letter writing, logos or watermarks. Shop signs and street signs stay blank even when the prompt names a place.
- Subtitles are added later over the bottom third. Do not draw any bar, band, border or empty strip: paint the scene to every edge, with the floor, street, counter or table continuing naturally into the lower third. Keep every face, hand and important object in the upper two-thirds.
- Always a finished scene in its real place. Never a character sheet, never the same person twice, never people on a blank background.
- If "Reference images" are listed (up to 3: people first, then a place or object), attach those files from the `00_refs` folder and keep the faces, hair, clothes, rooms and objects the same as in them. If only 2 can be attached, leave out the last one.
- File names: save each image as the name in its heading (for example `{ex}`). For more than one version add `_1`, `_2`, `_3` before `.png` (for example `{exv}`).
- Save the images in this folder only."""

REF_RULES = """## Instructions for Grok
- Make one image for each prompt below, in order. Use the prompt text exactly as written. Make 2 or 3 versions of each.
- Aspect ratio 16:9, landscape, the highest resolution available (1920×1080 or larger).
- Same painting style in every image: soft watercolor and gouache book illustration.
- Jisu is a 34-year-old adult woman, never a girl or a teenager. Uncle Andy wears no glasses; his cast is on his RIGHT wrist.
- No readable text anywhere: no letters, numbers, signs, logos or watermarks.
- File names: save each image as the name in its heading (for example `ref_jisu.png`). For more than one version add `_1`, `_2`, `_3` before `.png`.
- Save the images in this folder only. Keep only the best version under the plain name; every scene uses these as references."""


def block(o):
    b = [f'### {o["file"]}', f'장면: {o["ko"]}']
    if o.get('prefix'):
        b.append(f'시작 조각: 「{o["prefix"]}…」')
    if o.get('reference_images'):
        b.append('Reference images: ' + ', '.join(f'`00_refs/{x}`' for x in o['reference_images']))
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
      f'인물·장소·물건 참고 그림 {len(refs)}장. 장면 그림보다 먼저 만들고, 마음에 드는 한 장만 정해진 이름으로 남긴다. '
      '자주 나오는 것부터 적었다. 급하면 위에서부터 만들고, 드문 인물은 그 장을 그리기 전에 만들어도 된다.', refs, REF_RULES)
for ch in sorted(last):
    g = [o for o in out if o.get('ch') == ch]
    write(H / f'ch{ch:02d}', f'{ch}장 장면 그림', f'{ch}장 장면 {len(g)}장. 필요한 `00_refs` 그림이 있어야 시작한다. 장면마다 2–3장 만들어 하나를 고른다.',
          g, RULES.format(ex=g[0]['file'], exv=g[0]['file'].replace('.png', '_1.png')))
print(len(refs), '참고 그림,', sum(o['kind'] == 'scene' for o in out), '장면,', len(last), '장')
