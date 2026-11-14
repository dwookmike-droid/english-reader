# 그라시아 audiobook.py에서 필요한 부분만 복사해 영어책용으로 고침(11-14), _kit 분리 때 합칠 것
"""Ready by Friday 오디오북 공용: 원고 → 낭독 조각, 말투 지시, Gemini 호출, 소리 다듬기.

- 서술(한국어)·장 제목·주소·메모: 지수 서술 목소리(narr)
- 대사 `@이름 —…`: 그 배역. 뜻 줄(` :: `)은 읽지 않는다. `{들리는 대로|원래 말}`은 왼쪽(들리는 대로)을 읽는다
- `@note`(오늘의 표현)는 읽지 않는다(Mike 결정 전 기본값)
"""
import base64, json, os, re, sys, time, urllib.error, urllib.request
from array import array
from pathlib import Path

CONF = Path(__file__).resolve().parent          # books/en-ready-by-friday/audiobook
ROOT = CONF.parent
SRC = ROOT / 'src'
CACHE = CONF / 'cache'
LEDGER = CACHE / 'ledger.tsv'
RATE = 24000
NARR_MAX = 700
CHARS_PER_SEC = dict(ko=6.5, en=14.0, es=14.0)
SAMPLE_MODEL = 'gemini-2.5-pro-preview-tts'      # 그라시아 BOOK_MODEL(11-10 Mike 선택)
USD_PER_M = {SAMPLE_MODEL: dict(out=20.0, inp=1.0), 'gemini-2.5-flash-preview-tts': dict(out=10.0, inp=0.5)}   # 유료 단가(무료 키면 실제 0)


def load_tsv(path, ncol):
    rows = []
    for line in path.read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        rows.append(line.split('\t')[:ncol])
    return rows


CAST = {k: dict(voice=v, lang=l) for k, v, l in load_tsv(CONF / 'cast.tsv', 3)}


def clean(s):
    """책 표기를 걷어 낸다: {들리는 대로|원래 말} → 들리는 대로."""
    s = re.sub(r'\{([^|}]+)\|[^}]*\}', r'\1', s)
    return s.replace('*', '').replace('_', '').strip()


def lang(s):
    return 'ko' if re.search('[가-힣]', s) else 'en'


def segments(ch):
    """장 하나를 낭독 조각 목록으로. 조각: dict(kind, who, text, pause)"""
    lines = (SRC / f'ch{ch:02d}.txt').read_text().split('\n')
    out, narr = [], []

    def add(kind, who, text, pause='para'):
        out.append(dict(kind=kind, who=who, text=text, pause=pause, lang=lang(text)))

    def flush():
        if narr:
            add('narr', 'narr', ' '.join(narr))
            narr.clear()

    i = 0
    notes = load_notes(ch)
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        if not s:
            continue
        if s.startswith('# '):
            n, en, _ = [x.strip() for x in s[2:].split('|')]
            add('title', 'narr', f'{n}장. {en}.', 'scene')
        elif s == '##':
            flush()
            if out:
                out[-1]['pause'] = 'scene'
        elif s in ('@letter', '@address', '@note'):
            flush()
            body = []
            while i < len(lines) and lines[i].strip() != '@end':
                body.append(lines[i].strip())
                i += 1
            i += 1
            block = '\n'.join(b for b in body if b)
            if s == '@note':
                continue
            # 여러 줄 블록은 한 줄로(줄바꿈을 그대로 두면 건너뛰고 읽는다, 그라시아 11-09)
            text = ' '.join(l if re.search(r'[.:,;!?…»]$', l) else l + '.' for l in clean(block).split('\n'))
            # 대문자 간판은 한 글자씩 읽힐 수 있어 첫 글자만 대문자로
            text = re.sub(r"\b[A-Z][A-Z’']+(?:\s+[A-Z][A-Z’'.,]+)*\b",
                          lambda m: ' '.join(w.capitalize() if len(re.sub(r'\W', '', w)) > 2 and '.' not in w.rstrip('.,') else w for w in m.group(0).split()), text)
            add('letter' if s == '@letter' else 'address', 'narr', text.replace(' · ', ', '))
        elif re.match(r'@\w+ ', s):
            flush()
            who, rest = s[1:].split(' ', 1)
            text = clean(rest.split(' :: ')[0]).lstrip('—').strip()
            add('say', who, text, 'line')
            if ' :: ' in rest:
                out[-1]['gloss'] = clean(rest.split(' :: ', 1)[1])
        else:
            t = clean(s)
            if narr and (sum(len(x) for x in narr) + len(t) > NARR_MAX
                         or any(t.startswith(clean(note_prefix(p))) for p, _ in notes)):
                flush()
            narr.append(t)
    flush()
    apply_notes(ch, out, notes)
    return out


def load_notes(ch):
    p = CONF / f'ch{ch:02d}.tsv'
    return load_tsv(p, 2) if p.exists() else []


def note_prefix(p):
    return p[7:] if p.startswith('@scene ') else p


