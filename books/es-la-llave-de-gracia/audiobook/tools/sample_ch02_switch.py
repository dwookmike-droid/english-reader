"""2장 언어 전환 비교 샘플(11-17 Mike 승인, 핸드오프_2장_언어전환.md 9-3).

  /opt/homebrew/bin/python3.14 tools/sample_ch02_switch.py            # 생성(캐시 있으면 건너뜀) + 조립 + 검사표

대상: 2장 62·66·68·71·84번 조각(A.segments(2)의 1부터 센 번호).
  ① 지금     cache_vb 토막을 지금 방식(_v4)대로 이음. 생성 없음
  ② 한글     스페인어 자리를 된소리 한글 표기로 바꾼 문단을 CosyVoice(narr1) 한 토막으로
  ③ 원어     같은 문단을 스페인어 철자 그대로 CosyVoice(narr1) 한 토막으로
  ④a/④b     ② 위에 앞뒤가 실제 무음인 자리 9곳만 스페인어로 교체.
             a = CosyVoice가 narr1로 직접 읽은 스페인어, b = 지금의 IndexTTS(yunha) 토막을 inference_vc로 narr1 음색 변환
교체 규칙: ② 녹음에서 그 낱말 앞뒤 무음이 각각 0.12초 이상일 때만, 무음 한가운데서 자르고, 스페인어 토막을
그 자리 한글 대역의 음높이 중앙값·음량·길이에 맞춘다. 1.5반음 초과 또는 길이 ±15%로 못 맞추면 교체하지 않는다.
출력: out/시험본_2장_전환/ (문단별·판별 mp3, 전체_판.mp3, 검사표.tsv). EQ·BGM 없음.
"""
import csv
import difflib
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import voicebox_book as V  # noqa: E402
import numpy as np  # noqa: E402

A = V.A
CH = 2
OUT = HERE / 'out' / '시험본_2장_전환'
QA = HERE / 'out_vb' / 'ch02_v4.qa.tsv'
NARR = 'cosy|narr1||short2'           # spec('narr1', …, 'cosy') 와 같은 pid
MIN_SIL = 0.12                         # 교체 조건: 앞뒤 무음 각각 이 이상
MAX_ST = 1.5                           # 음높이 차 한도(반음)
MAX_LEN = 0.15                         # 길이 맞춤 한도(±)
SIL_THR = 0.015                        # 무음 문턱: 문단 최대 진폭의 1.5%(약 −36 dB). 끝 s 같은 여린 소리 보호

