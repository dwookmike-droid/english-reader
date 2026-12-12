"""후보 wav: large-v3 받아쓰기, 마지막 낱말 뒤 남는 소리 길이, 지정 낱말 끝의 음높이 변화(반음)."""
import json, sys, re, wave, math
import numpy as np, mlx_whisper
MODEL='mlx-community/whisper-large-v3-mlx'
def f0(x, sr):
    x = x - x.mean()
    if len(x) < sr*0.03 or np.abs(x).max() < 300: return None
    ac = np.correlate(x, x, 'full')[len(x)-1:]
    lo, hi = int(sr/400), int(sr/70)
    if hi >= len(ac): return None
    k = lo + int(np.argmax(ac[lo:hi]))
    return sr/k if ac[k] > 0.3*ac[0] else None
def track(x, sr, a, b):
    out = []
    t = a
    while t + 0.04 <= b:
        f = f0(x[int(t*sr):int((t+0.04)*sr)].astype(float), sr)
        if f: out.append((t, f))
        t += 0.02
    return out
for l in open(sys.argv[1]):
    c = json.loads(l); k = tuple(c['k'])
    fn = f"cache_vb/{c['key']}.wav"
    w = wave.open(fn); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    r = mlx_whisper.transcribe(fn, path_or_hf_repo=MODEL, language=c['lang'], word_timestamps=True, condition_on_previous_text=False, verbose=None)
    ws = [q for sg in r['segments'] for q in sg.get('words', [])]
    env = np.array([np.abs(x[i:i+int(sr*0.01)]).max() for i in range(0, len(x), int(sr*0.01))])
    loud = np.where(env > 400)[0]
    info = dict(k=k, mode=c['mode'], seed=c['seed'], cur=c['cur'], sec=c['sec'], h1=c['heard'][:70], h2=r['text'].strip()[:70])
    if ws: info['tail'] = round(loud[-1]*0.01 - ws[-1]['end'], 2) if len(loud) else None
    if k == (7,28,1):
        d = {}
        for q in ws:
            for name in ('거리', '번지'):
                if name in q['word'] and name not in d:
                    tr = track(x, sr, q['start'], q['end'] + 0.1)
                    if len(tr) >= 4:
                        a = np.median([f for _, f in tr[:len(tr)//2]]); b = np.median([f for _, f in tr[-3:]])
                        d[name] = round(12*math.log2(b/a), 1)
        info['pitch'] = d
    print(json.dumps(info, ensure_ascii=False), flush=True)