def apply_notes(ch, segs, notes):
    hits = {}
    texts = {x['text'] for x in segs}
    for s in segs:
        for j, (prefix, note) in enumerate(notes):
            pf = clean(note_prefix(prefix))
            if (s['text'] == pf) if pf in texts else s['text'].startswith(pf):
                s['scene' if prefix.startswith('@scene ') else 'note'] = note
                hits[j] = hits.get(j, 0) + 1
    for j, (prefix, _) in enumerate(notes):
        if j not in hits:
            print(f'  ! {ch}장 지시를 붙일 조각을 못 찾음: {prefix}', file=sys.stderr)
    mood = scene = ''
    for s in segs:
        scene = s.get('scene', scene)
        if scene:
            s['scene'] = scene
        if s['kind'] in ('narr', 'letter', 'address') and s['who'] == 'narr':
            mood = s.get('note', mood)
            s['mood'] = mood
        if s['pause'] == 'scene':
            mood = scene = ''


# ── 소리 다듬기 ───────────────────────────────────────
def trim(pcm, head=0.05, tail=0.3, thr=150, fade=0.03):
    a = array('h', pcm)
    if not a:
        return pcm
    i = next((k for k, x in enumerate(a) if abs(x) > thr), 0)
    j = next((k for k in range(len(a) - 1, -1, -1) if abs(a[k]) > thr), len(a) - 1)
    a = a[max(0, i - int(RATE * head)):min(len(a), j + int(RATE * tail))]
    n = min(len(a), int(RATE * fade))
    for k in range(n):
        a[len(a) - n + k] = int(a[len(a) - n + k] * (n - k) / n)
    return a.tobytes()


def level(pcm, target=4100):
    """말소리 부분의 크기(RMS)를 맞춘다(약 -18 dBFS)."""
    a = array('h', pcm)
    loud = [x for x in a if abs(x) > 500]
    if not loud:
        return pcm
    rms = (sum(x * x for x in loud) / len(loud)) ** 0.5
    g = min(2.5, max(0.5, target / rms), 30000 / max(map(abs, a)))
    return array('h', (int(x * g) for x in a)).tobytes()


# ── Gemini ───────────────────────────────────────────
class DailyLimit(Exception):
    pass


def load_key():
    """audiobook/.env.local의 GEMINI_API_KEY(유료 키). 셸 기본 키(무료 등급)는 쓰지 않는다. 값은 출력하지 않는다."""
    p = CONF / '.env.local'
    if not p.exists():                     # 11-14 Mike: 무료 키(셸 기본 키와 같음)로 한도까지
        if os.environ.get('GEMINI_API_KEY'):
            return os.environ['GEMINI_API_KEY']
        sys.exit('audiobook/.env.local도 셸 GEMINI_API_KEY도 없음')
    for line in p.read_text().splitlines():
        if line.strip().startswith('GEMINI_API_KEY='):
            return line.split('=', 1)[1].strip().strip('"\'')
    sys.exit('audiobook/.env.local에 GEMINI_API_KEY 줄이 없음')


def spent():
    if not LEDGER.exists():
        return 0.0
    return sum(float(l.split('\t')[3]) for l in LEDGER.read_text().splitlines()[1:] if l.count('\t') >= 4)


def log(in_tok, out_tok, usd, what):
    CACHE.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with open(LEDGER, 'a') as f:
        if new:
            f.write('time\tin_tok\tout_tok\tusd\twhat\n')
        f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")}\t{in_tok}\t{out_tok}\t{usd:.6f}\t{what}\n')


def post(url, body, headers):
    req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json', **headers})
    for n in range(6):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:4000]
            if e.code == 429:               # 11-14: 한도 오류는 기다리지 않고 멈춘다
                q = re.findall(r'"quotaId":\s*"([^"]+)"', msg) or re.findall(r'quota[^.,]*', msg)
                raise DailyLimit('429 한도: ' + ', '.join(dict.fromkeys(q)) if q else '429 한도(종류 미상)')
            if e.code in (429, 500, 502, 503, 504) and n < 5:
                time.sleep(20 * (n + 1)); continue
            raise RuntimeError(f'HTTP {e.code}: {msg}')
        except (urllib.error.URLError, TimeoutError):
            if n == 5:
                raise
            time.sleep(10)


def gemini(prompt, voice, what, model=SAMPLE_MODEL):
    body = {'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {'responseModalities': ['AUDIO'],
                                 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}
    r = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', body,
             {'x-goog-api-key': load_key()})
    u = r.get('usageMetadata', {})
    out_tok, in_tok = u.get('candidatesTokenCount', 0), u.get('promptTokenCount', 0)
    rate = USD_PER_M[model]
    usd = out_tok / 1e6 * rate['out'] + in_tok / 1e6 * rate['inp']
    log(in_tok, out_tok, usd, what)
    try:
        return base64.b64decode(r['candidates'][0]['content']['parts'][0]['inlineData']['data'])
    except (KeyError, IndexError):
        raise RuntimeError(f'오디오 없음({r.get("candidates", [{}])[0].get("finishReason")})')
