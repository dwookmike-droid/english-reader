#!/usr/bin/env python3
"""영어책 영상 화면 시험 렌더 (VIDEO.md 형식 확인용, 2026-12-05).

장면 그림이 아직 없어서 단색 임시 그림을 쓴다. 확대·교차 전환 없이 화면이 바뀔 때마다
PNG 한 장을 만들고 ffmpeg concat으로 잇는다(메모리를 적게 쓰는 방식).

  PY=~/yt-pipeline/.venv/bin/python   # Pillow가 있는 파이썬
  $PY test_render.py --audio A.m4a --timeline T.json --from 205 --to 263 --design A
  $PY test_render.py --stills --design A        # 제목 카드·주소 상자·연음 대사 정지 화면

결과: out/test/ (커밋하지 않음)
디자인: A = 아래 크림색 판(책 한 쪽), C = 판 없이 그늘 위 흰 글자(영화 자막).
"""
import argparse
import functools
import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out' / 'test'
W, H = 1920, 1080
FONTS = Path.home() / 'Library' / 'Fonts'

# 글자 규칙 (그라시아 render.py와 같은 값)
KEEP_GAP = 1.2      # 다음 조각까지 이 안이면 앞 글자를 그대로 둔다
CLEAR_AFTER = 0.4   # 더 비면 끝난 뒤 이만큼 있다가 지운다
MIN_SHOW = 0.8      # 아무리 짧아도 이만큼은 보인다
NARR_LINES = 2      # 서술은 한 화면에 최대 2줄

INK = (29, 29, 27)
CREAM = (251, 246, 236)
GREEN = (47, 91, 74)
ORANGE = (200, 100, 42)
PURPLE = (138, 60, 153)
GREY = (110, 104, 96)

NAMES = {'staff': '직원', 'officer': '심사관', 'jisu': '지수', 'uncle': '삼촌', 'woman': '여자',
         'customer': '손님', 'announcement': '안내 방송'}

SCENES = {1: ('s01', '성수동 빈티지 가게, 문 닫는 날', ((92, 54, 44), (196, 150, 118))),
          2: ('s03', 'JFK 입국 심사장', ((44, 56, 70), (150, 162, 172)))}


@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def f_serif(size, weight='Regular'):
    return font(f'NotoSerifKR-{weight}.otf', size)


def f_sans(size, weight='Medium'):
    return font(f'NotoSansKR-{weight}.otf', size)


# ---------- 바탕 ----------
_bg_cache = {}


def background(scene):
    if scene in _bg_cache:
        return _bg_cache[scene].copy()
    code, desc, (top, bot) = SCENES.get(scene, ('s??', '장면', ((60, 60, 60), (160, 160, 160))))
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    d.text((60, 50), f'임시 그림 · {code} · {desc}', font=f_sans(30, 'Regular'), fill=(255, 255, 255, 180))
    _bg_cache[scene] = im
    return im.copy()


# ---------- 글자 나누기 ----------
def wrap(text, fnt, width):
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if fnt.getlength(t) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def sentences(text):
    parts = re.split(r'(?<=[.?!”’])\s+', text.strip())
    return [p for p in parts if p]


def narr_pages(text, fnt, width):
    """문장 단위로 NARR_LINES 줄 안에 들어가게 묶는다."""
    pages, cur = [], ''
    for s in sentences(text):
        t = (cur + ' ' + s).strip()
        if cur and len(wrap(t, fnt, width)) > NARR_LINES:
            pages.append(cur)
            cur = s
        else:
            cur = t
    if cur:
        pages.append(cur)
    # 한 문장이 2줄을 넘으면 줄 단위로 다시 자른다
    out = []
    for p in pages:
        ls = wrap(p, fnt, width)
        for i in range(0, len(ls), NARR_LINES):
            out.append(' '.join(ls[i:i + NARR_LINES]))
    return out


YEON = re.compile(r'\{([^|}]+)\|([^}]+)\}')


def split_yeoneum(text):
    """'{들리는|원래}' → (화면 큰 줄, 원래 말 줄 또는 None, 밑줄 칠 구간 목록)."""
    heard, spans, orig = '', [], text
    pos = 0
    for m in YEON.finditer(text):
        heard += text[pos:m.start()]
        spans.append((len(heard), len(heard) + len(m.group(1))))
        heard += m.group(1)
        pos = m.end()
    heard += text[pos:]
    if not spans:
        return text, None, []
    orig = YEON.sub(lambda m: m.group(2), text)
    return heard, orig, spans


