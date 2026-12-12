"""12-07 Mike: 1–10장 합본을 대본판(video/out/vb_sc)으로 다시. 12-04 합본과 같은 방식: 장마다 앞뒤 음악을 빼고(첫 조각 -0.25초 ~ 끝 조각 +0.7초) 이어 붙인다."""
import json, subprocess, os
from pathlib import Path
AB = Path(__file__).resolve().parents[2]
O = AB / 'out' / '통합본_1-10장_대본판'; T = O / 'tmp'; T.mkdir(parents=True, exist_ok=True)
chs, t = [], 0.0
for c in range(1, 11):
    tl = json.loads((AB / 'out' / 'vb_final_sc' / f'ch{c:02d}.timeline.json').read_text())
    a, b = round(tl[0]['start'] - 0.25, 2), round(tl[-1]['end'] + 0.7, 2)
    seg = T / f'seg{c:02d}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a}', '-to', f'{b}', '-i', str(AB / 'video' / 'out' / 'vb_sc' / f'ch{c:02d}.mp4'),
                    '-c:v', 'h264_videotoolbox', '-b:v', '4M', '-r', '24', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', str(seg)], check=True)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(seg)], capture_output=True, text=True).stdout)
    chs.append(dict(ch=c, start=round(t, 2), dur=round(d, 2), cut=[a, b])); t += d
    print(c, a, b, round(d, 1), flush=True)
(T / 'list.txt').write_text(''.join(f"file '{T}/seg{c:02d}.mp4'\n" for c in range(1, 11)))
mp4 = O / '그라시아의_열쇠_1-10장_통합본.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(T / 'list.txt'), '-c', 'copy', '-movflags', '+faststart', str(mp4)], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k', str(O / '그라시아의_열쇠_1-10장_통합본.mp3')], check=True)
(O / 'chapters.json').write_text(json.dumps(chs, ensure_ascii=False, indent=1))
print('total', round(t, 1))
