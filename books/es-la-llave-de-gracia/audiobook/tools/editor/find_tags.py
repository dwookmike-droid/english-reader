"""장마다 최종본(out/vb_final/chNN.timeline.json)이 어느 판(out_vb/chNN<tag>.timeline.json)에서 나왔는지 찾는다.
조각 수가 같고 조각 길이(end-start)가 모두 0.06초 안에서 같은 판 → 그 판의 앞 여백(offset)도 같이."""
import json, glob, re, sys
from pathlib import Path
AB = Path(__file__).resolve().parents[2]
out = {}
for ch in range(1, 31):
    fin = json.loads((AB / 'out' / 'vb_final' / f'ch{ch:02d}.timeline.json').read_text())
    best = None
    for p in sorted(glob.glob(str(AB / 'out_vb' / f'ch{ch:02d}*.timeline.json'))):
        tag = re.sub(rf'^ch{ch:02d}', '', Path(p).name.replace('.timeline.json', ''))
        if not (AB / 'out_vb' / f'ch{ch:02d}{tag}.qa.tsv').exists():
            continue
        tl = json.loads(Path(p).read_text())
        if len(tl) != len(fin):
            continue
        d = max(abs((a['end'] - a['start']) - (b['end'] - b['start'])) for a, b in zip(tl, fin))
        offs = [b['start'] - a['start'] for a, b in zip(tl, fin)]
        spread = max(offs) - min(offs)
        if best is None or d < best[1]:
            best = (tag, d, round(sum(offs) / len(offs), 3), round(spread, 3))
    out[ch] = dict(tag=best[0], dur_diff=round(best[1], 3), offset=best[2], spread=best[3]) if best else None
    print(ch, out[ch], flush=True)
(AB / 'tools' / 'editor' / 'final_tags.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