# ---------- 그리기 ----------
def draw_shadowed(d, xy, text, fnt, fill, design):
    if design == 'C':
        x, y = xy
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
            d.text((x + dx, y + dy), text, font=fnt, fill=(0, 0, 0))
    d.text(xy, text, font=fnt, fill=fill)


def base_layer(scene, design):
    im = background(scene)
    if design == 'A':
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle([0, 770, W, H], fill=CREAM + (238,))
        od.rectangle([0, 770, W, 774], fill=PURPLE + (255,))
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    else:
        sh = Image.new('L', (W, H), 0)
        sd = ImageDraw.Draw(sh)
        for y in range(640, H):
            sd.line([(0, y), (W, y)], fill=int(190 * (y - 640) / (H - 640)))
        black = Image.new('RGB', (W, H), (0, 0, 0))
        im = Image.composite(black, im, sh)
    return im


def col(design, role):
    if design == 'A':
        return {'narr': INK, 'name': ORANGE, 'say': INK, 'orig': GREEN, 'gloss': GREY}[role]
    return {'narr': (255, 255, 255), 'name': (240, 190, 150), 'say': (255, 236, 170),
            'orig': (190, 230, 205), 'gloss': (220, 220, 220)}[role]


def frame_narr(scene, text, design):
    im = base_layer(scene, design)
    d = ImageDraw.Draw(im)
    fnt = f_serif(46)
    lines = wrap(text, fnt, 1640)
    y = 830 if design == 'A' else 900
    for ln in lines:
        draw_shadowed(d, (140, y), ln, fnt, col(design, 'narr'), design)
        y += 78
    return im


def frame_say(scene, who, text, gloss, design):
    im = base_layer(scene, design)
    d = ImageDraw.Draw(im)
    heard, orig, spans = split_yeoneum(text)
    f_name, f_en, f_orig, f_gl = f_sans(30, 'Medium'), f_serif(64, 'SemiBold'), f_serif(40, 'Medium'), f_serif(36)
    rows = 1 + (1 if orig else 0) + (1 if gloss else 0)
    y = (792 if design == 'A' else 790) if rows == 3 else (810 if design == 'A' else 840)
    name = NAMES.get(who, who)
    draw_shadowed(d, (140, y), name, f_name, col(design, 'name'), design)
    y += 46
    x0 = 140
    draw_shadowed(d, (x0, y), heard, f_en, col(design, 'say'), design)
    for a, b in spans:  # 연음 밑줄
        xa = x0 + f_en.getlength(heard[:a])
        xb = x0 + f_en.getlength(heard[:b])
        d.rectangle([xa, y + 96, xb, y + 100], fill=ORANGE)
    y += 100
    if orig:
        draw_shadowed(d, (x0, y), '= ' + orig, f_orig, col(design, 'orig'), design)
        y += 58
    if gloss:
        draw_shadowed(d, (x0, y), gloss, f_gl, col(design, 'gloss'), design)
    return im


def frame_address(scene, text, design):
    im = background(scene)
    d = ImageDraw.Draw(im)
    lines = [s.strip() for s in re.split(r'\.\s+', text) if s.strip()]
    f1 = f_serif(58, 'SemiBold')
    bw = max(f1.getlength(l) for l in lines) + 160
    bh = 90 * len(lines) + 80
    x, y = (W - bw) / 2, (H - bh) / 2
    d.rounded_rectangle([x, y, x + bw, y + bh], radius=12, fill=(30, 46, 88), outline=(230, 230, 230), width=3)
    yy = y + 40
    for l in lines:
        d.text(((W - f1.getlength(l)) / 2, yy), l, font=f1, fill=(255, 255, 255))
        yy += 90
    return im


def frame_title(num, en, ko):
    im = Image.new('RGB', (W, H), CREAM)
    d = ImageDraw.Draw(im)
    f1, f2, f3 = f_sans(34, 'Medium'), f_serif(120, 'SemiBold'), f_serif(48)
    d.rectangle([W / 2 - 60, 330, W / 2 + 60, 336], fill=PURPLE)
    for txt, f, y, c in ((f'CHAPTER {num}', f1, 380, GREY), (en, f2, 440, INK), (ko, f3, 620, GREY)):
        d.text(((W - f.getlength(txt)) / 2, y), txt, font=f, fill=c)
    return im


# ---------- 시간표 → 화면 목록 ----------
def chapter_head():
    src = HERE.parents[1] / 'src' / 'ch01.txt'
    m = re.match(r'#\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+)', src.read_text().splitlines()[0])
    return m.groups()


