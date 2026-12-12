"""완성 음성(out_vb/chNN_tag.wav)을 토막 시각으로 잘라 large-v3로 다시 받아쓴다. 결과 JSON 줄."""
import json, sys, wave, tempfile, os, array, math
import mlx_whisper
MODEL='mlx-community/whisper-large-v3-mlx'
out=open(sys.argv[1],'w')
for ch in (7,8,9,10):
    d=json.load(open(f'tools/editor/data/ch{ch:02d}_ed.json'))
    w=wave.open(f"out_vb/ch{ch:02d}{d['tag']}.wav"); sr=w.getframerate(); nc=w.getnchannels()
    pcm=array.array('h',w.readframes(w.getnframes()))
    if nc==2: pcm=pcm[::2]
    ps=[(s,p) for s in d['segs'] for p in s['pieces']]
    for k,(s,p) in enumerate(ps):
        a=p['start']-d['offset']; b=p['end']-d['offset']
        prev_end=ps[k-1][1]['end']-d['offset'] if k else 0
        nxt=ps[k+1][1]['start']-d['offset'] if k+1<len(ps) else b+1
        a2=max(a-0.08,(a+prev_end)/2,0); b2=min(b+0.08,(b+nxt)/2)
        x=pcm[int(a2*sr):int(b2*sr)]
        rms=math.sqrt(sum(v*v for v in x)/max(1,len(x)))
        with tempfile.NamedTemporaryFile(suffix='.wav',delete=False) as f: fn=f.name
        ww=wave.open(fn,'w'); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(sr); ww.writeframes(x.tobytes()); ww.close()
        r=mlx_whisper.transcribe(fn,path_or_hf_repo=MODEL,language=p['lang'],word_timestamps=True,condition_on_previous_text=False,verbose=None)
        os.unlink(fn)
        ws=[dict(w=x_['word'],s=round(x_['start'],2),e=round(x_['end'],2)) for sg in r['segments'] for x_ in sg.get('words',[])]
        out.write(json.dumps(dict(ch=ch,seg=s['i'],n=p['n'],t=p['start'],lang=p['lang'],voice=p['voices'][0],text=p['text'],heard1=p['heard'],heard2=r['text'].strip(),
            dur=round(b2-a2,2),gap_prev=round(a-prev_end,2),db=round(20*math.log10(max(rms,1)/32768),1),words=ws),ensure_ascii=False)+'\n'); out.flush()
    print(ch,'done',flush=True)
