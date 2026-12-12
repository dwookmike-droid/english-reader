"""장 음성을 Voicebox(로컬 Qwen3-TTS 복제)로 만들고 받아쓰기로 검수한다(AUDIOBOOK.md 0절).

  python3 audiobook/voicebox_book.py 1 --plan          # 생성 없이 조각·낭독 글·언어만
  python3 audiobook/voicebox_book.py 1 --only 12       # 앞 12조각만(시험)
  python3 audiobook/voicebox_book.py 1 2 3             # 장 전체

- 11-11 Mike: "오디오북 1-30은 전부 보이스박스에서 한다", "1-3장을 배포가능한 수준까지 반복해서 테스트 생성 검수".
- 원고 조각은 audiobook.py segments(). 조각 하나를 언어별 '토막'으로 나눈다: 한국어 서술 속 스페인어 낱말은
  같은 목소리로 스페인어로 따로 만들어 잇는다(한국어로 읽히면 '쾌리다'가 된다, 11-11 시험).
- 읽기 고침: voicebox/readings.tsv(글자 이름 h·ll, 숫자 등). 한국어 토막의 숫자는 한자어 수로 바꾼다.
- 장 제목은 "일 장." + 스페인어 제목으로 나눈다("1장. Hola."가 "한 장 콜라"로 읽혔다).
- 짧은 글("Hola.", "¿Agua?")은 Qwen이 빈 소리를 낸다. 앞에 짧은 문장(CARRIER)을 붙여 만든 뒤
  받아쓰기 낱말 시각으로 그 부분을 잘라 낸다.
- 검수: 토막마다 로컬 Whisper(turbo)로 받아써 낭독 글과 비교(일치율)하고 길이를 본다. 기준 미달이면
  시드·방식을 바꿔 다시 만들고, 끝까지 미달이면 가장 나은 것을 쓰고 보고서에 남긴다.
- 캐시: cache_vb/(토막·시드·방식별 wav와 검수 결과 json). 출력: out_vb/chNN.m4a, .timeline.json, .qa.tsv.
- 생성은 Mike 승인 뒤에 한다(로컬이라 비용은 없다).
"""
import argparse
import os
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.request
import wave
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import audiobook as A  # noqa: E402

API = 'http://localhost:17493'
VB = A.CONF / 'voicebox'
CACHE = A.CONF / 'cache_vb'
OUTV = A.CONF / 'out_vb'
ALIAS = {'mama': 'madre', 'megafonia': 'taquillera'}
CROWD = {'vecinos': ['montse', 'jaume', 'pau', 'senyora'], 'todos': ['vale', 'pau', 'sofia', 'luca']}
PAUSE = dict(line=0.5, para=0.8, scene=2.0)
JOIN = dict(stop=0.28, mid=0.07)          # 토막 사이 쉼: 문장 끝 / 문장 가운데
# --pace: 낭독 호흡(11-12 Mike "너무 다급하게 느껴진다"). 서술이 8.1자/초로 샘플(6.5자/초)보다 25% 빨랐다.
PACE = dict(pause=dict(line=0.75, para=1.15, scene=2.6), join=dict(stop=0.5, mid=0.1),
            breath=(0.15, 0.25), tempo=0.95)   # 토막 속 0.15초 넘는 쉼에 0.25초를 더한다. 장 전체 속도 0.95
# CosyVoice 서술용(11-13 Mike "1장 엄청 느리다"): 낱말 속 발음이 5.17자/초로 원래 Gemini(5.88)보다 12% 느렸다.
# 서술 토막만 1.08배, 장 전체 속도는 그대로, 쉼은 줄인다. 제목 뒤 쉼은 따로.
PACE_COSY = dict(pause=dict(line=0.55, para=0.9, scene=1.8), join=dict(stop=0.4, mid=0.1),
                 narr_speed=1.08, tempo=1.0, title=1.2)
CARRIER = {'es': 'Eso es todo.', 'ko': '그게 전부다.'}
TRIES = [('plain', 7), ('plain', 11), ('carrier', 7), ('carrier', 11), ('plain', 23), ('carrier', 23), ('plain', 37)]
PASS = {'ko': 0.85, 'es': 0.82}          # ko는 자모 단위 비교
SHORT = 7                                  # 글자(공백·부호 빼고) 이 이하는 처음부터 carrier
CATALAN = re.compile(r"[àèòï·]|\b(adéu|bon dia|gràcies|carrer|plaça|tancat|serralleria|si us plau"
                     r"|rrellot\w*|rreyud\w*|rreyód\w*|grásia|akét|egsístesh|tumáket|munchuík|paralél|póble|plása|gótic|tancát|vacánses|serrallería|reyoy\w*|reyóy\w*|bon día)\b", re.I)   # 소리 표기도(readings.tsv)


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
    s = re.sub(r'(?<!\d)10월', '시월', s); s = re.sub(r'(?<!\d)6월', '유월', s)   # 11-14: 십월→시월
    # 시각은 고유어로: '10:00'이 '십:영', '9시'가 '구시'로 읽혔다(11-13 4–30장 점검)
    s = re.sub(r'(\d{1,2}):(\d{2})', lambda m: hour(int(m.group(1))) + ('' if m.group(2) == '00' else f' {sino(int(m.group(2)))} 분'), s)
    s = re.sub(r'(\d{1,2})\s*시(?!간|대|장|작|절|티|도|민)', lambda m: hour(int(m.group(1))), s)
    # 12-02 Mike: 연도는 '천구백 칠십팔년'처럼 백 자리 뒤에서 띄어 읽는다(전 장)
    def year(m):
        n = int(m.group(1)); hi, lo = n // 100 * 100, n % 100
        return sino(hi) + (' ' + sino(lo) if lo else '')
    s = re.sub(r'(?<!\d)(\d{4})(?=년)', year, s)
    s = re.sub(r'\d+', lambda m: sino(int(m.group(0))), s)
    # 12-05 Mike: 기간 뒤의 '동안'은 된소리로 붙여 읽는다(일 분 동안 → 일 분똥안). '하는 동안', '한동안', '오랫동안'은 그대로
    return re.sub(r'(년|분|시간|달|주|주일|해|이틀|사흘|며칠|참|깐) 동안', r'\1똥안', s)


def readings(ch):
    p = VB / 'readings.tsv'
    rows = [l.split('\t') for l in p.read_text().split('\n') if l and not l.startswith('#')] if p.exists() else []
    return [(a, b) for c, a, b in rows if c == '*' or int(c) == ch]


LAT = r"[¿¡]?[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’·\-]*"
RUN = re.compile(rf"{LAT}(?:[ ,]+{LAT})*[.?!…:;]*")


KO_GLUE = [('였', '이었'), ('라고', '이라고'), ('란', '이란'), ('라는', '이라는'), ('랑', '이랑'), ('라서', '이라서')]


HANGUL = False   # --hangul(11-17 Mike): v4 그대로에 조사 붙은 낱말 한글 표기만 켠다
MERGE = False    # --merge(12-05): 스페인어 낱말 앞 짧은 우리말 꼬리를 따로 떼지 않는다(톤이 3반음씩 떨어지던 토막, 1–10장 측정)
SCRIPT = False   # --script(11-18 Mike 승인): 서술 조각 글을 voicebox/script/chNN_ko.tsv(음성용 대본, 한글 표기판)에서 읽는다
V5 = False   # --v5(11-16 3장 시험): 조사 붙은 낱말 한글 표기·윤하 스페인어 한국어 기준 녹음·쉼 줄임·꼬리 검사


def hangul_es():
    f = VB / 'hangul_es.tsv'
    if not f.exists():
        return {}
    return dict(l.split('\t')[:2] for l in f.read_text().splitlines() if l.strip() and not l.startswith('#'))


def glue_ko(t, after_es):
    """스페인어 낱말에 바로 붙은 한국어 서술격·인용 조사(vale였다, eso라고)는 엔진이 머리에 'ㅎ'·'ㅌ'를 붙여
    '허였다·토'처럼 읽었다(11-14 Mike '토 보스 허였다'). TTS 글만 '이었다·이라고'로 바꾼다. 자막·원고는 그대로."""
    if after_es and t and not t[0].isspace():
        for a, b in KO_GLUE:
            if t.startswith(a):
                return b + t[len(a):]
    return t


def pieces(text):
    """낭독 글 → [(언어, 글)]. ⟦es:…⟧·⟦ko:…⟧ 표시는 그대로 따른다."""
    out = []
    for m in re.finditer(r'⟦(es|ko):([^⟧]*)⟧|([^⟦]+)', text):
        if m.group(1):
            out.append([m.group(1), m.group(2)])
            continue
        chunk = m.group(3)
        if not re.search('[가-힣]', chunk):
            out.append(['es', chunk])
            continue
        k, han, HAN = 0, False, (hangul_es() if (V5 or HANGUL) else {})
        for r in RUN.finditer(chunk):
            out.append(['ko', glue_ko(chunk[k:r.start()], k > 0 and not han)])
            w = r.group(0)
            h = HAN.get(w.strip().rstrip('.,;:')) if re.match(r"[’”'\"]?[가-힣]", chunk[r.end():]) else None
            if h:                                  # --v5: 'yave를' → '야베를'을 한국어 토막으로(조사는 원고 그대로)
                out.append(['ko', h])
            else:
                out.append(['es', w])
            han = bool(h)
            k = r.end()
        out.append(['ko', glue_ko(chunk[k:], k > 0 and not han)])
    res = []
    for lang, t in out:                    # 글자 없는 토막(따옴표·쉼표)은 앞 토막에 붙인다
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
        t = re.sub(r'\s+', ' ', t).strip().strip('‘’“”\'"«»()').strip()
        t = re.sub(r'^[,.;:·]+\s*', '', t)
        if lang == 'ko':
            t = ko_digits(t)
            # 문장이 끝난 뒤 스페인어 낱말 앞에 남은 짧은 꼬리("고맙습니다. 앱은")는 Qwen이 빼먹는다(11-11).
            # 꼬리를 따로 떼어 짧은 글 방식(carrier)으로 만든다.
            m = re.match(r'(.*[.?!…’”])\s+([^.?!…]{3,15})$', t)   # 2자 이하 꼬리는 떼면 더 어색(11-14)
            if m and re.search(r'\w', m.group(2)) and not V5 and not MERGE:      # CosyVoice는 꼬리를 빼먹지 않는다. 떼면 억양이 끊긴다(11-16)
                fixed += [(lang, m.group(1)), (lang, m.group(2))]
                continue
        if re.search(r'\w', t):
            fixed.append((lang, t))
    return fixed


