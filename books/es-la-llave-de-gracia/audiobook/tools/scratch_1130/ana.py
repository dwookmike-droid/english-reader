import json,re,difflib,sys,statistics
rows=[json.loads(l) for l in open(sys.argv[1])]
def cl(s,lang):
    s=re.sub(r"[^\w ]" if lang!='ko' else r"[^\w]","",s.lower()); return s
by={}
for r in rows: by.setdefault((r['ch'],r['voice'],r['lang']),[]).append(r['db'])
med={k:statistics.median(v) for k,v in by.items()}
for r in rows:
    a,b=cl(r['text'],r['lang']),cl(r['heard2'],r['lang'])
    if r['lang']!='ko': a,b=a.split(),b.split()
    j=(lambda x:''.join(x)) if r['lang']=='ko' else (lambda x:' '.join(x))
    ds=[f"[{j(a[max(0,i1-3):i1])}]{j(a[i1:i2])}→{j(b[j1:j2])}" for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
    fl=[]
    w=r['words']
    if w:
        if w[0]['s']>0.6: fl.append(f"앞무음{w[0]['s']}")
        if r['dur']-w[-1]['e']>1.0: fl.append(f"뒤{r['dur']-w[-1]['e']:.1f}")
        g=max([y['s']-x['e'] for x,y in zip(w,w[1:])],default=0)
        if g>1.2: fl.append(f"속끊김{g:.1f}")
    else: fl.append('낱말없음')
    dd=r['db']-med[(r['ch'],r['voice'],r['lang'])]
    if abs(dd)>4 and r['dur']>1.5: fl.append(f"음량{dd:+.1f}dB")
    if r['gap_prev']>3.2 or r['gap_prev']<0.03 and r['n']>1: fl.append(f"앞간격{r['gap_prev']}")
    if ds or fl:
        print(f"{r['ch']}장 {r['seg']}-{r['n']} {r['t']:.0f}s {r['lang']} {r['voice']} {' '.join(fl)} :: {' | '.join(ds)}")
print({str(k):v for k,v in med.items()})
