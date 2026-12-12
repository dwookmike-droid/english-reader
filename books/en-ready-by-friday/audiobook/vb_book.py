# 그라시아 audiobook/voicebox_book.py에서 복사해 영어책용으로 고침(11-14), _kit 분리 때 합칠 것
"""장 음성을 로컬 엔진으로 만들고 받아쓰기로 검수한다.

  python3 audiobook/vb_book.py 1 --plan       # 생성 없이 조각·낭독 글·언어·엔진
  python3 audiobook/vb_book.py 1 --only 12    # 앞 12조각만(시험)
  python3 audiobook/vb_book.py 1              # 장 전체

엔진(그라시아 11-13 정한 방식): 한국어 서술 = CosyVoice 3(짧은 기준 녹음 voicebox/ref/short/narr_01),
서술 속 영어 = CosyVoice 3(지수 영어 기준 jisu_01), 영어 대사 = IndexTTS-2.5(배역 ref/<배역>_01, 말투 지시 → 감정 0.45),
한국어 대사 = Voicebox 프로필(IndexTTS에 한국어가 없다). --engine-narr/--engine-dlg voicebox 로 전부 Voicebox도 된다.
- 조각 하나를 언어별 토막으로 나눈다(한국어 서술 속 영어 낱말은 영어로 따로 만들어 잇는다).
- 읽기 고침: voicebox/readings.tsv. 한국어 토막 숫자는 한자어 수, 시각은 고유어. 영어 토막 숫자는 글로.
- 짧은 글은 앞에 CARRIER를 붙여 만든 뒤 받아쓰기 낱말 시각으로 잘라 낸다.
- 검수: 토막마다 Whisper(turbo) 받아쓰기 일치율·길이. 미달이면 시드·방식을 바꿔 다시, 끝까지 미달이면 가장 나은 것.
- 캐시 cache_vb/, 출력 out_vb/chNN.m4a + .timeline.json + .qa.tsv (커밋 안 함).
"""
import argparse, difflib, hashlib, json, re, subprocess, sys, tempfile, time, unicodedata, urllib.request, wave
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ab as A  # noqa: E402
import vb_samples as S  # noqa: E402

API = 'http://localhost:17493'
VB = A.CONF / 'voicebox'
CACHE = A.CONF / 'cache_vb'
OUTV = A.CONF / 'out_vb'
PAUSE = dict(line=0.5, para=0.8, scene=2.0)
JOIN = dict(stop=0.28, mid=0.07)
PACE_COSY = dict(pause=dict(line=0.55, para=0.9, scene=1.8), join=dict(stop=0.4, mid=0.1),
                 narr_speed=1.08, tempo=1.0, title=1.2)
CARRIER = {'en': "That's all.", 'ko': '그게 전부다.', 'es': 'Eso es todo.'}
TRIES = [('plain', 7), ('plain', 11), ('carrier', 7), ('carrier', 11), ('plain', 23), ('carrier', 23), ('plain', 37)]
PASS = {'ko': 0.85, 'en': 0.82, 'es': 0.82}
SHORT = 7
FILTER = {'announcement': 'highpass=f=300,lowpass=f=3400,acompressor=threshold=0.1:ratio=3'}   # 스피커 소리(안)


# ── 낭독 글 ───────────────────────────────────────────
SINO = '영일이삼사오육칠팔구'


def sino(n):
    if n == 0:
        return '영'
    out = ''
    for unit, name in ((1000, '천'), (100, '백'), (10, '십'), (1, '')):
        d, n = divmod(n, unit)
        if d:
            out += ('' if d == 1 and name else SINO[d]) + name
    return out


NATIVE = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열한', '열두']


def hour(h):
    return (NATIVE[h] if 0 < h <= 12 else sino(h)) + ' 시'


def ko_digits(s):
    s = re.sub(r'(\d{1,2}):(\d{2})', lambda m: hour(int(m.group(1))) + ('' if m.group(2) == '00' else f' {sino(int(m.group(2)))} 분'), s)
    s = re.sub(r'(\d{1,2})\s*시(?!간|대|장|작|절|티|도|민)', lambda m: hour(int(m.group(1))), s)
    return re.sub(r'\d+', lambda m: sino(int(m.group(0))), s)