def script_ko(ch):
    """음성용 대본(조각 번호 → 엔진에 넣을 글). 파일이 없는 장은 {} → 지금 방식 그대로."""
    f = VB / 'script' / f'ch{ch:02d}_ko.tsv'
    if not f.exists():
        return {}
    return {int(a): b for a, b in (l.split('\t', 1) for l in f.read_text().splitlines() if l.strip() and not l.startswith('#'))}


def spoken(seg, ch, tight=False):
    if SCRIPT and seg['who'] == 'narr' and seg['kind'] != 'title' and seg.get('_n') in script_ko(ch):
        # 12-05 "다" 방식: ⟦es:…⟧는 따로 세운 스페인어 토막, 나머지는 한국어 토막(‖에서 나눔). 짧은 꼬리는 떼지 않는다
        res = []
        for x in script_ko(ch)[seg['_n']].split('‖'):
            for m in re.finditer(r'⟦es:([^⟧]*)⟧|([^⟦]+)', re.sub(r'\s+', ' ', x)):
                t = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
                if not re.search(r'\w', t):
                    continue
                if m.group(1) is not None:
                    res.append(('es', t))
                    continue
                if '¦' in t:                      # ¦ = 쉼은 그대로, 토막만 끊는다(지금 방식과 같게)
                    res.extend(('ko', ko_digits(q.strip())) for q in t.split('¦')[:-1] if re.search(r'\w', q))
                    t = t.split('¦')[-1]
                ps = t.split('⏸')               # ⏸ = 1초 쉼: 토막을 끊고 표시를 앞 토막 끝에 남긴다(아래 지금 방식과 같게)
                for k, pt in enumerate(ps):
                    if re.search(r'\w', pt):
                        res.append(('ko', ko_digits(pt.strip()) + ('⏸' if k < len(ps) - 1 else '')))
                    elif k < len(ps) - 1 and res and not res[-1][1].endswith('⏸'):   # 토막 첫머리 ⏸ → 앞 토막(스페인어여도) 뒤 쉼
                        res[-1] = (res[-1][0], res[-1][1] + '⏸')
        return res
    if seg['kind'] == 'title':
        n, es = re.match(r'(\d+)장\. (.*)$', seg['text']).groups()
        es = re.sub(r'([?!])\.$', r'\1', es)
        # CosyVoice는 '일 장.'을 '이이일~ 장'으로 늘인다(1.2초). 붙여 쓰면 0.7초(11-13 Mike)
        return [('ko', f'{sino(int(n))}{"" if tight else " "}장.'), ('es', es)]
    t = seg['text']
    for a, b in readings(ch):
        t = t.replace(a, b)
    out = pieces(t)
    if True:                               # 스페인어 숫자는 글로 풀어 엔진마다 다르게 읽지 않게(11-13). 11-14 Mike: 1–3장도 같게
        def es_words(x):
            x = re.sub(r'(\d{1,2}):(\d{2})', lambda m: es_num(int(m.group(1))) + ('' if m.group(2) == '00' else ' y ' + es_num(int(m.group(2)))), x)
            return re.sub(r'\d+', lambda m: es_num(int(m.group(0))), x)
        out = [(l, es_words(x) if l == 'es' else x) for l, x in out]
    if any('¦' in x for _, x in out):     # 11-24: ¦ = 쉼은 그대로 두고 토막만 끊는다(말끝이 깎이지 않게, 5장 '돌렸다')
        out = [(l, pt.strip()) for l, x in out for pt in x.split('¦') if pt.strip()]
    if any('⏸' in x for _, x in out):     # 11-24 Mike: 낱말 설명과 설명 사이 1초 쉼. 읽기 표의 ⏸에서 토막을 끊고 표시를 앞 토막 끝에 남긴다
        o2 = []
        for l, x in out:
            ps = x.split('⏸')
            for k, pt in enumerate(ps):
                if pt.strip():
                    o2.append((l, pt.strip() + ('⏸' if k < len(ps) - 1 else '')))
                elif k > 0 and o2 and not o2[-1][1].endswith('⏸'):
                    o2[-1] = (o2[-1][0], o2[-1][1] + '⏸')
        out = o2
    if V5 and seg['who'] == 'yunha':       # 한국어 기준 녹음은 'Yunha'를 '융가'로 읽는다. Yunja → '윤하'(11-16 후보 시험)
        out = [(l, x.replace('Yunha', 'Yunja') if l == 'es' else x) for l, x in out]
    return out


# ── Voicebox ─────────────────────────────────────────
def profiles():
    return {k: v['profile_id'] for k, v in json.loads((VB / 'profiles.json').read_text()).items()}


def voices_of(seg):
    w = seg['who']
    return CROWD.get(w) or [ALIAS.get(w, w)]


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return r.read() if path.startswith('/audio/') else json.loads(r.read() or 'null')


# ── 다른 엔진(11-13 시험): CosyVoice 3, IndexTTS-2.5. pid가 'cosy|목소리|지시' / 'index|목소리|감정json|세기'면 작업자로 보낸다
LAB = Path.home() / 'Developer' / 'tts-lab'
WORKERS = {'cosy': (LAB / 'CosyVoice' / '.venv' / 'bin' / 'python', 'cosy_worker.py'),
           'index': (LAB / 'mlx-indextts2' / '.venv' / 'bin' / 'python', 'index_worker.py')}
_procs = {}
# 11-14 전수조사로 다시 씀: 낱말 경계(\b)로 겹침 막기(explain→plain, slow→low, already→read, finally→final),
# 부정어 지우기(not angry→angry 막기), 'beginner'는 감정이 아니라 빼기, 무표정 농담(deadpan)이면 happy 빼기.
# 1–30장 모두 같은 규칙(전 장을 다시 만든다).
EMO = [('happy', r'\b(laugh|playful|cheer|delight|pleasant|happy|bright|excit|teas|amused|smil|warm|friendly|pleased|proud|fond'
                 r'|eager|relie[fv]|grateful|approv|easygoing|tender|hope|affection|caring|joke)\w*'),
       ('melancholic', r'\b(sad|melanch|wistful|final\b|tired|lonely|nostalg|tear|moved|hurt|grief|sorrow|longing|bittersweet'
                       r'|holding back|sigh|regret|overwhelm|unsteady|breaking|wet eyes|rueful|distant)\w*'),
       ('surprised', r'\b(surpris|curious|cutting in|astonish|amazed|shock|puzzled|impressed|wonder|stunned|shaken|realiz|confused)\w*'),
       ('angry', r'\b(angry|annoy|irritat|snap|scold|furious|impatien|shout|raising .{0,10}voice|upset|protest|defensive|bitter|accus)\w*'),
       ('afraid', r'\b(afraid|nervous|anxious|worr|concern|scared|unsure|hesita|shy|sheepish|awkward|frighten|alarm|panic|plead'
                  r'|vulnerable|startl|fluster|embarrass|urgent)\w*'),
       ('calm', r'\b(quiet|gentl|hush|shrug|unbother|casual|calm|slow|explain|teach|read\b|reading|soft|kind|patient|brisk|purpose'
                r'|plain|low|dry|deadpan|neutral|serious|steady|polite|sincere|honest|simple|practical|routine|businesslike'
                r'|unhurried|thoughtful|careful|flat|matter|curt)\w*')]
EMO_WIDE = {}                                   # 예전 4장 이후 확장 목록은 위로 합침
NEG = re.compile(r"\b(not|no|never|unaware of|without)\s+((?:her|his|their|the|a|any)\s+)?(\w+)", re.I)


def emotion_of(note, alpha=0.45, wide=True):
    """대본 지시(영어) → IndexTTS 감정 비율. 세게 걸면 널뛰므로 기본 세기 0.45."""
    note = NEG.sub(' ', note or '')
    w = {k: len(re.findall(rx, note, re.I)) for k, rx in EMO}
    if re.search(r'deadpan|straight face', note, re.I):
        w['happy'] = 0
    w = {k: v for k, v in w.items() if v}
    if not w:
        return None, 0.0
    n = sum(w.values())
    return {k: round(v / n, 2) for k, v in w.items()}, alpha


def ref_of(voice, short=False, idx=False):
    """기준 녹음. short: 10초 안팎(voicebox/ref/short) — CosyVoice는 27초 기준이면 2–5배 느리다.
    idx: IndexTTS용 15초 안쪽 판(voicebox/ref/idx). IndexTTS는 앞 15초만 쓴다(11-14 전수조사).
    short가 없으면 idx 판을 쓴다(cosy가 한국어 대사도 읽게 됨)."""
    base = {'narr1': 'narr'}.get(voice, voice)
    r = VB / 'ref'
    for d, use in ((r / 'short', short), (r / 'idx', short or idx)):
        if use and (d / f'{base}_01.wav').exists():
            return str(d / f'{base}_01.wav'), (d / f'{base}_01.txt').read_text().strip()
    return str(r / f'{base}_01.wav'), (r / f'{base}_01.txt').read_text().strip()


