"""편집기 job_apply와 같은 순서로 한 장을 미리보기 판으로 만든다. cwd=audiobook."""
import json, subprocess, sys, time
from pathlib import Path
AB = Path.cwd(); ED = AB / 'tools' / 'editor'; DATA = ED / 'data'
PY = '/opt/homebrew/bin/python3.14'
for ch in [int(x) for x in sys.argv[1:]]:
    prev = json.loads((DATA / 'preview.json').read_text() or '{}')
    n = int(prev.get(str(ch), {}).get('n', 0)) + 1
    tag = f'_ed{n}'
    steps = [([PY, 'voicebox_book.py', str(ch), '--pace', '--narr', 'narr1', '--engine-narr', 'cosy', '--engine-dlg', 'index', '--tag', tag, '--hangul'], AB, '생성'),
             ([PY, 'voicebox_audit.py', str(ch), f'--tag={tag}'], AB, '검수'),
             ([PY, 'pilot_mix.py', str(ch), '--vb', '--tag', tag, '--out', 'out/vb_ed', '--intro'], AB, '믹스'),
             ([PY, 'render.py', str(ch), '--src', '../out/vb_ed', '--out', 'out/ed'], AB / 'video', '영상')]
    log = AB / 'out' / '7-10장_개선_1126'; log.mkdir(exist_ok=True)
    ok = True
    for cmd, cwd, name in steps:
        print(f'{ch}장 {name} ({tag})', flush=True)
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        (log / f'ch{ch:02d}{tag}_{name}.log').write_text(r.stdout + r.stderr)
        if r.returncode:
            print(f'{ch}장 {name} 실패\n' + (r.stdout + r.stderr)[-800:], flush=True); ok = False; break
    if not ok:
        continue
    prev = json.loads((DATA / 'preview.json').read_text() or '{}')
    prev[str(ch)] = dict(tag=tag, n=n, at=time.strftime('%m-%d %H:%M'))
    (DATA / 'preview.json').write_text(json.dumps(prev, ensure_ascii=False, indent=1))
    r = subprocess.run([PY, str(ED / 'manifest.py'), str(ch), '--src', 'ed'], cwd=AB, capture_output=True, text=True)
    print(r.stdout[-400:], r.stderr[-400:], flush=True)
    print(f'{ch}장 끝 {tag}', flush=True)
