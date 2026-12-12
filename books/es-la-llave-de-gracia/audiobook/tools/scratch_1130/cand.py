"""대상 토막에 시드 후보를 만들어 캐시에 두고, 결과를 JSON 줄로 남긴다. cwd=audiobook. 인자: 출력 jsonl, 장..."""
import sys, os, json, re
sys.path.insert(0, os.getcwd())
import voicebox_book as V
from array import array
OUT = open(sys.argv[1], 'a'); chs = [int(x) for x in sys.argv[2:]]
# (장, 조각, 토막): 받아쓰기에 있어야 할 말(공백 없이)
T = {(7,26,7):['천구백칠십팔|1978'], (8,4,2):['귀에'], (8,7,2):['보케리아'], (8,6,1):['boquer'], (8,18,1):['끈만','넣고'], (8,41,3):['낯익은'], (8,45,1):['unoviejo'],
     (9,35,1):['열두해'], (9,52,1):['오후','색유리'], (9,55,3):['색유리'], (9,28,1):['멨다'], (9,63,1):['장부','에스에게|s에게'],
     (10,38,1):['물은'], (10,42,1):['덜을'], (10,36,2):['과거형'], (10,22,1):[], (10,49,1):['aquíyo|aquiyo'], (10,30,1):['puerto'], (10,19,1):['앉으려'], (10,13,1):['더라는말이라면']}
SEEDS = [('plain', 11), ('plain', 23), ('plain', 37), ('plain', 41), ('carrier', 7), ('plain', 53), ('carrier', 11), ('plain', 67)]
def flat(s): return re.sub(r'[^\w]', '', s.lower())
def has(heard, musts):
    h = flat(heard); return all(any(flat(x) in h for x in m.split('|')) for m in musts)
def inner(pcm):
    a = array('h', pcm); fr = int(V.A.RATE * 0.01); lv = [max(map(abs, a[i:i+fr]), default=0) < 180 for i in range(0, len(a), fr)]
    best = cur = 0; started = False
    for x in lv:
        if not x: started = True; cur = 0
        elif started: cur += 1; best = max(best, cur)
    return best * 0.01
cur = {}
orig = V.make
def make(pid, voice, text, lang):
    p, m = orig(pid, voice, text, lang)
    k = cur.get('k')
    if k in T and not cur.get('done'):
        cur['done'] = True
        musts = T[k]; n_ok = 0
        cands = [(m['mode'], m['seed'])] + [s for s in SEEDS if s != (m['mode'], m['seed'])]
        for mode, seed in cands:
            q, n = V.attempt(pid, voice, text, lang, mode, seed)
            if not q: continue
            good = bool(V.ok(n)) and has(n['heard'], musts) and not (pid.startswith('index|') and V.long_tail(q, lang)) and inner(q) < (1.0 if lang == 'es' else 1.4)
            OUT.write(json.dumps(dict(k=k, ch=k[0], text=text, lang=lang, voice=voice, mode=mode, seed=seed, key=n['key'], score=n['score'], sec=n['sec'], expect=n['expect'],
                      abrupt=n.get('abrupt'), inner=round(inner(q), 2), good=good, cur=(mode, seed) == (m['mode'], m['seed']), heard=n['heard']), ensure_ascii=False) + '\n'); OUT.flush()
            n_ok += good
            if n_ok >= 2: break
    return p, m
V.make = make
osp = V.spoken
def spoken(s, ch, tight=False):
    r = osp(s, ch, tight=tight)
    cur['seg'] = s.get('_n'); cur['i'] = 0; cur['list'] = r
    return r
V.spoken = spoken
# 토막 번호 추적: make가 불릴 때마다 (조각, 순서)를 센다
omk = V.make
state = {'seg': None, 'j': 0}
def make2(pid, voice, text, lang):
    if state['seg'] != cur.get('seg'): state['seg'] = cur.get('seg'); state['j'] = 0
    state['j'] += 1
    cur['k'] = (V._CH, state['seg'], state['j']); cur['done'] = False
    return omk(pid, voice, text, lang)
V.make = make2
for ch in chs:
    segs = sorted({k[1] for k in T if k[0] == ch})
    sys.argv = ['voicebox_book.py', str(ch), '--pace', '--narr', 'narr1', '--engine-narr', 'cosy', '--engine-dlg', 'index', '--tag', '_cand', '--hangul', '--segs', ','.join(map(str, segs))]
    V.main()