def plan(items, design):
    """[(start, end, kind, payload)] 화면 상태 목록. payload는 프레임을 만드는 함수 인자."""
    fnt = f_serif(46)
    states = []
    for i, it in enumerate(items):
        s, e = it['start'], it['end']
        nxt = items[i + 1]['start'] if i + 1 < len(items) else e + 2
        hold_end = nxt if nxt - e <= KEEP_GAP else e + CLEAR_AFTER
        k = it['kind']
        if k == 'narr':
            pages = narr_pages(it['text'], fnt, 1640)
            total = sum(len(p) for p in pages)
            t = s
            for j, p in enumerate(pages):
                pe = t + (e - s) * len(p) / total
                states.append((t, hold_end if j == len(pages) - 1 else pe, ('narr', it['scene'], p)))
                t = pe
        elif k == 'say':
            states.append((s, max(hold_end, s + MIN_SHOW), ('say', it['scene'], it['who'], it['text'], it.get('gloss'))))
        elif k == 'address':
            states.append((s, max(hold_end, s + MIN_SHOW), ('address', it['scene'], it['text'])))
        elif k == 'title':
            states.append((s, hold_end, ('title',)))
    return states


def render_state(st, design):
    k = st[0]
    if k == 'narr':
        return frame_narr(st[1], st[2], design)
    if k == 'say':
        return frame_say(st[1], st[2], st[3], st[4], design)
    if k == 'address':
        return frame_address(st[1], st[2], design)
    if k == 'title':
        return frame_title(*chapter_head())
    return background(st[1])


def build_clip(audio, timeline, t0, t1, design):
    items = json.loads(Path(timeline).read_text())
    states = plan(items, design)
    fdir = OUT / f'frames_{design}'
    fdir.mkdir(parents=True, exist_ok=True)
    for f in fdir.glob('*.png'):
        f.unlink()
    # 구간 안 화면 목록(빈 화면 포함)을 시간 순서로 만든다
    cuts, t = [], t0
    scene_at = lambda tt: next((it['scene'] for it in reversed(items) if it['start'] <= tt), items[0]['scene'])
    for s, e, payload in sorted(states, key=lambda x: x[0]):
        if e <= t0 or s >= t1:
            continue
        s, e = max(s, t0), min(e, t1)
        if s > t:
            cuts.append((t, s, ('blank', scene_at(t))))
        cuts.append((s, e, payload))
        t = e
    if t < t1:
        cuts.append((t, t1, ('blank', scene_at(t))))
    lines = []
    for n, (s, e, payload) in enumerate(cuts):
        p = fdir / f'{n:04d}.png'
        render_state(payload, design).save(p, optimize=False)
        lines += [f"file '{p}'", f'duration {e - s:.3f}']
    lines.append(f"file '{fdir / f'{len(cuts) - 1:04d}.png'}'")
    lst = fdir / 'list.txt'
    lst.write_text('\n'.join(lines) + '\n')
    out = OUT / f'ch01_test_{design}_{int(t0)}-{int(t1)}.mp4'
    cmd = ['ffmpeg', '-y', '-v', 'error', '-threads', '2',
           '-f', 'concat', '-safe', '0', '-i', str(lst),
           '-ss', f'{t0}', '-to', f'{t1}', '-i', str(audio),
           '-map', '0:v', '-map', '1:a', '-vf', 'fps=24,format=yuv420p',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-threads', '2',
           '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-shortest', str(out)]
    subprocess.run(cmd, check=True)
    print(out, f'{len(cuts)} screens')


def stills(design):
    OUT.mkdir(parents=True, exist_ok=True)
    frame_title(*chapter_head()).save(OUT / 'still_title.png')
    frame_address(1, 'Place of birth. NEW YORK, U.S.A.', design).save(OUT / f'still_{design}_address.png')
    frame_say(2, 'officer', '{Whereya comin’ from?|Where are you coming from?}', '어디서 오시는 길이에요?',
              design).save(OUT / f'still_{design}_yeoneum.png')
    frame_say(2, 'woman', '{You good?|Are you good?}', '괜찮아요?', design).save(OUT / f'still_{design}_yeoneum2.png')
    frame_narr(2, '웨얼야커민프럼. 한 단어였다. 적어도 내 귀에는 그랬다. 토익 듣기 시험에서는 아무도 이렇게 말하지 않았다.',
               design).save(OUT / f'still_{design}_narr.png')
    print('stills', design)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--audio')
    ap.add_argument('--timeline')
    ap.add_argument('--from', dest='t0', type=float, default=0)
    ap.add_argument('--to', dest='t1', type=float, default=60)
    ap.add_argument('--design', default='A', choices=['A', 'C'])
    ap.add_argument('--stills', action='store_true')
    a = ap.parse_args()
    if a.stills:
        stills(a.design)
    else:
        build_clip(a.audio, a.timeline, a.t0, a.t1, a.design)