# ── 문단별 글과 스페인어 자리 ───────────────────────────
# 자리: (원어, 한글 표기, 뒤에 붙은 조사, ④ 교체 대상인가)
SPOTS = {
    62: [('mira.', '미라', '', True), ('plaza.', '쁠라사', '', True), ('español', '에스빠뇰', '이라고', False),
         ('castellano', '까스떼야노', '라고', False), ('plaza', '쁠라사', '', False)],
    66: [('reyóye.', '레요제', '', True), ('Carrer del Reyoyé.', '까레르 델 레요제르', '', True),
         ('rellotge', '레요제', '와', False), ('Reyoyé.', '레요제르', '', True)],
    68: [('señor', '세뇨르', '는', False), ('señora', '세뇨라', '의', False), ('relojes', '렐로헤스', '는', False),
         ('reloj', '렐로흐', '가', False), ('s', '스', '나', False), ('es', '에스', '가', False), ('M.', '엠', '은', False)],
    71: [('antes.', '안떼스', '', True), ('ahora.', '아오라', '', True)],
    84: [('cerrado.', '세라도', '', True), ('vacaciones', '바까시오네스', '는', False), ('hoy.', '오이', '', True),
         ('antes', '안떼스', '에', False), ('hoy', '오이', '', False)],
}
# ③ 원어 철자(readings.tsv 적용 뒤 글. 숫자는 한자어 수로)
ORIG = {
    62: 'mira. 봐. plaza. 광장. 까레르와 까예처럼, 여기서는 광장도 이름이 두 개였다. 플라사와, 플라자. '
        '표지판에는 언제나 카탈루냐어가 적혀 있었다. 그리고 몬세는 스페인어를 español이라고 하지 않고 castellano라고 했다. '
        '카탈루냐에서는 스페인어를 흔히 그렇게 부른다. 이 나라에는 스페인의 말이 하나만 있는 게 아니니까. '
        'plaza 한가운데에는 가느다란 탑이 서 있었다. 나는 탑을 가리켰다. 오늘 아침에 배운 마법의 문장이 있었다.',
    66: 'reyóye. 나는 숨을 멈췄다. 봉투의 주소가 떠올랐다. Carrer del Reyoyé. 레요예와 Reyoyé. 시계와 시계공. '
        '몬세가 내 얼굴을 보고 천천히 고개를 끄덕였다.',
    68: 'señor는 señora의 남자 짝이었다. 그리고 relojes는 reloj가 여러 개라는 뜻이었다. '
        '스페인어는 여러 개가 되면 끝에 s나 es가 붙는다. 시계들의 아저씨. 시계공의 거리. '
        '할머니에게 편지를 보낸 M.은 시계공의 거리에 살았다. 몬세가 광장에서 이어지는 골목 모퉁이를 가리켰다. '
        '거기에는 평범한 낡은 건물이 서 있었고, 일층은 휴대폰 가게였다.',
    71: 'antes. 예전에. ahora. 지금. 두 단어 사이에 반세기 가까운 시간이 있었다. 나는 휴대폰 가게의 반짝이는 유리문을 '
        '오래 바라보았다. 할머니의 편지가 출발한 곳은 이제 세상에 없었다. 몬세가 내 손을 꼭 쥐었다.',
    84: 'cerrado. 닫힌. vacaciones는 앱을 열지 않아도 알 것 같았다. 휴가. 팔월의 바르셀로나에서는 동네 가게들이 '
        '몇 주씩 문을 닫는다고 했다. hoy. 오늘. 오늘은 안 된다는 뜻이었다. 시계공의 거리는 antes에 사라졌고, '
        '열쇠공방은 hoy 닫혀 있었다. 나는 실망한 채 돌아서려다가, 진열창에 눈이 멈췄다.',
}
# ② 한글 표기(된소리). rellotge 레요제 / Rellotger 레요제르로 구별, 's나 es'는 '스나 에스', M.은 '엠'
HANGUL = {
    62: '미라. 봐. 쁠라사. 광장. 까레르와 까예처럼, 여기서는 광장도 이름이 두 개였다. 플라사와, 플라자. '
        '표지판에는 언제나 카탈루냐어가 적혀 있었다. 그리고 몬세는 스페인어를 에스빠뇰이라고 하지 않고 까스떼야노라고 했다. '
        '카탈루냐에서는 스페인어를 흔히 그렇게 부른다. 이 나라에는 스페인의 말이 하나만 있는 게 아니니까. '
        '쁠라사 한가운데에는 가느다란 탑이 서 있었다. 나는 탑을 가리켰다. 오늘 아침에 배운 마법의 문장이 있었다.',
    66: '레요제. 나는 숨을 멈췄다. 봉투의 주소가 떠올랐다. 까레르 델 레요제르. 레요제와 레요제르. 시계와 시계공. '
        '몬세가 내 얼굴을 보고 천천히 고개를 끄덕였다.',
    68: '세뇨르는 세뇨라의 남자 짝이었다. 그리고 렐로헤스는 렐로흐가 여러 개라는 뜻이었다. '
        '스페인어는 여러 개가 되면 끝에 스나 에스가 붙는다. 시계들의 아저씨. 시계공의 거리. '
        '할머니에게 편지를 보낸 엠은 시계공의 거리에 살았다. 몬세가 광장에서 이어지는 골목 모퉁이를 가리켰다. '
        '거기에는 평범한 낡은 건물이 서 있었고, 일층은 휴대폰 가게였다.',
    71: '안떼스. 예전에. 아오라. 지금. 두 단어 사이에 반세기 가까운 시간이 있었다. 나는 휴대폰 가게의 반짝이는 유리문을 '
        '오래 바라보았다. 할머니의 편지가 출발한 곳은 이제 세상에 없었다. 몬세가 내 손을 꼭 쥐었다.',
    84: '세라도. 닫힌. 바까시오네스는 앱을 열지 않아도 알 것 같았다. 휴가. 팔월의 바르셀로나에서는 동네 가게들이 '
        '몇 주씩 문을 닫는다고 했다. 오이. 오늘. 오늘은 안 된다는 뜻이었다. 시계공의 거리는 안떼스에 사라졌고, '
        '열쇠공방은 오이 닫혀 있었다. 나는 실망한 채 돌아서려다가, 진열창에 눈이 멈췄다.',
}
SEGS = list(SPOTS)


