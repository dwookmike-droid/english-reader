"""장마다 썸네일(1920×1080 JPG, 2MB 미만)을 만든다(11-23 Mike "1-30장 썸네일 첫장면으로").
첫 장면 그림 + 영상 시작 제목 카드와 같은 글자(책 이름·N장·스페인어 제목·한글 읽기), 화면 세로 가운데.
  python3.14 tools/thumbs.py [장 ...]   → video/out/thumbs/chNN.jpg, out/스포티파이_올릴것/N장_최종/N장_썸네일.jpg
"""
import shutil, sys
from pathlib import Path
AB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AB / 'video'))
import render as R
from PIL import Image, ImageDraw

OUT = AB / 'video' / 'out' / 'thumbs'
OUT.mkdir(parents=True, exist_ok=True)


def thumb(ch, sq=False):
    """sq=True: 스포티파이 에피소드 커버용 정사각형 1600×1600(N장_커버.jpg)."""
    n, es, ko = R.chapter_title(ch)
    W, H = (1600, 1600) if sq else (R.W, R.H)
    bg = R.cover(Image.open(R.IMG / f'ch{ch:02d}_s01.png'), W, H).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (14, 10, 6, 150))
    d = ImageDraw.Draw(ov)
    W2, dy = W // 2, H // 2 - (280 + 734) // 2   # 영상 제목 카드 묶음(280~734)을 화면 가운데로
    R.text(d, (W2, 300 + dy), '그라시아의 열쇠', R.sd(44, 'medium'), (230, 220, 200), 'mm')
    d.line([(W2 - 60, 345 + dy), (W2 + 60, 345 + dy)], fill=(230, 220, 200), width=2)
    R.text(d, (W2, 470 + dy), f'{n}장', R.sd(72, 'semibold'), R.WHITE, 'mm')
    size = 132
    while size > 70 and d.textlength(es, font=R.font(R.GEORGIA_BI, size)) > W - 280:   # 긴 제목은 양옆 140px 여백 안으로
        size -= 4
    R.text(d, (W2, 590 + dy), es, R.font(R.GEORGIA_BI, size), R.WHITE, 'mm')
    R.text(d, (W2, 714 + dy), ko, R.sd(54, 'regular'), (235, 225, 205), 'mm')
    im = Image.alpha_composite(bg, ov).convert('RGB')
    p = OUT / (f'ch{ch:02d}_sq.jpg' if sq else f'ch{ch:02d}.jpg')
    for q in (92, 88, 84, 80):
        im.save(p, quality=q, optimize=True)
        if p.stat().st_size < 1_900_000:
            break
    D = AB / 'out' / '스포티파이_올릴것' / f'{ch}장_최종'
    if D.exists():
        shutil.copy(p, D / (f'{ch}장_커버.jpg' if sq else f'{ch}장_썸네일.jpg'))
    print(ch, p.name, p.stat().st_size // 1024, 'KB')


for c in [int(x) for x in sys.argv[1:]] or range(1, 31):
    thumb(c)
    thumb(c, sq=True)
