"""오디오북 통합 편집기 서버(11-20 Mike).
  /opt/homebrew/bin/python3.14 tools/editor/serve.py      → http://localhost:8765
- 영상: 장별 mp4를 이어 튼다(최종본 video/out/vb, 편집 미리보기 video/out/ed). Range 지원.
- 토막 정보: tools/editor/data/chNN.json(manifest.py).
- 코멘트·지시: tools/editor/edits/chNN.json.
- [수정실행]: 그 토막만 후보 생성(엔진 글·감정·세기·빠르기·시드) → 듣고 [선택] → voicebox/overrides.json.
- [전체 수정 반영]: 먼저 미리 계산(새로 만들 토막 수) → 확인 → 장마다 새 판 생성·검수·믹스·렌더(out/vb_ed, video/out/ed).
  최종본 교체·스포티파이·유튜브는 하지 않는다(채팅에서 Mike 확인 후).
생성 작업은 한 번에 하나(큐). gen.lock이 다른 세션에 잡혀 있으면 후보 생성은 바로 실패로 알린다."""
import fcntl, hashlib, json, os, queue, re, subprocess, sys, threading, time, traceback, uuid, wave
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ED = Path(__file__).resolve().parent
AB = ED.parents[1]
sys.path.insert(0, str(AB)); sys.path.insert(0, str(AB.parent))
import voicebox_book as V  # noqa: E402
import audiobook as A      # noqa: E402

DATA, EDITS, CAND = ED / 'data', ED / 'edits', ED / 'cand'
for d in (DATA, EDITS, CAND):
    d.mkdir(parents=True, exist_ok=True)
PY = '/opt/homebrew/bin/python3.14'
PORT = int(os.environ.get('EDITOR_PORT', 8765))
_flock = threading.Lock()          # edits·overrides 파일 쓰기
jobs, jobq = {}, queue.Queue()
_last_gen = [0.0]