def score(text, heard, lang):
    """V.score와 같되 autojunk 끔. 200자 넘는 문단에서 difflib autojunk가 자주 나오는 자모를 버려
    거의 맞게 들린 문단도 0.64로 나왔다(11-17, ② 62)."""
    a, b = V.norm(text, lang), V.norm(heard, lang)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


def log(*a):
    print(*a, flush=True)


def sec(p):
    return len(p) / 2 / A.RATE


def arr(p):
    return np.frombuffer(p, np.int16).astype(np.float32)


def rms_db(p):
    a = arr(p)
    a = a[np.abs(a) > 500]
    return 20 * math.log10(math.sqrt(float((a ** 2).mean())) / 32768) if len(a) else -99.0


def semis(f1, f2):
    return 12 * math.log2(f1 / f2) if f1 and f2 else None


def narr_post(p):
    """서술 토막 처리: 지금 파이프라인과 같게(빠르기 1.08 → 음량 → 앞뒤 페이드)."""
    return V.fade(A.level(V.speed(p, V.PACE_COSY['narr_speed'])))


def tight(p, margin=0.02):
    """말소리 앞뒤를 바짝(최대 진폭의 1.5% 문턱, margin초 여유) 자르고 10 ms 페이드."""
    a = arr(p)
    if not len(a):
        return p
    thr = max(150, np.abs(a).max() * SIL_THR)
    idx = np.nonzero(np.abs(a) > thr)[0]
    if not len(idx):
        return p
    i, j = max(0, idx[0] - int(A.RATE * margin)), min(len(a), idx[-1] + int(A.RATE * margin))
    return V.fade(p[2 * i:2 * j], 0.01)


# ── 무음·섬 찾기 ──────────────────────────────────────
FR = int(A.RATE * 0.01)


def frames(p):
    a = np.abs(arr(p))
    n = len(a) // FR
    lv = a[:n * FR].reshape(n, FR).max(axis=1)
    return lv < max(150, lv.max() * SIL_THR)          # True = 조용함


def island(quiet, t0, t1):
    """받아쓰기 시각 [t0,t1] 의 가운데가 든 소리 섬과 앞뒤 무음 길이(초).
    섬: 0.12초 이상 무음으로 둘러싸인 구간이 아니어도, 짧은 틈(<0.12초)은 섬 안으로 본다."""
    n = len(quiet)
    k = min(n - 1, max(0, int((t0 + t1) / 2 * 100)))
    if quiet[k]:                                       # 가운데가 조용하면 가장 가까운 소리 칸으로
        cand = [i for i in range(max(0, k - 15), min(n, k + 15)) if not quiet[i]]
        if not cand:
            return None
        k = min(cand, key=lambda i: abs(i - k))
    gap = int(MIN_SIL * 100)

    def run(i, step):                                  # i에서 step 방향으로 이어진 무음 길이(칸)
        c = 0
        while 0 <= i < n and quiet[i]:
            c += 1; i += step
        return c
    s = k
    while s > 0:
        if quiet[s - 1]:
            r = run(s - 1, -1)
            if r >= gap or s - r <= 0:
                break
            s -= r
        else:
            s -= 1
    e = k
    while e < n - 1:
        if quiet[e + 1]:
            r = run(e + 1, 1)
            if r >= gap or e + r >= n - 1:
                break
            e += r
        else:
            e += 1
    pre, post = run(s - 1, -1), run(e + 1, 1)
    d = dict(s=s / 100, e=(e + 1) / 100, pre=pre / 100, post=post / 100,
             cut_a=(s - pre / 2) / 100, cut_b=(e + 1 + post / 2) / 100, edge='')
    # 문단 맨 앞·맨 끝은 장 안에서 문단 쉼(0.9초)과 닿는다 → 무음 경계로 본다. 자르는 자리는 녹음 끝
    para = V.PACE_COSY['pause']['para']
    if s - pre <= 0:
        d.update(pre=para, cut_a=0.0, edge='앞=문단 경계')
    if e + 1 + post >= n:
        d.update(post=para, cut_b=n / 100, edge=(d['edge'] + ' 뒤=문단 경계').strip())
    return d