_refsig = {}


def refsig(pid):
    """캐시 키에 넣을 기준 녹음 지문. 기준 녹음을 바꾸면 옛 캐시를 쓰지 않는다(11-14)."""
    if '|' not in pid:
        return ''
    eng, voice = pid.split('|')[:2]
    k = (eng, voice)
    if k not in _refsig:
        wav, txt = ref_of(voice, short=eng == 'cosy', idx=eng == 'index')
        _refsig[k] = hashlib.md5(Path(wav).read_bytes() + txt.encode()).hexdigest()[:8]
    return '|r' + _refsig[k]


def readj(p, timeout=600):
    """작업자 표준출력에서 JSON 한 줄(라이브러리 로그 줄은 건너뛴다). timeout초 안에 답이 없으면 {}(11-14)."""
    import select
    end = time.time() + timeout
    while True:
        left = end - time.time()
        if left <= 0 or not select.select([p.stdout], [], [], left)[0]:
            return {}
        line = p.stdout.readline()
        if not line:
            return {}
        if line.startswith('{'):
            try:
                return json.loads(line)
            except ValueError:
                pass


_lock = None
_jobs = {}


def gen_lock():
    """엔진 작업자를 쓰는 프로세스는 한 번에 하나만(11-14: 두 파이프라인이 겹쳐 116 GB → 맥 멈춤).
    다른 프로세스가 쓰고 있으면 끝날 때까지 기다린다."""
    global _lock
    if _lock is None:
        import fcntl
        _lock = open(LAB / 'gen.lock', 'w')
        try:
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('  다른 생성 작업이 끝나기를 기다립니다(tts-lab/gen.lock)', file=sys.stderr, flush=True)
            fcntl.flock(_lock, fcntl.LOCK_EX)


