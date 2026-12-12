"""1–10장 최종본: 토막마다 음성 원본(out_vb/chNN<tag>.wav)을 잘라 large-v3로 받아쓰고, 음량·쉼·빠르기·음높이·앞머리 소리·끝 억양을 잰다.
  (mlx-whisper 파이썬으로) quality_pass.py 출력.jsonl [장 ...]"""
import json, sys, wave, tempfile, os, math, re
import numpy as np, mlx_whisper
MODEL = 'mlx-community/whisper-large-v3-mlx'
out = open(sys.argv[1], 'w'); chs = [int(x) for x in sys.argv[2:]] or list(range(1, 11))
def f0s(x, sr, a, b, step=0.02, win=0.04):
    r = []; t = a
    while t + win <= b:
        y = x[int(t * sr):int((t + win) * sr)].astype(np.float32); t += step
        if len(y) < sr * 0.03 or np.abs(y).max() < 400: continue
        y = y - y.mean(); c = np.correlate(y, y, 'full')[len(y) - 1:]
        lo, hi = int(sr / 450), int(sr / 70); k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.4 * c[0]: r.append(sr / k)
    return r
for ch in chs:
    d = json.load(open(f'tools/editor/data/ch{ch:02d}.json'))
    w = wave.open(f"out_vb/ch{ch:02d}{d['tag']}.wav"); sr = w.getframerate(); nc = w.getnchannels()
    pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if nc == 2: pcm = pcm[::2]
    ps = [(s, p) for s in d['segs'] for p in s['pieces']]
    for k, (s, p) in enumerate(ps):
        a = p['start'] - d['offset']; b = p['end'] - d['offset']
        prev_end = ps[k - 1][1]['end'] - d['offset'] if k else 0
        nxt = ps[k + 1][1]['start'] - d['offset'] if k + 1 < len(ps) else b + 1
        a2 = max(a - 0.08, (a + prev_end) / 2, 0); b2 = min(b + 0.08, (b + nxt) / 2)
        x = pcm[int(a2 * sr):int(b2 * sr)]
        if len(x) < sr * 0.1: continue
        rms = float(np.sqrt((x.astype(np.float32) ** 2).mean()))
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: fn = f.name
        ww = wave.open(fn, 'w'); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(sr); ww.writeframes(x.tobytes()); ww.close()
        r = mlx_whisper.transcribe(fn, path_or_hf_repo=MODEL, language=p['lang'], word_timestamps=True, condition_on_previous_text=False, verbose=None)
        os.unlink(fn)
        ws = [dict(w=q['word'], s=round(q['start'], 2), e=round(q['end'], 2)) for sg in r['segments'] for q in sg.get('words', [])]
        h = int(sr * 0.01); env = np.array([np.abs(x[i:i + h]).max() for i in range(0, len(x) - h, h)]) if len(x) > h else np.array([0])
        loud = np.where(env > 350)[0]
        voiced = (loud[-1] - loud[0] + 1) * 0.01 if len(loud) else 0
        lead = loud[0] * 0.01 if len(loud) else None
        # 첫 낱말 시작 전에 난 소리 길이(앞머리 '아' 같은 것)
        pre = float((env[:int(ws[0]['s'] / 0.01)] > 800).sum() * 0.01) if ws else 0
        gaps = []; run = 0; started = False
        for v in env < 220:
            if not v:
                if started and run * 0.01 > 0.5: gaps.append(round(run * 0.01, 2))
                started = True; run = 0
            elif started: run += 1
        fs = f0s(x, sr, 0, len(x) / sr)
        tail = f0s(x, sr, max(0, len(x) / sr - 0.6), len(x) / sr)
        nsyl = len(re.sub(r'[^가-힣]', '', p['text'])) if p['lang'] == 'ko' else len(re.findall(r'[aeiouáéíóúü]+', p['text'].lower()))
        out.write(json.dumps(dict(ch=ch, seg=s['i'], n=p['n'], t=p['start'], lang=p['lang'], kind=s['kind'], who=s['who'], voice=p['voices'][0], engine=p.get('engine'), mode=p.get('mode'), seed=p.get('seed'),
            text=p['text'], heard1=p.get('heard'), heard2=r['text'].strip(), dur=round(b2 - a2, 2), gap_prev=round(a - prev_end, 2), db=round(20 * math.log10(max(rms, 1) / 32768), 1),
            voiced=round(voiced, 2), lead=lead, pre=round(pre, 2), gaps=gaps, nsyl=nsyl, f0=round(float(np.median(fs)), 1) if len(fs) > 5 else None,
            f0_tail=round(float(np.median(tail[-4:])), 1) if len(tail) > 5 else None, f0_tail0=round(float(np.median(tail[:4])), 1) if len(tail) > 5 else None, words=ws), ensure_ascii=False) + '\n'); out.flush()
    print(ch, 'done', len(ps), flush=True)