def find_spots(words, spots):
    """받아쓰기 낱말 목록에서 자리(한글 표기+조사)를 차례로 찾는다 → [(자리, start, end, 들린 말, 닮음)]."""
    out, i = [], 0
    for sp in spots:
        target = V.jamo((sp[1] + sp[2]).replace(' ', ''))
        latin = ''.join(c for c in sp[0].lower() if c.isalnum()) + V.jamo(sp[2])   # 받아쓰기가 로마자로 적을 때(③)
        best = (0, None)
        for a in range(i, len(words)):                 # 남은 낱말 전부(같은 점수면 앞쪽). 14개 안에서만 찾다가 놓쳤다
            for n in (1, 2, 3):
                if a + n > len(words):
                    break
                got = ''.join(w['word'] for w in words[a:a + n])
                g = V.jamo(''.join(c for c in got.lower() if c.isalnum()))
                r = max(difflib.SequenceMatcher(None, target, g).ratio(), difflib.SequenceMatcher(None, latin, g).ratio())
                if r > best[0] + 1e-9:
                    best = (r, (a, n, got.strip()))
        if best[1] and best[0] >= 0.45:
            a, n, got = best[1]
            out.append((sp, words[a]['start'], words[a + n - 1]['end'], got, round(best[0], 2)))
            i = a + n
        else:
            out.append((sp, None, None, '', 0.0))
    return out


# ── 생성 ─────────────────────────────────────────────
def gen_para(text, ref_text, bar=V.PASS['ko']):
    """문단 한 토막. 받아쓰기는 ref_text(한글 표기판)와 비교해 bar 미달이면 시드를 바꿔 다시(같은 토막 재시도).
    ③은 받아쓰기가 스페인어 낱말을 로마자로 적어 일치가 낮게 나오므로 bar를 낮춘다(진짜로 뭉개진 것만 다시)."""
    best = None
    for seed in (7, 11, 23, 37):
        p, m = V.attempt(NARR, 'narr1', text, 'ko', 'plain', seed)
        if not p:
            continue
        sc = score(ref_text, m['heard'], 'ko')
        e = V.expect(text, 'ko')
        good = sc >= bar and e * 0.35 <= m['sec'] <= e * 2.6 + 0.6
        log(f'    seed {seed}: 일치 {sc:.3f} {m["sec"]}초 {"통과" if good else "미달"}')
        if best is None or sc > best[2]:
            best = (p, m, sc)
        if good:
            break
    return best


def vc(src_pcm, pad, seed):
    """IndexTTS 토막을 narr1 음색으로(inference_vc). 캐시: cache_vb/vc_<key>.wav"""
    ref, _ = V.ref_of('narr1', short=True)
    key = hashlib.sha1(hashlib.sha1(src_pcm).digest() + f'|{pad}|{seed}|{V.refsig(NARR)}'.encode()).hexdigest()[:16]
    wav = V.CACHE / f'vc_{key}.wav'
    if wav.exists():
        return V.pcm_of(wav)
    z = b'\0\0' * int(A.RATE * pad)
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d) / 'src.wav', Path(d) / 'o.wav'
        # inference_vc 는 원음을 16 kHz로 읽는다(_extract_speech_token). 24 kHz wav를 그대로 넘기면 작업자 안 load_wav가 바꾼다
        V.save(src, z + src_pcm + z)
        p = V.worker('cosy')
        p.stdin.write(json.dumps(dict(vc=True, src=str(src), ref=ref, seed=seed, out=str(out))) + '\n'); p.stdin.flush()
        r = V.readj(p, timeout=300)
        if not r:
            p.kill(); V._procs.pop('cosy', None)
        if not r.get('ok') or not out.exists():
            log(f'    ! vc 실패: {r.get("err")}')
            return b''
        pcm = V.pcm_of(out)
    V.save(wav, pcm)
    return pcm


def shift(pcm, semitones, ratio):
    """rubberband(포먼트 보존 -F, R3 엔진): 음높이 semitones, 길이 ratio배."""
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'
        V.save(a, pcm)
        subprocess.run(['rubberband', '-q', '-3', '-F', '-t', f'{ratio:.5f}', '-p', f'{semitones:.4f}', str(a), str(b)],
                       check=True, capture_output=True)
        return V.pcm_of(b)


