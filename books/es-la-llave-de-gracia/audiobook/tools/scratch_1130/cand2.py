"""후보 wav를 large-v3로 다시 받아써 두 받아쓰기 모두에서 맞는 후보를 고른다."""
import json, sys, re, difflib
import mlx_whisper
MODEL='mlx-community/whisper-large-v3-mlx'
T = {(7,26,7):['천구백칠십팔|1978'], (8,4,2):['귀에'], (8,7,2):['보케리아'], (8,6,1):['boquer'], (8,18,1):['끈만','넣고'], (8,41,3):['낯익은'], (8,45,1):['unoviejo'],
     (9,35,1):['열두해'], (9,52,1):['오후','색유리'], (9,55,3):['색유리'], (9,28,1):['멨다'], (9,63,1):['장부','에스에게|s에게'],
     (10,38,1):['물은'], (10,42,1):['덜을'], (10,36,2):['과거형'], (10,22,1):[], (10,49,1):['aquíyo|aquiyo'], (10,30,1):['puerto'], (10,19,1):['앉으려'], (10,13,1):['더라는말이라면']}
def flat(s): return re.sub(r'[^\w]', '', s.lower())
def has(h, musts): h=flat(h); return all(any(flat(x) in h for x in m.split('|')) for m in musts)
def nd(a,b): return sum(1 for op in difflib.SequenceMatcher(None,flat(a),flat(b),autojunk=False).get_opcodes() if op[0]!='equal')
for l in open(sys.argv[1]):
    c=json.loads(l); k=tuple(c['k'])
    h2=mlx_whisper.transcribe(f"cache_vb/{c['key']}.wav",path_or_hf_repo=MODEL,language=c['lang'],condition_on_previous_text=False,verbose=None)['text'].strip()
    m1,m2=has(c['heard'],T[k]),has(h2,T[k])
    print(json.dumps(dict(k=k,mode=c['mode'],seed=c['seed'],cur=c['cur'],good1=c['good'],must1=m1,must2=m2,d1=nd(c['text'],c['heard']),d2=nd(c['text'],h2),inner=c['inner'],sec=c['sec'],abrupt=c['abrupt'],text=c['text'],h2=h2 if len(h2)<90 else ''),ensure_ascii=False),flush=True)
