"""12-05: 장별 조각 목록(build와 같은 번호) → 점검/대본_1205/segs_chNN.tsv. 열: 번호, kind, who, 원고 글, 읽기표 적용 글(지금 엔진에 들어가는 글)."""
import sys
sys.path.insert(0, '.')
import voicebox_book as V
import audiobook as A
from pathlib import Path
for ch in map(int, sys.argv[1:]):
    segs = A.segments(ch)
    for after, text in V.inserts(ch):
        k = next(k for k, s in enumerate(segs) if s['text'] == after)
        segs.insert(k + 1, dict(kind='narr', who='narr', text=text, pause='para', lang='ko'))
    rows = ['#n\tkind\twho\t원고\t읽기표적용']
    for n, s in enumerate(segs, 1):
        t = s['text']
        for a, b in V.readings(ch):
            t = t.replace(a, b)
        rows.append('\t'.join([str(n), s['kind'], s['who'], s['text'].replace('\n', ' '), t.replace('\n', ' ') if t != s['text'] else '=']))
    Path(f'점검/대본_1205/segs_ch{ch:02d}.tsv').write_text('\n'.join(rows) + '\n')
    print(ch, len(segs))