def fit(es_pcm, ko_pcm):
    """스페인어 토막을 한글 대역 소리에 맞춘다 → (맞춘 pcm, 정보) 또는 (None, 정보)."""
    es_pcm = tight(es_pcm)
    fe, fk = V.f0_of(es_pcm), V.f0_of(ko_pcm)
    d = semis(fe, fk)
    ratio = sec(ko_pcm) / sec(es_pcm)
    info = dict(st_before=round(d, 2) if d is not None else '', len_ratio=round(ratio, 3), es_sec=round(sec(es_pcm), 2),
                ko_sec=round(sec(ko_pcm), 2))
    if d is None:
        return None, dict(info, why='음높이 못 잼')
    if abs(d) > MAX_ST:
        return None, dict(info, why=f'음높이 차 {d:+.2f}반음 > {MAX_ST}')
    if abs(ratio - 1) > MAX_LEN:
        return None, dict(info, why=f'길이 비 {ratio:.2f} (±{MAX_LEN:.0%} 밖)')
    p = shift(es_pcm, -d, ratio)
    g = 10 ** ((rms_db(ko_pcm) - rms_db(p)) / 20)
    a = np.clip(arr(p) * g, -32767, 32767).astype(np.int16)
    p = V.fade(a.tobytes(), 0.01)
    st_after = semis(V.f0_of(p), fk)
    return p, dict(info, st_after=round(st_after, 2) if st_after is not None else '',
                   db_diff=round(rms_db(p) - rms_db(ko_pcm), 2), why='')


def es_score(pcm, text):
    h = V.hear(pcm, 'es') if sec(pcm) >= 0.15 else ''
    return round(score(text, h, 'es'), 3), h


# ── 조립 ─────────────────────────────────────────────
def qa_rows():
    with open(QA) as f:
        return [r for r in csv.DictReader(f, delimiter='\t')]


