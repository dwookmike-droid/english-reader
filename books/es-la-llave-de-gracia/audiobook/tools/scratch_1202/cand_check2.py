"""후보 wav: large-v3 받아쓰기(낱말 시각), 지정 낱말의 음높이 흐름(시작·최고·끝, 반음), 지정 낱말 사이 쉼."""
import json, sys, wave, math
import numpy as np, mlx_whisper
MODEL='mlx-community/whisper-large-v3-mlx'
PITCH={(8,54,1):['탔다']}
GAP={(8,10,6):[('바지','주머니'),('하몽과','치즈'),('든','관광')], (8,25,1):[('젊은','여자'),('여자','경찰')]}
def f0(x, sr):
    x = x - x.mean()
    if len(x) < sr*0.03 or np.abs(x).max() < 300: return None
    ac = np.correlate(x, x, 'full')[len(x)-1:]
    lo, hi = int(sr/400), int(sr/70)
    k = lo + int(np.argmax(ac[lo:hi]))
    return sr/k if ac[k] > 0.3*ac[0] else None
for l in open(sys.argv[1]):
    c = json.loads(l); k = tuple(c['k']); fn = f"cache_vb/{c['key']}.wav"
    w = wave.open(fn); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    r = mlx_whisper.transcribe(fn, path_or_hf_repo=MODEL, language=c['lang'], word_timestamps=True, condition_on_previous_text=False, verbose=None)
    ws = [q for sg in r['segments'] for q in sg.get('words', [])]
    info = dict(k=k, mode=c['mode'], seed=c['seed'], cur=c['cur'], sec=c['sec'])
    for name in PITCH.get(k, []):
        idx = [i for i, q in enumerate(ws) if name in q['word']]
        if idx:
            i = idx[0]; a = ws[i-1]['start'] if i else ws[i]['start']; b = ws[i]['end'] + 0.12
            tr = []; t = a
            while t + 0.04 <= b:
                f = f0(x[int(t*sr):int((t+0.04)*sr)].astype(float), sr)
                if f: tr.append(f)
                t += 0.02
            if len(tr) >= 5:
                st = lambda f: round(12*math.log2(f/tr[0]), 1)
                info['pitch'] = dict(peak=st(max(tr)), peak_at=round(tr.index(max(tr))/len(tr), 2), end=st(np.median(tr[-3:])))
    g = {}
    for a_, b_ in GAP.get(k, []):
        for q1, q2 in zip(ws, ws[1:]):
            if a_ in q1['word'] and b_ in q2['word']: g[a_+'|'+b_] = round(q2['start']-q1['end'], 2); break
    if g: info['gap'] = g
    info['h1'] = c['heard'] if len(c['heard']) < 80 else ''
    info['h2'] = r['text'].strip() if c['sec'] < 14 else r['text'].strip()[:0]
    if c['sec'] >= 14:
        import re
        t2 = re.sub(r'\s', '', r['text'])
        info['has'] = {m: (m in t2) for m in ['바지주머니', '스테인드글라스', '꼬깔', '고깔', '관광객용', '관광객뇽', '열걸음', '여자경찰관', '경찰관']}
    print(json.dumps(info, ensure_ascii=False), flush=True)