def rss_gb(pid):
    """작업자 실제 메모리(GB). ps의 rss는 MPS·MLX 통합 메모리를 거의 못 잡아(1.5 GB vs 실제 9.8 GB) footprint를 쓴다(11-14)."""
    out = subprocess.run(['footprint', str(pid)], capture_output=True, text=True).stdout
    m = re.search(r'phys_footprint:\s*([\d.]+)\s*(KB|MB|GB)', out)
    if not m:
        out = subprocess.run(['ps', '-o', 'rss=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
        return int(out) / 1048576 if out else 0.0
    return float(m.group(1)) / {'KB': 1048576, 'MB': 1024, 'GB': 1}[m.group(2)]


def worker(eng):
    gen_lock()
    p = _procs.get(eng)
    _jobs[eng] = _jobs.get(eng, 0) + 1
    if p is not None and p.poll() is None and (_jobs[eng] > 60 or rss_gb(p.pid) > 14):
        p.terminate()                                # 작업자가 불어나면 새로 띄운다(11-14)
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait()
        _jobs[eng] = 1
    if p is None or p.poll() is not None:
        py, script = WORKERS[eng]
        p = subprocess.Popen([str(py), str(Path(__file__).resolve().parent / 'engines' / script)], text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(LAB / f'{eng}_worker.log', 'a'))
        if readj(p).get('ready') is not True:
            raise RuntimeError(f'{eng} 작업자가 뜨지 않음(로그 {LAB}/{eng}_worker.log)')
        _procs[eng] = p
    return p


def chunks(text, limit=110):
    """긴 글을 문장 끝에서 limit자 안쪽 덩이로. IndexTTS는 몬세 편지(200자)에서 거의 무음을 냈다(11-13)."""
    out = []
    sents = []
    for sent in re.split(r'(?<=[.?!:…»])\s+', text.strip()):
        # 한 문장이 limit보다 길면 쉼표에서 더 나눈다. 못 나누면 그대로(24장에서 무한 반복으로 멈췄다, 11-14)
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
        gap = b'\0\0' * int(A.RATE * 0.3)
        return gap.join(A.trim(x) for x in parts)
    eng, voice, *rest = pid.split('|')
    ref, ref_text = ref_of(voice, short=eng == 'cosy', idx=eng == 'index')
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
        r = readj(p, timeout=180 + 2 * len(text))
        if not r:                                   # 멈춘 작업자는 버리고 다음에 새로 띄운다
            p.kill(); _procs.pop(eng, None)
        if not r.get('ok') or not out.exists():
            print(f'  ! {eng} 실패: {r.get("err")}', file=sys.stderr)
            return b''
        return pcm_of(out)


def synth(pid, text, lang, seed):
    """Voicebox 한 번 → 24 kHz 모노 pcm(빈 소리면 b'')."""
    if '|' in pid:
        return eng_synth(pid, text, lang, seed)
    r = call('POST', '/generate', {'profile_id': pid, 'text': text, 'language': lang, 'seed': seed,
                                   'engine': 'qwen', 'model_size': '1.7B', 'normalize': True})
    gid = r['id']
    while r.get('status') not in ('completed', 'failed', 'error'):
        time.sleep(1)
        r = call('GET', f'/history/{gid}')        # /generate/{id}/status는 SSE 스트림이라 history로 본다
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


def save(path, pcm):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(A.RATE); w.writeframes(pcm)


# ── 받아쓰기 ─────────────────────────────────────────
_W = None


def whisper_model():
    global _W
    if _W is None:
        import warnings
        warnings.filterwarnings('ignore')
        import whisper
        _W = whisper.load_model('turbo')
    return _W


def hear(pcm, lang, words=False):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'h.wav'
        save(p, pcm)
        r = whisper_model().transcribe(str(p), language=lang, fp16=False, word_timestamps=words,
                                       condition_on_previous_text=False)
    if words:
        return [w for s in r['segments'] for w in s.get('words', [])]
    return r['text'].strip()


ES1 = 'cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte'.split()
ES10 = {3: 'treinta', 4: 'cuarenta', 5: 'cincuenta', 6: 'sesenta', 7: 'setenta', 8: 'ochenta', 9: 'noventa'}
ES100 = {1: 'ciento', 2: 'doscientos', 3: 'trescientos', 4: 'cuatrocientos', 5: 'quinientos', 6: 'seiscientos',
         7: 'setecientos', 8: 'ochocientos', 9: 'novecientos'}


def es_num(n):
    """받아쓰기가 숫자로 적은 것을 글로(0–999). 'tres'를 '3'으로 적어 미달이 났다(11-12)."""
    if n <= 20:
        return ES1[n]
    if n < 30:
        return 'veinti' + ES1[n - 20]
    if n < 100:
        t, u = divmod(n, 10)
        return ES10[t] + (' y ' + ES1[u] if u else '')
    if n < 1000:
        h, r = divmod(n, 100)
        return ('cien' if n == 100 else ES100[h]) + (' ' + es_num(r) if r else '')
    if n < 10000:                          # 연도(1978 → mil novecientos setenta y ocho)
        k, r = divmod(n, 1000)
        return ('mil' if k == 1 else es_num(k) + ' mil') + (' ' + es_num(r) if r else '')
    return str(n)


def jamo(s):
    """한글을 자모로 풀고, 소리가 같은 모음(ㅐ/ㅔ, ㅒ/ㅖ, ㅙ/ㅚ/ㅞ)을 하나로. '내'와 '네'는 받아쓰기로 못 가른다."""
    V = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
    same = {'ㅐ': 'ㅔ', 'ㅒ': 'ㅖ', 'ㅙ': 'ㅞ', 'ㅚ': 'ㅞ'}
    out = []
    for c in s:
        k = ord(c) - 0xAC00
        if 0 <= k < 11172:
            v = V[k % 588 // 28]
            out += [chr(0x1100 + k // 588), same.get(v, v)] + ([chr(0x11A7 + k % 28)] if k % 28 else [])
        else:
            out.append(c)
    return ''.join(out)


def norm(s, lang):
    if lang == 'ko':
        s = re.sub(r'(\d)\s*kg\b', r'\1킬로', s)          # Whisper는 '이백 그램'을 '200g'으로 적는다
        s = re.sub(r'(\d)\s*g\b', r'\1그램', s)
        s = re.sub(r'\b([1-9])\s*(개|명|살|마리|시간|번)', lambda m:
                   ['한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉'][int(m.group(1)) - 1] + ' ' + m.group(2), s)
        s = jamo(ko_digits(s))
    else:
        s = re.sub(r'\d+', lambda m: es_num(int(m.group(0))), s)
        s = s.lower().replace('ll', 'y')                       # 소리 표기 yave ↔ 받아쓰기 llave(11-14)
        s = re.sub(r'\b(eme|m)\b', 'eme', s)
        s = re.sub(r'\b(ese|s)\b', 'ese', s)
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def score(text, heard, lang):
    a, b = norm(text, lang), norm(heard, lang)
    # --script: 문단 한 토막(자모 200자 넘음)은 autojunk가 거의 맞게 들린 글도 0.64로 깎는다(11-17 샘플). 끈다
    return difflib.SequenceMatcher(None, a, b, autojunk=not SCRIPT).ratio() if a and b else 0.0


def cut_carrier(pcm, lang):
    """carrier 문장 뒤의 진짜 글만 남긴다. 못 자르면 b''."""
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
    for k in range(min(len(a), int(A.RATE * 0.012))):     # 자른 자리 딸깍 소리 방지
        a[k] = int(a[k] * k / (A.RATE * 0.012))
    return a.tobytes()


# ── 토막 하나 만들기 + 검수 ────────────────────────────
def expect(text, lang):
    return len(text) / A.CHARS_PER_SEC[lang]


def untail(pcm, lang):
    """마지막 낱말 뒤 쉼 다음에 붙는 소리를 잘라낸다. IndexTTS가 끝에 짧은 잡음 덩어리를 붙였다(11-13)."""
    ws = hear(pcm, lang, words=True)
    if not ws:
        return pcm
    a = array('h', pcm)
    fr = int(A.RATE * 0.02)
    thr = max(150, int(max(map(abs, a)) * 0.03))   # 절대값 400 대신 최대값의 3%(여린 끝자음 보호)
    k = max(0, int((ws[-1]['end'] - 0.05) * A.RATE)) // fr * fr
    run = 0
    while k + fr <= len(a):
        run = run + 1 if max(map(abs, a[k:k + fr])) < thr else 0
        if run * 0.02 >= 0.16:                   # 0.16초 조용하면 말이 끝난 것
            cut = k + fr - int(A.RATE * 0.16) + int(A.RATE * 0.15)
            if len(a) - cut > A.RATE * 1.0:      # 1초 넘게 잘라야 하면 Whisper가 끝을 놓친 것 → 자르지 않음
                return pcm
            return a[:cut].tobytes()
        k += fr
    return pcm


def drop_tail_bursts(pcm):
    """말이 끝나고 0.3초 넘게 쉰 뒤 붙는 짧은(0.35초 미만)·작은 소리 덩어리를 뗀다. Whisper에 기대지 않는다.
    11-14: 2장 Vale '¿Y vos?' 뒤 1초 쉼 + 0.15초 잡음이 untail의 1초 상한에 걸려 남았다."""
    a = array('h', pcm)
    fr = int(A.RATE * 0.01)
    lv = [max(map(abs, a[i:i + fr]), default=0) for i in range(0, len(a) - fr + 1, fr)]
    if not lv:
        return pcm
    peak = max(lv)
    act = [x > peak * 0.01 for x in lv]                       # 최대값보다 40 dB 아래면 조용함
    runs, i = [], 0
    while i < len(act):
        if act[i]:
            j = i
            while j < len(act) and (act[j] or any(act[j:j + 25])):   # 0.25초 안 틈은 한 덩어리
                j += 1
            runs.append((i, j)); i = j
        else:
            i += 1
    while len(runs) > 1:
        (s0, e0), (s1, e1) = runs[-2], runs[-1]
        if (s1 - e0) >= 30 and (e1 - s1) < 35 and max(lv[s1:e1]) < peak * 0.5:
            runs.pop(); cut = min(len(a), (e0 + 10) * fr)
            a = a[:cut]
        else:
            break
    return a.tobytes()


def attempt(pid, voice, text, lang, mode, seed):
    key = hashlib.sha1(f'{pid}{refsig(pid)}|{lang}|{seed}|{mode}|{text}'.encode()).hexdigest()[:16]
    wav, meta = CACHE / f'{key}.wav', CACHE / f'{key}.json'
    if meta.exists():
        m = json.loads(meta.read_text())
        m['score'] = round(score(text, m['heard'], lang), 3)     # 비교 방식이 바뀌어도 다시 받아쓰지 않는다
        m['key'] = key
        return (pcm_of(wav) if wav.exists() else b''), m
    pcm = synth(pid, (CARRIER[lang] + ' ' + text) if mode == 'carrier' else text, lang, seed)
    if pcm and mode == 'carrier':
        pcm = cut_carrier(pcm, lang)
    if pcm and pid.startswith('index|'):          # 끝 잡음은 IndexTTS 문제. 서술(cosy)에 걸면 문장이 잘릴 수 있다
        pcm = untail(pcm, lang)
        pcm = drop_tail_bursts(pcm)
    pcm = A.trim(pcm) if pcm else b''
    sec = len(pcm) / 2 / A.RATE
    heard = hear(pcm, lang) if sec >= 0.15 else ''
    m = dict(voice=voice, lang=lang, mode=mode, seed=seed, text=text, heard=heard, sec=round(sec, 2),
             score=round(score(text, heard, lang), 3), expect=round(expect(text, lang), 2),
             abrupt=bool(pcm) and lang == 'es' and abrupt_end(pcm))
    CACHE.mkdir(parents=True, exist_ok=True)
    if pcm:                                        # 소리가 없으면 캐시에 남기지 않는다(일시 실패가 영구 실패가 되지 않게)
        save(wav, pcm)
        meta.write_text(json.dumps(m, ensure_ascii=False))
    m['key'] = key
    return pcm, m


def abrupt_end(pcm):
    """마지막 소리가 -30 dBFS 넘는 데서 25 ms 안에 뚝 끊기면 True(스페인어 토막 끝 급정지, 11-14 전수조사)."""
    a = array('h', pcm)
    fr = int(A.RATE * 0.005)
    lv = [max(map(abs, a[i:i + fr]), default=0) for i in range(0, len(a) - fr, fr)]
    last = max((i for i, x in enumerate(lv) if x > 32767 * 0.0056), default=None)   # -45 dBFS
    if last is None:
        return False
    return any(x > 32767 * 0.0316 for x in lv[max(0, last - 5):last + 1])        # -30 dBFS


def ok(m):
    if m.get('abrupt'):
        return False
    lim = PASS[m['lang']]
    if m['lang'] == 'es' and CATALAN.search(m['text']):
        lim = 0.6                         # Qwen·Whisper 모두 카탈루냐어가 없다. 귀로 따로 본다
    if len(norm(m['text'], m['lang'])) <= 4:
        lim = min(lim, 0.74)
    e = max(m['expect'], 0.5)              # 낱말 하나는 예상 길이가 너무 짧게 나온다(taxi 0.29초)
    return m['score'] >= lim and e * 0.35 <= m['sec'] <= e * 2.6 + 0.6


def make(pid, voice, text, lang):
    tries = TRIES
    if len(norm(text, lang)) <= SHORT:
        tries = [t for t in TRIES if t[0] == 'carrier'] + [t for t in TRIES if t[0] == 'plain']
    if (_CH, text) in LINE_SEED:                   # 후보 시험에서 귀·받아쓰기로 고른 것 → 그대로 쓴다
        pcm, m = attempt(pid, voice, text, lang, *LINE_SEED[(_CH, text)])
        if pcm:
            m['tries'], m['pass'] = 1, True
            return pcm, m
    best = None
    for mode, seed in tries:
        pcm, m = attempt(pid, voice, text, lang, mode, seed)
        m['tries'] = tries.index((mode, seed)) + 1
        if pcm and (best is None or m['score'] > best[1]['score']):
            best = (pcm, m)
        if pcm and ok(m) and not (V5 and pid.startswith('index|') and long_tail(pcm, lang)):
            m['pass'] = True
            return pcm, m
    if best is None:                               # 모두 실패해도 장을 멈추지 않는다. 0.5초 무음 + qa에 기록
        print(f'  ! 소리 없음: {voice} {text[:40]}', file=sys.stderr)
        return b'\0\0' * int(A.RATE * 0.5), dict(voice=voice, lang=lang, mode='-', seed=0, text=text, heard='',
                                                  sec=0.5, score=0.0, expect=0, err='no audio', tries=len(tries), **{'pass': False})
    best[1]['pass'] = False
    return best


def long_tail(pcm, lang):
    """마지막 낱말 뒤 1초 넘게 소리가 남으면 True(voicebox_audit '뒤 꼬리', 2장 ¿Y vos? 2.1초)."""
    ws = hear(pcm, lang, words=True)
    return bool(ws) and len(pcm) / 2 / A.RATE - ws[-1]['end'] > 1.0


def f0_of(pcm):
    import numpy as np
    a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    fr, hop, out = int(A.RATE * 0.04), int(A.RATE * 0.01), []
    for i in range(0, len(a) - fr, hop):
        x = a[i:i + fr]
        if np.sqrt((x ** 2).mean()) < 0.02:
            continue
        x = x - x.mean()
        c = np.correlate(x, x, 'full')[fr - 1:]
        lo, hi = A.RATE // 400, A.RATE // 75
        k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.45 * c[0]:
            out.append(A.RATE / k)
    return float(np.median(out)) if len(out) > 5 else None


def near_pitch(pid, voice, text, lang, ref_f0, pcm, m):
    """서술 속 스페인어가 앞 한국어보다 2반음 넘게 높거나 낮으면 다른 시드 중 가장 가까운 합격본으로(11-16)."""
    import math
    f = f0_of(pcm)
    if not (ref_f0 and f) or abs(12 * math.log2(f / ref_f0)) <= 2:
        return pcm, m
    best = (abs(12 * math.log2(f / ref_f0)), pcm, m)
    for seed in (41, 53, 67):
        p2, m2 = attempt(pid, voice, text, lang, 'plain', seed)
        f2 = f0_of(p2) if p2 else None
        if p2 and f2 and ok(m2) and abs(12 * math.log2(f2 / ref_f0)) < best[0]:
            m2['pass'] = True
            best = (abs(12 * math.log2(f2 / ref_f0)), p2, m2)
        if best[0] <= 2:
            break
    return best[1], best[2]


def cap_pauses(pcm, most=0.6):
    """토막 안 문장 사이 쉼이 most초를 넘으면 most초로(1·2장 0.8–1.1초, 11-16)."""
    a = array('h', pcm)
    fr = int(A.RATE * 0.02)
    lv = [max(map(abs, a[i:i + fr]), default=0) for i in range(0, len(a), fr)]
    th = max(lv, default=0) * 0.03
    out, run = array('h'), []
    for i, x in enumerate(lv):
        blk = a[i * fr:(i + 1) * fr]
        if x < th:
            run.append(blk)
            continue
        if run:
            keep = int(most / 0.02)
            for b in (run if len(run) <= keep else run[:keep // 2] + run[-(keep - keep // 2):]):
                out.extend(b)
            run = []
        out.extend(blk)
    for b in run:
        out.extend(b)
    return out.tobytes()


PAUSES = False   # --pauses(11-18 Mike "쉼표가 나오면 충분한 쉼", "마침표 쉼표 뒤에는 적절하게 간격")
PAUSE_MIN = dict(comma=(0.12, 0.40), stop=(0.30, 0.65))   # (이 길이 이상인 쉼을, 이 길이까지 늘린다)


def stretch_pauses(pcm, text=''):
    """서술 토막 안 쉼표·마침표 자리 쉼을 늘린다. 글의 문장부호 수(끝 부호 빼고)만큼만, 가장 긴 쉼부터 고른다.
    11-18 첫 판은 소리 크기만 보고 0.12초 넘는 틈을 다 늘려 "일이었…다", "적었…다"처럼 낱말 안을 끊었다.
    0.3초 넘는 쉼(마침표 자리)은 0.65초, 나머지(쉼표 자리)는 0.4초까지. 말소리는 건드리지 않는다."""
    n = len(re.findall(r'[,.?!…;:](?=\s)', text.strip()))
    if not n:
        return pcm
    a = array('h', pcm)
    fr = int(A.RATE * 0.01)
    lv = [max(map(abs, a[k:k + fr]), default=0) for k in range(0, len(a), fr)]
    thr = max(200, max(lv, default=0) * 0.015)
    loud = [j for j, x in enumerate(lv) if x >= thr]
    if not loud:
        return pcm
    runs, i = [], loud[0]
    while i < loud[-1]:
        if lv[i] < thr:
            j = i
            while j < len(lv) and lv[j] < thr:
                j += 1
            if (j - i) * 0.01 >= 0.1:
                runs.append((i, j))
            i = j
        else:
            i += 1
    pick = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:n])
    out, k = bytearray(), 0
    for i, j in pick:
        run = (j - i) * 0.01
        want = PAUSE_MIN['stop'][1] if run >= PAUSE_MIN['stop'][0] else PAUSE_MIN['comma'][1]
        if want > run:
            mid = (i + j) // 2 * fr
            out += a[k:mid].tobytes() + b'\0\0' * int(A.RATE * (want - run))
            k = mid
    return bytes(out) + a[k:].tobytes()


def fade(pcm, sec=0.012):
    """토막 앞뒤를 아주 짧게 페이드. 잘라 붙인 자리의 딸깍 소리를 막는다(캐시된 토막에도 적용되게 조립 때 한다)."""
    a = array('h', pcm)
    n = min(len(a) // 2, int(A.RATE * sec))
    for k in range(n):
        a[k] = int(a[k] * k / n)
        a[-1 - k] = int(a[-1 - k] * k / n)
    return a.tobytes()


def speed(pcm, x):
    """음높이는 두고 빠르기만 x배."""
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'
        save(a, pcm)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(a), '-af', f'atempo={x}', '-ar', str(A.RATE), '-ac', '1', str(b)], check=True)
        return pcm_of(b)


def breathe(pcm, min_gap, add):
    """토막 속 쉼(문장·쉼표 사이)을 늘린다. 말소리는 건드리지 않는다."""
    a = array('h', pcm)
    fr = int(A.RATE * 0.02)
    quiet = [max(map(abs, a[k:k + fr])) < 400 for k in range(0, len(a) - fr, fr)]
    out, k, start = bytearray(), 0, None
    for i, q in enumerate(quiet + [False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * 0.02 >= min_gap and start > 0 and i < len(quiet):
                mid = (start + i) // 2 * fr
                out += a[k:mid].tobytes() + b'\0\0' * int(A.RATE * add)
                k = mid
            start = None
    return bytes(out) + a[k:].tobytes()


CROWD_SYNC = {(6, 'Cinc! Quatre! Tres! Dos! U!')}   # 11-25 Mike: 카운트다운은 여럿이 한꺼번에 — 숫자마다 토막(¦)을 끊고 앞 묵음을 깎아 거의 같이 시작


def crowd_even(ps):
    """11-25: 군중 한 목소리만 길게 끌거나 웃음이 붙으면가운데 길이의 1.2배(최대 0.8초)에서 자르고 0.08초로 줄인다."""
    ls = sorted(len(p) for p in ps)
    cap = min(int(ls[(len(ls) - 1) // 2] * 1.2), int(0.8 * A.RATE) * 2) // 2 * 2   # 아래쪽 가운데값 기준, 숫자 하나는 0.8초를 넘지 않게
    out = []
    for p in ps:
        if len(p) > cap:
            a = array('h', p[:cap]); n = min(len(a), int(0.08 * A.RATE))
            for i in range(n):
                a[len(a) - n + i] = int(a[len(a) - n + i] * (n - i) / n)
            p = a.tobytes()
        out.append(p)
    return out


def trim_lead(p, th=500):
    a = array('h', p)
    k = next((i for i, x in enumerate(a) if abs(x) > th), 0)
    return a[max(0, k - int(0.01 * A.RATE)):].tobytes()


def mix(pcms, step=0.12):
    """군중: 여러 목소리를 조금씩 어긋나게 겹친다."""
    n = max(len(p) // 2 + int(i * step * A.RATE) for i, p in enumerate(pcms))
    out = [0] * n
    for i, p in enumerate(pcms):
        off = int(i * step * A.RATE)
        for k, x in enumerate(array('h', p)):
            out[off + k] += x // len(pcms) * 2
    return array('h', (max(-32767, min(32767, x)) for x in out)).tobytes()


# ── 장 ──────────────────────────────────────────────
# 11-14 Mike: 마르티가 택시 기사 목소리(Rafael)를 쓰게 되어, 택시 기사는 같은 목소리로 "살짝 방정맞게".
# 밝은 감정을 세게 + 반음 올리고 5% 빠르게(마르티와 구별).
# 같은 날 Mike: "방정은 폐기" → 택시 기사도 원래 말투 그대로. 틀은 남겨 둔다(비어 있으면 아무것도 안 함).
VOICE_TONE = {}
# 대사 한 줄만 감정 덮어쓰기: (장, 엔진에 넣는 글) → (감정 비율 또는 None=감정 없음, 세기). 11-18 Mike 2장 지적
LINE_TONE = {(6, 'Montse… ¿Qué es esto?'): (None, 0.0),
             (9, '¿El… qué?'): (None, 0.0),   # 12-03: 망설이는 말투 후보가 감정 없이에서 나옴                       # 11-25 Mike '윤하 말투 감정이 너무 과함'
             (2, '¿Adónde?'): (None, 0.0),                                       # "너무 경쾌해"
             (2, '¡No es cashe! Calie. Ca-lie.'): ({'calm': 1.0}, 0.45),          # 너무 세지 않게 고쳐 주기
             (2, '¡Ay, cashe, calle… ¿cuál es la diferencia? ¡Es igualito!'): ({'happy': 0.6, 'calm': 0.4}, 0.45),
             (3, '¿Montse? ¿Sí?'): (None, 0.0),                                  # 윤하 톤이 너무 다름, 감정 과함
             (3, 'No… ¿de quién?'): ({'calm': 1.0}, 0.3),
             (3, 'Montse… ¿Marc?'): (None, 0.0),                                  # 감정 없이가 끝이 가장 올라감(+6.4반음)
             (3, '¿Quién es el último?'): (None, 0.0),
             (4, '¿Dale?'): (None, 0.0),
             (4, '¡Muy bonita!'): (None, 0.0),                                    # 11-23 윤하 성격에 맞게
             (5, 'No sé.'): ({'calm': 1.0}, 0.3),
             (5, '¿Qué reloj?'): ({'calm': 1.0}, 0.2)}                                         # 11-19 감정 과함 → 가벼운 질문
# 대사 한 줄 빠르기(atempo, 1보다 작으면 느리게). 11-18 Mike 3장 "너무 빨리 말한다, 또박또박"
LINE_TEMPO = {(3, '¿Quién es el último?'): 0.85}
# 대사 한 줄을 후보 시험에서 고른 (mode, seed)로 먼저 만든다(11-19 4장). 키는 엔진에 넣는 글
LINE_SEED = {(6, '¿Seguro?'): ('plain', 11),
             (10, '일요일 아침 열한 시, 나는 혼자 산타마리아 델마르 앞에 서 있었다. 누구를 기다리는 건 아니었다. 그냥, 편지 속 그 한 줄의 시간에 그 자리에 서 보고 싶었다.'): ('plain', 67),   # 12-03 Mike 10장 메모 뒤 재검수로 고름
             (10, '이슬라는 ‘섬’이라는 뜻이고, 레호스는 멀다는 말이었다. 바르셀로나보다 아프리카에 더 가까운, 먼 섬이라고 했다.'): ('plain', 23),   # 12-03 Mike 10장 메모 뒤 재검수로 고름
             (10, '그런데 왜 바르셀로나였을까. 마르크가 물은 것은 그것이었다. 섬에 살던 할머니가 왜 이 도시까지 왔는지. 나는 모른다고 고개를 저었다. 바다 위로는 어느새 석양이 빨갛게 물들어 가고 있었다. 그리고 해는 점점 산 너머로 지고 있었다. 해가 지는 쪽, 산 너머 아주 먼 바다에 할머니가 살던 섬이 있었다. 발레가 젖은 머리로 뛰어와 마르크의 장바구니를 기웃거렸다.'): ('plain', 23),   # 12-03 Mike 10장 메모 뒤 재검수로 고름
             (10, '일요일. 열한 시, 산타마리아 델마르. 종쏘리.'): ('carrier', 7),   # 12-03 Mike 10장 메모 뒤 재검수로 고름
             (10, '바르셀로네타 해변. 덥다. 물은 내 생각보다 더 차갑다.'): ('carrier', 11),   # 12-03 Mike 10장 메모 뒤 재검수로 고름
             (9, '서 있는 시계, 그러니까 사람 키만 한 괘종시계였다. 받을 사람 자리에는 이름 첫 글자만 적혀 있었다. 에스에게. 그리고 맨 끝에는 큰 글씨로 이렇게 적혀 있었다.'): ('plain', 67),   # 12-03: 기본 시드는 첫 '서'가 빠짐
             (9, '일요일, 열한 시, 산타마리아 델마르에서. 온세는 할머니의 편지를 세며 배운 열하나였다.'): ('plain', 67),   # 12-03: 기본 시드는 '델마레에서'로 들림
             (9, '¿El… el qué?'): ('plain', 11),   # 12-03 Mike: 진짜 몰라서 망설이는 말투(톤·글 12가지×시드 3 시험)
             (8, '이라는 말이 귀에 밟혔다. 앱이 알려 주었다.'): ('carrier', 7),   # 12-03: 가운데 쉼이 긴 기본 시드 대신
             (8, '그날 밤 발레의 아사도는 조금 탔다. 몬세는 먹으면서 웃었고, 맛있다고 세 번 말했다. 나는 그날 일을 스페인어로 일기에 적었다. 가방은 잃었지만, 쓸 말은 많은 하루였다.'): ('carrier', 11),   # 12-03 Mike: '조금 탔다' 올라갔다 내려오게(음높이 재서 고름)
             (7, 'relojero'): ('plain', 23),   # 12-03 Mike: 낱말 앞머리에 '아' 소리가 붙던 것(4:33) → 깨끗하게 시작하는 시드
             (7, 'Calle del Relojero.'): ('plain', 11),   # 12-02 Mike: 끝에 '앙' 같은 소리 → 짧게 끝나는 시드
             (7, '뿌치 시계방. 시계공의 거리. 칠번지. 뿌치는 마르크의 성이었고, 몬세의 성이기도 했다. 칠번지는 할머니의 봉투에 적힌 바로 그 번지였다. 마르크가 아주 작은 목소리로 말했다.'): ('plain', 67),   # 12-02 Mike: 거리·칠번지 내려 읽기(음높이 재서 고름)
             (7, '나 혼자가 아니라, 우리가. 여자는 이번에는 두꺼운 책 한 권을 가져왔다. 천구백칠십팔년판 상점 주소록이었다. 마르크가 책장을 넘겼다. 손가락이 한 줄에서 멈췄다.'): ('plain', 23),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (8, '귀에 걸린 말은'): ('plain', 11),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (8, '¡En la Boqueria! Dale, vamos juntas.'): ('plain', 41),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (8, '보케리아 시장에서, 그리고'): ('plain', 23),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (8, '피곤했다. 그래도 괜찮았다. 골목 끝에 낯익은 하늘색 베스파가 서 있었다. 마르크가 헬멧을 들고 기다리고 있었다. 발레가 하숙집에 전화를 했고, 몬세가 마르크를 보낸 것이었다.'): ('plain', 23),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (8, 'Mañana te voy a traer un móvil. Uno viejo, de mi taller.'): ('plain', 11),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (9, '상자 안에는 장부 한 권. ‘괘종시계. 이니셜 에스에게. 팔지 않음.'): ('plain', 37),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, '나는 수건 위에 누워 하늘을 보았다. 구름이 하나도 없었다. 얼마 만인지 몰랐다. 아무 일도 하지 않고 누워 있는 것이. 한 시간 뒤, 등이 뜨거웠다. 이상하게 뜨거웠다. 일어나 앉으려는데 소피아가 내 등을 보고 소리를 질렀다.'): ('plain', 11),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, '¿No tenés protector? ¡Ay, Yuna!'): ('plain', 41),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, 'Es. — Las Palmas de Gran Canaria. Calle de… (puerto).'): ('plain', 11),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, '대성당 계단에서 마르티가 살아 계시냐고 물을 때 쓴 말이었다. 어디에 산다고 할 때도 같은 말을 썼다. 할머니는 바르셀로나에 오기 전에 섬에 살았다. 그 말을 하고 싶었다. 과거형을 몰라서, 내 문장 속의 할머니는 아직 섬에 살고 있었다.'): ('plain', 11),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, '그런데 왜 바르셀로나였을까. 마르크가 물은 것은 그것이었다. 섬에 살던 할머니가 왜 이 도시까지 왔는지. 나는 모른다고 고개를 저었다. 바다 위로는 해 대신 주황빛만 번지고 있었다. 해는 등 뒤의 산으로 지고 있었다. 해가 지는 쪽, 산 너머 아주 먼 바다에 할머니가 살던 섬이 있었다. 발레가 젖은 머리로 뛰어와 마르크의 장바구니를 기웃거렸다.'): ('plain', 37),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, '사랑 이야기 책이냐는 물음에 마르크는 시계 장부라고 했고, 발레는 그럼 덜 재밌다고 했다. 마르크가 아주 조금 웃었다. 나도 웃었다. 그러다 등이 아파서 다시 얼굴을 찡그렸다. 그날 밤 나는 화끈거리는 등을 참으며 일기를 적었다. 해변에서 배운 ‘더’와 ‘덜’을 잔뜩 써 보았다.'): ('plain', 23),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (10, 'El pan con tomate es mejor aquí. (yo).'): ('plain', 41),   # 11-30 전체 검수: 두 받아쓰기 모두 원고와 맞는 시드
             (6, 'Montse. ¿Once?'): ('plain', 11),   # 11-26 일기 줄: 7시드 중 'Monse, once' 유일
             (8, 'Esta noche voy a hacer un asado para Montse. ¡Un asado argentino!'): ('carrier', 41),   # 11-27 기본 7시드 모두 뒤 꼬리
             (8, 'Ojo, Yuna. En la Rambla hay muchos carteristas. ¿Vos tenés el bolso adelante?'): ('plain', 131),   # 11-27 carrier 53은 속 끊김 1.5초
             (8, 'he, hemos.'): ('plain', 67),   # 11-27 기본은 길이 2.4배
             (9, '¿El… qué?'): ('plain', 67),   # 11-27 기본은 '¿Veis que?'
             (9, 'Santa María del Mar… ¿Está cerca?'): ('plain', 79),   # 11-27 기본은 길이 2배, 꼬리 1.9초
             (10, '¡Yuna! ¿Dónde estás? Vamos a la playa. Mis amigos y yo. ¡Dale, vení!'): ('carrier', 11),   # 11-27 20후보 모두 끝 급정지 판정, 길이 가장 가까운 것
             (10, 'Ah. Menos interesante.'): ('plain', 41),   # 11-27 기본은 꼬리 2.1초
             (6, '루이도는 소음이라는 뜻이었다.'): ('plain', 11),   # 11-26 Mike: plain 7은 '괄호이도'로 들림
             (6, 'verde.'): ('plain', 11), (6, 'a mí también.'): ('plain', 11),   # 11-25 Mike '끝나고 잡음'
             (6, '¡Qué lindo! ¡Re lindo!'): ('plain', 11),                    # 11-25 꼬리 2.6초                                 # 11-25 Mike '세구로 다음 인 발음이 끼어듦'
             (5, '뿌에르따는 문이라는 말이었다. 문 열쇠가 아니라면 무엇일까. 마르크가 벽에 걸린 낡은 시계 하나를 내려 뒷면의 작은 구멍을 보여 주었다. 그리고 그 구멍에, 진열창의 열쇠를 꽂고, 천천히 돌렸다.'): ('carrier', 23),   # 11-24 Mike '돌렸다 다가 안 들림': 7시드 중 끝 음절이 가장 길게 잦아듦
             (4, '¡Yuna!… Hoy, turismo. Vos y yo. ¡Dale!'): ('plain', 7),    # 11-23 메모: 유나와 오이가 붙음 → 띄움("Yuna, oye")
             (4, '¡Muy bonita!'): ('plain', 7),                                # 11-23 메모: 윤하 톤(감정 없이)
             (4, 'Todo recto… y luego… ¿a la iskierda?'): ('plain', 7),        # 11-23 메모: izquierda 발음
             (4, 'Para la coreana.'): ('plain', 7),                            # 11-23 메모: 봉투 장면 잡음
             (4, '길은 잃었어도 집에는 왔다는 말이었다. 그리고 몬세는 식탁 위의 봉투 하나를 내 쪽으로 밀었다. 하얀 봉투였다. 앞면에 한 줄이 적혀 있었다.'): ('plain', 11),
             (5, 'Hola. … Sí. Las diez.'): ('plain', 7),                       # 11-23 메모: 올라.^ 시
             (5, 'No sé.'): ('plain', 7),
             (5, '¿Qué reloj?'): ('plain', 37),                                # 11-23 메모: 자연스러운 의문문(끝 +3.9반음)                                      # 11-23 메모: 질질 끌지 않게(calm)
             (5, 'Es de mi abuelo.'): ('plain', 7),                            # 11-23 메모: 아구엘로로 들림
             (4, '¡Yuna! Hoy, turismo. Vos y yo. ¡Dale!'): ('plain', 23),     # 받아쓰기 "Yuna hoy"(다른 시드는 "Y una")
             (4, '¿Dale?'): ('plain', 11),                                      # 감정 없음, 끝 +5.4반음
             (4, '¿Turismo? Muy bien. Pero, Vale… despacio con Yuna.'): ('plain', 7),   # despacio 또렷(v7은 "después yo")
             (4, 'La Casa Bayó. De Gaudí. ¿Te gusta?'): ('plain', 7),          # Batlló → '바요'
             (4, '¿El metro? Está serca. Todo recto, y luego, a la derecha.'): ('plain', 23)}   # cerca가 '뻬르카'(θ)로 → s
# 대사 한 줄을 생성하지 않고 정해진 녹음으로(11-19 Mike 4장 안내방송: 실제 TMB L3 녹음, 유튜브 D_3XyJ5fuU0에서 배경음 분리)
LINE_FIXED = {(4, 'Pròxima estació: Diagonal.'): VB / 'fixed' / 'ch04_megafonia_diagonal.wav'}
_CH = 0


OVR_FILE = VB / 'overrides.json'


def overrides(ch):
    """통합 편집기에서 고른 토막별 덮어쓰기(11-20). (조각 글, 토막 번호) → dict(orig, text, emotion, alpha, tempo, mode, seed).
    emotion: 'note'(대본 지시 그대로) / None(감정 없음) / {'calm': 1.0} 같은 비율."""
    if not OVR_FILE.exists():
        return {}
    out = {}
    for o in json.loads(OVR_FILE.read_text()):
        if int(o['ch']) == ch and o.get('active', True):
            out[(o['seg_text'], int(o['piece']))] = o
    return out


def apply_override(ch, o):
    """덮어쓰기 하나를 LINE_SEED·LINE_TONE·LINE_TEMPO에 넣는다(키는 바뀐 엔진 글)."""
    t = o['text']
    if o.get('seed') is not None:
        LINE_SEED[(ch, t)] = (o.get('mode') or 'plain', int(o['seed']))
    if o.get('emotion', 'note') != 'note':
        LINE_TONE[(ch, t)] = (o['emotion'], float(o.get('alpha') or 0.0))
    if o.get('tempo') and float(o['tempo']) != 1.0:
        LINE_TEMPO[(ch, t)] = float(o['tempo'])


def release_workers():
    """엔진 작업자를 끄고 gen.lock을 놓는다(편집기 서버가 다른 생성 작업을 막지 않게, 11-20)."""
    global _lock
    for eng, p in list(_procs.items()):
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()
        _procs.pop(eng, None)
    if _lock is not None:
        _lock.close()
        _lock = None


def inserts(ch):
    """voicebox/inserts.tsv: 장 → 이 조각 글 뒤 → 새 서술(오디오에만 넣는 문장, 원고는 그대로. 11-19 Mike 4장)."""
    f = VB / 'inserts.tsv'
    rows = [l.split('\t') for l in f.read_text().splitlines() if l.strip() and not l.startswith('#')] if f.exists() else []
    return [(a, b) for c, a, b in rows if int(c) == ch]


def tone_shift(pcm, semitones=0.0, tempo=1.0):
    """음높이를 semitones만큼, 빠르기를 tempo배로(ffmpeg asetrate+atempo)."""
    r = 2 ** (semitones / 12)
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'
        save(a, pcm)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(a), '-af',
                        f'asetrate={A.RATE * r:.0f},aresample={A.RATE},atempo={tempo / r:.5f}', '-ac', '1', str(b)], check=True)
        return pcm_of(b)


def spec(v, lang, s, eng_narr, eng_dlg, pid, ch=0):
    """토막 하나를 어느 엔진·목소리·말투로 만들지 → attempt()에 넘길 pid 문자열."""
    narr = s['who'] == 'narr' or v in ('narr', 'narr1')
    eng = eng_narr if narr else eng_dlg
    if V5 and lang == 'es' and v == 'yunha':   # 윤하 스페인어: 서술(한국어) 기준 녹음 → 한국인 억양, 서술과 같은 높이(11-16)
        if narr:
            return 'index|narr||0.45'
        e, a = emotion_of(s.get('note'))
        return f"index|narr|{json.dumps(e) if e else ''}|{a}"
    if eng == 'voicebox':
        return pid[v]
    if eng == 'index' and lang != 'es':
        return f"cosy|{v}||short2"          # IndexTTS는 한국어가 없다 → CosyVoice(스튜디오 기준 녹음, 11-14 Mike 결정)
    if eng == 'cosy':
        return f"cosy|{v}|{'' if narr else (s.get('note') or '')}|short2"
    e, a = emotion_of(s.get('note'))
    if (ch, s.get('_line')) in LINE_TONE:
        e, a = LINE_TONE[(ch, s['_line'])]
    if v in VOICE_TONE:                    # 인물별 말투 덮어쓰기(11-14)
        e, a = VOICE_TONE[v]['emotion'], VOICE_TONE[v]['alpha']
    return f"index|{v}|{json.dumps(e) if e else ''}|{a}"


def pick(segs, sel):
    """--segs '50-58,63-71'(1부터) → 그 조각만."""
    keep = set()
    for part in sel.split(','):
        a, _, b = part.partition('-')
        keep |= set(range(int(a), int(b or a) + 1))
    return [s for i, s in enumerate(segs, 1) if i in keep]


# --glue(11-14 Mike): "스페인어와 한국어 조사는 좀 붙이고, 그 조사와 다음 한국어 사이를 띄우면".
# 'agua를 마시고'에서 agua→를 사이는 거의 붙이고, '를' 뒤에 조금 띄운다. 이미 만든 소리를 다시 잇기만 한다.
GLUE = dict(before=0.02, after=0.15, tail=0.06, head=0.02, thr=300)


def tighten(pcm, head=None, tail=None):
    """토막마다 끝에 0.3초를 남겨 두는데(A.trim), 붙일 자리에서는 그 여운을 줄인다."""
    a = array('h', pcm)
    thr = GLUE['thr']
    if tail is not None:
        j = next((k for k in range(len(a) - 1, -1, -1) if abs(a[k]) > thr), len(a) - 1)
        a = a[:min(len(a), j + int(A.RATE * tail))]
        n = min(len(a), int(A.RATE * 0.02))
        for k in range(n):
            a[len(a) - n + k] = int(a[len(a) - n + k] * (n - k) / n)
    if head is not None:
        i = next((k for k, x in enumerate(a) if abs(x) > thr), 0)
        a = a[max(0, i - int(A.RATE * head)):]
    return a.tobytes()


def glued(seg, ch, es_text, ko_text):
    """원고에서 스페인어 낱말 바로 뒤에 한글이 띄어쓰기 없이 붙어 있으면(조사) True."""
    t = seg['text']
    for a, b in readings(ch):
        t = t.replace(a, b)
    tail = re.sub(r'[.?!…:;,’”\'"]+$', '', es_text.strip())[-8:]
    return bool(tail) and bool(re.search(re.escape(tail) + r"[’”'\"]?" + re.escape(ko_text.strip()[:1]), t))


def after_particle(pcm, ko_text):
    """한국어 토막 첫 어절(조사) 끝에 GLUE['after']초 쉼을 넣는다. 받아쓰기 낱말 시각 근처의 가장 조용한 곳에서 자른다."""
    first, _, rest = ko_text.strip().partition(' ')
    if not rest or re.search(r'[.?!…,]$', first):
        return pcm
    words = hear(pcm, 'ko', words=True)
    if len(words) < 2 or len(re.sub(r'\W', '', words[0]['word'])) > len(re.sub(r'\W', '', first)) + 1:
        return pcm                         # 첫 낱말이 조사보다 길게 잡히면 자리를 모르니 그대로 둔다
    t = words[0]['end']
    a = array('h', pcm)
    fr = int(A.RATE * 0.01)
    lo, hi = max(0, int((t - 0.08) * A.RATE)), min(len(a) - fr, int((t + 0.08) * A.RATE))
    if hi <= lo:
        return pcm
    k = min(range(lo, hi, fr), key=lambda i: max(map(abs, a[i:i + fr])))
    return a[:k].tobytes() + b'\0\0' * int(A.RATE * GLUE['after']) + a[k:].tobytes()


def build(ch, only=None, plan=False, pace=False, narr='narr', tag='', eng_narr='voicebox', eng_dlg='voicebox', sel=None, glue=False):
    global _CH
    _CH = ch
    segs = A.segments(ch)
    for after, text in inserts(ch):
        k = next((k for k, s in enumerate(segs) if s['text'] == after), None)
        if k is None:
            sys.exit(f'inserts.tsv: {ch}장에 "{after}" 조각이 없음')
        segs.insert(k + 1, dict(kind='narr', who='narr', text=text, pause='para', lang='ko'))
    for k, s in enumerate(segs, 1):
        s['_n'] = k                            # 조각 번호(1부터) — 음성용 대본 찾기
    ovr = overrides(ch)
    if only:
        segs = segs[:only]
    if sel:
        segs = pick(segs, sel)
    pid = profiles()
    missing = sorted({v for s in segs for v in voices_of(s) if v not in pid})
    if missing:
        sys.exit(f'프로필 없음: {missing}')
    if plan:
        for i, s in enumerate(segs, 1):
            print(f'{i:3d} {s["kind"]:7s} {s["who"]:>10s}→{"+".join(voices_of(s))}')
            for lang, t in spoken(s, ch):
                print(f'      {lang} {t[:100]}')
        print(f'{ch}장: 조각 {len(segs)}개, 토막 {sum(len(spoken(s, ch)) for s in segs)}개')
        return
    cosy = pace and eng_narr == 'cosy'
    cfg = PACE_COSY if cosy else PACE
    pause, join = (cfg['pause'], cfg['join']) if pace else (PAUSE, JOIN)
    pcm, tl, qa, scene, t0 = bytearray(), [], [], 1, time.time()
    last_ko_f0 = None
    for i, s in enumerate(segs, 1):
        parts, spans = [], []
        prev_long = False
        for j, (lang, text) in enumerate(spoken(s, ch, tight=cosy)):
            long_after = text.endswith('⏸')       # 이 토막 뒤 쉼을 1초로(⏸)
            text = text.rstrip('⏸')
            o = ovr.get((s['text'], j + 1))
            if o:
                if o['orig'] != text:              # 원고·읽기가 바뀌어 토막 글이 달라졌으면 덮어쓰지 않는다
                    print(f'  ! 덮어쓰기 건너뜀(토막 글이 바뀜): {i}-{j + 1} {o["orig"][:30]} ≠ {text[:30]}', file=sys.stderr)
                else:
                    text = o['text']
                    apply_override(ch, o)
            got = []
            for v in voices_of(s):
                if v == 'narr' and lang == 'es':
                    v = 'yunha'           # 같은 목소리(Seulki). narr 프로필은 한국어 샘플이라 스페인어를 못 읽는다(vale→Baila, 11-11)
                elif v == 'narr':
                    v = narr
                s['_line'] = text
                sp_ = spec(v, lang, s, eng_narr, eng_dlg, pid, ch)
                if (ch, text) in LINE_FIXED:
                    p = A.trim(pcm_of(LINE_FIXED[(ch, text)]))
                    m = dict(voice='fixed', lang=lang, mode='fixed', seed=0, text=text, heard='(녹음)', sec=round(len(p) / 2 / A.RATE, 2),
                             score=1.0, expect=0, tries=0, **{'pass': True})
                else:
                    p, m = make(sp_, v, text, lang)
                if V5 and p and s['who'] == 'narr' and lang == 'es':
                    p, m = near_pitch(sp_, v, text, lang, last_ko_f0, p, m)
                if V5 and p and lang == 'ko' and sp_.startswith('cosy|'):
                    p = cap_pauses(p)
                if p and (ch, text) in LINE_TEMPO and s['who'] != 'narr':
                    p = speed(p, LINE_TEMPO[(ch, text)])
                if v in VOICE_TONE and p and lang == 'es':
                    p = tone_shift(p, VOICE_TONE[v]['semitones'], VOICE_TONE[v]['tempo'])
                if pace and lang == 'ko' and len(text) >= 20 and eng_narr == 'voicebox':
                    p = breathe(p, *PACE['breath'])   # CosyVoice는 문장 끝 쉼이 이미 길다. 더하면 '~다' 사이가 끊긴다(11-13 Mike)
                if cosy and s['who'] == 'narr' and p:
                    p = speed(p, PACE_COSY['narr_speed'])
                if PAUSES and p and s['who'] == 'narr' and lang == 'ko':
                    p = stretch_pauses(p, text)
                if V5 and p and s['who'] == 'narr' and lang == 'ko':
                    last_ko_f0 = f0_of(p) or last_ko_f0
                got.append(p)
                qa.append(dict(seg=i, piece=j + 1, who=s['who'], **m))
            p = fade(A.level(got[0] if len(got) == 1 else mix(crowd_even([trim_lead(g) for g in got]), step=0.02) if (ch, s['text']) in CROWD_SYNC else mix(got)))
            if os.environ.get('ROOM'):              # 인물별 같은 녹음실 맞추기 시험(11-14, room_fx.py)
                import room_fx
                p = fade(room_fx.room(p, voices_of(s)[0] if voices_of(s)[0] != 'narr' else narr))
            stuck = glue and parts and lang == 'ko' and parts_lang[-1] == 'es' and glued(s, ch, parts_text[-1], text)
            if stuck:
                p = tighten(after_particle(p, text), head=GLUE['head'])
                parts[-1] = tighten(parts[-1], tail=GLUE['tail'])
            if parts:
                gap = join['stop'] if re.search(r'[.?!…:]$', parts_text[-1]) else join['mid']
                if stuck:
                    gap = GLUE['before']
                if prev_long:
                    gap = 1.0
                parts.append(b'\0\0' * int(A.RATE * gap))
            else:
                parts_text, parts_lang, spans = [], [], []
            spans.append((sum(len(x) for x in parts) / 2 / A.RATE, (sum(len(x) for x in parts) + len(p)) / 2 / A.RATE, text, lang))
            parts.append(p)
            parts_text.append(text)
            parts_lang.append(lang)
            prev_long = long_after
        a = b''.join(parts)
        start = len(pcm) / 2 / A.RATE
        pcm += a
        tl.append(dict(start=round(start, 2), end=round(len(pcm) / 2 / A.RATE, 2), scene=scene, kind=s['kind'],
                       who=s['who'], text=s['text'], **({'gloss': s['gloss']} if s.get('gloss') else {}),
                       parts=[[round(x0, 2), round(x1, 2), tx, lg] for x0, x1, tx, lg in spans]))   # 12-06 Mike "싱크 고쳐": 토막 시각(조각 시작 기준)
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
    tempo = cfg['tempo'] if pace else 1.0
    if tempo != 1.0:                       # 시간표도 같은 비율로 늘린다
        for t in tl:
            t['start'], t['end'] = round(t['start'] / tempo, 2), round(t['end'] / tempo, 2)
            for q in t.get('parts', []):
                q[0], q[1] = round(q[0] / tempo, 2), round(q[1] / tempo, 2)
    (OUTV / f'{name}.timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    cols = ['seg', 'piece', 'who', 'voice', 'lang', 'pass', 'score', 'sec', 'expect', 'mode', 'seed', 'tries', 'text', 'heard', 'key']
    (OUTV / f'{name}.qa.tsv').write_text('\t'.join(cols) + '\n' + ''.join(
        '\t'.join(str(q.get(c, '')).replace('\t', ' ') for c in cols) + '\n' for q in qa))
    wav, m4a = OUTV / f'{name}.wav', OUTV / f'{name}.m4a'
    save(wav, bytes(pcm))
    # 배포 음량: -19 LUFS, 최대 -3 dBTP(AAC로 1 dB 남짓 올라가 -4.0으로 맞춘다, 11-13 1장 -2.8)(오디오북 통상 기준). AAC 128k
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-af', (f'atempo={tempo},' if tempo != 1.0 else '') + 'loudnorm=I=-19:TP=-4.0:LRA=11,alimiter=limit=0.6:level=disabled',  # loudnorm이 장 첫 0.3초에 넘침(11-13 1장 -1.1)
                    '-ar', '44100', '-c:a', 'aac', '-b:a', '128k', str(m4a)], check=True)
    # wav는 지우지 않는다: 마스터링(pilot_mix --vb)이 무손실 원본에서 한 번만 처리·인코딩한다(11-14 전수조사).
    # m4a는 들어보기용.
    bad = [q for q in qa if not q['pass']]
    print(f'\n  {ch}장: {len(pcm) / 2 / A.RATE / 60:.1f}분, 토막 {len(qa)}개 중 미달 {len(bad)}개, '
          f'{time.time() - t0:.0f}초 → {m4a.relative_to(A.ROOT)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('chs', nargs='+', type=int)
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--only', type=int)
    ap.add_argument('--pace', action='store_true', help='낭독 호흡(쉼 늘리고 속도 0.95)')
    ap.add_argument('--narr', default='narr', help='서술 프로필 이름(profiles.json 키). narr1 = 샘플 하나 시험')
    ap.add_argument('--tag', default='', help='출력 이름 꼬리(비교본)')
    ap.add_argument('--engine-narr', default='voicebox', choices=['voicebox', 'cosy'], help='서술 엔진')
    ap.add_argument('--engine-dlg', default='voicebox', choices=['voicebox', 'cosy', 'index'], help='대사 엔진')
    ap.add_argument('--glue', action='store_true', help='스페인어 낱말+조사는 붙이고 조사 뒤를 띄운다(11-14)')
    ap.add_argument('--v5', action='store_true', help='11-16 시험: 낱말+조사 한글 표기, 윤하 스페인어 한국어 기준 녹음, 쉼 0.6초, 꼬리 검사')
    ap.add_argument('--merge', action='store_true', help='12-05: 짧은 우리말 꼬리를 따로 떼지 않는다')
    ap.add_argument('--hangul', action='store_true', help='11-17: 조사 붙은 스페인어 낱말만 한글 표기(hangul_es.tsv)로 한국어 토막에 넣는다')
    ap.add_argument('--pauses', action='store_true', help='11-18: 서술 토막 안 쉼표·마침표 쉼 늘리기')
    ap.add_argument('--script', action='store_true', help='11-18: 서술 조각 글을 voicebox/script/chNN_ko.tsv에서(없는 장은 지금 방식)')
    ap.add_argument('--segs', help="조각 번호만(1부터), 예: '50-58,63-71'")
    a = ap.parse_args()
    global V5, HANGUL, SCRIPT, PAUSES
    V5 = a.v5
    PAUSES = a.pauses
    SCRIPT = a.script
    HANGUL = a.hangul
    global MERGE
    MERGE = a.merge
    for c in a.chs:
        build(c, a.only, a.plan, a.pace, a.narr, a.tag, a.engine_narr, a.engine_dlg, a.segs, a.glue)


if __name__ == '__main__':
    main()