def now_para(seg, rows):
    """① 지금: _v4 토막을 build()와 같은 방식으로 잇는다. → (pcm, 스페인어 토막의 [시작,끝] 목록)"""
    rs = [r for r in rows if int(r['seg']) == seg]
    parts, spans, t, prev = [], [], 0, None
    for r in rs:
        p = V.pcm_of(V.CACHE / f'{r["key"]}.wav')
        p = V.fade(A.level(V.speed(p, V.PACE_COSY['narr_speed'])))
        if prev is not None:
            g = V.PACE_COSY['join']['stop'] if __import__('re').search(r'[.?!…:]$', prev) else V.PACE_COSY['join']['mid']
            parts.append(b'\0\0' * int(A.RATE * g)); t += int(A.RATE * g)
        if r['lang'] == 'es':
            spans.append((r['text'], t / A.RATE, (t + len(p) // 2) / A.RATE))
        parts.append(p); t += len(p) // 2; prev = r['text']
    return b''.join(parts), spans


def splice(base, isl, es):
    """base의 [cut_a, cut_b]를 무음 + es + 무음으로 바꾼다. es 소리는 섬 시작 자리에서 시작."""
    a, b = int(isl['cut_a'] * A.RATE), int(isl['cut_b'] * A.RATE)
    s = int(isl['s'] * A.RATE)
    e_new = s + len(es) // 2
    post = int((isl['cut_b'] - isl['e']) * A.RATE)
    head = V.fade(base[:2 * a], 0.01)[:2 * a]
    tail = base[2 * b:]
    return head + b'\0\0' * (s - a) + es + b'\0\0' * post + tail, (e_new - (s + int((isl['e'] - isl['s']) * A.RATE)))


def mp3(pcm, path):
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / 'a.wav'
        V.save(w, pcm)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(w), '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '192k',
                        str(path)], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = qa_rows()
    segs = A.segments(CH)
    table = []
    T = lambda **k: table.append(k)
    paras = {k: {} for k in ('①', '②', '③', '④a', '④b')}

    # ① 지금
    for seg in SEGS:
        p, spans = now_para(seg, rows)
        paras['①'][seg] = p
        q = frames(p)
        h = V.hear(p, 'ko')
        T(판='①', 문단=seg, 자리='(문단)', 받아쓰기일치=round(score(HANGUL[seg], h, 'ko'), 3), 길이=round(sec(p), 2),
          비고='', 들린말=h)
        for txt, t0, t1 in spans:
            isl = island(q, t0, t1)
            T(판='①', 문단=seg, 자리=txt, 앞무음=isl['pre'] if isl else '', 뒤무음=isl['post'] if isl else '',
              비고='yunha 목소리 토막')
    log('① 끝')

    # ②③ 생성
    for seg in SEGS:
        log(f'② {seg}')
        p, m, sc = gen_para(HANGUL[seg], HANGUL[seg])
        paras['②'][seg] = narr_post(p)
        T(판='②', 문단=seg, 자리='(문단)', 받아쓰기일치=round(sc, 3), 길이=round(sec(paras['②'][seg]), 2),
          비고=f'seed {m["seed"]}', 들린말=m['heard'])
        log(f'③ {seg}')
        p, m, sc = gen_para(ORIG[seg], HANGUL[seg], bar=0.75)
        paras['③'][seg] = narr_post(p)
        T(판='③', 문단=seg, 자리='(문단)', 받아쓰기일치=round(sc, 3), 길이=round(sec(paras['③'][seg]), 2),
          비고=f'seed {m["seed"]} (한글 표기판과 비교)', 들린말=m['heard'])

    # 자리 찾기(②③): 받아쓰기 낱말 시각
    where = {}
    for ver in ('②', '③'):
        for seg in SEGS:
            p = paras[ver][seg]
            ws = V.hear(p, 'ko', words=True)
            q = frames(p)
            found = find_spots(ws, SPOTS[seg])
            where[ver, seg] = []
            for sp, t0, t1, got, sim in found:
                isl = island(q, t0, t1) if t0 is not None else None
                if isl:                                # 섬 안에 그 자리 말고 다른 낱말이 있으면 교체 대상이 아니다
                    inside = [w for w in ws if isl['s'] - 0.02 <= (w['start'] + w['end']) / 2 <= isl['e'] + 0.02]
                    own = [w for w in inside if t0 - 0.02 <= (w['start'] + w['end']) / 2 <= t1 + 0.02]
                    isl['others'] = ' '.join(w['word'].strip() for w in inside if w not in own)
                where[ver, seg].append((sp, isl, got, sim, t0, t1))
                row = dict(판=ver, 문단=seg, 자리=sp[0], 앞무음=isl['pre'] if isl else '', 뒤무음=isl['post'] if isl else '',
                           들린말=got, 비고=(f'닮음 {sim} ' + (isl['edge'] if isl else '')).strip() if t0 is not None else '못 찾음')
                if ver == '③' and t0 is not None:
                    # 원어 낱말이 제대로 읽혔는지: 그 어절을 잘라 스페인어로 받아쓴다. 조사: 들린 어절이 조사로 끝나는지
                    clip = p[2 * int(max(0, t0 - 0.05) * A.RATE):2 * int((t1 + 0.05) * A.RATE)]
                    s_, h_ = es_score(clip, sp[0].rstrip('.'))
                    row['원어읽힘'] = f'{s_} ({h_})'
                    if sp[2]:
                        tail = ''.join(c for c in got if c.isalnum())
                        row['조사온전'] = 'O' if tail.endswith(sp[2]) else f'X({tail[-3:]})'
                table.append(row)

    # ④ 교체
    es_rows = {(int(r['seg']), r['text']): r for r in rows if r['lang'] == 'es'}
    for src in ('a', 'b'):
        ver = '④' + src
        for seg in SEGS:
            base = paras['②'][seg]
            q_shift = 0.0                                     # 앞 교체로 늘거나 준 시간(초)
            for sp, isl, got, sim, t0, t1 in where['②', seg]:
                if not sp[3]:
                    continue
                row = dict(판=ver, 문단=seg, 자리=sp[0], 들린말=got)
                if isl is None:
                    table.append(dict(row, 비고='교체 안 함: 자리 못 찾음')); continue
                isl = {k: (v + q_shift if k in ('s', 'e', 'cut_a', 'cut_b') else v) for k, v in isl.items()}
                row.update(앞무음=isl['pre'], 뒤무음=isl['post'], 경계=isl['edge'])
                if isl.get('others'):
                    table.append(dict(row, 비고=f'교체 안 함: 무음 섬 안에 다른 낱말({isl["others"]})')); continue
                if isl['pre'] < MIN_SIL or isl['post'] < MIN_SIL:
                    table.append(dict(row, 비고=f'교체 안 함: 무음 부족(앞 {isl["pre"]} 뒤 {isl["post"]})')); continue
                ko = base[2 * int(isl['s'] * A.RATE):2 * int(isl['e'] * A.RATE)]
                text = sp[0]
                cands = []                                    # (설명, es pcm, 받아쓰기 점수, 들린말)
                if src == 'a':
                    tries = [t for t in V.TRIES if t[0] == 'carrier'] + [t for t in V.TRIES if t[0] == 'plain']
                    for mode, seed in tries:
                        p, m = V.attempt(NARR, 'narr1', text, 'es', mode, seed)
                        if not p:
                            continue
                        m['tries'] = 1
                        fitted, info = fit(p, ko)
                        cands.append((f'{mode} {seed}', fitted, info, m['score'], m['heard'], V.ok(m)))
                        log(f'  {ver} {seg} {text} {mode} {seed}: 일치 {m["score"]} {info.get("why") or "맞춤 " + str(info.get("st_after"))}')
                        if fitted is not None and V.ok(m):
                            break
                else:
                    r = es_rows.get((seg, text))
                    if not r:
                        table.append(dict(row, 비고='교체 안 함: IndexTTS 토막 없음')); continue
                    srcp = V.pcm_of(V.CACHE / f'{r["key"]}.wav')
                    done = False
                    for seed in (7, 11):
                        for pad in (0.0, 0.3):
                            p = vc(srcp, pad, seed)
                            if not p:
                                continue
                            sc, h = es_score(tight(p), text)
                            fitted, info = fit(p, ko)
                            okk = sc >= (0.6 if V.CATALAN.search(text) else (0.74 if len(V.norm(text, 'es')) <= 4 else V.PASS['es']))
                            cands.append((f'vc pad {pad} seed {seed}', fitted, info, sc, h, okk))
                            log(f'  {ver} {seg} {text} pad {pad} seed {seed}: 일치 {sc} ({h}) {info.get("why") or "맞춤 " + str(info.get("st_after"))}')
                        good = [c for c in cands if c[1] is not None and c[5]]
                        if good:
                            done = True; break
                    if not cands:
                        table.append(dict(row, 비고='교체 안 함: vc 실패')); continue
                good = [c for c in cands if c[1] is not None and c[5]]
                if not good:
                    c = max(cands, key=lambda c: c[3])
                    why = c[2].get('why') or '받아쓰기 미달'
                    table.append(dict(row, 받아쓰기일치=c[3], 음높이차=c[2].get('st_before', ''), 비고=f'교체 안 함: {why} [{c[0]}] ({c[4]})'))
                    continue
                c = min(good, key=lambda c: abs(c[2]['st_before']))
                base, dlen = splice(base, isl, c[1])
                q_shift += dlen / A.RATE
                table.append(dict(row, 받아쓰기일치=c[3], 음높이차=c[2]['st_after'], 음량차=c[2]['db_diff'],
                                  길이=c[2]['es_sec'], 비고=f'{row.get("경계", "")} 교체 [{c[0]}] 맞추기 전 {c[2]["st_before"]:+}반음, 길이비 {c[2]["len_ratio"]}',
                                  들린말=c[4]))
            paras[ver][seg] = base
            h = V.hear(base, 'ko')
            table.append(dict(판=ver, 문단=seg, 자리='(문단)', 받아쓰기일치=round(score(HANGUL[seg], h, 'ko'), 3),
                              길이=round(sec(base), 2), 들린말=h, 비고='한국어 받아쓰기(교체 자리는 스페인어라 일치가 조금 내려감)'))

    # 파일
    name = {'①': '①지금', '②': '②한글', '③': '③원어', '④a': '④a교체_cosy', '④b': '④b교체_vc'}
    gap = b'\0\0' * int(A.RATE * 1.5)
    for ver, d in paras.items():
        for seg in SEGS:
            mp3(d[seg], OUT / f'{seg}_{name[ver]}.mp3')
        mp3(gap.join(d[seg] for seg in SEGS), OUT / f'전체_{name[ver]}.mp3')
    cols = ['판', '문단', '자리', '받아쓰기일치', '길이', '앞무음', '뒤무음', '음높이차', '음량차', '원어읽힘', '조사온전', '비고', '들린말']
    order = {k: i for i, k in enumerate(['①', '②', '③', '④a', '④b'])}
    table.sort(key=lambda r: (order[r['판']], r['문단'], r['자리'] != '(문단)'))
    with open(OUT / '검사표.tsv', 'w') as f:
        f.write('\t'.join(cols) + '\n')
        for r in table:
            f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in cols) + '\n')
    log('→', OUT)


if __name__ == '__main__':
    main()
