"""한글로 적은 스페인어의 된소리가 제대로 나는지 비교(12-05 Mike "된소리 발음들이 정확하지 않는거 같은데?").
낱말마다 ① 스페인어 목소리(원어) ② 된소리 표기 ③ 거센소리 표기(외래어 표기법식) ④ 된소리 표기를 음절마다 띄움 — 서술 목소리, 시드 둘."""
import sys, os, json, wave, subprocess
from array import array
sys.path.insert(0, os.getcwd())
import voicebox_book as V
OUT = 'out/비교_된소리'; R = V.A.RATE
KO, ES = 'cosy|narr1||short2', 'cosy|yunha||short2'
W = [('me_gusta', 'me gusta.', '메 구스따와 같은 방식이었다.', '메 구스타와 같은 방식이었다.', '메 구쓰따와 같은 방식이었다.'),
     ('protector', 'protector.', '발레는 쁘로떽또르도 없이 왔느냐고 했다.', '발레는 프로텍토르도 없이 왔느냐고 했다.', '발레는 쁘로떽 또르도 없이 왔느냐고 했다.'),
     ('carteristas', 'carteristas.', '까르떼리스따스는 몰랐다.', '카르테리스타스는 몰랐다.', '까르떼리쓰따쓰는 몰랐다.'),
     ('espalda', 'la espalda.', '라 에스빨다는 등이라는 말이었다.', '라 에스팔다는 등이라는 말이었다.', '라 에쓰빨다는 등이라는 말이었다.'),
     ('pan_con_tomate', 'pan con tomate.', '빤 꼰 또마떼를 먹었다.', '판 콘 토마테를 먹었다.', '빤꼰 또마떼를 먹었다.'),
     ('calle', 'la calle.', '까예는 거리라는 말이었다.', '카예는 거리라는 말이었다.', '까 예는 거리라는 말이었다.')]
def strip(pcm, th=300):
    a = array('h', pcm); i = next((k for k, v in enumerate(a) if abs(v) > th), 0); j = next((k for k in range(len(a) - 1, -1, -1) if abs(a[k]) > th), len(a) - 1)
    return a[max(0, i - int(R * 0.02)):min(len(a), j + int(R * 0.06))].tobytes()
sil = lambda s: b'\0\0' * int(R * s)
log = []
for name, es, tense, asp, alt in W:
    buf = bytearray()
    pcm, m = V.make(ES, 'yunha', es, 'es'); buf += V.fade(strip(pcm)) + sil(0.9)
    log.append(dict(name=name, kind='원어', text=es, heard=m.get('heard'), key=m.get('key')))
    for kind, t in (('된소리', tense), ('거센소리', asp), ('된소리 변형', alt)):
        for seed in (7, 23):
            pcm, m = V.attempt(KO, 'narr1', t, 'ko', 'plain', seed)
            if not pcm: continue
            buf += V.fade(strip(V.speed(pcm, 1.08))) + sil(0.9)
            log.append(dict(name=name, kind=kind, seed=seed, text=t, heard=m.get('heard'), score=m.get('score'), key=m.get('key')))
            print(name, kind, seed, m.get('heard'), flush=True)
    f = f'{OUT}/{name}.wav'
    w = wave.open(f, 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(bytes(buf)); w.close()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '160k', f[:-4] + '.mp3'], check=True); os.remove(f)
json.dump(log, open(f'{OUT}/log.json', 'w'), ensure_ascii=False, indent=1)
V.release_workers()
