"""--segs로 고른 조각만 돌리며, 미달·뒤꼬리 토막에 시드를 더 넣어 본다. 결과 JSON 줄 출력."""
import sys, os, json; sys.path.insert(0, os.getcwd())
import voicebox_book as V
EXTRA = [(m, s) for s in (41, 53, 67, 79, 97, 113) for m in ('plain', 'carrier')]
orig = V.make
def good(pid, p, m):
    return p and V.ok(m) and not (pid.startswith('index|') and V.long_tail(p, m['lang']))
def make(pid, voice, text, lang):
    p, m = orig(pid, voice, text, lang)
    if good(pid, p, m) and m.get('pass'):
        return p, m
    best = (p, m); pick = None
    for mode, seed in EXTRA:
        q, n = V.attempt(pid, voice, text, lang, mode, seed)
        if not q: continue
        if good(pid, q, n):
            pick = (mode, seed, n); best = (q, n); n['pass'] = True; break
        if n['score'] > best[1]['score']: best = (q, n)
    n = best[1]
    print('PICK', json.dumps(dict(ch=V._CH, text=text, voice=voice, ok=bool(pick), mode=n['mode'], seed=n['seed'],
          score=n['score'], sec=n['sec'], expect=n['expect'], heard=n['heard']), ensure_ascii=False), flush=True)
    return best
V.make = make
V.main()
