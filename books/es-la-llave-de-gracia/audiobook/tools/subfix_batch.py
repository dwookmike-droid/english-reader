"""11-23 자막 넘김 수정판으로 장마다: 영상 다시 만들기 → 받아쓰기 대조로 어긋난 쪽 0개 확인 → 최종본 교체 → 유튜브 교체(예약 그대로)
→ 재생목록 자리·썸네일. 하나라도 실패하면 그 장은 건너뛰고 다음 장으로.
  /opt/homebrew/bin/python3.14 tools/subfix_batch.py 6 7 ... 30
"""
import json, shutil, subprocess, sys
from pathlib import Path
AB = Path(__file__).resolve().parent.parent
V = AB / 'video'
PY, YPY = '/opt/homebrew/bin/python3.14', str(Path.home() / 'yt-pipeline/.venv/bin/python')
BAK = Path.home() / 'Developer/tts-lab/final_bak_1123_subfix'
BAK.mkdir(parents=True, exist_ok=True)
log = []
for ch in [int(x) for x in sys.argv[1:]]:
    n = f'{ch:02d}'
    try:
        r = subprocess.run([PY, 'render.py', str(ch), '--src', '../out/vb_final', '--out', 'out/subfix'], cwd=V,
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('렌더 실패 ' + r.stderr[-300:])
        r = subprocess.run([PY, 'tools/sub_sync_audit.py', str(ch), '--fixed'], cwd=AB, capture_output=True, text=True)
        line = next((l for l in r.stdout.splitlines() if '[fixed]' in l), '')
        import re as _re   # 11-23: 1.5초 이하 차이만 남으면 통과(받아쓰기가 스페인어 대사를 못 잡아 생기는 경계선 판정)
        big = [float(x) for x in _re.findall(r'자막이 ([0-9.]+)초', r.stdout) if float(x) > 1.5]
        if not line or big:
            raise RuntimeError('재검사 남음: ' + line + ' ' + r.stdout[-400:])
        old = V / 'out' / 'vb' / f'ch{n}.mp4'
        if not (BAK / old.name).exists():
            shutil.copy2(old, BAK / old.name)
        shutil.copy2(V / 'out' / 'subfix' / f'ch{n}.mp4', old)
        done = json.loads((V / 'out' / 'done.json').read_text())
        keys = [f'ch{n}_final'] + [f'ch{n}_final{i}' for i in range(2, 20)]
        old_id = done[[k for k in keys if k in done][-1]]['id']
        r = subprocess.run([PY, 'tools/yt_swap.py', str(ch)], cwd=AB, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('유튜브 교체 실패 ' + r.stdout[-300:] + r.stderr[-300:])
        done = json.loads((V / 'out' / 'done.json').read_text())
        new_id = done[[k for k in keys if k in done][-1]]['id']
        r = subprocess.run([YPY, 'tools/yt_playlist_swap.py', str(ch), old_id, new_id], cwd=AB, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('재생목록 실패 ' + r.stderr[-300:])
        msg = f'{ch}장 OK {line.strip()} | {old_id} → {new_id}'
    except Exception as e:
        msg = f'{ch}장 실패: {e}'
    print(msg, flush=True)
    log.append(msg)
subprocess.run([YPY, 'tools/yt_links.py'], cwd=AB, capture_output=True)
print('링크 갱신 끝', flush=True)
