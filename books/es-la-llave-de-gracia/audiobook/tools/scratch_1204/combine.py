"""1–N장 최종본을 인트로·아웃트로 없이 이어 붙인다(낭독 시작 0.25초 앞 ~ 낭독 끝 0.7초 뒤, 장 사이 1.3초 쉼).
  python3.14 tools/scratch_1204/combine.py 10  → out/통합본_1-10장/ (mp4, m4a, mp3, chapters.json)"""
import json, subprocess, sys
from pathlib import Path
AB = Path(__file__).resolve().parents[2]
N = int(sys.argv[1]); OUT = AB / 'out' / f'통합본_1-{N}장'; TMP = OUT / 'tmp'; TMP.mkdir(parents=True, exist_ok=True)
PRE, POST, GAP = 0.25, 0.7, 1.3
def run(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)
marks, t0 = [], 0.0
for ch in range(1, N + 1):
    n = f'{ch:02d}'
    tl = json.loads((AB / 'out' / 'vb_final' / f'ch{n}.timeline.json').read_text())
    tl = tl if isinstance(tl, list) else next(v for v in tl.values() if isinstance(v, list))
    a, b = max(0, tl[0]['start'] - PRE), max(x['end'] for x in tl) + POST
    d = b - a
    seg = TMP / f'seg{n}.mp4'
    run('-ss', f'{a:.3f}', '-t', f'{d:.3f}', '-i', AB / 'video' / 'out' / 'vb' / f'ch{n}.mp4',
        '-ss', f'{a:.3f}', '-t', f'{d:.3f}', '-i', AB / 'out' / 'vb_final' / f'ch{n}.flac',
        '-filter_complex',
        f'[0:v]fps=24,format=yuv420p,tpad=stop_mode=clone:stop_duration={GAP}[v];'
        f'[1:a]aresample=48000,afade=t=in:d=0.12,afade=t=out:st={d - 0.45:.3f}:d=0.45,apad=pad_dur={GAP}[a]',
        '-map', '[v]', '-map', '[a]', '-t', f'{d + GAP:.3f}',
        '-c:v', 'h264_videotoolbox', '-b:v', '4M', '-g', '48', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
        '-video_track_timescale', '24000', seg)
    real = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(seg)], capture_output=True, text=True).stdout)
    marks.append(dict(ch=ch, start=round(t0, 2), dur=round(real, 2), cut=[round(a, 2), round(b, 2)]))
    t0 += real
    print(ch, round(real, 1), flush=True)
lst = TMP / 'list.txt'
lst.write_text(''.join(f"file 'seg{m['ch']:02d}.mp4'\n" for m in marks))
mp4 = OUT / f'그라시아의_열쇠_1-{N}장_통합본.mp4'
run('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', mp4)
run('-i', mp4, '-vn', '-c:a', 'copy', OUT / f'그라시아의_열쇠_1-{N}장_통합본.m4a')
run('-i', mp4, '-vn', '-c:a', 'libmp3lame', '-b:a', '160k', OUT / f'그라시아의_열쇠_1-{N}장_통합본.mp3')
(OUT / 'chapters.json').write_text(json.dumps(marks, ensure_ascii=False, indent=1))
print('합계', round(t0, 1))