def en_words_say(n):
    E1, E10 = S.EN1, S.EN10
    if n < 20:
        return E1[n]
    if n < 100:
        t, u = divmod(n, 10)
        return E10[t] + ('-' + E1[u] if u else '')
    if 1100 <= n < 2100 and n % 100:          # 연도식
        r = n % 100
        return en_words_say(n // 100) + ' ' + (('oh ' + E1[r]) if r < 10 else en_words_say(r))
    if n < 1000:
        h, r = divmod(n, 100)
        return E1[h] + ' hundred' + (' ' + en_words_say(r) if r else '')
    if n < 10000:
        k, r = divmod(n, 1000)
        return E1[k] + ' thousand' + (' ' + en_words_say(r) if r else '')
    return str(n)


ORD = {'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth', 'eight': 'eighth', 'nine': 'ninth', 'twelve': 'twelfth'}


def ordinal(w):
    head, _, last = w.rpartition('-') if '-' in w else w.rpartition(' ')
    sep = '-' if '-' in w else ' '
    last = ORD.get(last) or (last[:-1] + 'ieth' if last.endswith('y') else last + 'th')
    return (head + sep if head else '') + last


def en_say(s):
    """영어 토막 숫자를 글로(엔진마다 다르게 읽지 않게)."""
    s = re.sub(r'\b(\d+)(st|nd|rd|th)\b', lambda m: ordinal(en_words_say(int(m.group(1)))), s)
    return re.sub(r'\b\d+\b', lambda m: en_words_say(int(m.group(0))), s)


def readings(ch):
    p = VB / 'readings.tsv'
    rows = [l.split('\t') for l in p.read_text().split('\n') if l and not l.startswith('#')] if p.exists() else []
    return [(r[1], r[2]) for r in rows if len(r) >= 3 and (r[0] == '*' or r[0] == str(ch))]


LAT = r"[A-Za-z0-9][A-Za-z0-9'’\-]*"
RUN = re.compile(rf"{LAT}(?:[ ,]+{LAT})*[.?!…:;]*")


def pieces(text):
    """낭독 글 → [(언어, 글)]. ⟦en:…⟧·⟦ko:…⟧·⟦es:…⟧ 표시는 그대로 따른다."""
    out = []
    for m in re.finditer(r'⟦(en|ko|es):([^⟧]*)⟧|([^⟦]+)', text):
        if m.group(1):
            out.append([m.group(1), m.group(2)])
            continue
        chunk = m.group(3)
        if not re.search('[가-힣]', chunk):
            out.append(['en', chunk])
            continue
        k = 0
        for r in RUN.finditer(chunk):
            if not re.search('[A-Za-z]', r.group(0)):     # 숫자만 있는 덩이(1993년의 1993)는 한국어로
                continue
            out.append(['ko', chunk[k:r.start()]])
            out.append(['en', r.group(0)])
            k = r.end()
        out.append(['ko', chunk[k:]])
    res = []
    for lang, t in out:
        if not re.search(r'\w', t):
            if res:
                res[-1][1] += t
            continue
        if res and res[-1][0] == lang:
            res[-1][1] += t
        else:
            res.append([lang, t])
    fixed = []
    for lang, t in res:
        t = re.sub(r'\s+', ' ', t).strip().strip('‘’“”\'"').strip()
        t = re.sub(r'^[,.;:·]+\s*', '', t)
        if lang == 'ko':
            t = ko_digits(t)
            m = re.match(r'(.*[.?!…’”])\s+([^.?!…]{1,15})$', t)
            if m and re.search(r'\w', m.group(2)):
                fixed += [(lang, m.group(1)), (lang, m.group(2))]
                continue
        elif lang == 'en':
            t = en_say(t)
        if re.search(r'\w', t):
            fixed.append((lang, t))
    return fixed


def spoken(seg, ch, tight=True):
    if seg['kind'] == 'title':
        n, en = re.match(r'(\d+)장\. (.*)$', seg['text']).groups()
        return [('ko', f'{sino(int(n))}{"" if tight else " "}장.'), ('en', re.sub(r'([?!])\.$', r'\1', en))]
    t = seg['text']
    for a, b in readings(ch):
        t = t.replace(a, b)
    if seg['kind'] == 'say' and seg['lang'] == 'en' and '⟦' not in t:
        return [('en', en_say(t))]
    return pieces(t)


# ── 엔진 ─────────────────────────────────────────────
def profiles():
    p = VB / 'profiles.json'
    return {k: v['profile_id'] for k, v in json.loads(p.read_text()).items()} if p.exists() else {}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return r.read() if path.startswith('/audio/') else json.loads(r.read() or 'null')


LAB = Path.home() / 'Developer' / 'tts-lab'
WORKERS = {'cosy': (LAB / 'CosyVoice' / '.venv' / 'bin' / 'python', 'cosy_worker.py'),
           'index': (LAB / 'mlx-indextts2' / '.venv' / 'bin' / 'python', 'index_worker.py')}
_procs = {}
EMO = [('happy', r'laugh|playful|cheer|delight|pleasant|happy|bright|excit|joke|teas|amused|smil'
                 r'|warm|friendly|pleased|proud|fond|eager|relieved|grateful|approv|easygoing|tender'),
       ('melancholic', r'sad|not fine|melanch|wistful|final|tired|lonely|nostalg|tear|moved|hurt|grief|sorrow|longing|bittersweet|holding back|sigh|rueful|lump'),
       ('surprised', r'surpris|curious|cutting in|astonish|amazed|shock|puzzled|impressed|wonder|confused|baffled'),
       ('angry', r'angry|annoy|irritat|snap|scold|furious|impatien'),
       ('afraid', r'afraid|nervous|anxious|worr|concern|scared|unsure|hesita|shy|sheepish|awkward|flustered'),
       ('calm', r'quiet|gentl|hush|shrug|unbother|casual|calm|slow|explain|teach|read|soft|kind|patient|brisk|purpose'
                r'|plain|low|dry|deadpan|neutral|serious|steady|polite|sincere|honest|simple|practical|routine'
                r'|businesslike|unhurried|thoughtful|careful|beginner|flat|matter|firm|gruff|recorded')]


def emotion_of(note, alpha=0.45):
    w = {k: len(re.findall(rx, note or '', re.I)) for k, rx in EMO}
    w = {k: v for k, v in w.items() if v}
    if not w:
        return None, 0.0
    n = sum(w.values())
    return {k: round(v / n, 2) for k, v in w.items()}, alpha


def ref_of(voice, short=False):
    d = VB / 'ref' / 'short' if short and (VB / 'ref' / 'short' / f'{voice}_01.wav').exists() else VB / 'ref'
    return str(d / f'{voice}_01.wav'), (d / f'{voice}_01.txt').read_text().strip()


def readj(p):
    while True:
        line = p.stdout.readline()
        if not line:
            return {}
        if line.startswith('{'):
            try:
                return json.loads(line)
            except ValueError:
                pass


def worker(eng):
    p = _procs.get(eng)
    if p is None or p.poll() is not None:
        py, script = WORKERS[eng]
        p = subprocess.Popen([str(py), str(Path(__file__).resolve().parent / 'engines' / script)], text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(LAB / f'{eng}_worker_en.log', 'a'))
        if readj(p).get('ready') is not True:
            raise RuntimeError(f'{eng} 작업자가 뜨지 않음(로그 {LAB}/{eng}_worker_en.log)')
        _procs[eng] = p
    return p


def chunks(text, limit=110):
    out, sents = [], []
    for sent in re.split(r'(?<=[.?!:…»])\s+', text.strip()):
        sents += re.split(r'(?<=[,;])\s+', sent) if len(sent) > limit else [sent]
    for sent in sents:
        if out and len(out[-1]) + 1 + len(sent) <= limit:
            out[-1] += ' ' + sent
        else:
            out.append(sent)
    return out


def eng_synth(pid, text, lang, seed):
    if pid.startswith('index|') and len(text) > 110 and len(chunks(text)) > 1:
        parts = [eng_synth(pid, t, lang, seed) for t in chunks(text)]
        if not all(parts):
            return b''
        return (b'\0\0' * int(A.RATE * 0.3)).join(A.trim(x) for x in parts)
    eng, voice, *rest = pid.split('|')
    ref, ref_text = ref_of(voice, short=eng == 'cosy')
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'o.wav'
        job = dict(voice=voice, text=text, ref=ref, ref_text=ref_text, seed=seed, out=str(out), lang=lang)
        if eng == 'cosy':
            job['instruct'] = rest[0] if rest else ''
        else:
            job['emotion'] = json.loads(rest[0]) if rest and rest[0] else None
            job['alpha'] = float(rest[1]) if len(rest) > 1 else 0.6
        p = worker(eng)
        p.stdin.write(json.dumps(job, ensure_ascii=False) + '\n'); p.stdin.flush()
        r = readj(p)
        if not r.get('ok') or not out.exists():
            print(f'  ! {eng} 실패: {r.get("err")}', file=sys.stderr)
            return b''
        return pcm_of(out)


def synth(pid, text, lang, seed):
    if '|' in pid:
        return eng_synth(pid, text, lang, seed)
    r = call('POST', '/generate', {'profile_id': pid, 'text': text, 'language': lang, 'seed': seed,
                                   'engine': 'qwen', 'model_size': '1.7B', 'normalize': True})
    gid = r['id']
    while r.get('status') not in ('completed', 'failed', 'error'):
        time.sleep(1)
        r = call('GET', f'/history/{gid}')
    if r.get('status') != 'completed':
        return b''
    raw = call('GET', f'/audio/{gid}')
    if len(raw) <= 100:
        return b''
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / 'in.wav', Path(d) / 'out.wav'
        src.write_bytes(raw)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-ac', '1', '-ar', str(A.RATE), str(dst)], check=True)
        return pcm_of(dst)


def pcm_of(path):
    with wave.open(str(path)) as w:
        return w.readframes(w.getnframes())


save = S.save
hear = S.hear


def norm(s, lang):
    if lang == 'ko':
        s = S.jamo(ko_digits(s))
    else:
        s = S.en_words(s)
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def score(text, heard, lang):
    a, b = norm(text, lang), norm(heard, lang)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def cut_carrier(pcm, lang):
    ws = hear(pcm, lang, words=True)
    n = len(CARRIER[lang].split())
    if len(ws) <= n:
        return b''
    lo, hi = ws[n - 1]['end'] - 0.06, ws[n]['start'] + 0.03
    a = array('h', pcm)
    fr = int(A.RATE * 0.01)
    best, at = None, int(hi * A.RATE)
    for k in range(int(lo * A.RATE), int(hi * A.RATE) - fr, fr // 2):
        e = sum(abs(x) for x in a[max(0, k):k + fr])
        if best is None or e < best:
            best, at = e, k
    a = a[at:]
    for k in range(min(len(a), int(A.RATE * 0.012))):
        a[k] = int(a[k] * k / (A.RATE * 0.012))
    return a.tobytes()


def expect(text, lang):
    return len(text) / A.CHARS_PER_SEC[lang]


def untail(pcm, lang):
    ws = hear(pcm, lang, words=True)
    if not ws:
        return pcm
    a = array('h', pcm)
    fr = int(A.RATE * 0.02)
    k = max(0, int((ws[-1]['end'] - 0.05) * A.RATE)) // fr * fr
    run = 0
    while k + fr <= len(a):
        run = run + 1 if max(map(abs, a[k:k + fr])) < 400 else 0
        if run * 0.02 >= 0.16:
            return a[:k + fr - int(A.RATE * 0.1)].tobytes()
        k += fr
    return pcm


def attempt(pid, voice, text, lang, mode, seed):
    key = hashlib.sha1(f'{pid}|{lang}|{seed}|{mode}|{text}'.encode()).hexdigest()[:16]
    wav, meta = CACHE / f'{key}.wav', CACHE / f'{key}.json'
    if meta.exists():
        m = json.loads(meta.read_text())
        m['score'] = round(score(text, m['heard'], lang), 3)
        m['key'] = key
        return (pcm_of(wav) if wav.exists() else b''), m
    pcm = synth(pid, (CARRIER[lang] + ' ' + text) if mode == 'carrier' else text, lang, seed)
    if pcm and mode == 'carrier':
        pcm = cut_carrier(pcm, lang)
    if pcm and '|' in pid:
        pcm = untail(pcm, lang)
    pcm = A.trim(pcm) if pcm else b''
    sec = len(pcm) / 2 / A.RATE
    heard = hear(pcm, lang) if sec >= 0.15 else ''
    m = dict(voice=voice, lang=lang, mode=mode, seed=seed, text=text, heard=heard, sec=round(sec, 2),
             score=round(score(text, heard, lang), 3), expect=round(expect(text, lang), 2), engine=pid.split('|')[0] if '|' in pid else 'voicebox')
    CACHE.mkdir(parents=True, exist_ok=True)
    if pcm:
        save(wav, pcm)
    meta.write_text(json.dumps(m, ensure_ascii=False))
    m['key'] = key
    return pcm, m


def ok(m):
    lim = PASS[m['lang']]
    if len(norm(m['text'], m['lang'])) <= 4:
        lim = min(lim, 0.74)
    e = max(m['expect'], 0.5)
    return m['score'] >= lim and e * 0.35 <= m['sec'] <= e * 2.6 + 0.6


def make(pid, voice, text, lang):
    tries = TRIES
    if len(norm(text, lang)) <= SHORT:
        tries = [t for t in TRIES if t[0] == 'carrier'] + [t for t in TRIES if t[0] == 'plain']
    best = None
    for mode, seed in tries:
        pcm, m = attempt(pid, voice, text, lang, mode, seed)
        m['tries'] = tries.index((mode, seed)) + 1
        if pcm and (best is None or m['score'] > best[1]['score']):
            best = (pcm, m)
        if pcm and ok(m):
            m['pass'] = True
            return pcm, m
    if best is None:
        raise RuntimeError(f'소리 없음: {voice} {text[:40]}')
    best[1]['pass'] = False
    return best


def fade(pcm, sec=0.012):
    a = array('h', pcm)
    n = min(len(a) // 2, int(A.RATE * sec))
    for k in range(n):
        a[k] = int(a[k] * k / n)
        a[-1 - k] = int(a[-1 - k] * k / n)
    return a.tobytes()


def ff(pcm, af):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'
        save(a, pcm)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(a), '-af', af, '-ar', str(A.RATE), '-ac', '1', str(b)], check=True)
        return pcm_of(b)


# ── 장 ──────────────────────────────────────────────
def spec(v, lang, s, eng_narr, eng_dlg, pid):
    """토막 하나 → attempt()에 넘길 pid 문자열."""
    narr = s['who'] == 'narr'
    eng = eng_narr if narr else eng_dlg
    if eng == 'voicebox' or (eng == 'index' and lang == 'ko'):
        key = 'uncle_ko' if (v == 'uncle' and lang == 'ko') else v
        if key not in pid:
            sys.exit(f'Voicebox 프로필 없음: {key}')
        return pid[key]
    if eng == 'cosy':
        return f"cosy|{v}|{'' if narr else (s.get('note') or '')}|short2"
    e, a = emotion_of(s.get('note'))
    return f"index|{v}|{json.dumps(e) if e else ''}|{a}"


# 샘플이 없는 배역의 임시 대체(11-14, 무료 하루 한도로 못 만듦). 샘플이 생기면 이 줄에서 뺀다.
SUB = {'customer': 'woman', 'staff': 'woman', 'announcement': 'kevin'}


def voice_for(s, lang):
    v = s['who']
    if not (VB / 'ref' / f'{v}_01.wav').exists() and v in SUB:
        v = SUB[v]
    if v == 'narr' and lang != 'ko':
        return 'jisu'          # 서술 기준 녹음은 한국어라 영어 토막은 같은 목소리의 영어 샘플로(그라시아 narr→yunha)
    return v


def build(ch, only=None, plan=False, tag='', eng_narr='cosy', eng_dlg='index'):
    segs = A.segments(ch)
    if only:
        segs = segs[:only]
    pid = profiles()
    if plan:
        for i, s in enumerate(segs, 1):
            print(f'{i:3d} {s["kind"]:7s} {s["who"]:>12s}  {("[" + s["note"] + "]") if s.get("note") else ""}')
            for lang, t in spoken(s, ch):
                v = voice_for(s, lang)
                eng = (eng_narr if s['who'] == 'narr' else eng_dlg)
                eng = 'voicebox' if eng == 'index' and lang == 'ko' else eng
                print(f'      {lang} {eng:8s} {v:12s} {t[:90]}')
        n = sum(len(spoken(s, ch)) for s in segs)
        print(f'{ch}장: 조각 {len(segs)}개, 토막 {n}개')
        need = sorted({voice_for(s, l) for s in segs for l, _ in spoken(s, ch)})
        miss = [v for v in need if not (VB / 'ref' / f'{v}_01.wav').exists()]
        print('필요한 기준 녹음:', ', '.join(need), '| 없음:', ', '.join(miss) or '없음')
        return
    cosy = eng_narr == 'cosy'
    pause, join = (PACE_COSY['pause'], PACE_COSY['join']) if cosy else (PAUSE, JOIN)
    pcm, tl, qa, scene, t0 = bytearray(), [], [], 1, time.time()
    for i, s in enumerate(segs, 1):
        parts, parts_text = [], []
        for j, (lang, text) in enumerate(spoken(s, ch, tight=cosy)):
            v = voice_for(s, lang)
            p, m = make(spec(v, lang, s, eng_narr, eng_dlg, pid), v, text, lang)
            if cosy and s['who'] == 'narr' and p:
                p = ff(p, f'atempo={PACE_COSY["narr_speed"]}')
            if s['who'] in FILTER and p:
                p = ff(p, FILTER[s['who']])
            qa.append(dict(seg=i, piece=j + 1, who=s['who'], **m))
            p = fade(A.level(p))
            if parts:
                gap = join['stop'] if re.search(r'[.?!…:]$', parts_text[-1]) else join['mid']
                parts.append(b'\0\0' * int(A.RATE * gap))
            parts.append(p)
            parts_text.append(text)
        start = len(pcm) / 2 / A.RATE
        pcm += b''.join(parts)
        tl.append(dict(start=round(start, 2), end=round(len(pcm) / 2 / A.RATE, 2), scene=scene, kind=s['kind'],
                       who=s['who'], text=s['text'], **({'gloss': s['gloss']} if s.get('gloss') else {})))
        if s['pause'] == 'scene' and s['kind'] != 'title':
            scene += 1
        nxt = segs[i] if i < len(segs) else None
        gap = pause.get(s['pause'], 0.5)
        if cosy and s['kind'] == 'title':
            gap = PACE_COSY['title']
        if s['kind'] in ('letter', 'address') or (nxt and nxt['kind'] in ('letter', 'address')):
            gap = max(gap, pause['para'])
        pcm += b'\0\0' * int(A.RATE * gap)
        bad = sum(1 for q in qa if not q['pass'])
        print(f'  {ch}장 {i}/{len(segs)}  미달 {bad}  {time.time() - t0:5.0f}초', flush=True)
    OUTV.mkdir(parents=True, exist_ok=True)
    name = f'ch{ch:02d}' + (f'_first{only}' if only else '') + tag
    (OUTV / f'{name}.timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    cols = ['seg', 'piece', 'who', 'voice', 'engine', 'lang', 'pass', 'score', 'sec', 'expect', 'mode', 'seed', 'tries', 'text', 'heard', 'key']
    (OUTV / f'{name}.qa.tsv').write_text('\t'.join(cols) + '\n' + ''.join(
        '\t'.join(str(q.get(c, '')).replace('\t', ' ') for c in cols) + '\n' for q in qa))
    wav, m4a = OUTV / f'{name}.wav', OUTV / f'{name}.m4a'
    save(wav, bytes(pcm))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-af', 'loudnorm=I=-19:TP=-4.0:LRA=11,alimiter=limit=0.6:level=disabled',
                    '-ar', '44100', '-c:a', 'aac', '-b:a', '128k', str(m4a)], check=True)
    wav.unlink()
    bad = [q for q in qa if not q['pass']]
    print(f'\n  {ch}장: {len(pcm) / 2 / A.RATE / 60:.1f}분, 토막 {len(qa)}개 중 미달 {len(bad)}개, '
          f'{time.time() - t0:.0f}초 → {m4a.relative_to(A.ROOT)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('chs', nargs='+', type=int)
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--only', type=int)
    ap.add_argument('--tag', default='')
    ap.add_argument('--engine-narr', default='cosy', choices=['voicebox', 'cosy'])
    ap.add_argument('--engine-dlg', default='index', choices=['voicebox', 'cosy', 'index'])
    a = ap.parse_args()
    for c in a.chs:
        build(c, a.only, a.plan, a.tag, a.engine_narr, a.engine_dlg)


if __name__ == '__main__':
    main()
