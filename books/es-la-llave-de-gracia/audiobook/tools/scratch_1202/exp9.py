"""9장 시험: 산타 마리아 델 마르 읽기 변형, '¿El… qué?' 톤·글 변형. cwd=audiobook. 인자: 출력 jsonl"""
import sys, os, json
sys.path.insert(0, os.getcwd())
import voicebox_book as V
out = open(sys.argv[1], 'w')
def run(tag, pid, voice, text, lang, mode, seed):
    try:
        q, n = V.attempt(pid, voice, text, lang, mode, seed)
    except Exception as e:
        print('ERR', tag, text, e, flush=True); return
    if not q: print('none', tag, text, flush=True); return
    out.write(json.dumps(dict(tag=tag, pid=pid, text=text, lang=lang, mode=mode, seed=seed, key=n['key'], sec=n['sec'], heard=n['heard'], score=n['score']), ensure_ascii=False) + '\n'); out.flush()
    print(tag, seed, n['sec'], n['heard'], flush=True)
N = 'cosy|narr1||short2'
for t in ['산타 마리아 델 마르. 일요일, 열한 시.', '산타마리아 델마르. 일요일, 열한 시.', '산타 마리아 델, 마르. 일요일, 열한 시.', '산타 마리아 데엘 마르. 일요일, 열한 시.', '산타 마리아 델 마아르. 일요일, 열한 시.']:
    for seed in (7, 11):
        run('smm', N, 'narr1', t, 'ko', 'plain', seed)
note = "confused, she doesn't know the word \"destornillador\""
e0, a0 = V.emotion_of(note)
tones = [('note', e0, a0), ('none', None, 0.0), ('calm', {'calm': 1.0}, 0.3), ('mel', {'melancholic': 0.5, 'calm': 0.5}, 0.35)]
for name, e, a in tones:
    pid = f"index|yunha|{json.dumps(e) if e else ''}|{a}"
    for t in ['¿El… qué?', '¿El…? ¿Qué?', '¿El… el qué?']:
        for seed in (67, 11, 23):
            run('elque:' + name, pid, 'yunha', t, 'es', 'plain', seed)
V.release_workers()