# ── 파일 ─────────────────────────────────────────────
def jread(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def jwrite(p, obj):
    tmp = Path(str(p) + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    os.replace(tmp, p)                 # 쓰다 멈춰도 원래 파일이 깨지지 않게


EDIT_BAK = V.LAB / 'editor_edits_bak'


def save_edits(ch, es):
    """메모 파일을 쓰기 전에 지금 판을 tts-lab/editor_edits_bak/에 남긴다(메모를 잃지 않게, 11-21)."""
    p = EDITS / f'ch{ch:02d}.json'
    if p.exists():
        EDIT_BAK.mkdir(exist_ok=True)
        (EDIT_BAK / f'ch{ch:02d}.{time.strftime("%m%d_%H%M%S")}.json').write_text(p.read_text())
    jwrite(p, es)


def edits(ch):
    return jread(EDITS / f'ch{ch:02d}.json', [])


def manifest(ch, src='final'):
    return jread(DATA / (f'ch{ch:02d}.json' if src == 'final' else f'ch{ch:02d}_ed.json'), None)


def tags():
    return jread(ED / 'final_tags.json', {})


def flags(ch, upgrade=False):
    """최종본과 같은 방식(기본) / upgrade: 지금 기준(한글 표기·매 장 인트로, 2–4장 방식)."""
    t = tags().get(str(ch), {})
    if upgrade:
        return dict(hangul=True, intro=True)
    return dict(hangul=t.get('tag') != '_v4', intro=(t.get('offset') or 0) > 5)


# ── gen.lock ─────────────────────────────────────────
def lock_free():
    """다른 프로세스가 gen.lock을 쥐고 있으면 False. 이 서버가 쥐고 있으면 True."""
    if V._lock is not None:
        return True
    f = open(V.LAB / 'gen.lock', 'w')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(f, fcntl.LOCK_UN)
        return True
    except BlockingIOError:
        return False
    finally:
        f.close()


def idle_release():
    while True:
        time.sleep(20)
        if V._lock is not None and jobq.empty() and time.time() - _last_gen[0] > 120:
            V.release_workers()        # 2분 쉬면 작업자를 끄고 잠금을 놓는다(다른 세션 생성이 막히지 않게)


# ── 토막 → 지금 원고 기준 토막 ───────────────────────
def current_piece(ch, seg_text, piece_n, piece_text, upgrade=False):
    """최종본 토막(당시 원고)을 지금 원고·읽기 기준 토막에 맞춘다. 원고가 바뀌었으면 가장 비슷한 조각."""
    import difflib
    V.HANGUL = flags(ch, upgrade)['hangul']
    segs = A.segments(ch)
    s = next((x for x in segs if x['text'] == seg_text), None)
    moved = s is None
    if s is None:
        s = max(segs, key=lambda x: difflib.SequenceMatcher(None, x['text'], seg_text).ratio())
        if difflib.SequenceMatcher(None, s['text'], seg_text).ratio() < 0.6:
            return None
    sp = V.spoken(s, ch, tight=True)
    k = next((j for j, (_, t) in enumerate(sp) if t == piece_text), None)
    if k is None:
        k = min(piece_n - 1, len(sp) - 1)
    return dict(seg_text=s['text'], piece=k + 1, orig=sp[k][1], lang=sp[k][0], who=s['who'], note=s.get('note', ''),
                kind=s['kind'], moved=moved or sp[k][1] != piece_text)


def pid_for(ch, who, note, kind, voice, lang, text, emotion, alpha):
    s = dict(who=who, note=note, kind=kind, _line=text)
    if who != 'narr' and lang == 'es':
        if emotion == 'note':
            e, a = V.LINE_TONE.get((ch, text), V.emotion_of(note))
        else:
            e, a = emotion, float(alpha or 0)
        return f"index|{voice}|{json.dumps(e) if e else ''}|{a}"
    return V.spec(voice, lang, s, 'cosy', 'index', {}, ch)


def rise(pcm):
    import math
    import numpy as np
    a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    fr, hop, out = int(V.A.RATE * .04), int(V.A.RATE * .01), []
    for i in range(0, len(a) - fr, hop):
        x = a[i:i + fr]
        if np.sqrt((x ** 2).mean()) < .02:
            continue
        x = x - x.mean(); c = np.correlate(x, x, 'full')[fr - 1:]
        lo, hi = V.A.RATE // 400, V.A.RATE // 75; k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > .45 * c[0]:
            out.append(V.A.RATE / k)
    if len(out) < 8:
        return None
    n = len(out)
    return round(12 * math.log2(float(np.median(out[-max(3, n // 4):])) / float(np.median(out[:n // 2]))), 1)


# ── 작업 ─────────────────────────────────────────────
def job_candidates(j, a):
    ch = int(a['ch'])
    if not lock_free():
        raise RuntimeError('다른 세션이 생성 중입니다(gen.lock). 끝난 뒤 다시 눌러 주세요.')
    cur = current_piece(ch, a['seg_text'], int(a['piece']), a['piece_text'], bool(a.get('upgrade')))
    if cur is None:
        raise RuntimeError('지금 원고에서 이 조각을 찾지 못했습니다(원고가 크게 바뀜).')
    voice = a['voice']
    if voice == 'fixed':
        raise RuntimeError('정해진 녹음 토막이라 생성하지 않습니다.')
    text = a.get('text') or cur['orig']
    lang = cur['lang']
    emotion = a.get('emotion', 'note')
    pid = pid_for(ch, cur['who'], cur['note'], cur['kind'], voice, lang, text, emotion, a.get('alpha'))
    seeds = [int(x) for x in a.get('seeds') or [7, 11, 23]]
    mode = a.get('mode') or ('carrier' if len(V.norm(text, lang)) <= V.SHORT else 'plain')
    tempo = float(a.get('tempo') or 1.0)
    out = []
    for n, seed in enumerate(seeds, 1):
        j['log'] = f'후보 {n}/{len(seeds)} 만드는 중(시드 {seed})'
        _last_gen[0] = time.time()
        pcm, m = V.attempt(pid, voice, text, lang, mode, seed)
        _last_gen[0] = time.time()
        if not pcm:
            out.append(dict(seed=seed, mode=mode, err='소리 없음')); continue
        p = pcm
        if cur['who'] == 'narr':
            p = V.speed(p, V.PACE_COSY['narr_speed'])
        if tempo != 1.0:
            p = V.speed(p, tempo)
        name = f"{ch:02d}_{uuid.uuid4().hex[:10]}.wav"
        V.save(CAND / name, p)
        out.append(dict(seed=seed, mode=mode, file=name, heard=m['heard'], score=m['score'], ok=V.ok(m),
                        sec=round(len(p) / 2 / V.A.RATE, 2), rise=rise(pcm)))
    j['result'] = dict(cur=cur, text=text, emotion=emotion, alpha=a.get('alpha'), tempo=tempo, pid=pid, cands=out)
    upd_note(ch, a.get('note_id'), status='후보', cands=j['result'])


def job_dryrun(j, a):
    res = {}
    for ch in [int(x) for x in a['chs']]:
        j['log'] = f'{ch}장 미리 계산'
        res[ch] = dryrun(ch, bool(a.get('upgrade')))
    j['result'] = res


def dryrun(ch, upgrade=False):
    """지금 원고·읽기·덮어쓰기로 다시 만들면 캐시에 없는(새로 생성할) 토막이 몇 개인지."""
    F = flags(ch, upgrade)
    V.HANGUL = F['hangul']
    segs = A.segments(ch)
    for after, text in V.inserts(ch):
        k = next((k for k, s in enumerate(segs) if s['text'] == after), None)
        if k is not None:
            segs.insert(k + 1, dict(kind='narr', who='narr', text=text, pause='para', lang='ko'))
    ovr = V.overrides(ch)
    new, total = [], 0
    for i, s in enumerate(segs, 1):
        for jx, (lang, text) in enumerate(V.spoken(s, ch, tight=True)):
            o = ovr.get((s['text'], jx + 1))
            if o and o['orig'] == text:
                text = o['text']; V.apply_override(ch, o)
            for v in V.voices_of(s):
                if v == 'narr' and lang == 'es':
                    v = 'yunha'
                elif v == 'narr':
                    v = 'narr1'
                total += 1
                if (ch, text) in V.LINE_FIXED:
                    continue
                s['_line'] = text
                pid = V.spec(v, lang, s, 'cosy', 'index', {}, ch)
                tries = ([V.LINE_SEED[(ch, text)]] if (ch, text) in V.LINE_SEED else []) + V.TRIES
                hit = any((V.CACHE / (hashlib.sha1(f'{pid}{V.refsig(pid)}|{lang}|{sd}|{md}|{text}'.encode()).hexdigest()[:16] + '.json')).exists()
                          for md, sd in tries)
                if not hit:
                    new.append(dict(seg=i, who=s['who'], lang=lang, text=text[:80]))
    return dict(total=total, new=len(new), sample=new[:40], hangul=F['hangul'], intro=F['intro'])


def job_apply(j, a):
    V.release_workers()
    prev = jread(DATA / 'preview.json', {})
    done = []
    for ch in [int(x) for x in a['chs']]:
        f = flags(ch, bool(a.get('upgrade')))
        n = int(prev.get(str(ch), {}).get('n', 0)) + 1
        tag = f'_ed{n}'
        steps = [
            ([PY, 'voicebox_book.py', str(ch), '--pace', '--narr', 'narr1', '--engine-narr', 'cosy', '--engine-dlg', 'index',
              '--tag', tag] + (['--hangul'] if f['hangul'] else []), AB, '생성'),
            ([PY, 'voicebox_audit.py', str(ch), f'--tag={tag}'], AB, '검수'),
            ([PY, 'pilot_mix.py', str(ch), '--vb', '--tag', tag, '--out', 'out/vb_ed'] + (['--intro'] if f['intro'] else []), AB, '믹스'),
            ([PY, 'render.py', str(ch), '--src', '../out/vb_ed', '--out', 'out/ed'], AB / 'video', '영상'),
        ]
        for cmd, cwd, name in steps:
            j['log'] = f'{ch}장 {name} 중 ({tag})'
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            tail = (r.stdout + r.stderr)[-1500:]
            j.setdefault('logs', []).append(f'── {ch}장 {name}\n{tail}')
            if r.returncode != 0:
                raise RuntimeError(f'{ch}장 {name} 실패\n{tail}')
        prev[str(ch)] = dict(tag=tag, n=n, at=time.strftime('%m-%d %H:%M'))
        jwrite(DATA / 'preview.json', prev)
        r = subprocess.run([PY, str(ED / 'manifest.py'), str(ch), '--src', 'ed'], cwd=AB, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f'{ch}장 manifest 실패\n{r.stderr[-800:]}')
        for e in edits(ch):
            if e.get('status') == '선택':
                upd_note(ch, e['id'], status='반영됨', applied=tag)
        done.append(dict(ch=ch, tag=tag))
    j['result'] = dict(done=done)


WORK = dict(candidates=job_candidates, dryrun=job_dryrun, apply=job_apply)


def worker():
    while True:
        jid = jobq.get()
        j = jobs[jid]
        j['state'] = '실행 중'
        try:
            WORK[j['kind']](j, j['args'])
            j['state'] = '완료'
        except Exception as e:
            j['state'] = '실패'; j['error'] = str(e)
            j.setdefault('logs', []).append(traceback.format_exc()[-1500:])
        j['ended'] = time.time()


def submit(kind, args):
    jid = uuid.uuid4().hex[:8]
    jobs[jid] = dict(id=jid, kind=kind, args=args, state='대기', log='', created=time.time())
    jobq.put(jid)
    return jid


# ── 코멘트·덮어쓰기 ─────────────────────────────────
def upd_note(ch, nid, **kw):
    if not nid:
        return
    with _flock:
        es = edits(ch)
        for e in es:
            if e['id'] == nid:
                e.update(kw); e['updated'] = time.strftime('%Y-%m-%d %H:%M')
        save_edits(ch, es)


def add_note(a):
    ch = int(a['ch'])
    with _flock:
        es = edits(ch)
        e = dict(id=uuid.uuid4().hex[:8], ch=ch, seg=a['seg'], piece=a['piece'], seg_text=a['seg_text'],
                 piece_text=a['piece_text'], t=a.get('t'), kind=a.get('kind', '기타'), text=a.get('text', ''),
                 status='대기', tag=a.get('tag'), created=time.strftime('%Y-%m-%d %H:%M'))
        es.append(e)
        save_edits(ch, es)
    return e


def choose(a):
    ch = int(a['ch'])
    r = a['result']
    cur = r['cur']
    c = a['cand']
    with _flock:
        ov = jread(V.OVR_FILE, [])
        ov = [o for o in ov if not (int(o['ch']) == ch and o['seg_text'] == cur['seg_text'] and int(o['piece']) == int(cur['piece']))]
        ov.append(dict(ch=ch, seg_text=cur['seg_text'], piece=cur['piece'], orig=cur['orig'], text=r['text'],
                       emotion=r['emotion'], alpha=r.get('alpha'), tempo=r.get('tempo') or 1.0, mode=c['mode'], seed=c['seed'],
                       note_id=a.get('note_id'), at=time.strftime('%Y-%m-%d %H:%M'), active=True))
        if V.OVR_FILE.exists():
            bak = V.LAB / 'overrides_bak'; bak.mkdir(exist_ok=True)
            (bak / f'overrides.{time.strftime("%m%d_%H%M%S")}.json').write_text(V.OVR_FILE.read_text())
        jwrite(V.OVR_FILE, ov)
    upd_note(ch, a.get('note_id'), status='선택', chosen=dict(seed=c['seed'], mode=c['mode'], file=c.get('file'), text=r['text']))
    return dict(ok=True, pending=pending_chapters())


def all_edits():
    """1–30장 메모 전부(장별)."""
    return {ch: edits(ch) for ch in range(1, 31) if (EDITS / f'ch{ch:02d}.json').exists()}


def request_apply(a):
    """수정사항 확인 화면의 [현재까지 반영]/[전체 반영]: 대기 메모를 '반영 요청'으로 바꾸고 요청 목록에 적는다.
    실제 반영(글 고치기·생성)은 Claude가 요청 목록을 읽어 한다."""
    chs = [int(x) for x in a.get('chs') or []]
    upto = a.get('upto')                       # 장 안에서 이 시각(초)까지의 메모만(현재까지 반영)
    req = jread(ED / 'requests.json', [])
    picked = []
    with _flock:
        for ch in chs:
            es = edits(ch)
            for e in es:
                if e.get('status') != '대기':
                    continue
                if upto is not None and int(a.get('upto_ch', ch)) == ch and (e.get('t') or 0) > float(upto):
                    continue
                e['status'] = '반영 요청'; e['updated'] = time.strftime('%Y-%m-%d %H:%M')
                picked.append(dict(ch=ch, id=e['id']))
            save_edits(ch, es)
    if picked:
        req.append(dict(id=uuid.uuid4().hex[:8], at=time.strftime('%Y-%m-%d %H:%M'), items=picked, state='대기',
                        scope=a.get('scope', '')))
        jwrite(ED / 'requests.json', req)
    return dict(ok=True, count=len(picked))


def pending_chapters():
    out = set()
    for ch in range(1, 31):
        if any(e.get('status') == '선택' for e in edits(ch)):
            out.add(ch)
    return sorted(out)


# ── HTTP ─────────────────────────────────────────────
TYPES = {'.mp4': 'video/mp4', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.json': 'application/json',
         '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css'}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def send_file(self, p):
        p = Path(p)
        if not p.exists():
            return self.send_json(dict(error='없음', path=str(p)), 404)
        size = p.stat().st_size
        rng = self.headers.get('Range')
        start, end = 0, size - 1
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)', rng)
            if m:
                if m.group(1):
                    start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = size - int(m.group(2))
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', TYPES.get(p.suffix, 'application/octet-stream'))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        try:
            with open(p, 'rb') as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    b = f.read(min(1 << 20, left))
                    if not b:
                        break
                    self.wfile.write(b); left -= len(b)
        except (BrokenPipeError, ConnectionResetError):
            pass                                    # 브라우저가 탐색하며 끊는 건 정상

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}')

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); path = u.path
        try:
            if path in ('/', '/index.html'):
                return self.send_file(ED / 'index.html')
            m = re.match(r'^/video/(final|ed)/(\d+)$', path)
            if m:
                d = 'vb' if m.group(1) == 'final' else 'ed'
                return self.send_file(AB / 'video' / 'out' / d / f'ch{int(m.group(2)):02d}.mp4')
            m = re.match(r'^/audio/cache/([0-9a-f]{16})$', path)
            if m:
                return self.send_file(V.CACHE / f'{m.group(1)}.wav')
            m = re.match(r'^/audio/cand/([\w.]+\.wav)$', path)
            if m:
                return self.send_file(CAND / m.group(1))
            if path == '/api/book':
                return self.send_json(dict(book=jread(DATA / 'book.json', []), preview=jread(DATA / 'preview.json', {}),
                                           pending=pending_chapters()))
            m = re.match(r'^/api/ch/(\d+)$', path)
            if m:
                ch = int(m.group(1)); src = q.get('src', ['final'])[0]
                return self.send_json(dict(manifest=manifest(ch, src), edits=edits(ch), flags=flags(ch)))
            m = re.match(r'^/api/job/(\w+)$', path)
            if m:
                return self.send_json(jobs.get(m.group(1), dict(state='없음')))
            if path == '/api/edits':
                return self.send_json(dict(edits=all_edits(), requests=jread(ED / 'requests.json', [])))
            if path == '/api/status':
                busy = [j for j in jobs.values() if j['state'] in ('대기', '실행 중')]
                return self.send_json(dict(lock_free=lock_free(), mine=V._lock is not None, jobs=busy))
            return self.send_json(dict(error='없는 주소'), 404)
        except Exception as e:
            return self.send_json(dict(error=str(e), trace=traceback.format_exc()[-800:]), 500)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            a = self.body()
            if path == '/api/note':
                return self.send_json(add_note(a))
            if path == '/api/note/delete':
                ch = int(a['ch'])
                with _flock:
                    save_edits(ch, [e for e in edits(ch) if e['id'] != a['id']])
                return self.send_json(dict(ok=True))
            if path == '/api/note/update':
                upd_note(int(a['ch']), a['id'], **{k: v for k, v in a.items() if k in ('status', 'text', 'kind', 'reply')})
                return self.send_json(dict(ok=True))
            if path == '/api/request':
                return self.send_json(request_apply(a))
            if path == '/api/candidates':
                return self.send_json(dict(job=submit('candidates', a)))
            if path == '/api/choose':
                return self.send_json(choose(a))
            if path == '/api/dryrun':
                return self.send_json(dict(job=submit('dryrun', a)))
            if path == '/api/apply':
                if not a.get('confirmed'):
                    return self.send_json(dict(error='미리 계산을 보고 확인해야 합니다'), 400)
                return self.send_json(dict(job=submit('apply', a)))
            return self.send_json(dict(error='없는 주소'), 404)
        except Exception as e:
            return self.send_json(dict(error=str(e), trace=traceback.format_exc()[-800:]), 500)


if __name__ == '__main__':
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=idle_release, daemon=True).start()
    print(f'편집기: http://localhost:{PORT}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
